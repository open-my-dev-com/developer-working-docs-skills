#!/usr/bin/env python3
"""The index writes a list of the unit, integration and system test specifications, and keeps it true.

One row per specification, read from the page; written again when a specification changes; gone when the last one
goes; a file of that name the project already has is left alone; the acceptance test, which has its own overview,
gets none.

    python3 tools/test_lists.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
DEVDOCS = SKILLS / "find-dev-docs" / "scripts" / "devdocs.py"


def run(root: Path, *command: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *command], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})


def render(root: Path, kind: str, code: str, title: str) -> None:
    raw = (SKILLS / f"write-{kind}-test-spec-html" / "assets" / "example.json").read_text(encoding="utf-8")
    spec = json.loads(raw.replace(json.loads(raw)["code"], code))
    spec["title"] = title
    (root / "spec.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = run(root, str(SKILLS / f"write-{kind}-test-spec-html" / "scripts" / "render_spec.py"), "spec.json",
               "--out-dir", f"docs/test/{kind}", "--no-md")
    if done.returncode:
        raise SystemExit(f"{kind} {code} does not render:\n{done.stdout}{done.stderr}")


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        (root / "docs" / "devdocs.json").write_text('{"initialized": {"on": "2026-12-01", "by": "Kim"}, "lang": "en"}',
                                                    encoding="utf-8")
        render(root, "unit", "UT-AAA", "Order total")
        render(root, "unit", "UT-AAB", "Coupon <rule> & terms")
        render(root, "integration", "IT-AAA", "Order with payment")
        render(root, "acceptance", "UAT-AAA", "Order handling")
        run(root, str(DEVDOCS), "index")
        unit = root / "docs" / "test" / "unit" / "unit.html"
        text = unit.read_text(encoding="utf-8") if unit.is_file() else ""
        if text.count("<tr><td") != 2 or 'href="UT-AAA/UT-AAA.html"' not in text or "Order total" not in text:
            problems.append("the list of the unit test specifications does not hold its two specifications")
        purpose = json.loads((SKILLS / "write-unit-test-spec-html" / "assets" / "example.json").read_text(encoding="utf-8"))["purpose"]
        if any(point.replace("`", "") not in text.replace("&#x27;", "'") for point in purpose):
            problems.append("the list does not say what a unit test specification verifies: the points of its purpose are missing")
        said = (root / "docs" / "test" / "integration" / "integration.html").read_text(encoding="utf-8")
        summary = json.loads((SKILLS / "write-integration-test-spec-html" / "assets" / "example.json").read_text(encoding="utf-8"))["summary"]
        if summary.replace("`", "")[:40] not in said:
            problems.append("the list does not show the summary of an integration test specification")
        if "Coupon &lt;rule&gt; &amp; terms" not in text:
            problems.append("a title with < and & is not written safely into the list")
        if not (root / "docs" / "test" / "integration" / "integration.html").is_file():
            problems.append("no list of the integration test specifications")
        if (root / "docs" / "test" / "system" / "system.html").exists():
            problems.append("a list of the system test specifications although there is none")
        mine = root / "docs" / "test" / "acceptance" / "acceptance.html"
        if mine.is_file() and "dev-docs:test-list" in mine.read_text(encoding="utf-8"):
            problems.append("the acceptance test got a list; it has its own overview")
        nav = (root / "docs" / "index.html").read_text(encoding="utf-8")
        if nav.find('href="test/unit/unit.html"') < 0 or nav.find('href="test/unit/unit.html"') > nav.find('data-key="test/unit"'):
            problems.append("the list does not stand above the folded specifications in the menu")
        before = unit.stat().st_mtime_ns
        run(root, str(DEVDOCS), "index")
        if unit.stat().st_mtime_ns != before:
            problems.append("the list is written again although nothing changed")
        render(root, "unit", "UT-AAA", "Order total, with tax")
        run(root, str(DEVDOCS), "index")
        if "Order total, with tax" not in unit.read_text(encoding="utf-8"):
            problems.append("the list does not follow a specification that changed")
        shutil.rmtree(root / "docs" / "test" / "integration" / "IT-AAA")
        run(root, str(DEVDOCS), "index")
        if (root / "docs" / "test" / "integration" / "integration.html").exists():
            problems.append("the list stays after the last specification of its kind went away")
        unit.write_text("<html><title>Mine</title></html>", encoding="utf-8")
        run(root, str(DEVDOCS), "index")
        if unit.read_text(encoding="utf-8") != "<html><title>Mine</title></html>":
            problems.append("a unit.html that is not the list was written over")
    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("the lists of the test specifications are written, follow the specifications, and leave other files alone")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
