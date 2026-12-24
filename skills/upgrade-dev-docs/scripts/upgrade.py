#!/usr/bin/env python3
"""After the skills were updated: go through what each new version asks of a project that already has documents.

    upgrade.py look [--root DIR]          what changed since the documents were last brought up to date, as a list of work
    upgrade.py done U-03 --note TEXT      this piece of work is finished; what was done
    upgrade.py skip U-03 --reason TEXT    it does not apply here, or the user decided against it; why, and on whose word
    upgrade.py apply [--root DIR]         when nothing is open: render every document again and record the version

'look' checks every document with the installed version and reads references/upgrade-notes.md for the versions in
between. Each note and each document that no longer passes becomes one piece of work (U-01, U-02, ...), kept in
.ai/tmp/upgrade/work.json, which is never committed. A remark of a check that was left as it is at the last upgrade
is not brought up again: 'apply' records what was left, and 'look' lists only what is new since then. Nothing in the documents is changed by 'look', 'done' or 'skip':
the work itself is done with the skill that owns each document. 'apply' renders and records, and commits nothing.

Python 3.9 or later, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import os
import sys
from datetime import date
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3]
NOTES = Path(__file__).resolve().parents[1] / "references" / "upgrade-notes.md"
SETTINGS = Path("docs") / "devdocs.json"
WORK = Path(".ai") / "tmp" / "upgrade" / "work.json"
# The documents a folder holds and the skill whose renderer writes them. Test specifications keep no source of
# their own beside the page, and a meeting brief is made for one day: neither is rendered again from here.
RENDERED = (("write-requirements-spec-html", "docs/requirements"), ("track-decisions", "docs/decisions"),
            ("write-business-process-html", "docs/processes"), ("write-project-plan-html", "docs/plan"),
            ("define-working-rules", "docs/rules"), ("define-coding-rules", "docs/rules/coding"),
            ("write-system-architecture-html", "docs/design/architecture"), ("write-database-design-html", "docs/design/database"),
            ("write-api-design-html", "docs/design/api"), ("write-code-definitions-html", "docs/design/codes"),
            ("write-module-design-html", "docs/design/modules"),
            ("write-environment-design-html", "docs/design/environment"), ("write-operation-scenario-html", "docs/design/operation"),
            ("define-ui-design", "docs/design/ui"), ("write-screen-design-html", "docs/design/screens"))


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parts(version: str) -> tuple:
    return tuple(int(part) for part in re.findall(r"\d+", version)[:3])


def installed() -> str:
    for name in (".claude-plugin", ".codex-plugin", ".antigravity-plugin"):
        data = read_json(PLUGIN / name / "plugin.json")
        if isinstance(data, dict) and isinstance(data.get("version"), str):
            return data["version"]
    return ""


def notes_between(old: str, new: str) -> list[tuple[str, str, str]]:
    """(version, title, text) of every note for the versions after 'old' up to 'new', oldest version first."""
    try:
        text = NOTES.read_text(encoding="utf-8")
    except OSError:
        return []
    found = []
    for section in re.finditer(r"(?ms)^## (\d+\.\d+\.\d+)[ \t]*\n(.*?)(?=^## |\Z)", text):
        version = section.group(1)
        if (old and parts(version) <= parts(old)) or (new and parts(version) > parts(new)):
            continue
        for note in re.finditer(r"(?ms)^- \*\*(.+?)\*\*(.*?)(?=^- \*\*|\Z)", section.group(2)):
            body = re.sub(r"\n  ", "\n", note.group(2)).strip()
            gone = re.match(r"\(replaced in (\d+\.\d+\.\d+)\)", body)
            if gone and new and parts(gone.group(1)) <= parts(new):
                continue                              # a later version asks something else instead: its own note says what
            found.append((version, note.group(1).strip().rstrip("."), body))
    return sorted(found, key=lambda row: parts(row[0]))


def checked(root: Path, write: bool) -> list[dict]:
    """Every document the project has, checked (or rendered) with the installed version: folder, skill, passed, remarks."""
    out = []
    for skill, folder in RENDERED:
        if not (root / folder / "source").is_dir():
            continue
        script = next(iter(sorted((PLUGIN / "skills" / skill / "scripts").glob("render_*.py"))), None)
        if script is None:
            continue
        done = subprocess.run([sys.executable, "-B", str(script), str(root / folder)] + ([] if write else ["--check"]),
                              cwd=root, capture_output=True, text=True, check=False,
                              env=dict(os.environ, DEVDOCS_NO_INDEX="1"))     # the index is written once, after all of them
        remarks = [line for line in (done.stdout + done.stderr).splitlines() if line.startswith(("ERROR", "WARNING"))]
        out.append({"folder": folder, "skill": skill, "passed": done.returncode == 0, "remarks": remarks})
    return out


AGENT_FILES = "agent files"
RULE_BLOCKS = (("working rules", "<!-- working-rules:start"), ("coding rules", "<!-- coding-rules:start"))


def one_agent_only(root: Path) -> list[str]:
    """Rules that are in a file one agent reads, in a project without AGENTS.md: an agent that reads AGENTS.md does not get them.

    Whether another agent works here is not something a file shows, so it is asked once at an upgrade and the answer is kept."""
    if (root / "AGENTS.md").is_file():
        return []
    out = []
    for pattern in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "GEMINI.md", ".claude/rules/*.md"):
        for path in sorted(root.glob(pattern)):
            text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            out += [f"the {what} are in {path.relative_to(root).as_posix()} and the project has no AGENTS.md" for what, mark in RULE_BLOCKS if mark in text]
    return out


def project(root: Path) -> dict:
    settings = read_json(root / SETTINGS)
    if not isinstance(settings, dict) or not settings.get("initialized"):
        sys.exit("this project is not set up for the working documents: there is nothing to bring up to date (init-dev-docs)")
    return settings


def show(work: dict) -> None:
    for item in work["items"]:
        state = {"open": "OPEN", "done": "done", "skipped": "skipped"}[item["state"]]
        print(f"\n{item['id']}  [{state}]  {item['title']}" + (f"  (since {item['version']})" if item.get("version") else ""))
        if item["state"] == "open":
            print("\n".join(f"      {line}" for line in item["text"].splitlines()))
        else:
            print(f"      {item.get('note', '')}")


def cmd_look(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    settings = project(root)
    now, was = installed(), str((settings.get("skills") or {}).get("version") or "")
    print(f"documents last brought up to: {was or 'not recorded (set up before 0.4.0)'}")
    print(f"skills installed: {now or 'unknown'}")
    old = read_json(root / WORK)
    # What was settled stays settled when the list is made again, also after a still newer version was installed
    # in the middle of the work: a note is the same note, whichever version is the target.
    kept = {(item.get("version", ""), item["title"]): item for item in (old or {}).get("items", []) if isinstance(old, dict)}
    items = []
    for version, title, text in notes_between(was, now):
        items.append({"version": version, "title": title, "text": text})
    skills = settings.get("skills") if isinstance(settings.get("skills"), dict) else {}
    left = skills.get("left") if isinstance(skills.get("left"), dict) else None
    history = [entry for entry in skills.get("history") or [] if isinstance(entry, dict)]
    quiet = []
    for row in checked(root, write=False):
        if not row["passed"] or row["remarks"]:
            remarks, before, carried = row["remarks"], "", ""
            if row["passed"] and left is not None:
                # What the user left as it is at the last upgrade is settled. Only a remark that was not there then is asked about.
                known = set(left.get(row["folder"]) or [])
                remarks = [remark for remark in row["remarks"] if remark not in known]
                if not remarks:
                    quiet.append((row["folder"], len(row["remarks"])))
                    continue
                if len(remarks) < len(row["remarks"]):
                    before = (f"These are new since the last upgrade. {len(row['remarks']) - len(remarks)} other remark(s) of this document were left as they "
                              "are then, on the user's word, and are not asked about again.\n")
            elif row["passed"]:
                # A project brought up to date before the remarks were recorded: what was decided is in the history, in words.
                earlier = next(((entry, piece) for entry in reversed(history) for piece in entry.get("work") or []
                                if isinstance(piece, dict) and str(piece.get("title", "")).startswith(row["folder"] + ":") and piece.get("state") in ("skipped", "done")), None)
                if earlier:
                    # The user was asked about this document then and said to leave it. The answer holds; from this upgrade on the remarks are recorded.
                    carried = (f"left as it is, as settled at the upgrade to {earlier[0].get('to', 'an earlier version')}, with what was noted then: "
                               f"{earlier[1].get('note', '')} ({len(remarks)} remark(s); not asked about again)")
            lines = remarks[:15] + ([f"... {len(remarks) - 15} more: run the renderer of {row['skill']} with --check"] if len(remarks) > 15 else [])
            items.append({"version": "", "title": f"{row['folder']}: " + ("does not pass the checks of this version" if not row["passed"]
                                                                          else "passes, with remarks to look at"),
                          "text": before + "\n".join(lines) + f"\nMend it with the {row['skill']} skill; a warning that is as the user wants it can be skipped with the reason.",
                          "blocks": not row["passed"], "carried": carried})
    alone = [remark for remark in one_agent_only(root) if remark not in set((left or {}).get(AGENT_FILES) or [])]
    if alone:
        items.append({"version": "", "title": f"{AGENT_FILES}: the rules are in a file that one agent reads",
                      "text": "\n".join(alone) + "\nCodex and other agents read AGENTS.md and do not get these rules. Ask the user once: is this project also worked on "
                              "with another agent than the one that reads this file?\n"
                              "Yes: show the user each change first, then write the block into AGENTS.md (`agents --write AGENTS.md` of the rules skill), take the "
                              "block out of the other file and add a line `@AGENTS.md` there. Then this is done.\n"
                              "No: skip it with that answer. It is recorded and not asked again."})
    for number, item in enumerate(items, 1):
        earlier = kept.get((item["version"], item["title"]))
        item.update({"id": f"U-{number:02d}", "state": "open"})
        if earlier and earlier.get("state") in ("done", "skipped") and not item.get("blocks"):
            item.update({"state": earlier["state"], "note": earlier.get("note", ""), "on": earlier.get("on", "")})
        elif item.get("carried") and not item.get("blocks"):
            item.update({"state": "skipped", "note": item["carried"], "on": date.today().isoformat()})
    work = {"from": was, "to": now, "looked_on": date.today().isoformat(), "items": items}
    write_json(root / WORK, work)
    for folder, count in quiet:
        print(f"{folder}: {count} remark(s) were left as they are at the last upgrade, on the user's word. Not asked about again.")
    if not items:
        print("\nNothing in the notes or the checks asks anything of this project. 'upgrade.py apply' renders the documents again "
              "with this version and records it.")
        return 0
    show(work)
    left = sum(1 for item in items if item["state"] == "open")
    print(f"\n{len(items)} piece(s) of work, {left} open. Nothing in the documents was changed. The list is kept in {WORK.as_posix()}, "
          "which is not committed.")
    return 0


def settle(args: argparse.Namespace, state: str, text: str) -> int:
    root = Path(args.root).resolve()
    work = read_json(root / WORK)
    item = next((entry for entry in (work or {}).get("items", []) if entry.get("id") == args.id), None) if isinstance(work, dict) else None
    if item is None:
        sys.exit(f"no such piece of work: {args.id}. 'upgrade.py look' lists them")
    if state == "skipped" and item.get("blocks"):
        sys.exit(f"{args.id} cannot be skipped: the document does not pass, so it cannot be rendered with this version. Mend it")
    if state == "done":                               # what was changed has to be on the page the user reads
        stale = []
        for _, folder in RENDERED:
            source, pages = root / folder / "source", sorted((root / folder).glob("*.html"))
            if source.is_dir() and pages:
                newest = max((path.stat().st_mtime for path in source.rglob("*") if path.is_file()), default=0)
                if newest > max(page.stat().st_mtime for page in pages) + 1:
                    stale.append(folder)
        if stale:
            sys.exit(f"not marked done: the source of {', '.join(stale)} was changed after its page was rendered. Render it with the "
                     "skill that owns it, look at the remarks, tell the user where to look, then mark the piece done")
    item.update({"state": state, "note": text, "on": date.today().isoformat()})
    write_json(root / WORK, work)
    left = [entry["id"] for entry in work["items"] if entry["state"] == "open"]
    print(f"{item['id']} {item['title']}: {state}. " + (f"Still open: {', '.join(left)}" if left else "Nothing is open: 'upgrade.py apply'"))
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    settings = project(root)
    now = installed()
    work = read_json(root / WORK)
    if not isinstance(work, dict) or work.get("to") != now:
        sys.exit("run 'upgrade.py look' first: there is no list of work for the installed version")
    left = [item["id"] for item in work["items"] if item["state"] == "open"]
    if left:
        sys.exit(f"not applied: {', '.join(left)} still open. Each is done, or skipped with the reason and on whose word")
    rows = checked(root, write=True)
    for row in rows:
        print(f"{row['folder']}: " + ("rendered again" if row["passed"] else "DOES NOT PASS, left as it was"))
    if any(not row["passed"] for row in rows):
        sys.exit("the version is not recorded: mend what does not pass, then 'upgrade.py look' and 'apply' again")
    settings["skills"] = {"version": now, "on": date.today().isoformat(),
                          # What a check still remarks on after all the work is what the user left as it is: a later upgrade does not ask again.
                          "left": {**{row["folder"]: row["remarks"] for row in rows if row["remarks"]},
                                   **({AGENT_FILES: one_agent_only(root)} if one_agent_only(root) else {})},
                          "history": ((settings.get("skills") or {}).get("history") or []) + [{
                              "from": work.get("from", ""), "to": now, "on": date.today().isoformat(),
                              "work": [{"title": item["title"], "state": item["state"], "note": item.get("note", "")} for item in work["items"]]}]}
    write_json(root / SETTINGS, settings)
    index = PLUGIN / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
    if index.is_file():
        subprocess.run([sys.executable, "-B", str(index), "index", "--root", str(root)], capture_output=True, text=True, check=False)
    (root / WORK).unlink()
    # A page right under the folder of a kind is the list or the overview of its specifications, not one of them.
    tests = (sum(1 for page in (root / "docs" / "test").rglob("*.html") if len(page.relative_to(root / "docs" / "test").parts) > 2)
             if (root / "docs" / "test").is_dir() else 0)
    if tests:
        print(f"{tests} test specification page(s) were not rendered again: each takes the new form when it is next edited")
    print(f"recorded in {SETTINGS.as_posix()}: the documents are at {now}, with what was done and what was skipped. Nothing was "
          "committed: the user reviews the changes and commits them.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    look = commands.add_parser("look", help="what the new version asks of this project, as a list of work")
    look.add_argument("--root", default=".")
    look.set_defaults(run=cmd_look)
    done = commands.add_parser("done", help="a piece of work is finished")
    done.add_argument("id", metavar="U-01")
    done.add_argument("--note", required=True, help="what was done")
    done.add_argument("--root", default=".")
    done.set_defaults(run=lambda args: settle(args, "done", args.note))
    skip = commands.add_parser("skip", help="a piece of work does not apply or the user decided against it")
    skip.add_argument("id", metavar="U-01")
    skip.add_argument("--reason", required=True, help="why, and on whose word")
    skip.add_argument("--root", default=".")
    skip.set_defaults(run=lambda args: settle(args, "skipped", args.reason))
    apply = commands.add_parser("apply", help="render every document again and record the version")
    apply.add_argument("--root", default=".")
    apply.set_defaults(run=cmd_apply)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
