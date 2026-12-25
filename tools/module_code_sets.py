#!/usr/bin/env python3
"""A code set that a module uses is known to the code definitions, to the module design and to the lookup.

A module could name a code set only in words, so nothing compared the name with the code definitions: the code
definitions said that no design points to the set, a wrong name passed and the module could be confirmed with it,
and a change of the set afterwards was never reported for the module. This check builds a project from the examples
in which only a module points to a code set, and looks at the three places: the code definitions list the module
under the uses of the set and no longer warn that nothing points to it; the module design refuses a `code_set`
that is not in the code definitions, shows the set where the field is shown, and compares a `source` written as an
entity with the database design; and `devdocs.py stale` reports a confirmed module after its code set changed, until
`devdocs.py seen module` records that it was looked at. A module design without `code_set` and without code
definitions renders as before.

    python3 tools/module_code_sets.py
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
MODULES = SKILLS / "write-module-design-html"
CODES = SKILLS / "write-code-definitions-html"
DEVDOCS = str(SKILLS / "find-dev-docs" / "scripts" / "devdocs.py")
problems: list[str] = []


def run(root: Path, *command: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-B", *command], cwd=root, capture_output=True, text=True, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.returncode, done.stdout + done.stderr


def modules(root: Path, *more: str) -> tuple[int, str]:
    return run(root, str(MODULES / "scripts" / "render_spec.py"), "docs/design/modules", *more)


def codes(root: Path, *more: str) -> tuple[int, str]:
    return run(root, str(CODES / "scripts" / "render_spec.py"), "docs/design/codes", *more)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def project(root: Path, with_codes: bool = True, with_database: bool = False, code_set: str | None = "order_status") -> Path:
    """The module design of the example, with the code definitions and the database design of the shop beside it.
    Field `status` of Order in MOD-ORD-001 points to `code_set`, or to nothing when it is None."""
    docs = root / "docs"
    shutil.copytree(MODULES / "assets" / "example" / "requirements", docs / "requirements")
    shutil.copytree(MODULES / "assets" / "example" / "design" / "modules" / "source", docs / "design" / "modules" / "source")
    save(docs / "devdocs.json", {"lang": "en", "initialized": {"on": "x", "by": "k"}})
    if with_codes:
        shutil.copytree(CODES / "assets" / "example" / "codes" / "source", docs / "design" / "codes" / "source")
        path = docs / "design" / "codes" / "source" / "project.json"      # the other designs are found in their usual folders, or not at all
        save(path, {key: value for key, value in load(path).items() if not key.endswith("_root")})
    if with_database:
        shutil.copytree(CODES / "assets" / "example" / "database" / "source", docs / "design" / "database" / "source")
    module = docs / "design" / "modules" / "source" / "modules" / "MOD-ORD-001.json"
    change(module, lambda field: field.update(code_set=code_set) if code_set else field.pop("code_set", None))
    return module


def change(module: Path, edit, structure: bool = False) -> None:
    """Edit field `status` of the data structure Order, or the structure itself."""
    item = load(module)
    order = next(entry for entry in item["data"] if entry["name"] == "Order")
    edit(order if structure else next(field for field in order["fields"] if field["name"] == "status"))
    save(module, item)


def main() -> int:
    with tempfile.TemporaryDirectory() as temp:      # only a module points to the set
        root = Path(temp)
        module = project(root)
        code, said = modules(root)
        if code or "ERROR" in said:
            problems.append(f"a module field with a 'code_set' of the code definitions is refused: {said[:300]}")
        page = root / "docs" / "design" / "modules" / "modules.html"
        if "Order status (order_status)" not in (page.read_text(encoding="utf-8") if page.is_file() else ""):
            problems.append("the module page does not show the code set where the field is shown")
        text = root / "docs" / "design" / "modules" / "md" / "MOD-ORD-001.md"
        if "Order status (order_status)" not in (text.read_text(encoding="utf-8") if text.is_file() else ""):
            problems.append("the Markdown of the module does not show the code set where the field is shown")
        code, said = codes(root)
        if code:
            problems.append(f"the code definitions do not render beside a module design that points to a set: {said[:300]}")
        lines = [line for line in said.splitlines() if "points to this set yet" in line]
        if any("order_status" in line for line in lines):
            problems.append("the code definitions warn that nothing points to a set a module points to")
        if not any("member_status" in line for line in lines):
            problems.append("a project whose only design is the module design gets no warning for a set that nothing points to")
        for line in lines:
            if "module design" not in line:
                problems.append(f"the warning does not name the module design: {line}")
        page = root / "docs" / "design" / "codes" / "codes.html"
        held = page.read_text(encoding="utf-8") if page.is_file() else ""
        if "MOD-ORD-001" not in held or 'href="../modules/modules.html#m-MOD-ORD-001"' not in held:
            problems.append("the page of the code definitions does not list the module under the uses of the set, with a link to its page")
        text = root / "docs" / "design" / "codes" / "md" / "order_status.md"
        held = text.read_text(encoding="utf-8") if text.is_file() else ""
        if "- Module design: " not in held or "(MOD-ORD-001): Order (Order): Order status (status)" not in held:
            problems.append("the Markdown of the set does not name the module, the data structure and the field that use it")

        # the lookup: a confirmed module is reported once its code set is not what it was
        code, said = run(root, DEVDOCS, "seen", "module", "MOD-ORD-001", "--root", str(root))
        if code or "1 code set(s)" not in said:
            problems.append(f"'seen module' does not record the code set of the module: {said[:300]}")
        code, said = run(root, DEVDOCS, "stale", "--root", str(root))
        if "order_status" in said:
            problems.append(f"'stale' reports a module whose code set did not change: {said[:300]}")
        path = root / "docs" / "design" / "codes" / "source" / "sets" / "order_status.json"
        held = load(path)
        held["values"].append({"code": "RETURNED", "name": "Returned", "meaning": "The goods came back after shipment."})
        save(path, held)
        code, said = run(root, DEVDOCS, "stale", "--root", str(root))
        if "MOD-ORD-001.json" not in said or "code set order_status: added RETURNED" not in said:
            problems.append(f"'stale' does not report a confirmed module after its code set changed: {said[:300]}")
        if "seen database | screen <id> | api | module <id>" not in said:
            problems.append("'stale' does not say how to record that a module was looked at")
        run(root, DEVDOCS, "seen", "module", "MOD-ORD-001", "--root", str(root))
        code, said = run(root, DEVDOCS, "stale", "--root", str(root))
        if "order_status" in said:
            problems.append("'stale' still reports the module after 'seen module' recorded the code set")
        code, said = modules(root, "--check")
        if code or "ERROR" in said:
            problems.append(f"a module file with what 'seen' recorded does not render: {said[:300]}")

        # a set that does not exist
        change(module, lambda field: field.update(code_set="order_state"))
        code, said = modules(root, "--check")
        if not code or "the code set 'order_state' is not in the code definitions" not in said:
            problems.append(f"a module field whose 'code_set' is not in the code definitions is not refused: {said[:300]}")
        code, said = codes(root, "--check")
        if not code or "code set 'order_state' does not exist" not in said:
            problems.append(f"the code definitions do not refuse a set that a module names and that does not exist: {said[:300]}")

    with tempfile.TemporaryDirectory() as temp:      # the other typed places take a code set too
        root = Path(temp)
        module = project(root, code_set=None)
        item = load(module)
        item["operations"][0]["gives"].append({"name": "status_after", "label": "Order status afterwards", "type": "OrderStatus", "code_set": "order_state",
                                               "what": "The status of the order when the operation ends."})
        save(module, item)
        code, said = modules(root, "--check")
        if not code or "the code set 'order_state' is not in the code definitions" not in said:
            problems.append(f"an output of an operation whose 'code_set' is not in the code definitions is not refused: {said[:300]}")

    with tempfile.TemporaryDirectory() as temp:      # no code definitions in the project
        root = Path(temp)
        module = project(root, with_codes=False, code_set=None)
        code, said = modules(root, "--check")
        if code or "ERROR" in said or "WARNING" in said:
            problems.append(f"a module design without 'code_set' in a project without code definitions does not render as before: {said[:300]}")
        change(module, lambda field: field.update(code_set="order_status"))
        code, said = modules(root, "--check")
        if not code or "the project has no code definitions" not in said:
            problems.append(f"a 'code_set' in a project without code definitions is not refused: {said[:300]}")

    with tempfile.TemporaryDirectory() as temp:      # 'source' as an entity of the database design
        root = Path(temp)
        module = project(root, with_database=True)
        code, said = modules(root, "--check")
        if code or "database design" in said.replace("The order table in the database design", ""):
            problems.append(f"a 'source' in free words is compared with the database design: {said[:300]}")
        change(module, lambda entry: entry.update(source="orders_old"), structure=True)
        code, said = modules(root, "--check")
        if code or "the database design has no entity 'orders_old'" not in said:
            problems.append(f"a 'source' that names an entity the database design does not have is not said, or stops the render: {said[:300]}")
        change(module, lambda entry: entry.update(source="order"), structure=True)
        code, said = modules(root, "--check")
        if code or "entity 'order' of the database design has no attribute or column 'paid_at'" not in said or "column 'status'" in said:
            problems.append(f"the fields of a structure whose 'source' is an entity are not compared with its attributes and columns: {said[:300]}")
        change(module, lambda field: field.pop("code_set"))
        code, said = modules(root, "--check")
        if "order.status is the code set 'order_status' in the database design" not in said:
            problems.append(f"a field that the database design gives a code set, and that points to none, is not said: {said[:300]}")

    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("a code set a module uses is listed under its uses, a wrong one is refused, and a change of it afterwards is reported for the confirmed module")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
