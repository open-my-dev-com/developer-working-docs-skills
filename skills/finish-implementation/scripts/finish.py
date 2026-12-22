#!/usr/bin/env python3
"""Bring the requirements up to date when a piece of implementation is finished.

    finish.py changed [--root DIR] [--base REF]      files this work changed, compared with the base branch
    finish.py record REQ-ID --state built|partial|not_built [--files FILE...] [--drop FILE...] [--root DIR]
                                                      write where the requirement is built, as of today
    finish.py check [--root DIR]                      requirements whose recorded files are gone, and
                                                      agreed requirements with nothing recorded

Python 3 standard library only.

Recording where a requirement is built does not change the requirement: no history entry is
added, so documents that were confirmed against it are not flagged as out of date.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

REQUIREMENTS = Path("docs") / "requirements" / "source"
DOCS = ("docs/", ".ai/")


def git(root: Path, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["git", "-c", "core.quotePath=false", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None


def requirement_files(root: Path) -> dict[str, Path]:
    source = root / REQUIREMENTS
    return {path.stem: path for path in sorted(source.rglob("REQ-*.json"))} if source.is_dir() else {}


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def base_of(root: Path, given: str | None) -> str | None:
    candidates = [given] if given else []
    head = git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if head is not None and head.returncode == 0 and head.stdout.strip():
        candidates.append(head.stdout.strip())
    candidates += ["origin/main", "origin/master", "main", "master"]
    for name in candidates:
        found = git(root, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
        if found is not None and found.returncode == 0:
            return name
    return None


def cmd_changed(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if git(root, "rev-parse", "--show-toplevel") is None or git(root, "rev-parse", "--show-toplevel").returncode != 0:
        sys.exit("not a git repository: name the files of this work yourself")
    base = base_of(root, args.base)
    rows: dict[str, str] = {}
    if base:
        fork = git(root, "merge-base", base, "HEAD")
        start = fork.stdout.strip() if fork is not None and fork.returncode == 0 and fork.stdout.strip() else base
        head = git(root, "rev-parse", "HEAD")
        if head is not None and head.returncode == 0 and head.stdout.strip() == start:
            print(f"NOTE: HEAD is on {base} itself, so no committed file is listed. If the work was committed on {base}, "
                  "pass the commit before the work started: changed --base <commit>")
        diff = git(root, "diff", "--name-status", "--no-renames", start, "HEAD")
        for line in (diff.stdout.splitlines() if diff is not None and diff.returncode == 0 else []):
            state, _, name = line.partition("\t")
            rows[name] = {"A": "added", "M": "changed", "D": "deleted"}.get(state[:1], state)
    status = git(root, "status", "--porcelain", "--untracked-files=all")
    for line in (status.stdout.splitlines() if status is not None else []):
        name = line[3:].split(" -> ")[-1].strip('"')
        state = line[:2]
        rows[name] = "deleted, not committed" if "D" in state else \
            ("added, not committed" if state.strip() in ("??", "A") else "changed, not committed")
    print(f"compared with: {base or 'nothing (no base branch found; only uncommitted work is listed)'}")
    code = {name: state for name, state in rows.items() if not name.startswith(DOCS)}
    documents = len(rows) - len(code)
    for name in sorted(code):
        print(f"  {code[name]:<24} {name}")
    print(f"{len(code)} file(s) of the project" + (f"; {documents} under docs/ or .ai/ left out" if documents else ""))
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    path = requirement_files(root).get(args.id)
    if path is None:
        sys.exit(f"{args.id}: no such requirement")
    item = read_json(path)
    if not isinstance(item, dict):
        sys.exit(f"{path}: not readable")
    old = item.get("built") if isinstance(item.get("built"), dict) else {}
    missing = [name for name in args.files or [] if not (root / name).is_file()]
    if missing:
        sys.exit("not in the project: " + ", ".join(missing))
    refs = [str(ref) for ref in old.get("refs") or [] if str(ref) not in set(args.drop or [])]
    gone = [ref for ref in refs if not (root / ref).exists()]
    refs = sorted({ref for ref in refs if ref not in gone} | set(args.files or []))
    if args.state != "not_built" and not refs:
        sys.exit("a requirement that is built or partly built names the files it is built in: --files")
    item["built"] = {"state": args.state, "checked": date.today().isoformat()}
    if refs and args.state != "not_built":
        item["built"]["refs"] = refs
    path.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{args.id}: {old.get('state') or 'nothing recorded'} -> {args.state}, {len(refs)} file(s)")
    if gone:
        print("  removed, no longer in the project: " + ", ".join(gone))
    if args.state == "not_built" and old.get("refs"):
        print("  no longer recorded as built in: " + ", ".join(map(str, old["refs"])))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    lost, silent, counts = [], [], {"built": 0, "partial": 0, "not_built": 0}
    for ident, path in requirement_files(root).items():
        item = read_json(path)
        if not isinstance(item, dict) or item.get("status") == "retired":
            continue
        built = item.get("built") if isinstance(item.get("built"), dict) else None
        if built is None:
            if item.get("status") == "agreed" and item.get("priority") != "wont":
                silent.append((ident, str(item.get("title") or "")))
            continue
        counts[built.get("state")] = counts.get(built.get("state"), 0) + 1
        for ref in built.get("refs") or []:
            if not (root / str(ref)).exists():
                lost.append((ident, str(ref)))
    print("recorded: " + ", ".join(f"{name} {count}" for name, count in counts.items()))
    if lost:
        print(f"\n{len(lost)} recorded file(s) are no longer in the project (moved, renamed or deleted):")
        for ident, ref in lost:
            print(f"  {ident}  {ref}")
    if silent:
        print(f"\n{len(silent)} agreed requirement(s) say nothing about whether they are built:")
        for ident, title in silent:
            print(f"  {ident}  {title}")
    return 1 if lost else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    changed = commands.add_parser("changed")
    changed.add_argument("--root", default=".")
    changed.add_argument("--base", help="the branch this work started from (default: the repository's main branch)")
    changed.set_defaults(run=cmd_changed)
    record = commands.add_parser("record")
    record.add_argument("id")
    record.add_argument("--root", default=".")
    record.add_argument("--state", required=True, choices=("built", "partial", "not_built"))
    record.add_argument("--files", nargs="+", help="files the requirement is built in, added to those already recorded")
    record.add_argument("--drop", nargs="+", help="recorded files that no longer implement it")
    record.set_defaults(run=cmd_record)
    check = commands.add_parser("check")
    check.add_argument("--root", default=".")
    check.set_defaults(run=cmd_check)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
