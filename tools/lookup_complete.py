#!/usr/bin/env python3
"""The lookups leave nothing out.

A skill may tell an agent to run a lookup where it used to say "read every file". That is only right while the lookup
shows everything the files hold: every name in the list, and every field in the full form except the ones it says it
leaves out. This check compares the output of each lookup with the source files of the examples.

    python3 tools/lookup_complete.py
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


def run(root: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, "-B", *args], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    if done.returncode:
        print(f"FAILED: {' '.join(args[:3])}: {done.stderr.strip()[:300]}")
        sys.exit(1)
    return done.stdout


def main() -> int:
    problems: list[str] = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        docs = root / "docs"
        shutil.copytree(SKILLS / "write-requirements-spec-html" / "assets" / "example", docs / "requirements")
        shutil.copytree(SKILLS / "write-database-design-html" / "assets" / "example", docs / "design" / "database")
        shutil.copytree(SKILLS / "write-business-process-html" / "assets" / "example", docs / "processes")
        (docs / "devdocs.json").write_text(json.dumps({"lang": "en", "initialized": {"on": "x", "by": "k"}}), encoding="utf-8")
        devdocs = str(SKILLS / "find-dev-docs" / "scripts" / "devdocs.py")

        # requirements: every id, area, actor and term in the list; every field but the history in the full form
        source = docs / "requirements" / "source"
        files = {path: json.loads(path.read_text(encoding="utf-8")) for path in sorted(source.rglob("REQ-*.json"))}
        listed = run(root, devdocs, "requirements", "--root", str(root))
        for item in files.values():
            if str(item["id"]) not in listed or " ".join(str(item["title"]).split()) not in listed:
                problems.append(f"requirements: {item['id']} or its title is not in the list")
        for name, key in (("areas", "code"), ("actors", "name"), ("glossary", "term")):
            for entry in json.loads((source / f"{name}.json").read_text(encoding="utf-8")):
                if str(entry[key]) not in listed:
                    problems.append(f"requirements: {name} '{entry[key]}' is not in the list")
        codes = sorted({str(item["id"]).split("-")[1] for item in files.values()})
        full = {entry["id"]: entry for entry in json.loads(run(root, devdocs, "requirements", *codes, "--root", str(root)))}
        for item in files.values():
            want = {key: value for key, value in item.items() if key != "history"}
            got = {key: value for key, value in full.get(item["id"], {}).items() if key != "file"}
            if got != want:
                problems.append(f"requirements: the full form of {item['id']} differs from its file")
        one = json.loads(run(root, devdocs, "requirements", next(iter(files.values()))["id"], "--root", str(root)))
        if len(one) != 1:
            problems.append("requirements: asking for one id does not give one requirement")

        # database: every entity, attribute, column and relationship in the list; an entity in full is its file
        renderer = str(SKILLS / "write-database-design-html" / "scripts" / "render_spec.py")
        base = docs / "design" / "database"
        entities = {}
        for path in sorted((base / "source").rglob("*.json")):
            item = json.loads(path.read_text(encoding="utf-8"))
            if path.parent != base / "source" and isinstance(item, dict) and item.get("key"):
                entities[item["key"]] = item
        relations = json.loads((base / "source" / "relationships.json").read_text(encoding="utf-8"))
        listed = run(root, renderer, str(base), "--brief")
        for key, entity in entities.items():
            names = [key, str(entity["name"])] + [str(attribute["key"]) for attribute in entity.get("attributes") or []] \
                    + [str(column["name"]) for column in (entity.get("physical") or {}).get("columns") or []]
            problems += [f"database: '{name}' of {key} is not in the list" for name in names if name not in listed]
        problems += [f"database: relationship {relation['key']} is not in the list" for relation in relations if str(relation["key"]) not in listed]
        full = json.loads(run(root, renderer, str(base), "--brief", *entities))
        for entry in full["entities"]:
            if {key: value for key, value in entry.items() if key != "file"} != entities[entry["key"]]:
                problems.append(f"database: the full form of {entry['key']} differs from its file")
        if len(full["relationships"]) != len(relations):
            problems.append("database: asking for every entity does not give every relationship")

        # processes: every process and step in the list; a process in full is its file
        renderer = str(SKILLS / "write-business-process-html" / "scripts" / "render_spec.py")
        base = docs / "processes"
        processes = {}
        for path in sorted((base / "source").rglob("BP-*.json")):
            item = json.loads(path.read_text(encoding="utf-8"))
            processes[item["id"]] = item
        listed = run(root, renderer, str(base), "--brief")
        for ident, process in processes.items():
            names = [ident, str(process["title"])] + [str(step["name"]) for step in process.get("steps") or []]
            problems += [f"processes: '{name}' of {ident} is not in the list" for name in names if name not in listed]
        for entry in json.loads(run(root, renderer, str(base), "--brief", *processes)):
            if {key: value for key, value in entry.items() if key != "file"} != processes[entry["id"]]:
                problems.append(f"processes: the full form of {entry['id']} differs from its file")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} thing(s) a lookup leaves out" if problems else "the lookups show everything their files hold")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
