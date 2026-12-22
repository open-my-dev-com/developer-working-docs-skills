#!/usr/bin/env python3
"""Entries are recorded under the name of a person, the same before and after version control is set up.

Without a name on this computer and without git: no name is used, and the session start says to ask for one; the name
of whoever set the project up is not taken for the person sitting here. A word for a role or the name of a tool is
refused as a name. A name given here is used, and stays when git gets a name of its own. Without a name given here,
the one git has is used. Entries that hold a role or a tool are found, and filled with the name only on request.

    python3 tools/whose_name.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
INIT = ROOT / "skills" / "init-dev-docs" / "scripts" / "init.py"


def run(root: Path, *args: str, script: Path = DEVDOCS, event: dict | None = None) -> str:
    done = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False, cwd=root,
                          input=json.dumps({**event, "cwd": str(root)}) if event is not None else None)
    return done.stdout + done.stderr


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root / "docs" / "requirements" / "source").mkdir(parents=True)
        (root / "docs" / "devdocs.json").write_text('{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Lee"}}', encoding="utf-8")
        entries = root / "docs" / "requirements" / "source" / "entries.json"
        entries.write_text(json.dumps({"history": [{"by": "developer"}, {"by": "Purchasing team"}, {"by": "Claude"}]}), encoding="utf-8")
        said = run(root, "who", "--root", ".")
        if "no name is known" not in said or "recorded under: Lee" in said:
            problems.append("without a name on this computer the one who set the project up is taken for the person working here")
        start = run(root, "hook", event={"hook_event_name": "SessionStart"})
        if "No name is known for the person working in this session" not in start:
            problems.append("the session start does not say to ask for the name when none is known")
        for word in ("developer", "User", "개발자", "Claude", "  "):
            if "is not the name of a person" not in run(root, "who", "--set", word, "--root", "."):
                problems.append(f"'{word}' is taken as the name of a person")
        run(root, "who", "--set", "Kim", "--root", ".")
        if "recorded under: Kim" not in run(root, "who", "--root", "."):
            problems.append("a name given on this computer is not used")
        subprocess.run(["git", "init", "-q", str(root)], check=False)
        subprocess.run(["git", "-C", str(root), "config", "user.name", "kim-dev"], check=False)
        said = run(root, "who", "--root", ".")
        if "recorded under: Kim" not in said or "kim-dev" not in said:
            problems.append("the name changes when git gets one, or the other name is not told")
        if json.loads(entries.read_text(encoding="utf-8"))["history"][0]["by"] != "developer":
            problems.append("entries were changed without --fix")
        run(root, "who", "--fix", "--root", ".")
        after = [entry["by"] for entry in json.loads(entries.read_text(encoding="utf-8"))["history"]]
        if after != ["Kim", "Purchasing team", "Kim"]:
            problems.append(f"--fix leaves {after}: a role and a tool become the person, a party that was named stays")
        run(root, "who", "--unset", "--root", ".")
        if "recorded under: kim-dev" not in run(root, "who", "--root", "."):
            problems.append("without a name given here the one git has is not used")
    with tempfile.TemporaryDirectory() as temp:
        said = run(Path(temp), "setup", "--root", ".", "--lang", "en", "--by", "developer", script=INIT)
        if "is not the name of a person" not in said or (Path(temp) / "docs" / "devdocs.json").exists():
            problems.append("the setup takes a word for a role as the name of who sets the project up")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "entries carry the name of a person, the same with and without version control")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
