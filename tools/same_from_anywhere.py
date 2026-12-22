#!/usr/bin/env python3
"""The rules give the same result however their folder is named: by a relative path, by an absolute one, from another folder.

The block of the rules that is written into a rules file of an agent names the rules document. Named by the path the
command was given, it held one person's absolute path when the command was run that way, and the render then said
that the block in the file was older than the rules although nothing had changed. Checked for the working rules and
the coding rules: no such remark from any way of naming the folder, and no absolute path in the block.

    python3 tools/same_from_anywhere.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
CASES = (("define-working-rules", "docs/rules", "rules.py"), ("define-coding-rules", "docs/rules/coding", "coding.py"))


def run(script: Path, cwd: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False, cwd=cwd,
                          env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.stdout + done.stderr


def main() -> int:
    problems = []
    for skill, folder, tool in CASES:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            shutil.copytree(SKILLS / skill / "assets" / "example", root, dirs_exist_ok=True)
            scripts = SKILLS / skill / "scripts"
            for how, cwd, named in (("a relative path", root, folder), ("an absolute path", root, str(root / folder)), ("another folder", Path("/"), str(root / folder))):
                if "older block" in run(scripts / "render_spec.py", cwd, named):
                    problems.append(f"{skill}: rendered by {how}, the block in the rules file of the agent is called older although nothing changed")
            block = run(scripts / tool, Path("/"), "agents", "--rules", str(root / folder))
            if str(root) in block:
                problems.append(f"{skill}: the block for agents holds the absolute path of this computer when the rules are named by one")
            elif folder not in block:
                problems.append(f"{skill}: the block for agents does not name the rules document from the folder of the project")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "the rules give the same result from any folder and by any path")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
