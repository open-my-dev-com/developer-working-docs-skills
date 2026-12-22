#!/usr/bin/env python3
"""Keep a work log: what was said in the sessions of a project, so that a later session can look it up.

A session can end without warning, and the next one knows nothing of what was said. When the person working here
chose to keep a work log, a hook of the coding tool appends every turn, word for word, to one file a day under
.ai/work-log/. Nobody opens or closes it. Python 3 standard library only.

    worklog.py set --keep yes|no [--days N] [--mb N]         choose whether a log is kept, for how many days (0: for good)
                                                             and how much room it may take (0: no limit)
    worklog.py status [--root DIR]                           what was chosen, what is kept, whether it is private
    worklog.py show [--grep WORD] [--day DATE] [--last N]    the turns of a day, or the turns that hold a word
    worklog.py prune [--root DIR]                            remove the days older than the days chosen, and the oldest days past the room chosen
    worklog.py hook                                          (run by the tool; reads the hook event from stdin)

The log is private to the person who works here: it holds everything that was typed. It is an aid to memory and
nothing else. No document names it as its source, and nothing is copied from it into a file that is committed. It
is written only while version control ignores its folder; `set --keep yes` adds the rule to .gitignore when a git
repository lacks it. The choice is kept beside the log, so each person on a project chooses for themselves.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

LOG = Path(".ai") / "work-log"
CHOICE = LOG / "settings.json"
STATE = LOG / ".state.json"
IGNORE_NOTE = "# The work log of each person (what was said in the sessions of this project): never committed"
USER_EVENTS = {"UserPromptSubmit", "BeforeAgent"}
ASSISTANT_EVENTS = {"Stop", "AfterAgent"}
JSON_REPLY_EVENTS = {"BeforeAgent", "AfterAgent"}
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
DEFAULT_DAYS = 14
DEFAULT_MB = 50                  # the room the whole log may take when the person named none


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_root(starts: list) -> Path | None:
    """The nearest folder, from each start upwards, that is set up for the working documents."""
    for start in starts:
        if not start:
            continue
        here = Path(start).resolve()
        for folder in (here, *here.parents):
            if read_json(folder / "docs" / "devdocs.json").get("initialized"):
                return folder
    return None


def choice(root: Path) -> dict:
    """What the person chose: {"keep": True or False, "days": N}. Empty when they were never asked."""
    return read_json(root / CHOICE)


def git(root: Path, *args: str):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None


def svn_ignores(root: Path, path: Path) -> tuple[Path | None, bool]:
    """In a Subversion working copy: its top, and whether Subversion ignores `path`. (None, False) outside a working copy."""
    def svn(*args: str):
        try:
            return subprocess.run(["svn", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, check=False)
        except (OSError, subprocess.SubprocessError):
            return None

    found = svn("info", "--show-item", "wc-root")
    if found is None or found.returncode != 0 or not found.stdout.strip():
        marked = next((up for up in [root, *root.parents] if (up / ".svn").is_dir()), None)
        return marked, False
    top = Path(found.stdout.strip()).resolve()
    here, child = (root / path).resolve(), None
    while here == top or top in here.parents:
        if here.exists():
            state = svn("status", "--no-ignore", "--depth", "empty", str(here))
            first = state.stdout[:1] if state is not None and state.stdout else ""
            if first == "I":
                return top, True
            if first == "?":
                return top, False
            if state is not None and "W155010" not in (state.stderr or ""):
                if child is None:
                    return top, False
                patterns = svn("propget", "svn:ignore", str(here))
                return top, any(fnmatch.fnmatch(child, pattern) for pattern in (patterns.stdout.split() if patterns is not None and patterns.returncode == 0 else []))
        child, here = here.name, here.parent
    return top, False


def privacy(root: Path, fix: bool) -> tuple[str, list[str]]:
    """Whether version control keeps its hands off the log: "no_vcs", "ignored", "added" or "exposed", and what to tell the user.

    With fix, a git repository that does not ignore the folder gets the rule in its .gitignore. A Subversion working
    copy is not changed from here: the setup (init-dev-docs) sets the property.
    """
    probe = LOG / "2000-01-01.md"
    top = git(root, "rev-parse", "--show-toplevel")
    in_git = top is not None and top.returncode == 0 and bool(top.stdout.strip())
    copy, kept_out = svn_ignores(root, probe)
    if copy is not None and (not in_git or len(copy.parts) >= len(Path(top.stdout.strip()).resolve().parts)):
        if kept_out:
            return "ignored", []
        return "exposed", [f"Subversion does not ignore {LOG.as_posix()}/, so the log could be committed. Run the setup of init-dev-docs, which sets "
                           f"svn:ignore, or add the pattern by hand: svn propedit svn:ignore {LOG.parent.as_posix()}"]
    if not in_git:
        return "no_vcs", []
    ignored = lambda: (git(root, "check-ignore", "-q", probe.as_posix()) or top).returncode == 0
    state, notes = "ignored", []
    if not ignored():
        state = "exposed"
        if fix:
            base = Path(top.stdout.strip())
            rule = "/" + (root / LOG).resolve().relative_to(base.resolve()).as_posix() + "/"
            path = base / ".gitignore"
            old = path.read_text(encoding="utf-8") if path.is_file() else ""
            path.write_text(old + ("" if not old or old.endswith("\n") else "\n") + f"\n{IGNORE_NOTE}\n{rule}\n", encoding="utf-8")
            if ignored():
                state = "added"
                notes.append(f"added '{rule}' to {path.name}: commit that file so that the rule holds for everyone")
        if state == "exposed":
            notes.append(f"git does not ignore {LOG.as_posix()}/. Add it to .gitignore; a rule that re-includes it (a line starting with '!') has to go")
    tracked = git(root, "ls-files", "--", LOG.as_posix())
    files = [line for line in (tracked.stdout.splitlines() if tracked and tracked.returncode == 0 else []) if line]
    if files:
        notes.append(f"{len(files)} file(s) of the log are tracked by git and stay in its history: " + ", ".join(files[:5])
                     + ". Tell the user; 'git rm --cached <file>' stops tracking them from the next commit on")
    return state, notes


def private_today(root: Path, state: dict) -> bool:
    """Whether the log may be written: version control was seen to ignore it. Asked once a day, not at every turn."""
    today = date.today().isoformat()
    if state.get("private_on") == today:
        return True
    if privacy(root, fix=False)[0] == "exposed":
        return False
    state["private_on"] = today
    return True


def quote(text: str) -> str:
    """A message as a Markdown blockquote, so that its own headings cannot break the file."""
    return "\n".join(f"> {line}" if line else ">" for line in text.strip("\n").split("\n"))


def append(root: Path, role: str, text: str, session: str = "", now: datetime | None = None) -> bool:
    """Add one message to the file of the day. Returns False when nothing was written."""
    state = read_json(root / STATE)
    if not private_today(root, state):
        return False
    digest = hashlib.sha256(f"{role}\n{text}".encode("utf-8")).hexdigest()
    if state.get("last") == digest:              # a tool can send the same turn twice
        return False
    now = now or datetime.now()
    path = root / LOG / f"{now:%Y-%m-%d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        if handle.tell() == 0:
            handle.write(f"# {now:%Y-%m-%d}\n\nWork log: what was said in the sessions of this project on this day, word for word. Private, not committed, "
                         "and not a source for any document.\n")
            state.pop("session", None)
        if session and state.get("session") != session:
            handle.write(f"\n## {now:%H:%M} session {session[:8]}\n")
            state["session"] = session
        handle.write(f"\n### {now:%H:%M} {'User' if role == 'user' else 'Assistant'}\n\n{quote(text)}\n")
    state["last"] = digest
    write_json(root / STATE, state)
    return True


def limit_of(chosen: dict) -> int:
    """The megabytes the whole log may take: what the person chose, the usual limit when they named none, 0 for no limit."""
    size = chosen.get("mb")
    return size if isinstance(size, int) and size >= 0 else DEFAULT_MB


def day_files(root: Path) -> list[Path]:
    return sorted(path for path in (root / LOG).iterdir() if DAY.match(path.name)) if (root / LOG).is_dir() else []


def prune(root: Path) -> list[str]:
    """Remove the days older than the person chose to keep, and then, while the log takes more room than its limit, the
    oldest day that is left. The file of today is never removed, however large it is."""
    chosen = choice(root)
    if not chosen.get("keep"):
        return []
    days, gone = chosen.get("days"), []
    if isinstance(days, int) and days > 0:
        oldest = (date.today() - timedelta(days=days)).isoformat()
        for path in day_files(root):
            if path.stem < oldest:
                path.unlink()
                gone.append(path.name)
    limit = limit_of(chosen) * 1024 * 1024
    if limit:
        left = day_files(root)
        total = sum(path.stat().st_size for path in left)
        for path in left:
            if total <= limit or path.stem >= date.today().isoformat():
                break
            total -= path.stat().st_size
            path.unlink()
            gone.append(path.name)
    return gone


def told(root: Path) -> str:
    """What a session is told about the log when it starts. Empty when the person chose to keep none."""
    chosen = choice(root)
    here = Path(__file__).resolve()
    if "keep" not in chosen:
        return ("## Work log: not chosen yet\n\n"
                "The person working here has not said whether a work log is kept. A work log is every turn of the sessions in this "
                f"project, word for word, in one file a day under {LOG.as_posix()}/, so that a later session can look up what was said "
                "when a session ended without warning. It stays on this computer and is never committed. Ask them once, in your first "
                "reply, and go on with what they asked for; give two named answers: keep it (and for how many days; " f"{DEFAULT_DAYS} is usual, 0 keeps it for good; it takes up to {DEFAULT_MB} MB unless they name another limit) or keep none. "
                f"Then record the answer: python3 \"{here}\" set --keep yes --days {DEFAULT_DAYS}   or   set --keep no. "
                "Do not ask again once it is recorded.")
    if not chosen.get("keep"):
        return ""
    days = chosen.get("days")
    span = (f"the last {days} days" if isinstance(days, int) and days > 0 else "every day since it was turned on") \
        + (f", up to {limit_of(chosen)} MB" if limit_of(chosen) else "")
    return ("## Work log\n\n"
            f"What was said in the sessions of this project is kept under {LOG.as_posix()}/, one file a day ({span}), word for word. "
            "You do not know what earlier sessions said, and it is not in your context. Look there when the user speaks of something "
            "said before that you do not have, and when a job was cut off and its plan does not tell enough: "
            f"python3 \"{here}\" show --grep <word>, or show --day <YYYY-MM-DD>. Do not read whole days without a reason.\n"
            "- It is an aid to memory, not a record of the project. What was decided lives in the requirements and the decision "
            "register; when you find in the log something the user decided that is in neither, write it there now, with the "
            "conversation of that day as its source, and tell the user.\n"
            "- No document names the log as a source, and nothing is copied from it into a file that is committed. It holds "
            "everything that was typed.")


def run_hook() -> int:
    """Append the turn a hook event carries. Never fails the tool: every error is swallowed."""
    event: dict = {}
    try:
        event = json.loads(sys.stdin.read() or "{}")
        name = event.get("hook_event_name", "")
        root = find_root([os.environ.get("CLAUDE_PROJECT_DIR"), os.environ.get("GEMINI_PROJECT_DIR"), event.get("cwd"), os.getcwd()])
        if root and choice(root).get("keep"):
            if name in USER_EVENTS:
                role, text = "user", event.get("prompt")
            elif name in ASSISTANT_EVENTS:
                role, text = "assistant", event.get("last_assistant_message") or event.get("prompt_response")
            else:
                role, text = "", None
            if role and isinstance(text, str) and text.strip():
                append(root, role, text, str(event.get("session_id") or ""))
    except Exception:  # noqa: BLE001 - a problem with the log must never interrupt the conversation
        pass
    if isinstance(event, dict) and event.get("hook_event_name") in JSON_REPLY_EVENTS:
        print("{}")
    return 0


def root_of(args: argparse.Namespace) -> Path:
    root = find_root([Path(args.root).resolve() if args.root else Path.cwd()])
    if root is None:
        sys.exit("no project set up for the working documents was found from here")
    return root


def cmd_set(args: argparse.Namespace) -> int:
    root = root_of(args)
    keep = args.keep == "yes"
    chosen = {"keep": keep, "on": date.today().isoformat()}
    if keep:
        days = DEFAULT_DAYS if args.days is None else args.days
        if days < 0:
            sys.exit("--days takes 0 (keep for good) or a number of days")
        state, notes = privacy(root, fix=True)
        for note in notes:
            print(f"NOTE: {note}")
        if state == "exposed":
            sys.exit("no log is kept: version control would see it. Nothing was changed.")
        chosen["days"] = days
        chosen["mb"] = limit_of(choice(root)) if args.mb is None else args.mb
        if chosen["mb"] < 0:
            sys.exit("--mb takes 0 (no limit) or a number of megabytes")
        write_json(root / CHOICE, chosen)
        print(f"a work log is kept under {LOG.as_posix()}/, " + (f"for {days} days" if days else "for good")
              + (f", up to {chosen['mb']} MB (the oldest days go first when it is full)" if chosen["mb"] else ", with no limit on its size")
              + (" (no version control here)" if state == "no_vcs" else " (ignored by version control)")
              + ". It starts with the next message.")
    else:
        state, notes = privacy(root, fix=True)       # the choice lies in the same folder, so that folder is kept out of version control too
        for note in notes:
            print(f"NOTE: {note}")
        if state == "exposed":
            sys.exit("the choice could not be recorded: version control would see its file. Nothing was changed.")
        write_json(root / CHOICE, chosen)
        kept = sorted(path.name for path in (root / LOG).iterdir() if DAY.match(path.name)) if (root / LOG).is_dir() else []
        print("no work log is kept from now on." + (f" {len(kept)} day(s) written before are still there ({kept[0]} to {kept[-1]}); "
                                                     "ask the user whether they go too, and remove them only with their word." if kept else ""))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root = root_of(args)
    chosen = choice(root)
    if "keep" not in chosen:
        print("not chosen yet: the person working here was not asked whether a work log is kept")
        return 1
    if not chosen.get("keep"):
        print("no work log is kept")
        return 0
    state, notes = privacy(root, fix=False)
    for note in notes:
        print(f"NOTE: {note}")
    files = day_files(root)
    days = chosen.get("days")
    used = sum(path.stat().st_size for path in files) / (1024 * 1024)
    print(f"a work log is kept, {'for ' + str(days) + ' days' if days else 'for good'}"
          + (f", up to {limit_of(chosen)} MB" if limit_of(chosen) else ", with no limit on its size") + f": {used:.1f} MB in {len(files)} day(s)"
          + (f", {files[0].stem} to {files[-1].stem}" if files else "")
          + f" ({ {'no_vcs': 'no version control here', 'exposed': 'NOT IGNORED BY VERSION CONTROL, so nothing is written'}.get(state, 'ignored by version control') })")
    return 0


def turns(path: Path) -> list[tuple[str, str]]:
    """The turns of a day: (heading, text) in the order they were said."""
    found, heading, lines = [], "", []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("### "):
            if heading:
                found.append((heading, "\n".join(lines).strip()))
            heading, lines = line[4:], []
        elif line.startswith("## "):
            if heading:
                found.append((heading, "\n".join(lines).strip()))
            heading, lines = "", []
        elif heading:
            lines.append(line[2:] if line.startswith("> ") else "" if line == ">" else line)
    if heading:
        found.append((heading, "\n".join(lines).strip()))
    return found


def cmd_show(args: argparse.Namespace) -> int:
    root = root_of(args)
    files = sorted(path for path in (root / LOG).iterdir() if DAY.match(path.name)) if (root / LOG).is_dir() else []
    if args.day:
        files = [path for path in files if path.stem == args.day]
    if not files:
        print("nothing is kept" + (f" for {args.day}" if args.day else ""))
        return 1
    word = (args.grep or "").casefold()
    if not word and not args.day:
        files = files[-1:]                       # without a word or a day: the last day there is
    shown = 0
    for path in files:
        said = turns(path)
        picked = [index for index, (_, text) in enumerate(said) if word in text.casefold()] if word else list(range(len(said)))
        if word:                                 # a turn that holds the word, with the turn before and after it
            picked = sorted({near for index in picked for near in (index - 1, index, index + 1) if 0 <= near < len(said)})
        if args.last and not word:
            picked = picked[-args.last:]
        if picked:
            print(f"# {path.stem}")
        for index in picked:
            heading, text = said[index]
            print(f"\n[{heading}]\n{text if len(text) <= args.width else text[:args.width] + ' ... (' + str(len(text)) + ' characters; read the file for the rest)'}")
            shown += 1
    if not shown:
        print(f"no turn holds '{args.grep}'")
        return 1
    return 0


def cmd_prune(args: argparse.Namespace) -> int:
    gone = prune(root_of(args))
    print(f"removed {len(gone)} day(s): {', '.join(gone)}" if gone else "nothing to remove")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("set", help="choose whether a work log is kept")
    one.add_argument("--keep", choices=("yes", "no"), required=True)
    one.add_argument("--days", type=int, help=f"days to keep (default {DEFAULT_DAYS}; 0 keeps the log for good)")
    one.add_argument("--mb", type=int, help=f"megabytes the whole log may take (default {DEFAULT_MB}; 0 sets no limit). When it is full, the oldest days are removed")
    one.add_argument("--root", default=None)
    one.set_defaults(run=cmd_set)
    one = commands.add_parser("status", help="what was chosen and what is kept")
    one.add_argument("--root", default=None)
    one.set_defaults(run=cmd_status)
    one = commands.add_parser("show", help="the turns of the last day, of one day, or those that hold a word")
    one.add_argument("--grep", metavar="WORD")
    one.add_argument("--day", metavar="YYYY-MM-DD")
    one.add_argument("--last", type=int, default=0, help="only the last N turns")
    one.add_argument("--width", type=int, default=1500, help="characters of a turn that are shown")
    one.add_argument("--root", default=None)
    one.set_defaults(run=cmd_show)
    one = commands.add_parser("prune", help="remove the days older than the days chosen")
    one.add_argument("--root", default=None)
    one.set_defaults(run=cmd_prune)
    commands.add_parser("hook", help="append the turn of a hook event read from stdin").set_defaults(run=None)
    args = parser.parse_args()
    return run_hook() if args.command == "hook" else args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
