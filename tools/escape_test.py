#!/usr/bin/env python3
"""Check that text in a source cannot become markup in the HTML a skill writes.

    python3 tools/escape_test.py [skill ...]

Copies the example of each skill to a temporary folder, appends a hostile string to the free text of its
source (an attempt to close a script or style element and open an element with an event handler), renders it,
and parses every HTML page that comes out. It fails when the parser finds the injected element: then a value
of the source was written into the page without being escaped. Rendering needs no network and no browser;
with a Chromium-based browser installed the screen design also takes its pictures, which only costs time.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = "PWN-7391"
HOSTILE = "\"'></script></style><img src=x onerror=" + MARK + "> &lt;b&gt;"
# Values of these keys are names, codes, dates and choices that the renderers check, so they are left alone.
FIXED = {"id", "key", "code", "lang", "status", "kind", "type", "nature", "level", "topic", "state", "verdict", "area",
         "areas", "method", "path", "from", "to", "on", "date", "by", "url", "pattern", "format", "stored", "system",
         "hosting", "target", "ref", "refs", "requirement", "requirements", "decisions", "source", "file", "files",
         "covers", "verifies", "code_set", "unit", "icon", "color", "colour", "value", "tone", "mode", "class",
         "default", "base", "layout", "parent", "after", "phase", "owner", "role", "actor", "lane", "screen", "api",
         "entity", "table", "column", "component", "environment", "resource", "scenario", "grade", "step", "start",
         "end", "effort", "people"}
SINGLE_FILE = ("write-unit-test-spec-html", "write-integration-test-spec-html", "write-system-test-spec-html")


class Finder(HTMLParser):
    """Counts elements that carry the injected event handler: these exist only when a value was not escaped."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if any(MARK in (value or "") for name, value in attrs if name.startswith("on")):
            self.found += 1


def hostile(value, key=None, count=None):
    if isinstance(value, dict):
        return {name: hostile(item, name, count) for name, item in value.items()}
    if isinstance(value, list):
        return [hostile(item, key, count) for item in value]
    if (isinstance(value, str) and key not in FIXED and " " in value and 12 < len(value) < 150
            and not re.match(r"[A-Z]+-[A-Z0-9-]+$|\d{4}-\d\d", value)):
        count[0] += 1
        return value + " " + HOSTILE
    return value


def run(skill: str, work: Path) -> tuple[int, int, int, int]:
    """(strings changed, pages read, times the string is in a page, injected elements found)."""
    script = ROOT / "skills" / skill / "scripts" / "render_spec.py"
    count = [0]
    if skill in SINGLE_FILE:
        data = json.loads((ROOT / "skills" / skill / "assets" / "example.json").read_text(encoding="utf-8"))
        (work / "spec.json").write_text(json.dumps(hostile(data, None, count), ensure_ascii=False), encoding="utf-8")
        subprocess.run([sys.executable, str(script), str(work / "spec.json"), "--out-dir", str(work / "out")],
                       capture_output=True, text=True, check=False)
    else:
        shutil.copytree(ROOT / "skills" / skill / "assets" / "example", work / "example")
        for old in list(work.rglob("*.html")):
            old.unlink()
        for path in work.rglob("source/**/*.json"):
            if path.name == "formats.json":      # its examples must match their patterns
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
            path.write_text(json.dumps(hostile(data, None, count), ensure_ascii=False, indent=1), encoding="utf-8")
        for project in sorted(work.rglob("source/project.json")):
            subprocess.run([sys.executable, str(script), str(project.parent.parent)], capture_output=True, text=True, check=False)
    pages = reached = found = 0
    for page in work.rglob("*.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        finder = Finder()
        finder.feed(text)
        pages, reached, found = pages + 1, reached + text.count(MARK), found + finder.found
    return count[0], pages, reached, found


def main() -> int:
    skills = sys.argv[1:] or sorted(path.parent.parent.name for path in ROOT.glob("skills/*/scripts/render_spec.py")
                                    if (path.parent.parent / "assets" / "example").is_dir()
                                    or path.parent.parent.name in SINGLE_FILE)
    bad = 0
    for skill in skills:
        with tempfile.TemporaryDirectory() as folder:
            changed, pages, reached, found = run(skill, Path(folder))
        note = "" if reached else "  (the string reached no page: nothing was tested)"
        print(f"{skill}: {changed} strings changed, {pages} page(s), in the pages {reached} time(s), "
              f"injected elements {found}{note}")
        bad += found
    print(f"{bad} injected element(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
