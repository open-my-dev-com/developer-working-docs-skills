#!/usr/bin/env python3
"""A number of the decision register that should not have been an item is made void.

Without the reason the command refuses. After it the file holds the id and the three texts and nothing that was asked,
the pages do not show the old title, the number is not given out again, the item is not counted as waiting, a file that
still carries what was asked is refused, and the lookup says that the number is void.

    python3 tools/void_numbers.py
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
SKILL = ROOT / "skills" / "track-decisions"
RENDER = SKILL / "scripts" / "render_spec.py"
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(SKILL / "assets" / "example", root / "docs" / "decisions")
        (root / "docs" / "devdocs.json").write_text(json.dumps({"initialized": {"on": "2026-01-05", "by": "Kim"}}), encoding="utf-8")
        source = root / "docs" / "decisions" / "source"

        def run(*args: str, script: Path = RENDER) -> tuple[int, str]:
            done = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False, cwd=root,
                                  env=dict(os.environ, DEVDOCS_NO_INDEX="1"))
            return done.returncode, done.stdout + done.stderr
        old = next(source.rglob("DEC-004.json"))
        title = json.loads(old.read_text(encoding="utf-8"))["title"]
        code, said = run("docs/decisions", "--void", "DEC-004", "--about", "x")
        if code == 0 or not old.is_file():
            problems.append("an item was made void without the reason")
        code, said = run("docs/decisions", "--void", "DEC-004", "--about", "How a parcel is packed", "--wrong", "A requirement says it already.",
                         "--right", "It is designed from the requirement.", "--by", "Kim")
        new = source / "void" / "DEC-004.json"
        if code or old.is_file() or not new.is_file():
            problems.append(f"the item was not made void: {said[-200:]}")
        else:
            kept = json.loads(new.read_text(encoding="utf-8"))
            if set(kept) != {"id", "status", "void"}:
                problems.append(f"the void file keeps more than the id and the reason: {sorted(kept)}")
            for name in ("decisions.html", "decisions.md"):
                page = (root / "docs" / "decisions" / name).read_text(encoding="utf-8")
                if title in page or "How a parcel is packed" not in page:
                    problems.append(f"{name} still shows what was asked, or does not show the reason")
        code, said = run("docs/decisions", "--waiting")
        if "DEC-004" in said:
            problems.append("a void number is listed as waiting")
        code, said = run("docs/decisions", "--next-id")
        if said.strip() != "DEC-010":
            problems.append(f"the next id does not come after the void numbers: {said.strip()}")
        code, said = run("impact", "DEC-004", "--root", str(root), script=DEVDOCS)
        if "void" not in said:
            problems.append(f"the lookup does not say that the number is void: {said[:160]}")
        kept = json.loads(new.read_text(encoding="utf-8")) if new.is_file() else {}
        kept["question"] = "What was asked"
        new.write_text(json.dumps(kept), encoding="utf-8")
        code, said = run("docs/decisions", "--check")
        if code == 0 or "keeps nothing of what was asked" not in said:
            problems.append("a void number that still carries what was asked passes the check")
    for problem in problems:
        print(f"FAIL: {problem}")
    if not problems:
        print("a number that should not have been an item is void: the reason stays, what was asked does not")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
