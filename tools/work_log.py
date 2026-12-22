#!/usr/bin/env python3
"""The work log is kept only when the person chose it, only out of sight of version control, and only as long as they said.

Not chosen: nothing is written, and the session start says to ask once. Chosen: every turn of a session is appended to
the file of the day, a repeated turn once, and git is told to ignore the folder. A repository that shows the folder
all the same gets nothing written. Days older than the days chosen are removed, and the oldest days past the room
chosen; the choice and the file of today stay. Turned off: nothing
more is written, and what is there is left to the person.

    python3 tools/work_log.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKLOG = ROOT / "skills" / "find-dev-docs" / "scripts" / "worklog.py"
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"


def run(script: Path, root: Path, *args: str, event: dict | None = None) -> str:
    done = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, text=True, check=False, cwd=root,
                          input=json.dumps({**event, "cwd": str(root)}) if event is not None else None)
    return done.stdout + done.stderr


def turn(root: Path, name: str, text: str, session: str = "s-one") -> None:
    key = "prompt" if name == "UserPromptSubmit" else "last_assistant_message"
    run(WORKLOG, root, "hook", event={"hook_event_name": name, key: text, "session_id": session})


def main() -> int:
    problems = []
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root / "docs").mkdir()
        (root / "docs" / "devdocs.json").write_text('{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Kim"}}', encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(root)], check=False)
        log = root / ".ai" / "work-log"
        turn(root, "UserPromptSubmit", "said before anything was chosen")
        if log.exists():
            problems.append("a turn was written although the person was never asked whether a work log is kept")
        start = run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"})
        if "Work log: not chosen yet" not in start:
            problems.append("the session start does not say that the person was not asked about the work log yet")
        said = run(WORKLOG, root, "set", "--keep", "yes", "--days", "7")
        ignored = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".ai/work-log/2026-01-01.md"], check=False).returncode == 0
        if not ignored or "ignored by version control" not in said:
            problems.append("choosing to keep a log does not make git ignore its folder")
        turn(root, "UserPromptSubmit", "Cancel an order only before it ships.\n# not a heading")
        turn(root, "Stop", "Written as decided: REQ-ORD-002.")
        turn(root, "Stop", "Written as decided: REQ-ORD-002.")
        today = log / f"{date.today().isoformat()}.md"
        text = today.read_text(encoding="utf-8") if today.is_file() else ""
        if text.count("Cancel an order only before it ships.") != 1 or text.count("Written as decided") != 1 or "> # not a heading" not in text:
            problems.append("the turns of a session are not in the file of the day once each, word for word and quoted")
        if "refund" in run(WORKLOG, root, "show", "--grep", "ships") or "Cancel an order" not in run(WORKLOG, root, "show", "--grep", "ships"):
            problems.append("show --grep does not give the turn that holds the word")
        start = run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"})
        if "## Work log" not in start or "not chosen yet" in start or "not a record of the project" not in start:
            problems.append("the session start does not tell where the work log is and what it is not")
        old = log / f"{(date.today() - timedelta(days=30)).isoformat()}.md"
        kept = log / f"{(date.today() - timedelta(days=3)).isoformat()}.md"
        for path in (old, kept):
            path.write_text("# a day\n", encoding="utf-8")
        run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"})
        if old.exists() or not kept.exists() or not (log / "settings.json").is_file():
            problems.append("a session start does not remove the days older than the days chosen, or removes more than those")
        # Room: a log without a limit of its own has the usual one; past the limit the oldest days go, and today stays.
        if "up to 50 MB" not in run(WORKLOG, root, "status"):
            problems.append("a log whose person named no limit does not have the usual one")
        run(WORKLOG, root, "set", "--keep", "yes", "--days", "7", "--mb", "1")
        days = [log / f"{(date.today() - timedelta(days=back)).isoformat()}.md" for back in (5, 4, 3)]
        for path in days:
            path.write_text("x" * 600_000, encoding="utf-8")
        today.write_text(today.read_text(encoding="utf-8") + "y" * 1_500_000, encoding="utf-8")
        run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"})
        if any(path.exists() for path in days) or not today.is_file():
            problems.append("past its limit the log does not lose its oldest days, or loses the file of today")
        run(WORKLOG, root, "set", "--keep", "yes", "--days", "7", "--mb", "0")
        days[0].write_text("x" * 600_000, encoding="utf-8")
        run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"})
        if not days[0].exists():
            problems.append("a day was removed for its size although the person set no limit")
        run(WORKLOG, root, "set", "--keep", "yes", "--days", "7")
        if "no limit" not in run(WORKLOG, root, "status"):
            problems.append("choosing the days again changes the limit the person had set")
        today.write_text(text, encoding="utf-8")
        (root / ".gitignore").write_text((root / ".gitignore").read_text(encoding="utf-8") + "!/.ai/work-log/\n", encoding="utf-8")
        (log / ".state.json").unlink()
        turn(root, "UserPromptSubmit", "said while git could see the folder")
        if "said while git could see the folder" in today.read_text(encoding="utf-8"):
            problems.append("a turn was written although version control does not ignore the folder")
        (root / ".gitignore").write_text((root / ".gitignore").read_text(encoding="utf-8").replace("!/.ai/work-log/\n", ""), encoding="utf-8")
        run(WORKLOG, root, "set", "--keep", "no")
        turn(root, "UserPromptSubmit", "said after it was turned off")
        if "said after it was turned off" in today.read_text(encoding="utf-8") or not today.is_file():
            problems.append("turning the log off does not stop it, or removes what was written without the person's word")
        if run(DEVDOCS, root, "hook", event={"hook_event_name": "SessionStart"}).count("Work log"):
            problems.append("a session is told about a work log the person chose not to keep")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "the work log is kept when chosen, out of sight of version control, for the days chosen")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
