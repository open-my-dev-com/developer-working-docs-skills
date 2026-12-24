#!/usr/bin/env python3
"""A requirement is not agreed while a question of the decision register waits on it.

The render refuses it and names the requirement and the item. A waiting proposal on an agreed requirement is a
warning only: until it is answered the requirement holds as it is.

    python3 tools/agreed_waiting.py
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
        code, said = render(root)
        if code:
            problems.append(f"the example does not render as it is:\n{said}")
        register = {json.loads(path.read_text(encoding="utf-8"))["id"]: path
                    for path in (root / "decisions" / "source" / "waiting").glob("DEC-*.json")}
        found = None
        for path in sorted((root / "source").rglob("REQ-*.json")):
            item = json.loads(path.read_text(encoding="utf-8"))
            waits = [key for key in item.get("decisions") or [] if key in register
                     and json.loads(register[key].read_text(encoding="utf-8")).get("kind") == "question"]
            if item.get("status") == "reviewing" and waits:
                found = (path, item, waits)
                break
        if not found:
            problems.append("the example has no requirement under review with a waiting question to test with")
        else:
            path, item, waits = found
            item["status"] = "agreed"
            path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            code, said = render(root)
            if not code:
                problems.append(f"{item['id']} set to agreed with {waits[0]} waiting still renders")
            elif item["id"] not in said or waits[0] not in said or "reviewing" not in said:
                problems.append(f"the refusal does not name {item['id']}, {waits[0]} and the status to set:\n{said}")
            for key in waits:
                entry = json.loads(register[key].read_text(encoding="utf-8"))
                entry["kind"] = "proposal"
                entry["summary"] = entry.pop("question", "We propose a change.")
                entry.setdefault("recommended", "As proposed")
                entry.setdefault("reason", "Test.")
                register[key].write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            code, said = render(root)
            if code:
                problems.append(f"an agreed requirement with only a proposal waiting does not render:\n{said}")
            elif "proposes" not in said and "propose a change" not in said:
                problems.append(f"no warning for the proposal that waits on the agreed requirement:\n{said}")
    for problem in problems:
        print(f"ERROR: {problem}")
    if not problems:
        print("an agreed requirement with a question waiting on it is refused; with a proposal it is a warning")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
