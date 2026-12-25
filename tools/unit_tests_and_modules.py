#!/usr/bin/env python3
"""A unit test specification and the module design know of each other.

A unit test specification named its module only in words under 'target', so nothing compared the id with the module
design, nothing listed the modules and operations that no specification tests, and the page of a module did not say
what tests it. A project whose logic is in its modules has the unit test as its main proof, and the only way to see
what was not tested was to read every specification. This check builds a project from the module design example and
a unit test specification made from the unit example, and looks at the three places: the unit test specification
accepts under 'modules' a module that exists and shows it by its name, and refuses a module that does not exist, an
operation the module does not have and a module that was retired; `devdocs.py untested` lists the modules and the
operations that no specification names and stops listing one once it is named; and the page of a module shows the
specifications that name it. A specification without 'modules' renders as before, with one warning when its
'target' holds a module id, and a module design in a project without unit tests renders as before.

    python3 tools/unit_tests_and_modules.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
UNIT = SKILLS / "write-unit-test-spec-html"
MODULES = SKILLS / "write-module-design-html"
DEVDOCS = str(SKILLS / "find-dev-docs" / "scripts" / "devdocs.py")
MODULE_LIST = "Modules named by no unit test specification:"
OPERATION_LIST = "Operations named by no unit test specification:"
problems: list[str] = []


def run(root: Path, *command: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-B", *command], cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.returncode, done.stdout + done.stderr


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def project(root: Path) -> None:
    """The module design of the example with its requirements and code definitions, in the folders of a project."""
    docs = root / "docs"
    shutil.copytree(str(MODULES / "assets" / "example" / "requirements"), str(docs / "requirements"))
    shutil.copytree(str(MODULES / "assets" / "example" / "design" / "codes"), str(docs / "design" / "codes"))
    shutil.copytree(str(MODULES / "assets" / "example" / "design" / "modules" / "source"), str(docs / "design" / "modules" / "source"))
    save(docs / "devdocs.json", {"lang": "en", "initialized": {"on": "x", "by": "k"}})


def example(modules=None, code: str = "UT-ORDT", target: bool = True) -> dict:
    """The unit example under `code`, with `modules` when given; without the module id in its 'target' when not `target`."""
    spec = json.loads((UNIT / "assets" / "example.json").read_text(encoding="utf-8").replace("UT-ORDT", code))
    spec.pop("modules", None)
    if not target:
        spec["target"] = [{"name": "Function", "value": "`calculateTotal(order)`"}]
    if modules is not None:
        spec["modules"] = modules
    return spec


def unit(root: Path, spec: dict, *target: str) -> tuple[int, str]:
    source = root / "spec.json"
    save(source, spec)
    return run(root, str(UNIT / "scripts" / "render_spec.py"), str(source), *(target or ("-o", str(root / "page.html"))))


def page(root: Path, spec: dict) -> str:
    code, _ = unit(root, spec)
    return (root / "page.html").read_text(encoding="utf-8") if code == 0 else ""


def design(root: Path) -> tuple[int, str]:
    return run(root, str(MODULES / "scripts" / "render_spec.py"), "docs/design/modules")


def untested(root: Path) -> str:
    return run(root, DEVDOCS, "untested", "--root", str(root))[1]


def listed(said: str, heading: str) -> str:
    """The lines of one list of `untested`: from its heading to the next empty line."""
    return said.split(heading, 1)[1].split("\n\n", 1)[0] if heading in said else ""


def card(text: str, ident: str) -> str:
    """The part of the page of the module design that is the module `ident`."""
    return text.split(f'id="m-{ident}"', 1)[-1].split('<section class="card"', 1)[0] if f'id="m-{ident}"' in text else ""


def main() -> int:
    module = load(MODULES / "assets" / "example" / "design" / "modules" / "source" / "modules" / "MOD-ORD-002.json")
    ident, shown, operation = module["id"], f"{module['name']} ({module['id']})", module["operations"][0]["key"]
    named = [{"id": ident, "operations": [operation]}]

    # A specification on its own: nothing is checked, and one without 'modules' is told once how to connect.
    with tempfile.TemporaryDirectory() as temp:
        alone = Path(temp)
        plain = page(alone, example())
        code, said = unit(alone, example())
        if not plain:
            problems.append(f"a specification without 'modules' does not render outside a project: {said.strip()[-300:]}")
        if said.count("WARNING") != 1 or "'modules'" not in said or ident not in said:
            problems.append("a specification that names a module id only in 'target' is not warned once, with what to write under 'modules'")
        code, said = unit(alone, example(target=False))
        if code or "WARNING" in said:
            problems.append("a specification without 'modules' and without a module id in 'target' does not render without a warning")
        code, said = unit(alone, example([{"id": "MOD-ORD-999", "operations": ["nothing"]}]))
        if code or "WARNING" in said:
            problems.append(f"outside a project a module under 'modules' is checked against something: {said.strip()[-300:]}")
        elif "MOD-ORD-999" not in (alone / "page.html").read_text(encoding="utf-8").split("<script", 1)[0]:
            problems.append("outside a project the page does not show the id of the module under 'modules'")
        code, said = unit(alone, example([{"id": "MODULE-1"}]))
        if not code or "MOD-<AREA>-<NNN>" not in said:
            problems.append("an id under 'modules' that is not shaped like the id of a module is not refused")

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        project(root)

        # The module design, before any unit test specification exists.
        code, said = design(root)
        before = (root / "docs" / "design" / "modules" / "modules.html").read_text(encoding="utf-8") if code == 0 else ""
        if not before:
            problems.append(f"the module design example does not render in a project: {said.strip()[-300:]}")
        elif before != (MODULES / "assets" / "example" / "design" / "modules" / "modules.html").read_text(encoding="utf-8"):
            problems.append("a module design in a project without unit tests does not render as its example page")

        # The unit test specification.
        if plain and page(root, example()) != plain:
            problems.append("a specification without 'modules' renders differently inside a project with a module design")
        code, said = unit(root, example(named))
        text = (root / "page.html").read_text(encoding="utf-8") if code == 0 else ""
        if code:
            problems.append(f"a module that exists is refused: {said.strip()[-300:]}")
        elif shown not in text.split("<script", 1)[0] or operation not in text.split("<script", 1)[0]:
            problems.append(f"the page does not show the module as '{shown}' with its operation {operation}")
        if "WARNING" in said:
            problems.append(f"a specification with 'modules' is still warned: {said.strip()[-300:]}")
        code, said = unit(root, example([{"id": "MOD-ORD-999"}]))
        if not code or "MOD-ORD-999 is not in the module design of this project" not in said:
            problems.append(f"a module that does not exist is not refused: {said.strip()[-200:] if code else 'it rendered'}")
        code, said = unit(root, example([{"id": ident, "operations": ["calculateTotal"]}]))
        if not code or f"{ident} has no operation 'calculateTotal'" not in said or operation not in said:
            problems.append(f"an operation the module does not have is not refused with the operations it has: {said.strip()[-200:] if code else 'it rendered'}")

        # What no unit test specification names.
        said = untested(root)
        first = said.split(MODULE_LIST, 1)[0]
        if ident not in listed(said, MODULE_LIST) or "MOD-PAY-001" not in listed(said, MODULE_LIST):
            problems.append("'devdocs.py untested' does not list the modules that no unit test specification names")
        if "requirements are named by a test case" not in first or "Named by no case:" not in first:
            problems.append("'devdocs.py untested' no longer prints the list of the requirements first")
        out = root / "docs" / "test" / "unit"
        code, told = unit(root, example(named), "--out-dir", str(out))
        if code:
            problems.append(f"the specification is not written into the project: {told.strip()[-300:]}")
        index = out / "UT-ORDT" / "UT-ORDT.md"
        if not index.is_file() or shown not in index.read_text(encoding="utf-8"):
            problems.append(f"the Markdown of the specification does not show the module as '{shown}'")
        unit(root, example([{"id": "MOD-PAY-001", "operations": ["request"]}], code="UT-PAYR"), "--out-dir", str(out))
        said = untested(root)
        if ident in listed(said, MODULE_LIST) or "MOD-PAY-001" in listed(said, MODULE_LIST):
            problems.append("'devdocs.py untested' still lists a module after a unit test specification names it")
        if "MOD-CRT-002" not in listed(said, MODULE_LIST):
            problems.append("'devdocs.py untested' lost a module that no unit test specification names")
        operations = listed(said, OPERATION_LIST)
        if "retry_open" not in operations or "MOD-PAY-001" not in operations or operation in operations:
            problems.append("'devdocs.py untested' does not list exactly the operation of a named module that no specification names")

        # The page of the module.
        code, said = design(root)
        text = (root / "docs" / "design" / "modules" / "modules.html").read_text(encoding="utf-8") if code == 0 else ""
        title = example()["title"]
        if code:
            problems.append(f"the module design does not render beside unit test specifications: {said.strip()[-300:]}")
        else:
            if "UT-ORDT" not in card(text, ident) or title not in card(text, ident) or "UT-PAYR" in card(text, ident):
                problems.append(f"the page of {ident} does not show the specification that names it, with its code and title")
            if "UT-PAYR" not in card(text, "MOD-PAY-001"):
                problems.append("the page of MOD-PAY-001 does not show the specification that names it")
            if "UT-" in card(text, "MOD-CRT-002") or "No unit test specification names this module" not in card(text, "MOD-CRT-002"):
                problems.append("a module that no specification names does not say so in a project that has unit test specifications")
            own = root / "docs" / "design" / "modules" / "md" / f"{ident}.md"
            if "UT-ORDT" not in own.read_text(encoding="utf-8"):
                problems.append(f"the Markdown of {ident} does not show the specification that names it")

        # A module that is gone.
        path = root / "docs" / "design" / "modules" / "source" / "modules" / "MOD-CRT-002.json"
        save(path, {**load(path), "status": "retired"})
        if "MOD-CRT-002" in untested(root).split(MODULE_LIST, 1)[-1]:
            problems.append("'devdocs.py untested' lists a module that was retired")
        code, said = unit(root, example([{"id": "MOD-CRT-002"}]))
        if not code or "MOD-CRT-002, which was retired" not in said:
            problems.append("a specification that names a module which was retired is not refused")

    # A project without a module design.
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        shutil.copytree(str(MODULES / "assets" / "example" / "requirements"), str(root / "docs" / "requirements"))
        save(root / "docs" / "devdocs.json", {"lang": "en", "initialized": {"on": "x", "by": "k"}})
        said = untested(root)
        if "requirements are named by a test case" not in said or "unit test specification" in said.split("not necessarily a gap", 1)[-1].split("\n", 1)[-1]:
            problems.append("'devdocs.py untested' prints something about modules in a project without a module design")

    for problem in problems:
        print(f"ERROR: {problem}")
    if problems:
        return 1
    print("a unit test specification names its modules and operations, 'untested' lists what none names, and a module shows what tests it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
