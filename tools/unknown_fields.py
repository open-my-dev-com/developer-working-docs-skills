#!/usr/bin/env python3
"""A requirement file that holds a field the renderer does not read gets a warning that names it.

A field with a wrong name was skipped without a word, so what was written in it was missing from the page. And a
`related` that is a list of ids, not of objects, ended in a traceback where a message belongs.

    python3 tools/unknown_fields.py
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
SKILL = ROOT / "skills" / "write-requirements-spec-html"


def render(root: Path) -> tuple[int, str]:
    done = subprocess.run([sys.executable, str(SKILL / "scripts" / "render_spec.py"), str(root), "--check"],
                          capture_output=True, text=True, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.returncode, done.stdout + done.stderr


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(SKILL / "assets" / "example", root, dirs_exist_ok=True)
        path = next(p for p in sorted((root / "source").rglob("REQ-*.json"))
                    if json.loads(p.read_text(encoding="utf-8")).get("acceptance"))
        item = json.loads(path.read_text(encoding="utf-8"))
        kept = dict(item)
        item["acceptance_criteria"] = item["acceptance"]
        path.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        code, said = render(root)
        if code:
            problems.append(f"an unknown field stops the render; it is a warning:\n{said}")
        elif "acceptance_criteria" not in said or "did you mean 'acceptance'" not in said:
            problems.append(f"no warning that names the unknown field and the one meant:\n{said}")
        item = dict(kept)
        item["related"] = ["REQ-ORD-003"]
        path.write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")
        code, said = render(root)
        if not code or "Traceback" in said or "'related' is a list of objects" not in said:
            problems.append(f"'related' as a list of ids is not refused with a message:\n{said}")
    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("an unknown field of a requirement is named in a warning; a wrong 'related' is refused with a message")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
