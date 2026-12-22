#!/usr/bin/env python3
"""Run the commands a session depends on against a small project, and fail when one of them breaks.

    python3 tools/smoke.py

The session start hook swallows every error on purpose, so a mistake in it shows nowhere. This runs the same code
without that net: the index of the documents, the page to move between them, the hook, the setup and the upgrade.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEVDOCS = ROOT / "skills" / "find-dev-docs" / "scripts" / "devdocs.py"
INIT = ROOT / "skills" / "init-dev-docs" / "scripts" / "init.py"
UPGRADE = ROOT / "skills" / "upgrade-dev-docs" / "scripts" / "upgrade.py"
ANSWERS = ROOT / "skills" / "track-decisions" / "scripts" / "answer_server.py"


def run(root: Path, *command: str, stdin: str = "", ok: tuple[int, ...] = (0,)) -> str:
    done = subprocess.run([sys.executable, "-B", *command], cwd=root, input=stdin, capture_output=True, text=True, check=False)
    if done.returncode not in ok or "Traceback" in done.stderr:
        print(f"FAILED ({done.returncode}): {' '.join(command[:3])}\n{done.stdout[-600:]}\n{done.stderr[-1200:]}")
        raise SystemExit(1)
    return done.stdout


def answers(root: Path) -> bool:
    """The answer server: serves the page with its key, takes an answer to a waiting item, refuses everything else."""
    import urllib.error
    import urllib.request
    shutil.copytree(ROOT / "skills" / "track-decisions" / "assets" / "example", root / "docs" / "decisions")
    server = subprocess.Popen([sys.executable, "-B", str(ANSWERS), "start", "--root", str(root), "--idle", "1"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def ask(path: str, body=None, key: str = "") -> tuple[int, str]:
        request = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                         headers={"X-Devdocs-Key": key, "Content-Type": "application/json"})
        try:
            with opener.open(request, timeout=10) as reply:
                return reply.status, reply.read().decode("utf-8")
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8")
    try:
        found = re.search(r"http://127\.0\.0\.1:\d+", server.stdout.readline())
        if not found:
            print("FAILED: the answer server did not say where it listens")
            return False
        base = found.group(0)
        page = ask("/decisions/decisions.html")[1]
        key = re.search(r'devdocs-answers" content="([^"]+)"', page)
        answer = {"id": "DEC-004", "choice": "Ship what is there, tell the member", "text": "by message"}
        checks = [("a page it serves carries the key", bool(key)),
                  ("no key, no answers", ask("/__answers")[0] == 403),
                  ("a wrong key writes nothing", ask("/__answers", answer, "wrong")[0] == 403),
                  ("nothing outside docs/ is served", ask("/../.git/config")[0] == 404),
                  ("a settled item takes no answer", ask("/__answers", {"id": "DEC-001", "text": "x"}, key.group(1) if key else "")[0] == 409),
                  ("an option the item does not have is refused", ask("/__answers", {"id": "DEC-004", "choice": "no"}, key.group(1) if key else "")[0] == 400),
                  ("an answer to a waiting item is kept", ask("/__answers", answer, key.group(1) if key else "")[0] == 200),
                  ("the agent can list it", "DEC-004" in run(root, str(ANSWERS), "list", "--root", str(root))),
                  ("the session start says answers wait", "wait to be applied" in run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)}))),
                  ("the register itself did not change", '"status": "waiting"' in (root / "docs/decisions/source/waiting/DEC-004.json").read_text(encoding="utf-8")),
                  ("applied answers are removed", "0 answer(s)" in run(root, str(ANSWERS), "clear", "DEC-004", "--root", str(root)))]
        for name, passed in checks:
            if not passed:
                print(f"FAILED: answer server: {name}")
                return False
        return True
    finally:
        server.terminate()
        server.wait(timeout=10)


def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        run(root, str(INIT), "setup", "--lang", "en", "--by", "Kim")
        shutil.copytree(ROOT / "skills" / "write-requirements-spec-html" / "assets" / "example", root / "docs" / "requirements")
        first = run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)}))     # the first session after the setup
        if "additionalContext" not in first:
            print("FAILED: in a project that is set up and has no index yet, the session start hook stays silent")
            return 1
        if "docs/README.md was just written" not in first:
            print("FAILED: the first session does not say that docs/README.md was written")
            return 1
        for name in ("INDEX.md", "index.html", "README.md"):
            if not (root / "docs" / name).is_file():
                print(f"FAILED: docs/{name} was not written")
                return 1
        # A job that stops without warning: the plan is on disk, the next session is told, and git does not take it.
        run(root, str(DEVDOCS), "work", "start", "smoke-job", "--goal", "Two steps", "--step", "one", "--step", "two", "--root", str(root))
        run(root, str(DEVDOCS), "work", "done", "smoke-job", "S01", "--root", str(root))
        told = run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)}))
        if "Plans of jobs are on disk" not in told or "1 of 2 steps done" not in told or not (root / ".ai" / "plans" / "smoke-job.md").is_file():
            print("FAILED: the session start does not tell of an unfinished job")
            return 1
        run(root, str(DEVDOCS), "work", "close", "smoke-job", "--root", str(root), ok=(1,))     # a step is open: refused without a note
        run(root, str(DEVDOCS), "work", "close", "smoke-job", "--note", "smoke", "--root", str(root))
        if "Plans of jobs are on disk" in run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)})):
            print("FAILED: a closed job is still told as unfinished")
            return 1
        # A name that is not Latin letters names a file all the same, and marks made at the same moment are all kept.
        run(root, str(DEVDOCS), "work", "start", "주문 화면", "--goal", "g", *[part for n in range(1, 7) for part in ("--step", f"s{n}")], "--root", str(root))
        if not (root / ".ai" / "plans" / "주문-화면.json").is_file() or (root / ".ai" / "plans" / ".json").exists():
            print("FAILED: a job named in Korean has no file of its own")
            return 1
        marks = [subprocess.Popen([sys.executable, "-B", str(DEVDOCS), "work", "done", "주문 화면", f"S0{n}", "--root", str(root)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for n in range(1, 7)]
        for mark in marks:
            mark.wait()
        if run(root, str(DEVDOCS), "work", "list", "--root", str(root)).count("[x]") != 6:
            print("FAILED: steps marked at the same moment were lost")
            return 1
        run(root, str(DEVDOCS), "work", "close", "주문 화면", "--root", str(root))
        # Working files: what is finished goes, what is not applied stays, and an answer of the user is never removed.
        tmp = root / ".ai" / "tmp"
        for name in ("answers", "scratch", "empty"):
            (tmp / name).mkdir(parents=True, exist_ok=True)
        (tmp / "answers" / "answers.json").write_text('{"DEC-999": {"choice": "A", "text": "", "at": "x"}}', encoding="utf-8")
        (tmp / "scratch" / "fix.py").write_text("x", encoding="utf-8")
        said = run(root, str(DEVDOCS), "tidy", "--root", str(root))
        if "no longer in the register" not in said or "can go  .ai/tmp/empty" not in said:
            print("FAILED: tidy does not say what may go and what an answer waits for")
            return 1
        run(root, str(DEVDOCS), "tidy", "--delete", "--root", str(root))
        run(root, str(DEVDOCS), "tidy", "--delete", "answers", "--root", str(root), ok=(1,))     # refused: not applied
        if (tmp / "empty").exists() or not (tmp / "answers" / "answers.json").is_file() or not (tmp / "scratch" / "fix.py").is_file():
            print("FAILED: tidy removed what is not finished, or left what is")
            return 1
        run(root, str(DEVDOCS), "tidy", "--delete", "scratch", "--root", str(root))
        (tmp / "answers" / "answers.json").unlink()
        if (tmp / "scratch").exists():
            print("FAILED: a folder named to tidy was not removed")
            return 1
        run(root, str(DEVDOCS), "find", "member", "--root", str(root), ok=(0, 1))
        run(root, str(DEVDOCS), "who", "--root", str(root), ok=(0, 1))
        hook = run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)}))
        if "additionalContext" not in hook:
            print("FAILED: the session start hook handed nothing over; it hides its errors, so run its parts by hand")
            return 1
        run(root, str(INIT), "status")
        if "folder" in run(root, str(INIT), "inspect"):
            print("FAILED: after the setup, the inspection lists the skills' own documents as files the project had before")
            return 1
        settings = json.loads((root / "docs" / "devdocs.json").read_text(encoding="utf-8"))
        settings.pop("skills", None)                  # as a project set up by an older version
        (root / "docs" / "devdocs.json").write_text(json.dumps(settings), encoding="utf-8")
        if "skills were updated" not in run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)})):
            print("FAILED: the hook does not say that the skills were updated")
            return 1
        listed = run(root, str(UPGRADE), "look", "--root", str(root))
        for ident in re.findall(r"^(U-\d+)  \[OPEN\]", listed, re.M):
            run(root, str(UPGRADE), "skip", ident, "--reason", "smoke test", "--root", str(root))
        run(root, str(UPGRADE), "apply", "--root", str(root))
        if "skills were updated" in run(root, str(DEVDOCS), "hook", stdin=json.dumps({"cwd": str(root)})):
            print("FAILED: the hook still says the skills were updated after the upgrade")
            return 1
        if not answers(root):
            return 1
    print("the index, the navigation page, the hook, the setup, the upgrade and the answer server run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
