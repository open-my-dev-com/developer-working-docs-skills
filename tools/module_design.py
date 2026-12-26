#!/usr/bin/env python3
"""The module design holds together.

Its own example renders without a warning, each module as a design document with a flowchart and steps for every
operation. What joins modules to each other and to the API design is checked: a call to an operation that does not
exist, a call to a module that `uses` does not list, handing over what the called operation does not take, an error
or an outcome that is not dealt with, a name without a logical name and steps after one that always ends are refused,
and an API and a module that do not name each other are said. A flowchart is as wide as what is drawn in it, its
shapes carry the numbers of the steps, and words too long for a shape and a type written as a phrase are said. The lookup
(`--brief`) shows every module and operation, and a module in full is its file.

    python3 tools/module_design.py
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

REPO = Path(__file__).resolve().parent.parent
SKILL = REPO / "skills" / "write-module-design-html"
RENDER = str(SKILL / "scripts" / "render_spec.py")
problems: list[str] = []


def run(root: Path, *more: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-B", RENDER, "docs/design/modules", *more], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.returncode, done.stdout + done.stderr


def project(root: Path, with_api: bool = False) -> Path:
    docs = root / "docs"
    shutil.copytree(SKILL / "assets" / "example" / "requirements", docs / "requirements")
    shutil.copytree(SKILL / "assets" / "example" / "design" / "modules" / "source", docs / "design" / "modules" / "source")
    shutil.copytree(SKILL / "assets" / "example" / "design" / "codes" / "source", docs / "design" / "codes" / "source")     # a field of the example points to a code set
    (docs / "devdocs.json").write_text(json.dumps({"lang": "en", "initialized": {"on": "x", "by": "k"}}), encoding="utf-8")
    if with_api:
        shutil.copytree(REPO / "skills" / "write-api-design-html" / "assets" / "example" / "design" / "api" / "source", docs / "design" / "api" / "source")
    return docs / "design" / "modules" / "source" / "modules"


def change(folder: Path, name: str, edit) -> None:
    path = folder / f"{name}.json"
    item = json.loads(path.read_text(encoding="utf-8"))
    edit(item)
    path.write_text(json.dumps(item, ensure_ascii=False, indent=1), encoding="utf-8")


def expect(said: str, needed: str, what: str) -> None:
    if needed not in said:
        problems.append(f"{what}: the renderer does not say '{needed}'")


def main() -> int:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        project(root)
        code, said = run(root)
        if code or "WARNING" in said or "ERROR" in said:
            problems.append(f"the example does not render cleanly: {said[:300]}")
        page = (root / "docs" / "design" / "modules" / "modules.html").read_text(encoding="utf-8") if not code else ""
        for needed in ("MOD-ORD-001", "MOD-CRT-001", 'class="flow"', 'class="sl"', "At an interval", "Order cancellation (REQ-ORD-002)", "Logical name", "Physical name"):
            if needed not in page:
                problems.append(f"the page lacks {needed}")
        code, listed = run(root, "--brief")
        folder = root / "docs" / "design" / "modules" / "source" / "modules"
        files = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in folder.glob("MOD-*.json")}
        for ident, item in files.items():
            names = [ident, item["name"]] + [operation["key"] for operation in item["operations"]]
            problems.extend(f"--brief does not list '{name}' of {ident}" for name in names if name not in listed)
        code, full = run(root, "--brief", *files)
        for entry in json.loads(full) if not code else []:
            if {key: value for key, value in entry.items() if key != "file"} != files[entry["id"]]:
                problems.append(f"--brief {entry['id']} differs from its file")

    cases = (
        ("a call to an operation that does not exist", "MOD-ORD-001",
         lambda item: item["operations"][0]["steps"][3]["calls"].update(operation="nothing"), "has no such operation"),
        ("a call to a module that 'uses' does not list", "MOD-ORD-001",
         lambda item: item.update(uses=item["uses"][:1]), "which 'uses' does not list"),
        ("steps after one that always ends", "MOD-ORD-002",
         lambda item: item["operations"][0]["steps"][1].update(ends="ok"), "are never done"),
        ("handing over what the called operation does not take", "MOD-ORD-001",
         lambda item: item["operations"][0]["steps"][3]["calls"]["passes"].append({"name": "nothing", "from": "x"}), "does not take"),
        ("an error of the called operation that is not dealt with", "MOD-ORD-001",
         lambda item: item["operations"][0]["steps"][6]["calls"]["on_fail"].pop(), "does not say what is done then"),
        ("an outcome of an external interface that is not dealt with", "MOD-PAY-001",
         lambda item: item["operations"][0]["steps"][4]["asks"]["on"].pop(), "does not say what is done when"),
        ("a name without a logical name", "MOD-ORD-001",
         lambda item: item["values"][0].pop("label"), "have no 'label'"),
        ("a step without its sentence", "MOD-ORD-002",
         lambda item: item["operations"][0]["steps"][1].pop("does"), "'does' says in a sentence"),
        ("an end that is no failure", "MOD-ORD-001",
         lambda item: item["operations"][0]["steps"][1].update(ends="lost"), "neither 'ok' nor a key of 'fails'"),
        ("a confirmed module without steps", "MOD-ORD-002",
         lambda item: item["operations"][0].update(steps=[]), "the builder decides the order"),
        ("a requirement that does not exist", "MOD-ORD-002",
         lambda item: item.update(requirements=["REQ-ORD-999"]), "is not in the requirements"),
    )
    for what, name, edit, needed in cases:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            change(project(root), name, edit)
            code, said = run(root, "--check")
            if not code:
                problems.append(f"{what}: not refused")
            expect(said, needed, what)

    with tempfile.TemporaryDirectory() as temp:      # the API design is there and does not name the module
        root = Path(temp)
        project(root, with_api=True)
        code, said = run(root, "--check")
        expect(said, "does not name MOD-ORD-001", "an API that is said to call a module and does not name it")
    with tempfile.TemporaryDirectory() as temp:      # the API names the module, and the module does not list the API
        root = Path(temp)
        folder = project(root, with_api=True)
        api = root / "docs" / "design" / "api" / "source" / "apis" / "API-ORD-021.json"
        held = json.loads(api.read_text(encoding="utf-8"))
        held["flow"][2]["note"] = "Handed to MOD-ORD-001."
        api.write_text(json.dumps(held, ensure_ascii=False, indent=1), encoding="utf-8")
        code, said = run(root, "--check")
        if "does not name MOD-ORD-001" in said:
            problems.append("an API that names the module is still said not to")
        change(folder, "MOD-ORD-001", lambda item: item["operations"][0].update(called_by=[]))
        code, said = run(root, "--check")
        expect(said, "no operation here lists API-ORD-021", "an API that names a module which does not list it")

    with tempfile.TemporaryDirectory() as temp:      # a caller no design describes is named, not given an invented id
        root = Path(temp)
        folder = project(root)
        change(folder, "MOD-ORD-001", lambda item: item["operations"][0].update(called_by=[]))
        code, said = run(root, "--check")
        expect(said, "nothing calls it", "an operation nothing calls")
        change(folder, "MOD-ORD-001", lambda item: item["operations"][0].update(callers=["The payment service"]))
        code, said = run(root)
        if "nothing calls it" in said:
            problems.append("an operation with 'callers' is still said to have no caller")
        if "The payment service" not in (root / "docs" / "design" / "modules" / "modules.html").read_text(encoding="utf-8"):
            problems.append("a caller named in 'callers' is not on the page")

    with tempfile.TemporaryDirectory() as temp:      # a flowchart is as wide as what is drawn in it, however deep the branches go
        root = Path(temp)
        folder = project(root)

        def deep(level: int) -> list:
            if not level:
                return [{"does": "Writes the line down with its product, its quantity, its price and the coupon that was used for it when there was one"}]
            return [{"does": "Goes through the lines.", "flow": "the lines", "each": "line", "steps": [
                {"does": "Checks whether the line counts; works on it when it does.", "flow": "Does the line count?", "only_if": "line.counts", "steps": deep(level - 1)}]}]

        def nest(item: dict) -> None:
            steps = item["operations"][0]["steps"]
            item["history"].append({"date": "2026-12-20", "change": "Added\n- a check of the coupon\nChanged\n- add_line: limit 10 → 20", "by": "Kim"})
            item["operations"][0]["steps"] = deep(3) + [{"does": "Sets both marks.", "flow": "Set the marks", "expr": "dirty = true; dirty = false"}] + steps
            item["holds"] = (item.get("holds") or []) + [{"name": "grid", "label": "grid", "type": "table of kinds by place (width x height)", "what": "Used by the first operation to look a place up."}]

        change(folder, "MOD-CRT-001", nest)
        code, said = run(root)
        expect(said, "reads as a description", "a type written as a phrase")
        expect(said, "do not fit its shape", "a step whose words are too long for its shape in the flowchart")
        page = (root / "docs" / "design" / "modules" / "modules.html").read_text(encoding="utf-8")
        if "dirty = true\ndirty = false" not in page:
            problems.append("two statements of one step stand on one line")
        if not re.search(r"<div[^>]*>Added</div><ul[^>]*><li>a check of the coupon</li></ul><div[^>]*>Changed</div><ul[^>]*><li>add_line", page):
            problems.append("a history entry of several lines is not shown as headings with a list under each")
        for whole in re.finditer(r'<svg class="flow" viewBox="0 0 ([\d.]+) [\d.]+".*?</svg>', page, re.S):
            width, body = float(whole.group(1)), whole.group(0)
            right = [float(x) for x in re.findall(r' x[12]?="([\d.]+)"', body)]
            right += [float(x) + float(w) for x, w in re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', body)]
            right += [float(pair.split(",")[0]) for points in re.findall(r'points="([^"]+)"', body) for pair in points.split()]
            if not re.search(r'class="fnt">1\.1\.1\.1\.1\.1\.1<', body) and "the lines" in body:
                problems.append("a shape of the flowchart does not carry the number its step has in the list of steps")
            if right and max(right) > width:
                problems.append(f"a flowchart is cut off: something is drawn at {max(right):g}, and the picture is {width:g} wide")
                break

    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "the module design renders, its joins are checked, and its lookup leaves nothing out")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
