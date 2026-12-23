#!/usr/bin/env python3
"""The number in an id has no largest value: a kind that is full is made wider, and the count goes on.

With REQ-...-999 taken, the next id is not given out and the message names the command. `ids.py widen REQ` lists what
would change and writes nothing; with --write every id of the kind has one more digit (001 becomes 0001), in file
names and in every document, the documents still render, a copy of every file as it was is kept, and the next id is
1000. A file outside docs/ is listed and left alone, `devdocs.py impact` takes the id in the old width, and an id is
never made shorter.

    python3 tools/id_width.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
IDS = SKILLS / "find-dev-docs" / "scripts" / "ids.py"
DEVDOCS = SKILLS / "find-dev-docs" / "scripts" / "devdocs.py"
REQUIREMENTS = SKILLS / "write-requirements-spec-html" / "scripts" / "render_spec.py"
DECISIONS = SKILLS / "track-decisions" / "scripts" / "render_spec.py"


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(SKILLS / "write-requirements-spec-html" / "assets" / "example", root / "docs" / "requirements")
        (root / "docs" / "devdocs.json").write_text(json.dumps({"initialized": {"on": "2026-01-05", "by": "Kim"}}), encoding="utf-8")
        (root / "src").mkdir()
        (root / "src" / "cart.py").write_text("# REQ-MEM-001\n", encoding="utf-8")

        def run(script: Path, *args: str) -> tuple[int, str]:
            done = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False, cwd=root,
                                  env=dict(os.environ, DEVDOCS_NO_INDEX="1"))
            return done.returncode, done.stdout + done.stderr
        first = next((root / "docs" / "requirements" / "source").rglob("REQ-MEM-001.json"))
        last = json.loads(first.read_text(encoding="utf-8"))
        last.update({"id": "REQ-MEM-999", "title": "Leave the shop", "statement": last["statement"].rstrip(".") + ", also on a second visit."})
        (first.parent / "REQ-MEM-999.json").write_text(json.dumps(last, ensure_ascii=False, indent=2), encoding="utf-8")
        code, said = run(REQUIREMENTS, "docs/requirements", "--next-id", "MEM")
        if code == 0 or "ids.py widen REQ" not in said:
            problems.append(f"with 999 taken the next id is given out, or the message does not name the command: {said[:160]}")
        code, said = run(IDS, "check")
        if "FULL" not in said:
            problems.append("the check does not say that the kind is full")
        code, said = run(IDS, "widen", "REQ")
        if not first.is_file() or "Nothing was written" not in said or "src/cart.py" not in said:
            problems.append("without --write something was changed, or the file outside the documents is not listed")
        code, said = run(IDS, "widen", "REQ", "--write")
        if code or first.is_file() or not (first.parent / "REQ-MEM-0001.json").is_file():
            problems.append(f"the files were not renamed: {said[-200:]}")
        left = [path.name for path in (root / "docs").rglob("*") if path.is_file() and path.suffix in (".json", ".md", ".html")
                and re.search(r"REQ-[A-Z0-9]+-\d{3}(?!\d)", path.name + path.read_text(encoding="utf-8"))]
        if left:
            problems.append(f"ids in the old width are left in: {left[:5]}")
        if "REQ-MEM-001\n" not in (root / "src" / "cart.py").read_text(encoding="utf-8"):
            problems.append("a file outside the documents was rewritten")
        if not list((root / ".ai" / "tmp" / "ids").rglob("REQ-MEM-001.json")):
            problems.append("no copy of the files as they were is kept")
        for script, folder in ((REQUIREMENTS, "docs/requirements"), (DECISIONS, "docs/requirements/decisions")):
            code, said = run(script, folder)
            if code:
                problems.append(f"{folder} does not render after the ids were made wider: {said[-200:]}")
        code, said = run(REQUIREMENTS, "docs/requirements", "--next-id", "MEM")
        if said.strip() != "REQ-MEM-1000":
            problems.append(f"the next id after 0999 is not 1000: {said[:120]}")
        code, said = run(REQUIREMENTS, "docs/requirements", "--next-id", "ORD")
        if not re.fullmatch(r"REQ-ORD-\d{4}", said.strip()):
            problems.append(f"another area of the same kind does not get the new width: {said[:120]}")
        code, said = run(DEVDOCS, "impact", "REQ-MEM-001", "--root", str(root))
        if "REQ-MEM-0001" not in said or "no such requirement" in said:
            problems.append(f"an id in the old width is not found: {said[:160]}")
        code, said = run(IDS, "widen", "REQ", "--digits", "3")
        if code == 0:
            problems.append("an id can be made shorter")
        code, said = run(IDS, "check", "--strict")
        if code or "TWO WIDTHS" in said:
            problems.append(f"the check still remarks on the kind: {said[:200]}")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("a kind of id that is full is made wider in every document, and the count goes on at 1000")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
