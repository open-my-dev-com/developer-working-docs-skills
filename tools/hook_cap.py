#!/usr/bin/env python3
"""What a session start hands to the agent fits inside what a coding tool lets one hook hand over.

Claude Code caps the text of one hook at 10,000 characters; what is longer is replaced by a preview of its first
2,000 and the agent is not told to read the rest. The index with its standing rules is longer than that. So it is
handed over in three parts, one hook each. Checked here: every part is inside the cap, every section of the index
is in exactly one part, a project with a very long index still gets what the session must be told, and the plugin
runs one hook for each part.

    python3 tools/hook_cap.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
CAP = 10000
PARTS = ("index", "rules-1", "rules-2")


def hook(root: Path, part: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(DEVDOCS), "hook", "--part", part], capture_output=True, text=True, check=False, cwd=root,
                          input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(root)}))
    try:
        return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]
    except (ValueError, KeyError):
        return ""


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        shutil.copytree(ROOT / "skills" / "write-requirements-spec-html" / "assets" / "example", root / "docs" / "requirements")
        (root / "docs" / "devdocs.json").write_text('{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Kim"}}', encoding="utf-8")
        texts = {part: hook(root, part) for part in PARTS}
        for part, text in texts.items():
            if not text:
                problems.append(f"the hook hands nothing over for the part '{part}'")
            elif len(text) > CAP:
                problems.append(f"the part '{part}' is {len(text)} characters: more than a tool lets one hook hand over ({CAP}), so the agent would see its first lines only")
        index = (root / "docs" / "INDEX.md").read_text(encoding="utf-8")
        for title in re.findall(r"^## (.+)$", index, re.M):
            where = [part for part, text in texts.items() if f"## {title}" in text]
            if len(where) != 1:
                problems.append(f"the section '{title}' of the index is handed over {len(where)} times; each section is in exactly one part")
        # A project whose index is very long: what the session must be told is still there, and the rest is pointed to.
        areas = root / "docs" / "requirements" / "source" / "areas.json"
        listed = json.loads(areas.read_text(encoding="utf-8"))
        first = listed[0]
        for number in range(400):
            listed.append({**first, "code": f"X{number:03d}"[:4], "name": f"An area with a long name, number {number}, that makes the index grow"})
        areas.write_text(json.dumps(listed, ensure_ascii=False), encoding="utf-8")
        long = hook(root, "index")
        if len(long) > CAP:
            problems.append(f"with a very long index the first part is {len(long)} characters, past the cap")
        if "Lookup command for this project" not in long:
            problems.append("with a very long index the session is not told the lookup command")
    sys.path.insert(0, str(DEVDOCS.parent))
    import devdocs
    notes = "# This session\nLookup command for this project: x"
    cut = devdocs.capped("## One\n" + "a line of the index\n" * 300 + "\n## Two\n" + "another line\n" * 600, notes)
    if len(cut) > CAP or not cut.startswith(notes) or "## One" not in cut or "## Two" in cut or "goes on in" not in cut:
        problems.append("an index past the cap is not cut at a section, after what the session must be told, with where the rest is")
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    commands = [entry["command"] for group in hooks for entry in group["hooks"]]
    for part in PARTS[1:]:
        if not any(f"hook --part {part}" in command for command in commands):
            problems.append(f"the plugin runs no hook for the part '{part}'")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "what a session start hands over fits inside the cap of one hook, in three parts")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
