#!/usr/bin/env python3
"""A unit test specification holds its data as structure, and the render does not push the other way.

An object as a group with a row for each attribute rendered with a warning for every case ("3 values marked"), and
the way to silence it was to put the whole list of objects into one row. Now only a group marked as a choice is
checked for one value a case, a row that packs several values is the one that is warned about, and the cases, the
purpose and the thing under test have their own places.

    python3 tools/unit_structure.py
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "write-unit-test-spec-html"
OLD = {
    "lang": "en", "code": "UT-RESP", "title": "Response by input", "date": "2026-12-07", "author": "", "updated": "",
    "updated_by": "", "history": [{"date": "2026-12-07", "author": "", "changes": ["Initial version"]}],
    "summary": "Verifies the response.", "cases": ["UT-RESP-01", "UT-RESP-02"],
    "conditions": [{"title": "Value of x", "children": [{"text": "2", "cases": ["UT-RESP-01"]},
                                                         {"text": "3", "cases": ["UT-RESP-02"]}]}],
    "expectations": [{"title": "Body", "children": [{"text": "The format is JSON", "cases": ["UT-RESP-01", "UT-RESP-02"]}]}],
}


def render(spec: dict) -> tuple[int, str, str]:
    with tempfile.TemporaryDirectory() as tmp:
        source, page = Path(tmp) / "spec.json", Path(tmp) / "spec.html"
        source.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        done = subprocess.run([sys.executable, str(SKILL / "scripts" / "render_spec.py"), str(source), "-o", str(page)],
                              capture_output=True, text=True, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
        return done.returncode, done.stdout + done.stderr, page.read_text(encoding="utf-8") if page.is_file() else ""


def main() -> int:
    problems = []
    example = json.loads((SKILL / "assets" / "example.json").read_text(encoding="utf-8"))
    code, said, page = render(example)
    if code or "WARNING" in said:
        problems.append(f"the example does not render without a warning:\n{said[-600:]}")
    for needed, what in (('class="name"', "an attribute row with its name and value apart"),
                         ('class="pick"', "the mark of a choice"), ('class="caselist"', "the list of the cases with their titles"),
                         ("MOD-ORD-002", "the thing under test")):
        if needed not in page:
            problems.append(f"the page of the example lacks {what}")

    code, said, page = render(OLD)
    if code:
        problems.append(f"a specification in the earlier form no longer renders:\n{said}")
    elif not all(word in said for word in ("no 'title'", "no 'purpose'", "no 'target'")):
        problems.append("a specification in the earlier form is not told what it lacks")
    if "Verifies the response." not in page:
        problems.append("the summary of a specification in the earlier form is not shown")

    whole = copy.deepcopy(example)
    whole["conditions"][0]["children"][0]["children"][0] = {
        "text": "[0] Notebook has the unit price 5,000 and the quantity 3. [1] Pen set has the unit price 10,000 and the quantity 2.",
        "cases": [case["code"] for case in example["cases"][:5]]}
    code, said, _ = render(whole)
    if code or "several values or statements in one text" not in said:
        problems.append("a row that holds a list of objects in one text is not warned about")

    twice = copy.deepcopy(example)
    kind = twice["conditions"][0]["children"][1]["children"][0]
    kind["children"][1]["cases"].append(example["cases"][0]["code"])
    code, said, _ = render(twice)
    if "of a choice a case takes one" not in said:
        problems.append("a choice with two values marked for one case is not warned about")

    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("objects and lists are written as groups and attribute rows without a warning; a packed row is the one warned about")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
