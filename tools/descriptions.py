#!/usr/bin/env python3
"""Check the frontmatter of every skill and agent, so that strict YAML readers (GitHub among them) accept it.

    python3 tools/descriptions.py

A description is one plain line. It fails here when it holds ": " or " #" (YAML reads them as a key or a
comment), starts with a character YAML gives a meaning, is longer than 1024 characters, or is not in English
letters (a description is English only; phrases in other languages belong in the body of the skill).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 1024


def problems(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    head = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not head:
        return ["no frontmatter"]
    found = []
    for line in head.group(1).split("\n"):
        key, colon, value = line.partition(": ")
        if not colon or not re.fullmatch(r"[A-Za-z][\w-]*", key):
            found.append(f"not a 'key: value' line: {line[:60]}")
            continue
        if value[:1] in "\"'":            # a quoted value is read as written
            continue
        if ": " in value:
            found.append(f"{key}: holds ': ' ({value[max(0, value.index(': ') - 30):value.index(': ') + 20]!r})")
        if " #" in value:
            found.append(f"{key}: holds ' #'")
        if value[:1] in "[]{}>|*&!%@`#,?-":
            found.append(f"{key}: starts with {value[:1]!r}")
        if key == "description":
            if len(value) > LIMIT:
                found.append(f"description: {len(value)} characters, the limit is {LIMIT}")
            other = re.findall(r"[^\x00-\x7f]+", value)
            if other:
                found.append(f"description: not English only ({other[0]!r})")
    return found


def main() -> int:
    bad = 0
    for path in sorted(ROOT.glob("skills/*/SKILL.md")) + sorted(ROOT.glob("agents/*.md")):
        for problem in problems(path):
            print(f"{path.relative_to(ROOT).as_posix()}: {problem}")
            bad += 1
    print(f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
