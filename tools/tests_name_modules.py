#!/usr/bin/env python3
"""A scenario or a case of a test specification can name a module of the module design under 'verifies'.

The integration, system and acceptance test specifications check what a case verifies against the documents of the
project. A project without screens or APIs has the working together of its modules as the main subject of its
integration tests, so a module (MOD-<AREA>-<NNN>) is named like a requirement: accepted when the module exists, shown
on the page and in the Markdown by its name, refused when it does not exist. A specification that names no module
renders as it did before. The acceptance test is run by the customer, so a module or operation scenario id written
in a step is warned about like the other internal ids.

    python3 tools/tests_name_modules.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
REQUIREMENT = SKILLS / "write-requirements-spec-html" / "assets" / "example" / "source" / "order(ORD)" / "REQ-ORD-001.json"
MODULE = SKILLS / "write-module-design-html" / "assets" / "example" / "design" / "modules" / "source" / "modules" / "MOD-ORD-002.json"
LEVELS = ("integration", "system", "acceptance")


def skill(level: str) -> Path:
    return SKILLS / f"write-{level}-test-spec-html"


def example(level: str, named: str = "") -> dict:
    """The example of a skill, tied to the one requirement of the temporary project; its first case also names `named`."""
    spec = json.loads((skill(level) / "assets" / "example.json").read_text(encoding="utf-8"))
    for scenario in spec["scenarios"]:
        for holder in [scenario, *scenario["cases"]]:
            holder.pop("verifies", None)
        scenario["verifies"] = ["REQ-ORD-001"]
        for case in scenario["cases"]:
            if "covers" in case:
                case["covers"] = [{"requirement": "REQ-ORD-001", "criteria": [1]}]
    if named:
        spec["scenarios"][0]["cases"][0]["verifies"] = [named]
    return spec


def render(level: str, root: Path, spec: dict, target: list) -> subprocess.CompletedProcess:
    source = root / "spec.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    return subprocess.run([sys.executable, "-B", str(skill(level) / "scripts" / "render_spec.py"), str(source), *target],
                          cwd=str(root), env=dict(os.environ, DEVDOCS_NO_INDEX="1"), capture_output=True, text=True, encoding="utf-8")


def page_of(level: str, root: Path, spec: dict) -> str:
    done = render(level, root, spec, ["-o", str(root / "page.html")])
    return (root / "page.html").read_text(encoding="utf-8") if done.returncode == 0 else ""


def main() -> int:
    problems = []
    module = json.loads(MODULE.read_text(encoding="utf-8"))
    ident, shown = module["id"], f"{module['name']} ({module['id']})"
    for level in LEVELS:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            area = root / "docs" / "requirements" / "source" / REQUIREMENT.parent.name
            area.mkdir(parents=True)
            shutil.copy(str(REQUIREMENT), str(area))

            before = page_of(level, root, example(level))
            if not before:
                problems.append(f"{level}: the example does not render in a project with one requirement")
            modules = root / "docs" / "design" / "modules" / "source" / "modules"
            modules.mkdir(parents=True)
            shutil.copy(str(MODULE), str(modules))
            if page_of(level, root, example(level)) != before:
                problems.append(f"{level}: a specification that names no module renders differently when the project has a module design")

            done = render(level, root, example(level, ident), ["--out-dir", str(root / "out")])
            if done.returncode:
                problems.append(f"{level}: a module that exists is refused: {done.stderr.strip() or done.stdout.strip()}")
            else:
                pages = list((root / "out").glob("*/*.html"))
                cases = list((root / "out").glob("*/md-case/*-01.md"))
                if not pages or shown not in pages[0].read_text(encoding="utf-8"):
                    problems.append(f"{level}: the page does not show the module as '{shown}'")
                if not cases or shown not in cases[0].read_text(encoding="utf-8"):
                    problems.append(f"{level}: the Markdown of the case does not show the module as '{shown}'")

            missing = "MOD-ORD-999"
            done = render(level, root, example(level, missing), ["-o", str(root / "missing.html")])
            if not done.returncode or f"verifies {missing}, which is not in the documents of this project" not in done.stderr + done.stdout:
                problems.append(f"{level}: a module that does not exist is not refused as missing: {done.stderr.strip() or 'it rendered'}")

            done = render(level, root, example(level, "MODULE-1"), ["-o", str(root / "wrong.html")])
            said = done.stderr + done.stdout
            absent = [kind for kind in ("REQ-", "SCR-", "API-", "BP-", "S-", "MOD-") if f"({kind}...)" not in said]
            if not done.returncode or absent:
                problems.append(f"{level}: the error for a wrong id does not name every kind that is accepted, missing: {', '.join(absent) or 'no error'}")

            if level == "acceptance":
                spec = example(level)
                spec["scenarios"][0]["cases"][0]["steps"][0]["action"] += f" ({ident}, S-01, TS-10, SIZE-S-10)"
                done = render(level, root, spec, ["-o", str(root / "named.html")])
                if f"names {ident}, S-01. The customer runs this test" not in done.stdout:
                    problems.append(f"{level}: a module id and a scenario id in a step are not the two things warned about")
    for problem in problems:
        print(f"ERROR: {problem}")
    if problems:
        return 1
    print("the three test specifications accept a module under 'verifies', show its name and refuse one that does not exist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
