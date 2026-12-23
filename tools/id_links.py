#!/usr/bin/env python3
"""An id of another document is a link to the place of that id, in every page under docs/.

The index links them after each render. A link goes to a place that exists: the page named after the id, or the
element that carries the id in the page of its document. An id without a place stays text, and so does an id inside a
link, a script or the heading of the page. A second run changes nothing, and when the place goes away the link goes.

    python3 tools/id_links.py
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
SKILLS = ROOT / "skills"
DEVDOCS = SKILLS / "find-dev-docs" / "scripts" / "devdocs.py"
PAGE = ('<!doctype html><html><head><title>Modules REQ-MEM-001</title></head><body><h1>Cart REQ-MEM-001</h1>'
        '<p id="basis">Sign up with an email address (REQ-MEM-001), DEC-001 and REQ-ZZZ-999.</p>'
        '<p><a href="#x">REQ-MEM-001</a></p><script>var named = "REQ-MEM-001";</script></body></html>')


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(SKILLS / "write-requirements-spec-html" / "assets" / "example", root / "docs" / "requirements")
        shutil.move(str(root / "docs" / "requirements" / "decisions"), str(root / "docs" / "decisions"))
        (root / "docs" / "devdocs.json").write_text(json.dumps({"initialized": {"on": "2026-01-05", "by": "Kim"}}), encoding="utf-8")
        page = root / "docs" / "design" / "modules" / "modules.html"
        page.parent.mkdir(parents=True)
        page.write_text(PAGE, encoding="utf-8")

        def index() -> None:
            subprocess.run([sys.executable, "-B", str(DEVDOCS), "index", "--root", str(root)], capture_output=True, text=True, check=False)
        mine = root / "docs" / "notes" / "sketch.html"
        mine.parent.mkdir()
        mine.write_text("<html><body><p>REQ-MEM-001</p></body></html>", encoding="utf-8")
        late = root / "docs" / "design" / "modules" / "late.html"
        late.write_text('<html><head><script>var s = "<a href=x>";</script></head><body><p>REQ-MEM-001</p></body></html>', encoding="utf-8")
        index()
        if "idlink" in mine.read_text(encoding="utf-8"):
            problems.append("a page of the user outside the documents was rewritten")
        if "idlink" not in late.read_text(encoding="utf-8"):
            problems.append("text of a script that looks like a tag stopped the linking of the rest of the page")
        text = page.read_text(encoding="utf-8")
        basis = re.search(r'<p id="basis">(.*?)</p>', text, re.S).group(1)
        links = dict(re.findall(r'<a class="idlink" href="([^"]+)"[^>]*>([^<]+)</a>', basis))
        by_id = {ident: href for href, ident in links.items()}
        if set(by_id) != {"REQ-MEM-001", "DEC-001"}:
            problems.append(f"the ids with a place are not the ones linked: {sorted(by_id)}")
        for ident, href in by_id.items():
            target, _, anchor = href.partition("#")
            there = (page.parent / target).resolve()
            if not there.is_file() or (anchor and f'id="{anchor}"' not in there.read_text(encoding="utf-8")):
                problems.append(f"the link of {ident} goes to a place that is not there: {href}")
        if "REQ-ZZZ-999</a>" in text:
            problems.append("an id without a place was linked")
        if "<h1>Cart REQ-MEM-001</h1>" not in text or '<a href="#x">REQ-MEM-001</a>' not in text or 'var named = "REQ-MEM-001";' not in text \
                or "<title>Modules REQ-MEM-001</title>" not in text:
            problems.append("an id inside a heading, a link, a script or the title was changed")
        own = (root / "docs" / "requirements" / "requirements.html").read_text(encoding="utf-8")
        if re.search(r'<a class="idlink" href="[^"]*requirements\.html', own):
            problems.append("a page links its own ids through its file name")
        for item in re.finditer(r'<(\w+)[^>]*\bid="(REQ-[A-Z0-9]+-\d+)"[^>]*>(.*?)</\1>', own, re.S):
            if f'href="#{item.group(2)}"' in item.group(3) and 'class="idlink"' in item.group(3):
                problems.append(f"{item.group(2)} links to itself inside its own item")
                break
        two = root / "docs" / "processes" / "processes.html"
        two.parent.mkdir(parents=True)
        two.write_text('<!doctype html><html><head><title>P</title></head><body><section id="BP-ORD-001"><h2>BP-ORD-001</h2><p>Goes on in BP-ORD-002.</p></section>'
                       '<section id="BP-ORD-002"><p>Comes from BP-ORD-001, see BP-ORD-002.</p></section></body></html>', encoding="utf-8")
        index()
        said = two.read_text(encoding="utf-8")
        if said.count('href="#BP-ORD-002"') != 1 or said.count('href="#BP-ORD-001"') != 1:
            problems.append("an item of the same page is not linked from another item exactly once, or an item links to itself")
        index()
        if page.read_text(encoding="utf-8") != text:
            problems.append("a second run changed the page")
        if text.count('class="idlink-frame"') != 1 or "devdocsGo" not in (root / "docs" / "index.html").read_text(encoding="utf-8"):
            problems.append("a document does not tell the page that shows it where a link leads, or that page does not listen")
        shutil.rmtree(root / "docs" / "decisions")
        index()
        if "DEC-001</a>" in page.read_text(encoding="utf-8") or "DEC-001" not in page.read_text(encoding="utf-8"):
            problems.append("the link to a place that went away was left, or the id was lost with it")
    # A link inside a page changes the address only. A page whose items are shown one at a time has to follow it.
    for skill in ("write-requirements-spec-html", "track-decisions", "write-business-process-html", "write-module-design-html",
                  "write-screen-design-html", "write-api-design-html", "write-operation-scenario-html"):
        if "hashchange" not in (SKILLS / skill / "scripts" / "render_spec.py").read_text(encoding="utf-8"):
            problems.append(f"the page of {skill} does not follow a link to one of its own items (no hashchange)")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("an id of another document is a link to its place, and only where the place exists")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
