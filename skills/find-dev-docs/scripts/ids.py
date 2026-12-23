#!/usr/bin/env python3
"""The numbers in the ids of the working documents: how wide each kind is, and making a kind wider.

An id ends in a number with leading zeros (REQ-ORD-001, DEC-014). The ids of one kind have one width, so they sort as
they count and read alike. There is no largest number: when the next one no longer fits, every id of the kind gets one
more digit (001 becomes 0001) and the count goes on (1000). The skill that gives out ids says when that is due.

    ids.py check  [--root DIR]            the width of each kind; a kind with two widths; a kind that is full
    ids.py widen KIND [--root DIR]        what would change: files renamed, ids rewritten; nothing is written
    ids.py widen KIND --write             do it. A copy of every file as it was is kept under .ai/tmp/ids/
    ids.py widen KIND --digits 5          to a width of your choice (at least one more than now)

KIND is the first part of the id: REQ, DEC, SCR, API, BP, MOD, WR, CR, UT and so on. B (build steps) and S (operation
scenarios) are short enough to occur in other text, so they are changed only under the document they belong to.

What is changed: every .json, .md and .html under docs/ (sources, pages and test specifications alike), the rules
files of agents in the project folder, and the plans under .ai/plans/. What is not changed: docs/local/ and
docs/meetings/, which record what was said at the time, and everything outside docs/. Ids found in other files of the
project (code, tests) are listed, never rewritten: whether to change them is the user's decision. Commit messages and
tickets keep the old form for good; `devdocs.py impact` takes an id in either width.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

TEXT = (".json", ".md", ".html")
RECORDS = ("docs/local", "docs/meetings")           # what was said at the time stays as it was said
AGENT_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
# A kind whose prefix is one letter is only looked for under the document it belongs to.
NARROW = {"B": "docs/design/environment", "S": "docs/design/operation"}
SKIP = {".git", ".svn", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next", ".idea", ".gradle", "vendor", "docs", ".ai"}
KINDS = ("REQ", "DEC", "SCR", "API", "BP", "MOD", "WR", "CR", "B", "S", "UT", "IT", "ST", "AT")


def token(kind: str) -> re.Pattern:
    middle = "" if kind in ("DEC", "WR", "CR", "B", "S") else r"(?:-[A-Z0-9]{1,6})*"
    return re.compile(rf"(?<![A-Za-z0-9_-])({kind}{middle}-)(\d{{2,}})(?![A-Za-z0-9_]|-\d)")


def scope(root: Path, kind: str) -> list[Path]:
    """The files in which ids of this kind are rewritten."""
    base = root / NARROW[kind] if kind in NARROW else root / "docs"
    files = [path for path in sorted(base.rglob("*")) if path.is_file() and path.suffix in TEXT] if base.is_dir() else []
    files = [path for path in files if not any(path.relative_to(root).as_posix().startswith(record + "/") for record in RECORDS)]
    if kind not in NARROW:
        files += [root / name for name in AGENT_FILES if (root / name).is_file()]
        plans = root / ".ai" / "plans"
        files += [path for path in sorted(plans.rglob("*")) if path.is_file() and path.suffix in TEXT] if plans.is_dir() else []
    return files


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def widths(root: Path, kind: str) -> tuple[Counter, dict]:
    """How many different ids of the kind there are at each width, by the ids the files of the documents are named after and hold."""
    found: dict[str, int] = {}
    pattern = token(kind)
    for path in scope(root, kind):
        for match in pattern.finditer(path.name + "\n" + read(path)):
            found[match.group(1) + str(int(match.group(2)))] = max(found.get(match.group(1) + str(int(match.group(2))), 0), len(match.group(2)))
    return Counter(found.values()), found


def state(root: Path) -> list[dict]:
    rows = []
    for kind in KINDS:
        count, found = widths(root, kind)
        if not found:
            continue
        width = max(count)
        largest = max(int(re.search(r"(\d+)$", ident).group(1)) for ident in found)
        rows.append({"kind": kind, "width": width, "ids": len(found), "largest": largest,
                     "mixed": sorted(count) if len(count) > 1 else [], "full": largest >= 10 ** width - 1})
    return rows


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    rows = state(root)
    if not rows:
        print("no ids found under docs/")
        return 0
    notes = 0
    for row in rows:
        line = f"{row['kind']}: {row['ids']} id(s), {row['width']} digits, the largest number is {row['largest']}"
        if row["mixed"]:
            notes += 1
            line += (f". TWO WIDTHS ({', '.join(str(width) for width in row['mixed'])} digits): ids of one kind have one width. "
                     f"Bring them to {row['width']}: ids.py widen {row['kind']} --digits {row['width']}")
        elif row["full"]:
            notes += 1
            line += f". FULL: the next id needs {row['width'] + 1} digits. Tell the user, then: ids.py widen {row['kind']}"
        print(line)
    return 1 if notes and args.strict else 0


def cmd_widen(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    kind = args.kind.upper()
    if not re.fullmatch(r"[A-Z]{1,4}", kind):
        sys.exit(f"{args.kind}: give the first part of the id, such as REQ or DEC")
    count, found = widths(root, kind)
    if not found:
        sys.exit(f"no {kind} ids found" + (f" under {NARROW[kind]}" if kind in NARROW else " under docs/"))
    now = max(count)
    least = now if len(count) > 1 else now + 1          # a kind with two widths is first brought to the wider one
    new = args.digits or least
    if new < least:
        sys.exit(f"the {kind} ids have {now} digits: --digits has to be at least {least}. An id is never made shorter, because the shorter form may be in use elsewhere")
    pattern = token(kind)

    def wide(match: re.Match) -> str:
        return match.group(1) + match.group(2).zfill(new)
    files, renames, total = [], [], 0
    for path in scope(root, kind):
        text = read(path)
        changed = pattern.sub(wide, text)
        hits = sum(1 for match in pattern.finditer(text) if len(match.group(2)) < new)
        name = pattern.sub(wide, path.name)
        if hits:
            files.append((path, changed, hits))
            total += hits
        if name != path.name:
            renames.append((path, path.with_name(name)))
    # Folders named after an id (a screen with its own folder, a group of requirements)
    base = root / NARROW[kind] if kind in NARROW else root / "docs"
    folders = [(path, path.with_name(pattern.sub(wide, path.name))) for path in sorted(base.rglob("*"), key=lambda path: -len(path.parts))
               if path.is_dir() and pattern.sub(wide, path.name) != path.name
               and not any(path.relative_to(root).as_posix().startswith(record) for record in RECORDS)] if base.is_dir() else []
    clash = [new_path for _, new_path in renames + folders if new_path.exists()]
    if clash:
        sys.exit("not changed: these names are taken already, so two ids would become one: " + ", ".join(path.relative_to(root).as_posix() for path in clash[:10]))
    outside = []
    for folder, names, files_here in os.walk(root) if kind not in NARROW else []:
        names[:] = sorted(name for name in names if name not in SKIP)          # a folder that is skipped is not walked into
        for name in sorted(files_here):
            path = Path(folder) / name
            if name in AGENT_FILES or not path.is_file() or path.stat().st_size > 2_000_000:
                continue
            hits = sum(1 for match in pattern.finditer(read(path)) if len(match.group(2)) < new)
            if hits:
                outside.append((path.relative_to(root).as_posix(), hits))
    print(f"{kind}: {len(found)} id(s), {now} digits now, {new} digits after ({kind}-...-{'1'.zfill(now)} becomes {kind}-...-{'1'.zfill(new)})")
    print(f"{total} place(s) in {len(files)} file(s) are rewritten, {len(renames)} file(s) and {len(folders)} folder(s) are renamed")
    for path, _, hits in files[:40]:
        print(f"  {path.relative_to(root).as_posix()}: {hits}")
    if len(files) > 40:
        print(f"  ... and {len(files) - 40} more file(s)")
    if outside:
        print(f"\nOutside the documents, {sum(hits for _, hits in outside)} place(s) in {len(outside)} file(s) name a {kind} id in the old width. They are NOT changed here. "
              "Show the user the list; they decide whether these are changed too:")
        for name, hits in outside[:40]:
            print(f"  {name}: {hits}")
    print("\nNot changed, and not changeable: commit messages, tickets, and the records under " + ", ".join(RECORDS)
          + ". An id in the old width is still found: devdocs.py impact takes either.")
    if not args.write:
        print("\nNothing was written. Show the user this list; with their word: add --write")
        return 0
    keep = root / ".ai" / "tmp" / "ids" / datetime.now().strftime("%Y%m%d-%H%M%S")
    touched = {path for path, _, _ in files} | {path for path, _ in renames}
    for path in sorted(touched):
        copy = keep / path.relative_to(root)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, copy)
    for path, changed, _ in files:
        path.write_text(changed, encoding="utf-8")
    for old, renamed in renames:
        old.rename(renamed)
    for old, renamed in folders:
        if old.exists():
            old.rename(renamed)
    print(f"\nwritten. Every file as it was is under {keep.relative_to(root).as_posix()}/ (not committed). Render each document again with its "
          "skill so that the checks run, look at the result with the user, and leave the commit to them")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="the width of each kind of id, and what is due")
    check.add_argument("--root", default=".")
    check.add_argument("--strict", action="store_true", help="exit with 1 when a kind has two widths or is full")
    widen = commands.add_parser("widen", help="give every id of a kind more digits")
    widen.add_argument("kind", metavar="KIND")
    widen.add_argument("--digits", type=int)
    widen.add_argument("--write", action="store_true")
    widen.add_argument("--root", default=".")
    args = parser.parse_args()
    return {"check": cmd_check, "widen": cmd_widen}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
