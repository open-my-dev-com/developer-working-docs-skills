#!/usr/bin/env python3
"""docs/README.md tells the people of a project what they can ask for, and keeps what they wrote.

One line for each skill of the plugin, in each language the text is written in. A new README holds the part; a
document that is added shows in it; a note outside the part stays. A README of an earlier version gets the part when
nobody changed it, and is left alone when somebody did, until --add is given.

    python3 tools/readme_ask.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
sys.path.insert(0, str(DEVDOCS.parent))
import devdocs as d  # noqa: E402


def run(root: Path, *args: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(DEVDOCS), "readme", *args, "--root", str(root)], capture_output=True, text=True, check=False)
    return done.stdout + done.stderr


def project(root: Path, lang: str) -> Path:
    (root / "docs" / "requirements" / "source").mkdir(parents=True)
    (root / "docs" / "requirements" / "source" / "project.json").write_text("{}", encoding="utf-8")
    (root / "docs" / "devdocs.json").write_text(f'{{"lang": "{lang}", "initialized": true}}', encoding="utf-8")
    return root / "docs" / "README.md"


def main() -> int:
    problems = []
    skills = sorted(path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md"))
    if len(d.ASK) != len(skills):
        problems.append(f"the README lists {len(d.ASK)} things to ask for and the plugin has {len(skills)} skills: every skill has one line")
    for key, folder, texts in d.ASK:
        if set(texts) != set(d.ASK_WORDS) or key not in d.ASK_WORDS["en"]["groups"]:
            problems.append(f"a line of the README ({folder or texts.get('en', ('?',))[0]}) is not written in every language, or names no group")
    if set(d.ASK_WORDS) != set(d.README_TEXT):
        problems.append("the part on what can be asked for and the rest of the README are written in different languages")
    with tempfile.TemporaryDirectory() as temp:
        path = project(Path(temp), "ko")
        run(Path(temp))
        text = path.read_text(encoding="utf-8")
        yes, no = d.ASK_WORDS["ko"]["yes"], d.ASK_WORDS["ko"]["no"]
        if d.ASK_BEGIN not in text or text.count(f"| {yes} |") != 1 or f"| {no} |" not in text:
            problems.append("a new README does not hold the part, or does not show which documents are here")
        path.write_text(text + "\nA note of the team.\n", encoding="utf-8")
        (Path(temp) / "docs" / "plan" / "source").mkdir(parents=True)
        (Path(temp) / "docs" / "plan" / "source" / "plan.json").write_text("{}", encoding="utf-8")
        run(Path(temp))
        text = path.read_text(encoding="utf-8")
        if text.count(f"| {yes} |") != 2 or "A note of the team." not in text:
            problems.append("a document that was added does not show in the README, or a note outside the part was lost")
    with tempfile.TemporaryDirectory() as temp:      # each document is seen where its skill keeps it, and only there
        path = project(Path(temp), "en")
        yes = d.ASK_WORDS["en"]["yes"]
        (Path(temp) / "docs" / "rules" / "coding" / "source" / "targets").mkdir(parents=True)
        (Path(temp) / "docs" / "rules" / "coding" / "source" / "targets" / "main.json").write_text("{}", encoding="utf-8")
        (Path(temp) / "docs" / "test" / "unit" / "UT-ORD").mkdir(parents=True)
        (Path(temp) / "docs" / "test" / "unit" / "UT-ORD" / "UT-ORD.html").write_text("x", encoding="utf-8")
        (Path(temp) / "docs" / "design" / "screens").mkdir(parents=True)                # a folder with nothing in it is not a document
        run(Path(temp))
        rows = {line.split("|")[1].strip(): line.split("|")[3].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.count("|") == 4}
        state = {texts["en"][0]: rows.get(texts["en"][0]) for _, folder, texts in d.ASK}
        expect = {"Unit test specification": True, "Coding rules: stack, checks, naming": True, "Working rules: branches, commits, reviews, tools": False, "Screen design": False}
        for name, here in expect.items():
            if (state.get(name) == yes) != here:
                problems.append(f"the README says '{state.get(name)}' for '{name}', and it is {'here' if here else 'not here'}")
        for _, folder, _ in d.ASK:
            if folder and folder.startswith("docs/local"):
                problems.append(f"the README shows the state of {folder}, which is not shared, in a file that is")
    with tempfile.TemporaryDirectory() as temp:
        path = project(Path(temp), "en")
        path.write_text(d.README_TEXT["en"], encoding="utf-8")
        run(Path(temp))
        if d.ASK_BEGIN not in path.read_text(encoding="utf-8"):
            problems.append("a README of an earlier version that nobody changed does not get the part")
        changed = d.README_TEXT["en"] + "\nOur own section.\n"
        path.write_text(changed, encoding="utf-8")
        said = run(Path(temp))
        if path.read_text(encoding="utf-8") != changed or "--add" not in said:
            problems.append("a README somebody changed was written to without being asked, or nothing was said about --add")
        run(Path(temp), "--add")
        text = path.read_text(encoding="utf-8")
        if d.ASK_BEGIN not in text or "Our own section." not in text:
            problems.append("--add does not put the part at the end of a changed README")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "the README of a project lists every skill, shows what is here, and keeps what people wrote")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
