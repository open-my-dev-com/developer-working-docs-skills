#!/usr/bin/env python3
"""The menu of the document page folds the pages of one document, and a long list starts folded.

A hundred test specifications were a hundred lines in the menu. They are one line with their number now; every page
is still in the menu once, the kinds of test stand in the order they are run in, and a box finds a document.

    python3 tools/nav_folds.py
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
PAGES = {"test/unit": ("UT", 12), "test/system": ("ST", 3), "test/acceptance": ("AT", 9), "design/screens": ("SCR", 2)}


def page(path: Path, title: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!DOCTYPE html><html><head><title>{title}</title></head><body></body></html>", encoding="utf-8")


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        (root / "docs" / "devdocs.json").write_text('{"lang": "en"}', encoding="utf-8")
        page(root / "docs" / "requirements" / "requirements.html", "Requirements")
        page(root / "docs" / "design" / "screens" / "screens.html", "Screen design")
        for folder, (code, count) in PAGES.items():
            for number in range(1, count + 1):
                name = f"{code}-ORD-{number:03d}"
                page(root / "docs" / folder / name / f"{name}.html", f"{name} case")
        subprocess.run([sys.executable, str(DEVDOCS), "index"], cwd=root, capture_output=True, text=True)
        path = root / "docs" / "index.html"
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        if not text:
            problems.append("the document page was not written")
        folds = {key: (bool(start), int(count), body) for key, start, count, body in re.findall(
            r'<details data-key="([^"]+)"( open)?><summary>[^<]*<i>(\d+)</i></summary>(.*?)</details>', text, re.S)}
        for folder, (code, count) in PAGES.items():
            if folder not in folds:
                problems.append(f"the pages under {folder} do not fold")
                continue
            start, said, body = folds[folder]
            if said != count or body.count("<a ") != count:
                problems.append(f"{folder}: {count} pages, the menu says {said} and holds {body.count('<a ')}")
            if start != (count <= 8):
                problems.append(f"{folder} with {count} pages starts {'open' if start else 'folded'}")
        total = 2 + sum(count for _, count in PAGES.values())
        links = re.findall(r'<a href="([^"]+)"', text.split("<nav>")[-1].split("</nav>")[0])
        if len(links) != total or len(set(links)) != total:
            problems.append(f"{total} pages, {len(links)} links in the menu, {len(set(links))} different")
        order = [key for key in folds if key.startswith("test/")]
        if order != ["test/unit", "test/system", "test/acceptance"]:
            problems.append(f"the kinds of test stand as {order}, not in the order they are run in")
        if "screens.html" in folds.get("design/screens", (0, 0, ""))[2]:
            problems.append("the document itself is inside its folded pages; it stands above them")
        if 'id="find"' not in text:
            problems.append("no box to find a document")
    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("the pages of a document fold in the menu, a long list starts folded, and every page is there once")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
