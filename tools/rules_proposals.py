#!/usr/bin/env python3
"""A rule that is proposed and not answered stands in the decision register, in the coding rules and in the working rules.

For each of the two documents, with its example: a rule loses its agreement and the render says that nobody is asked
about it; the rule names a waiting proposal of the register and nothing is said; the proposal is approved and the
render says that the answer is not carried to the rule.

    python3 tools/rules_proposals.py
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
CASES = (("define-coding-rules", "docs/rules/coding", "docs/rules/coding/source/targets"), ("define-working-rules", "docs/rules", "docs/rules/source"))


def render(skill: str, root: Path, folder: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / "render_spec.py"), str(root / folder)],
                          capture_output=True, text=True, check=False, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.stdout + done.stderr


def first_rule(source: Path) -> tuple[Path, dict, dict]:
    for path in sorted(source.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for rule in data if isinstance(data, list) else data.get("rules") or []:
            if isinstance(rule, dict) and rule.get("rule") and rule.get("agreed"):
                return path, data, rule
    raise SystemExit(f"no agreed rule under {source}")


def main() -> int:
    problems = []
    for skill, folder, source in CASES:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shutil.copytree(SKILLS / skill / "assets" / "example", root, dirs_exist_ok=True)
            path, data, rule = first_rule(root / source)
            del rule["agreed"]
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            if "nobody is asked about" not in render(skill, root, folder):
                problems.append(f"{skill}: a proposal that is in no item of the decision register is not said")
            register = root / "docs" / "decisions" / "source"
            register.mkdir(parents=True, exist_ok=True)
            item = {"id": "DEC-900", "kind": "proposal", "status": "waiting", "title": "Rules of one topic", "summary": "The rules proposed for one topic.",
                    "raised": {"on": "2026-12-18", "by": "Kim", "doc": "rules"}, "waiting_on": "Kim"}
            (register / "DEC-900.json").write_text(json.dumps(item), encoding="utf-8")
            rule["decisions"] = ["DEC-900"]
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            said = render(skill, root, folder)
            if "nobody is asked about" in said or "holds the answer" in said:
                problems.append(f"{skill}: a proposal that waits in the decision register is reported as not asked about")
            item["status"] = "approved"
            (register / "DEC-900.json").write_text(json.dumps(item), encoding="utf-8")
            if "holds the answer" not in render(skill, root, folder):
                problems.append(f"{skill}: an answered item whose rule still waits is not said")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "a proposed rule stands in the decision register, and its answer is carried back")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
