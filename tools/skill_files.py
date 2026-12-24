#!/usr/bin/env python3
"""Every file under references/ of a skill is named in its SKILL.md, so no part of a skill is left where nothing leads to it.

A skill's SKILL.md stays in the conversation for as long as the session lasts and comes back after every summary of
it, so it holds the steps and what applies throughout; what belongs to one step or one situation is in a file under
references/ that is read at that step. That only works when SKILL.md says the file exists: a file that is only
named in another reference file may be read in part. A long reference file lists what it holds at its top.

    python3 tools/skill_files.py            the check
    python3 tools/skill_files.py --sizes    also print the size of every SKILL.md, largest first
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    problems, sizes = [], []
    for skill in sorted((ROOT / "skills").iterdir()):
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        sizes.append((len(text), text.count("\n"), skill.name))
        for path in sorted((skill / "references").glob("*.md")) if (skill / "references").is_dir() else []:
            if f"references/{path.name}" not in text:
                problems.append(f"{skill.name}: references/{path.name} is not named in SKILL.md, so nothing leads to it")
            body = path.read_text(encoding="utf-8")
            if body.count("\n") > 100 and "## Contents" not in body and body.count("\n## ") > 1 and path.name != "upgrade-notes.md":
                problems.append(f"{skill.name}: references/{path.name} has over 100 lines and no '## Contents' at its top; a reader who "
                                "looks at the start of it does not see what it holds")
    if "--sizes" in sys.argv:
        for size, lines, name in sorted(sizes, reverse=True):
            print(f"{size:>7,} chars {lines:>4} lines  {name}")
        print(f"{sum(size for size, _, _ in sizes):>7,} chars in all")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("every file under references/ is named in the SKILL.md of its skill")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
