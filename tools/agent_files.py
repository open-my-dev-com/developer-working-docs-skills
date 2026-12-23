#!/usr/bin/env python3
"""The block of the rules reaches every agent that works in the folder, or the commands say which one it misses.

The block goes into AGENTS.md. A folder that also has a CLAUDE.md is named unless that file takes AGENTS.md in with a
line `@AGENTS.md`; a folder set up for Gemini CLI is named unless GEMINI.md takes it in or the settings name it; a
block that is in CLAUDE.md only, next to an AGENTS.md, is named. A folder with AGENTS.md alone is not named.

A project whose rules are in CLAUDE.md and that has no AGENTS.md is asked about once, at an upgrade: the answer to
leave it is kept, and the next upgrade does not ask again.

    python3 tools/agent_files.py
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = {"working rules": ROOT / "skills" / "define-working-rules" / "scripts" / "rules.py",
           "coding rules": ROOT / "skills" / "define-coding-rules" / "scripts" / "coding.py"}


def module(path: Path):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem + "_checked", path)
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    sys.path.pop(0)
    return made


def main() -> int:
    problems = []
    for what, path in SCRIPTS.items():
        reach = module(path).reach
        cases = [("AGENTS.md alone", {"AGENTS.md": "x"}, ["AGENTS.md"], None),
                 ("CLAUDE.md that does not take AGENTS.md in", {"AGENTS.md": "x", "CLAUDE.md": "# Project\n"}, ["AGENTS.md"], "@AGENTS.md"),
                 ("CLAUDE.md that takes AGENTS.md in", {"AGENTS.md": "x", "CLAUDE.md": "# Project\n\n@AGENTS.md\n"}, ["AGENTS.md"], None),
                 (".claude/CLAUDE.md that takes it in", {"AGENTS.md": "x", ".claude/CLAUDE.md": "@../AGENTS.md\n"}, ["AGENTS.md"], None),
                 ("GEMINI.md that does not take it in", {"AGENTS.md": "x", "GEMINI.md": "# Project\n"}, ["AGENTS.md"], "Gemini CLI"),
                 ("Gemini settings that name AGENTS.md", {"AGENTS.md": "x", "GEMINI.md": "", ".gemini/settings.json": '{"context": {"fileName": ["AGENTS.md"]}}'},
                  ["AGENTS.md"], None),
                 ("the block in CLAUDE.md next to an AGENTS.md", {"AGENTS.md": "x", "CLAUDE.md": "x"}, ["CLAUDE.md"], "not in AGENTS.md"),
                 ("the block in CLAUDE.md, no AGENTS.md", {"CLAUDE.md": "x"}, ["CLAUDE.md"], None),
                 ("no block anywhere", {"CLAUDE.md": "x"}, [], None)]
        for name, files, holders, expected in cases:
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for file, text in files.items():
                    (folder / file).parent.mkdir(parents=True, exist_ok=True)
                    (folder / file).write_text(text, encoding="utf-8")
                notes = reach(folder, [folder / holder for holder in holders], what)
            if expected is None and notes:
                problems.append(f"{what}, {name}: nothing is missing, and a note was given: {notes[0][:90]}")
            if expected is not None and not any(expected in note for note in notes):
                problems.append(f"{what}, {name}: no note names '{expected}'")
    upgrade = ROOT / "skills" / "upgrade-dev-docs" / "scripts" / "upgrade.py"
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        (root / "docs" / "devdocs.json").write_text(json.dumps({"initialized": {"on": "2026-01-05"}, "skills": {"version": version}}), encoding="utf-8")
        (root / "CLAUDE.md").write_text("# Shop\n\n<!-- working-rules:start (generated) -->\nrules\n<!-- working-rules:end -->\n", encoding="utf-8")

        def run(*args: str) -> str:
            done = subprocess.run([sys.executable, "-B", str(upgrade), *args, "--root", str(root)], capture_output=True, text=True, check=False)
            return done.stdout + done.stderr
        said = run("look")
        if "agent files" not in said or "U-01" not in said:
            problems.append(f"an upgrade does not ask about rules that are in CLAUDE.md only: {said[:200]}")
        run("skip", "U-01", "--reason", "Kim: only one agent works here")
        applied = run("apply")
        if "recorded" not in applied:
            problems.append(f"the upgrade was not applied after the answer: {applied[:200]}")
        if "agent files" in run("look"):
            problems.append("the answer to leave the rules where they are was asked again at the next upgrade")
        (root / "AGENTS.md").write_text("x", encoding="utf-8")
        if "agent files" in run("look"):
            problems.append("a project that has AGENTS.md was asked about it at an upgrade")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("the block of the rules reaches each agent of the folder, or the note says which one it misses; an upgrade asks once")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
