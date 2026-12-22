#!/usr/bin/env python3
"""Maintain the label files of the skills (skills/*/labels/<lang>.json). For people working on this repository, not part of a skill.

    python tools/labels.py check                       every language file has the keys of en.json and keeps its placeholders
    python tools/labels.py export --lang de -o de.json  the English texts that still need a translation into a language
    python tools/labels.py apply --lang de de.json      write the translations into every skill whose labels are then complete

`export` writes { "English text": "" , ... }; texts already translated in another skill are filled in. Fill the rest and `apply`.
A language file is written for a skill only when every key of its en.json has a translation, because a renderer refuses a
language that lacks a key. Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOLD = re.compile(r"\{[^{}]*\}|%[sd]")      # what a translation must carry over unchanged: {days}, {0}
DASH = re.compile("[\u2013\u2014]")      # en and em dash, written as escapes so that this file holds neither


def skills() -> list[Path]:
    return sorted(path for path in (ROOT / "skills").glob("*/labels") if (path / "en.json").is_file())


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def held(text: str) -> list[str]:
    return sorted(HOLD.findall(text))


def memory(lang: str) -> dict[str, str]:
    """Every English text that some skill already has in this language."""
    known: dict[str, str] = {}
    for folder in skills():
        path = folder / f"{lang}.json"
        if not path.is_file():
            continue
        english, other = read(folder / "en.json"), read(path)
        for key, text in english.items():
            if isinstance(text, str) and isinstance(other.get(key), str) and other[key]:
                known.setdefault(text, other[key])
    return known


def check(args) -> int:
    problems = 0
    for folder in skills():
        english = read(folder / "en.json")
        for path in sorted(folder.glob("*.json")):
            if path.name == "en.json":
                continue
            other = read(path)
            where = path.relative_to(ROOT).as_posix()
            for key in english:
                if key not in other:
                    problems += 1
                    print(f"{where}: lacks '{key}'")
                elif isinstance(english[key], str) and held(english[key]) != held(str(other[key])):
                    problems += 1
                    print(f"{where}: '{key}' does not carry over {held(english[key])} (has {held(str(other[key]))})")
                elif DASH.search(str(other[key])):
                    problems += 1
                    print(f"{where}: '{key}' has an en or em dash")
            for key in other:
                if key not in english:
                    problems += 1
                    print(f"{where}: has '{key}', which en.json does not have")
    langs = {path.stem for folder in skills() for path in folder.glob("*.json")}
    for folder in skills():
        missing = sorted(langs - {path.stem for path in folder.glob("*.json")})
        if missing:
            print(f"{folder.relative_to(ROOT).as_posix()}: no file for {', '.join(missing)}")
    print(f"{problems} problem(s) in the language files that exist")
    return 1 if problems else 0


def export(args) -> int:
    known = memory(args.lang)
    todo: dict[str, str] = {}
    for folder in skills():
        other = read(folder / f"{args.lang}.json") if (folder / f"{args.lang}.json").is_file() else {}
        for key, text in read(folder / "en.json").items():
            if isinstance(text, str) and key not in other:
                todo.setdefault(text, known.get(text, ""))
    Path(args.output).write_text(json.dumps(todo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(todo)} text(s) for {args.lang}, {sum(1 for value in todo.values() if value)} already known from other skills: {args.output}")
    return 0


def apply(args) -> int:
    given = {text: value for text, value in read(Path(args.file)).items() if isinstance(value, str) and value.strip()}
    known = dict(memory(args.lang), **given)
    exact: dict[tuple[str, str], str] = {}
    for entry in read(Path(args.keys)) if args.keys else []:
        value = (entry.get("translation") or "").strip()
        if not value:
            continue
        if held(entry.get("en") or "") != held(value) or DASH.search(value):
            print(f"refused: {entry.get('en')!r} -> {value!r} (a placeholder is not carried over, or it has an en or em dash)")
            return 1
        for name in entry.get("keys") or []:
            skill, _, key = name.partition(":")
            exact[(skill, key)] = value
    bad = [text for text, value in given.items() if held(text) != held(value) or DASH.search(value)]
    for text in bad:
        print(f"refused: {text!r} -> {given[text]!r} (a placeholder is not carried over, or it has an en or em dash)")
    if bad:
        return 1
    written = 0
    for folder in skills():
        english = read(folder / "en.json")
        path = folder / f"{args.lang}.json"
        old = read(path) if path.is_file() else {}
        new = {key: exact.get((folder.parent.name, key)) or old.get(key) or (known.get(text) if isinstance(text, str) else text)
               for key, text in english.items()}
        missing = [key for key, value in new.items() if value in (None, "")]
        if missing:
            print(f"{folder.parent.name}: {len(missing)} text(s) still without a translation; no file written")
            continue
        if new != old:
            path.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            written += 1
            print(f"{folder.parent.name}: wrote {path.name}")
    print(f"{written} file(s) written")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").set_defaults(run=check)
    one = commands.add_parser("export")
    one.add_argument("--lang", required=True)
    one.add_argument("-o", "--output", required=True)
    one.set_defaults(run=export)
    one = commands.add_parser("apply")
    one.add_argument("--lang", required=True)
    one.add_argument("file")
    one.add_argument("--keys", help="translations for single keys, where one English text has several meanings")
    one.set_defaults(run=apply)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
