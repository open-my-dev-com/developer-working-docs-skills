#!/usr/bin/env python3
"""The page that lists the documents names each document by its kind, and the project by the name the user gave.

The title of a document is written for that document alone, so the entries of one project differed: the name of the
project alone, the name with the kind after a colon, another wording of the name, no name at all. The head of the
list was the title of the requirements specification. An entry is the name of the kind now, the same in every
project; the name of the project stands once, at the head, and is recorded only when the user was asked.

    python3 tools/list_names.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
DEVDOCS = SKILLS / "find-dev-docs" / "scripts" / "devdocs.py"
problems: list[str] = []
# What the documents of the project made here are titled: every form a title was found to take.
TITLES = {"requirements": "Online shop renewal", "decisions": "Decisions needed", "rules": "Online shop working rules",
          "rules/coding": "Online shop: coding rules", "design/architecture": "Online shop system architecture",
          "design/codes": "Online shop: code definitions", "design/screens": "Web store: screen design", "design/ui": "Web store: common UI design"}


def run(root: Path, *args: str, stdin: str = "") -> str:
    # The session start is told its folder on its input here, so a folder the environment names is not taken in its place.
    done = subprocess.run([sys.executable, "-B", str(DEVDOCS), *args], cwd=root, capture_output=True, text=True, input=stdin,
                          env={name: value for name, value in os.environ.items() if not name.endswith("_PROJECT_DIR")})
    return done.stdout + done.stderr


def page(path: Path, title: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!DOCTYPE html><html><head><title>{title}</title></head><body></body></html>", encoding="utf-8")


def project(root: Path, lang: str) -> None:
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "devdocs.json").write_text(json.dumps({"lang": lang, "initialized": {"on": "2026-12-01", "by": "Kim"}}), encoding="utf-8")
    for folder, title in TITLES.items():
        page(root / "docs" / folder / f"{folder.split('/')[-1]}.html", title)
        source = root / "docs" / folder / "source"
        source.mkdir(parents=True)
        (source / "project.json").write_text(json.dumps({"title": title, "lang": lang}), encoding="utf-8")
    page(root / "docs" / "design" / "screens" / "screen" / "SCR-ORD-010" / "SCR-ORD-010.html", "SCR-ORD-010 Order list")


def menu(root: Path) -> tuple[str, dict[str, str]]:
    text = (root / "docs" / "index.html").read_text(encoding="utf-8") if (root / "docs" / "index.html").is_file() else ""
    head = re.search(r"<h1>(.*?)</h1>", text)
    return (head.group(1) if head else ""), dict(re.findall(r'<a href="([^"]+)"[^>]*>([^<]*)</a>', text.split("<nav>")[-1].split("</nav>")[0]))


def names_match_labels(devdocs) -> None:
    for path, (skill, key, names) in devdocs.NAV_KINDS.items():
        folder = SKILLS / skill / "labels"
        files = sorted(folder.glob("*.json"))
        if not files:
            problems.append(f"{path}: the skill {skill} has no labels")
        for file in files:
            label = json.loads(file.read_text(encoding="utf-8")).get(key)
            if not isinstance(label, str) or not label.strip():
                problems.append(f"{path}: {skill}/labels/{file.name} has no '{key}', the name of the kind of document")
            elif file.stem in names and names[file.stem] != label:
                problems.append(f"{path}: the script says '{names[file.stem]}' and {skill}/labels/{file.name} says '{label}'")
        if sorted(names) != ["en", "ja", "ko"]:
            problems.append(f"{path}: the script keeps the name in en, ko and ja")


def listed(lang: str, devdocs) -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "work-folder-name"
        project(root, lang)
        run(root, "index")
        head, entries = menu(root)
        if not entries:
            problems.append(f"{lang}: the page that lists the documents was not written")
            return
        labels = lambda skill, key: json.loads((SKILLS / skill / "labels" / f"{lang}.json").read_text(encoding="utf-8"))[key]
        for folder, title in TITLES.items():
            path = f"{folder}/{folder.split('/')[-1]}.html"
            skill, key, _ = devdocs.NAV_KINDS[path]
            if entries.get(path) != labels(skill, key):
                problems.append(f"{lang}: {path} is listed as '{entries.get(path)}', not by the name of its kind '{labels(skill, key)}'")
        if entries.get("design/screens/screen/SCR-ORD-010/SCR-ORD-010.html") != "SCR-ORD-010 Order list":
            problems.append(f"{lang}: a page inside a document lost its number and name")
        if head != devdocs.NAV_HEAD[lang]:
            problems.append(f"{lang}: with no name recorded the head is '{head}', not '{devdocs.NAV_HEAD[lang]}'")
        whole = (root / "docs" / "index.html").read_text(encoding="utf-8")
        for guess in ("work-folder-name", "Online shop", "Web store"):
            if guess in whole:
                problems.append(f"{lang}: '{guess}' stands on the page though the user gave no name")
        if lang != "en":
            return
        before = (root / "docs" / "devdocs.json").read_text(encoding="utf-8")
        said = run(root, "project")
        for needed in ('"Online shop"  5 document(s)', '"Web store"  2 document(s)', "ask what the project is called", "Do not choose a name yourself"):
            if needed not in said:
                problems.append(f"'project' with no name recorded does not say: {needed}")
        if "Decisions needed" in said:
            problems.append("a title that names no project is offered as a name of the project")
        if (root / "docs" / "devdocs.json").read_text(encoding="utf-8") != before:
            problems.append("'project' wrote the settings without being given a name")
        hook = run(root, "hook", stdin=json.dumps({"cwd": str(root)}))
        told = json.loads(hook)["hookSpecificOutput"]["additionalContext"] if hook.strip().startswith("{") else ""
        if "No name of the project is recorded" not in told or '"Online shop" (5)' not in told or "project --set" not in told:
            problems.append("the session start does not say that the project has no name, with what the documents carry")
        if "empty" not in run(root, "project", "--set", "  "):
            problems.append("an empty name of the project is not refused")
        said = run(root, "project", "--set", " Online  shop ")
        settings = json.loads((root / "docs" / "devdocs.json").read_text(encoding="utf-8"))
        if (settings.get("project") or {}).get("name") != "Online shop" or settings.get("lang") != "en" or not settings.get("initialized"):
            problems.append("'project --set' does not record the name beside the other settings")
        if menu(root)[0] != "Online shop":
            problems.append(f"after 'project --set' the head is '{menu(root)[0]}'")
        if "docs/design/ui" not in said or "docs/design/screens" not in said or "only on the user's word" not in said:
            problems.append("'project --set' does not list the documents that carry another name, to be told to the user")
        if "docs/decisions" in said or "docs/requirements" in said:
            problems.append("a document that carries the recorded name, or none, is listed as carrying another")
        hook = run(root, "hook", stdin=json.dumps({"cwd": str(root)}))
        if "No name of the project is recorded" in hook:
            problems.append("the session start still asks for the name after it was recorded")


def examples() -> None:
    for path in sorted(SKILLS.glob("*/assets/example/**/source/project.json")):
        title = json.loads(path.read_text(encoding="utf-8")).get("title")
        if isinstance(title, str) and not title.startswith("Online shop: "):
            problems.append(f"{path.relative_to(ROOT)}: the title '{title}' is not of the form 'Online shop: <the document>', which an agent copies")


def main() -> int:
    spec = importlib.util.spec_from_file_location("devdocs", DEVDOCS)
    devdocs = importlib.util.module_from_spec(spec)
    sys.modules["devdocs"] = devdocs
    try:
        spec.loader.exec_module(devdocs)
    except Exception as error:  # noqa: BLE001
        print(f"devdocs.py does not load: {error}")
        return 1
    if not hasattr(devdocs, "NAV_KINDS") or not hasattr(devdocs, "NAV_HEAD"):
        print("devdocs.py names no kinds of document: the list still shows the title each document carries")
        return 1
    names_match_labels(devdocs)
    for lang in ("en", "ko", "de"):
        listed(lang, devdocs)
    examples()
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "every document is listed by its kind, and the project by the name the user gave")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
