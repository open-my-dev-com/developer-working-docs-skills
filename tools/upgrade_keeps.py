#!/usr/bin/env python3
"""What the user left as it is at one upgrade is not asked again at the next.

A remark of a check that was skipped with a reason is recorded when the upgrade is applied. At the next upgrade the
document comes up only for a remark that is new, and lists only that one. A project whose earlier upgrade did not
record the remarks keeps the answer that was given then for that document.

Run from the repository root:  python3 tools/upgrade_keeps.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPGRADE = ROOT / "skills" / "upgrade-dev-docs" / "scripts" / "upgrade.py"
EXAMPLE = ROOT / "skills" / "write-module-design-html" / "assets" / "example"
FOLDER = "docs/design/modules"


def run(root: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(UPGRADE), *args, "--root", str(root)], capture_output=True, text=True, check=False)
    return done.stdout + done.stderr


def no_caller(root: Path, ident: str, index: int) -> None:
    path = root / FOLDER / "source" / "modules" / f"{ident}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["operations"][index]["called_by"] = []
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def older(root: Path, drop_left: bool = False) -> None:
    path = root / "docs" / "devdocs.json"
    settings = json.loads(path.read_text(encoding="utf-8"))
    settings["skills"]["version"] = "0.0.1"           # as if a newer version had been installed since
    if drop_left:
        settings["skills"].pop("left", None)
    path.write_text(json.dumps(settings), encoding="utf-8")


def piece(said: str) -> str:
    """The text of the piece of work about the module design, or '' when there is none."""
    start = said.find(f"{FOLDER}: passes, with remarks")
    if start < 0:
        return ""
    end = said.find("\nU-", start)
    return said[start:end if end > 0 else len(said)]


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        shutil.copytree(EXAMPLE / "requirements", root / "requirements")      # where the example's project.json looks for them
        shutil.copytree(EXAMPLE / "design" / "modules", root / FOLDER)
        shutil.copytree(EXAMPLE / "design" / "codes", root / "docs" / "design" / "codes")      # a field of the example points to a code set
        (root / "docs" / "devdocs.json").write_text(json.dumps({"lang": "en", "initialized": {"on": "2026-01-01", "by": "Kim"}}), encoding="utf-8")
        no_caller(root, "MOD-ORD-001", 0)             # a remark the user will want left as it is
        said = run(root, "look")
        if "cancel" not in piece(said) or "[OPEN]" not in said:
            problems.append("a document with a remark is not listed at the first upgrade")
        for ident in re.findall(r"^(U-\d+)  \[OPEN\]", said, re.M):
            run(root, "skip", ident, "--reason", "Kim: the caller is outside this project, leave it")
        if "recorded" not in run(root, "apply"):
            problems.append("the upgrade was not applied")
        older(root)
        said = run(root, "look")
        if piece(said):
            problems.append("a remark the user left as it is is asked about again at the next upgrade")
        if "left as they are" not in said:
            problems.append("the next upgrade does not say that the remark was left on the user's word")
        no_caller(root, "MOD-CRT-001", 1)             # something new since then
        said = run(root, "look")
        text = piece(said)
        if "add_line" not in text:
            problems.append("a new remark is not listed at the next upgrade")
        if "'cancel'" in text:
            problems.append("the remark that was left is listed again beside the new one")
        older(root, drop_left=True)                   # a project whose earlier upgrade recorded only the reason
        said = run(root, "look")
        if f"[skipped]  {FOLDER}" not in said or "leave it" not in piece(said):
            problems.append("a project without recorded remarks is asked again about a document the user said to leave at the earlier upgrade")
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print("a remark left as it is at one upgrade is not asked again at the next; only what is new is listed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
