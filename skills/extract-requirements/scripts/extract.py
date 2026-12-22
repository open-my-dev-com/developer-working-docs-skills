#!/usr/bin/env python3
"""Keep track of bringing an existing project into the requirements.

    extract.py list      [--root DIR] [--all]        what of the survey is still to be looked at
    extract.py mark ID   [--root DIR] --done REQ-... [REQ-...]
    extract.py mark ID   [--root DIR] --excluded --reason TEXT
    extract.py mark ID   [--root DIR] --asked DEC-...
    extract.py mark ID   [--root DIR] --todo
    extract.py files ID  [--root DIR]                 the files of an item, and which are accounted for
    extract.py nothing FILE... [--root DIR] --reason TEXT
                                                      files that were read and hold nothing to take
    extract.py sync      [--root DIR]                 fill a fresh survey from what the documents already say
    extract.py uncovered [--root DIR]                 files no requirement names and nothing excludes
    extract.py finish    [--root DIR] [--delete]      say whether the survey is done; delete it when told to

Python 3 standard library only.

The survey (.ai/tmp/survey/, made by init-dev-docs) is a working file and is thrown away at
the end. What must outlast it is written elsewhere as it happens: a requirement names the
files it was read from, and a folder that holds nothing to take is listed, with the reason,
under "not_a_source" in docs/devdocs.json.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

SETTINGS = Path("docs") / "devdocs.json"
SURVEY = Path(".ai") / "tmp" / "survey"
REQUIREMENTS = Path("docs") / "requirements" / "source"
OURS = ("docs/requirements", "docs/decisions", "docs/processes", "docs/design", "docs/test", "docs/plan",
        "docs/meetings/ai", "docs/local", "docs/formats", "docs/rules", "docs/INDEX.md", SETTINGS.as_posix())
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".next", ".idea",
             ".vscode", ".gradle", ".mypy_cache", ".pytest_cache", "vendor", ".ai"}
MARKS = {"todo": "[ ]", "done": "[x]", "excluded": "[-]", "asked": "[?]"}


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


DOCUMENTS = {".md", ".mdx", ".txt", ".rst", ".adoc", ".docx", ".doc", ".pdf", ".pptx", ".ppt", ".xlsx", ".xls",
             ".csv", ".hwp", ".hwpx", ".drawio", ".puml"}


def under(name: str, path: str) -> bool:
    """Whether a file or folder lies at or below a path. "." is the survey's item for the loose
    files at the top of the project that are not documents; it covers those and nothing else."""
    path = path.rstrip("/") or "."
    if path == ".":
        return name == "." or ("/" not in name and Path(name).suffix.lower() not in DOCUMENTS and Path(name).suffix != ""
                               or name.startswith(".") and "/" not in name)
    return name == path or name.startswith(path + "/")


def load_survey(root: Path) -> dict:
    survey = read_json(root / SURVEY / "survey.json")
    if not isinstance(survey, dict) or not isinstance(survey.get("items"), list):
        sys.exit("no survey on this machine. Make one with init.py survey (init-dev-docs), then run: extract.py sync")
    return survey


def drop_candidates(root: Path, item: dict) -> str:
    """The worker's notes on an item have done their work once the item is dealt with: its requirements are written,
    or it was found to hold nothing. Remove them then, not at the end of the whole survey."""
    path = root / SURVEY / "work" / f"{item['id']}.candidates.md"
    if not path.is_file():
        return ""
    path.unlink()
    return f"; removed {path.relative_to(root).as_posix()}"


def save_survey(root: Path, survey: dict) -> None:
    write_json(root / SURVEY / "survey.json", survey)
    done = sum(1 for item in survey["items"] if item.get("status", "todo") != "todo")
    out = ["# Survey of the existing project", "",
           "<!-- A working file of the init-dev-docs and extract-requirements skills. Not committed. It is deleted "
           "when everything in it has been dealt with. -->", "",
           f"Taken on {survey.get('taken_on')}. {done} of {len(survey['items'])} dealt with.", ""]
    for kind in ("document", "code", "schema", "config", "asset", "other"):
        rows = [item for item in survey["items"] if item.get("kind") == kind]
        if not rows:
            continue
        out += [f"## {kind}", ""]
        for item in rows:
            extra = ", ".join(str(part) for part in (item.get("requirements") or item.get("decisions") or [])) \
                or item.get("reason") or ""
            out.append(f"- {MARKS.get(item.get('status'), '[ ]')} `{item['id']}` "
                       f"`{item['path']}{'' if item.get('single') else '/'}` ({item.get('files')} files)"
                       + (f" {item['note']}" if item.get("note") else "") + (f" -> {extra}" if extra else "")
                       + (" (no longer in the project)" if item.get("missing") else ""))
        out.append("")
    out += ["`[ ]` not looked at, `[x]` taken into the documents, `[-]` holds nothing to take (reason given), "
            "`[?]` a question is registered.", ""]
    (root / SURVEY / "survey.md").write_text("\n".join(out), encoding="utf-8")


def requirement_refs(root: Path) -> dict[str, list[str]]:
    """Every path a requirement names: where it is built, and the files its history was read from."""
    refs: dict[str, list[str]] = {}
    source = root / REQUIREMENTS
    for path in sorted(source.rglob("REQ-*.json")) if source.is_dir() else []:
        item = read_json(path)
        if not isinstance(item, dict) or not item.get("id"):
            continue
        found = [str(ref) for ref in ((item.get("built") or {}).get("refs") or [])]
        for holder in (item.get("history") or []) + (item.get("design_notes") or []):
            source_of = holder.get("source") if isinstance(holder, dict) else None
            if isinstance(source_of, dict) and source_of.get("ref") and "://" not in str(source_of["ref"]):
                found.append(str(source_of["ref"]))
        for ref in found:
            refs.setdefault(ref.split("#")[0].split(":")[0].strip().removeprefix("./"), []).append(item["id"])
    return refs


def excluded_paths(root: Path) -> list[dict]:
    settings = read_json(root / SETTINGS)
    listed = settings.get("not_a_source") if isinstance(settings, dict) else None
    return [entry for entry in listed or [] if isinstance(entry, dict) and entry.get("path")]


def files_of(root: Path) -> list[str]:
    try:
        listed = subprocess.run(["git", "-c", "core.quotePath=false", "-C", str(root), "ls-files", "-co", "--exclude-standard"],
                                capture_output=True, text=True, encoding="utf-8", timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        listed = None
    if listed is not None and listed.returncode == 0:
        names = [line for line in listed.stdout.splitlines() if line]
    else:
        names = []
        for folder, dirs, files in os.walk(root):
            dirs[:] = sorted(name for name in dirs if name not in SKIP_DIRS)
            names += [(Path(folder) / name).relative_to(root).as_posix() for name in sorted(files)]
    return [name for name in names if not set(Path(name).parts[:-1]) & SKIP_DIRS and (root / name).is_file()
            and not any(under(name, path) for path in OURS)]


def loose_files(root: Path, item: dict, extra: list[str] | None = None) -> list[str]:
    """Files of an item that no requirement names and nothing excludes: not yet accounted for."""
    members = item.get("members")
    if not isinstance(members, list):
        return []
    refs = {str(ref).rstrip("/") for ref in requirement_refs(root)}
    excluded = [entry["path"] for entry in excluded_paths(root)]
    return [name for name in members if (root / name).is_file()
            and name not in refs and not any(under(name, path) for path in excluded)]      # a requirement names files: a folder among its refs accounts for nothing


def cmd_files(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    survey = load_survey(root)
    item = next((entry for entry in survey["items"] if entry.get("id") == args.id), None)
    if item is None:
        sys.exit(f"{args.id} is not in the survey")
    loose = set(loose_files(root, item))
    described = read_json(root / SURVEY / "files.json") or {}
    for name in item.get("members") or []:
        print(f"{'[ ]' if name in loose else '[x]'} {name}" + (f"  {described[name]}" if described.get(name) else ""))
    print(f"{len(loose)} of {len(item.get('members') or [])} not accounted for")
    return 0


def cmd_nothing(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    settings = read_json(root / SETTINGS)
    if not isinstance(settings, dict):
        sys.exit(f"{SETTINGS.as_posix()} is missing: the project is not set up (init-dev-docs)")
    missing = [name for name in args.files if not (root / name).exists()]
    if missing:
        sys.exit("not in the project: " + ", ".join(missing))
    listed = [entry for entry in settings.get("not_a_source") or [] if entry.get("path") not in args.files]
    listed += [{"path": name.rstrip("/"), "reason": args.reason} for name in args.files]
    settings["not_a_source"] = sorted(listed, key=lambda entry: entry["path"])
    write_json(root / SETTINGS, settings)
    print(f"listed {len(args.files)} path(s) under not_a_source in {SETTINGS.as_posix()}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    survey = load_survey(root)
    counts = Counter(item.get("status", "todo") for item in survey["items"])
    print(f"survey of {survey.get('taken_on')}: " + ", ".join(f"{state} {counts.get(state, 0)}" for state in MARKS))
    for item in survey["items"]:
        if args.all or item.get("status", "todo") in ("todo", "asked"):
            print(f"{MARKS.get(item.get('status'), '[ ]')} {item['id']}  {item.get('kind', ''):9} "
                  f"{item['path']}{'' if item.get('single') else '/'}  ({item.get('files')} files)"
                  + (f"  {item['note']}" if item.get("note") else ""))
    return 0


def cmd_mark(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    survey = load_survey(root)
    item = next((entry for entry in survey["items"] if entry.get("id") == args.id), None)
    if item is None:
        sys.exit(f"{args.id} is not in the survey")
    for key in ("requirements", "decisions", "reason"):
        item.pop(key, None)
    if args.done:
        known = {path.stem for path in (root / REQUIREMENTS).rglob("REQ-*.json")} if (root / REQUIREMENTS).is_dir() else set()
        missing = [ident for ident in args.done if ident not in known]
        if missing:
            sys.exit(f"not written yet: {', '.join(missing)}. Write the requirements first, then mark")
        loose = loose_files(root, item)
        if loose:
            print(f"{item['id']} is not done: {len(loose)} of its files are named by no requirement and excluded by "
                  "nothing. For each, either name it in a requirement (a source ref, or built.refs), or, if it was "
                  "read and holds nothing to take, list it with: extract.py nothing FILE... --reason TEXT")
            for name in loose[:30]:
                print(f"  {name}")
            if len(loose) > 30:
                print(f"  ... and {len(loose) - 30} more")
            return 1
        item["status"], item["requirements"] = "done", args.done
    elif args.excluded:
        if not args.reason:
            sys.exit("--excluded needs --reason: why nothing in it belongs in the documents")
        item["status"], item["reason"] = "excluded", args.reason
        settings = read_json(root / SETTINGS)
        if not isinstance(settings, dict):
            sys.exit(f"{SETTINGS.as_posix()} is missing: the project is not set up (init-dev-docs)")
        listed = [entry for entry in settings.get("not_a_source") or [] if entry.get("path") != item["path"]]
        listed.append({"path": item["path"], "reason": args.reason})
        settings["not_a_source"] = sorted(listed, key=lambda entry: entry["path"])
        write_json(root / SETTINGS, settings)
        print(f"listed {item['path']} under not_a_source in {SETTINGS.as_posix()}")
    elif args.asked:
        item["status"], item["decisions"] = "asked", args.asked
    elif args.todo:
        item["status"] = "todo"
        settings = read_json(root / SETTINGS)
        if isinstance(settings, dict) and any(entry.get("path") == item["path"] for entry in settings.get("not_a_source") or []):
            settings["not_a_source"] = [entry for entry in settings["not_a_source"] if entry.get("path") != item["path"]]
            write_json(root / SETTINGS, settings)
    else:
        sys.exit("say what happened to it: --done REQ-..., --excluded --reason TEXT, --asked DEC-..., or --todo")
    save_survey(root, survey)
    gone = drop_candidates(root, item) if item["status"] in ("done", "excluded") else ""     # only after the survey is saved
    print(f"{item['id']} {item['path']}: {item['status']}{gone}")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    """After a survey was made afresh (another machine, or it was deleted): mark what is already dealt with."""
    root = Path(args.root).resolve()
    survey = load_survey(root)
    refs = requirement_refs(root)
    excluded = excluded_paths(root)
    changed = 0
    for item in survey["items"]:
        if item.get("status", "todo") != "todo":
            continue
        hit = next((entry for entry in excluded if under(item["path"], entry["path"])), None)
        if hit:
            item["status"], item["reason"] = "excluded", hit.get("reason", "")
            changed += 1
            continue
        ids = sorted({ident for ref, found in refs.items() if under(ref, item["path"]) for ident in found})
        if ids:
            item["status"], item["requirements"] = "done", ids
            item["note"] = (item.get("note", "") + " (restored: requirements name files here; it may not be complete)").strip()
            changed += 1
    save_survey(root, survey)
    print(f"marked {changed} item(s) from the requirements and from not_a_source")
    return 0


def cmd_uncovered(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    refs = list(requirement_refs(root))
    excluded = [entry["path"] for entry in excluded_paths(root)]
    loose = [name for name in files_of(root)
             if not any(under(name, ref) or under(ref, name) for ref in refs)
             and not any(under(name, path) for path in excluded)]
    folders = Counter(str(Path(name).parent.as_posix()) for name in loose)
    print(f"{len(loose)} file(s) are named by no requirement and excluded by nothing")
    for folder, count in sorted(folders.items()):
        print(f"  {folder}/  {count}")
    return 0


def cmd_finish(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    survey = load_survey(root)
    left = [item for item in survey["items"] if item.get("status", "todo") in ("todo", "asked")]
    if left:
        print(f"not done: {len(left)} item(s) are still to be looked at or wait for an answer")
        for item in left:
            print(f"  {MARKS[item.get('status', 'todo')]} {item['id']} {item['path']}")
        return 1
    if not args.delete:
        print("everything in the survey is dealt with. Ask the user, then run: extract.py finish --delete")
        return 0
    shutil.rmtree(root / SURVEY)
    print(f"deleted {SURVEY.as_posix()}/")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run in (("list", cmd_list), ("sync", cmd_sync), ("uncovered", cmd_uncovered), ("finish", cmd_finish)):
        sub = commands.add_parser(name)
        sub.add_argument("--root", default=".")
        sub.set_defaults(run=run)
        if name == "list":
            sub.add_argument("--all", action="store_true", help="also show what is dealt with")
        if name == "finish":
            sub.add_argument("--delete", action="store_true", help="delete the survey; only after the user agreed")
    files = commands.add_parser("files")
    files.add_argument("id")
    files.add_argument("--root", default=".")
    files.set_defaults(run=cmd_files)
    nothing = commands.add_parser("nothing")
    nothing.add_argument("files", nargs="+")
    nothing.add_argument("--root", default=".")
    nothing.add_argument("--reason", required=True)
    nothing.set_defaults(run=cmd_nothing)
    mark = commands.add_parser("mark")
    mark.add_argument("id")
    mark.add_argument("--root", default=".")
    mark.add_argument("--done", nargs="+", metavar="REQ")
    mark.add_argument("--excluded", action="store_true")
    mark.add_argument("--reason")
    mark.add_argument("--asked", nargs="+", metavar="DEC")
    mark.add_argument("--todo", action="store_true")
    mark.set_defaults(run=cmd_mark)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
