#!/usr/bin/env python3
"""The decision register lists the item raised last first, on the page and in the Markdown.

A register grows downwards in its source, so a list in that order puts what was just asked at the bottom. The page
is written newest first and carries a control for the other orders; each row holds the day it was raised.

    python3 tools/newest_first.py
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
SKILL = ROOT / "skills" / "track-decisions"


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(SKILL / "assets" / "example", root, dirs_exist_ok=True)
        folder = next(path.parent for path in root.rglob("source") if path.is_dir() and any(path.rglob("DEC-*.json")))
        raised = {}
        for path in folder.rglob("DEC-*.json"):
            item = json.loads(path.read_text(encoding="utf-8"))
            if item.get("status") == "void":          # a void number is listed after the items, and has no day it was raised
                continue
            raised[item["id"]] = (item["raised"]["on"], int(item["id"].split("-")[1]))
        done = subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / "render_spec.py"), str(folder)], capture_output=True, text=True,
                              check=False, cwd=root, env=dict(os.environ, DEVDOCS_NO_INDEX="1"))
        if done.returncode:
            print(f"FAIL: the example does not render: {(done.stdout + done.stderr)[-300:]}")
            return 1
        page = (folder / "decisions.html").read_text(encoding="utf-8")
        picks = [ident for ident in re.findall(r'<li data-on="[^"]*" data-id="([^"]+)"', page) if ident in raised]
        if picks != sorted(raised, key=raised.get, reverse=True):
            problems.append(f"the list of all items is not newest first: {picks}")
        for body in re.findall(r'<table class="wait">.*?</table>', page, re.S):
            rows = re.findall(r'<tr data-on="[^"]*" data-id="([^"]+)"', body)
            if rows != sorted(rows, key=raised.get, reverse=True):
                problems.append(f"a table of waiting items is not newest first: {rows}")
        if page.count('<select class="order"') < 2 or 'value="oldest"' not in page:
            problems.append("the page has no control for the order under Waiting and under all items")
        text = (folder / "decisions.md").read_text(encoding="utf-8")
        first = re.findall(r"^- `(DEC-\d+)`", text, re.M)
        waiting = [ident for ident in sorted(raised, key=raised.get, reverse=True) if ident in first]
        seen = list(dict.fromkeys(first))
        if seen != waiting:
            problems.append(f"the Markdown lists the waiting items in another order: {seen}")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("the decision register lists the item raised last first, and the page can turn the order")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
