#!/usr/bin/env python3
"""A requirement that lies in a group (a subfolder of its area) is found by the test specifications.

The requirements skill allows groups inside an area. The system, integration and acceptance test specifications look
requirements up to check what a case verifies, and the acceptance overview lists the requirements of an area: both
find a requirement in a group as well as one directly under the area.

    python3 tools/nested_requirements.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"


def load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sys.path.pop(0)
    return module


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        area = root / "docs" / "requirements" / "source" / "Orders (ORD)"
        (area / "refunds").mkdir(parents=True)
        (root / "docs" / "requirements" / "source" / "areas.json").write_text(json.dumps([{"code": "ORD", "name": "Orders"}]), encoding="utf-8")
        for folder, ident in ((area, "REQ-ORD-001"), (area / "refunds", "REQ-ORD-002")):
            item = {"id": ident, "title": ident, "status": "approved", "acceptance": [{"text": "It can be checked."}]}
            (folder / f"{ident}.json").write_text(json.dumps(item), encoding="utf-8")
        for level in ("system", "integration", "acceptance"):
            module = load(SKILLS / f"write-{level}-test-spec-html" / "scripts" / "render_spec.py", f"render_{level}")
            names = module.project_names([root]) or {}
            if "REQ-ORD-001" not in names or "REQ-ORD-002" not in names:
                problems.append(f"{level} test specification: a requirement in a group of its area is not found, so a case that verifies it is refused")
        overview = load(SKILLS / "write-acceptance-test-spec-html" / "scripts" / "acceptance.py", "acceptance_overview")
        areas, _ = overview.collect(root)
        listed = {entry["id"] for item in areas for entry in item.get("requirements") or []}
        if listed != {"REQ-ORD-001", "REQ-ORD-002"}:
            problems.append(f"acceptance overview: the requirements of the area are {sorted(listed)}, without the one in a group")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "a requirement in a group of its area is found by the test specifications")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
