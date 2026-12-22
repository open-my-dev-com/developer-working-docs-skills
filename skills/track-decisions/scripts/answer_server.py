#!/usr/bin/env python3
"""Answer waiting items of the decision register on the page itself.

    answer_server.py start [--root DIR] [--port N] [--idle MINUTES]   serve docs/ on this computer and take answers
    answer_server.py list  [--root DIR]                               the answers given on the page, for the agent
    answer_server.py clear DEC-001 [DEC-002 ...] [--root DIR]         remove answers that were applied to the register

A page opened as a file cannot write anything. 'start' serves the rendered documents at an address on this computer
only; the decisions page opened through it shows, with every waiting item, its options to pick from and a field for
a remark. What the user saves there goes to .ai/tmp/answers/answers.json, which is never committed. Nothing in the
register changes: the agent reads the answers with 'list', records each in the register as the track-decisions
skill says (who answered, when, that it was answered on the page), reflects it in the documents, and removes it
with 'clear'.

The server listens on 127.0.0.1 only, takes writes only with the key it put into the pages it served itself,
accepts nothing but an answer to an item that is waiting, and stops by itself when it was not used for a while.

Python 3.9 or later, standard library only.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

INBOX = Path(".ai") / "tmp" / "answers" / "answers.json"
WAITING = Path("docs") / "decisions" / "source" / "waiting"
ITEM = re.compile(r"^DEC-\d{3,4}$")
PLACE = '<meta name="devdocs-answers" content="">'
LIMIT = 20_000                 # bytes of one request
TEXT = 4_000                   # characters of one remark


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def inbox(root: Path) -> dict:
    data = read_json(root / INBOX)
    return data if isinstance(data, dict) else {}


def keep(root: Path, data: dict) -> None:
    path = root / INBOX
    if not data:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    spare = path.with_suffix(".tmp")
    spare.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    spare.replace(path)


def waiting_item(root: Path, ident: str):
    data = read_json(root / WAITING / f"{ident}.json") if ITEM.match(ident) else None
    return data if isinstance(data, dict) and data.get("status") == "waiting" else None


def person(root: Path) -> str:
    """Who answers on the page: the name this person gave for themselves on this computer, else the one git has."""
    try:
        own = json.loads((root / "docs" / "local" / "person.json").read_text(encoding="utf-8")).get("name")
        if isinstance(own, str) and own.strip():
            return own.strip()
    except (OSError, ValueError, AttributeError):
        pass
    try:
        done = subprocess.run(["git", "config", "user.name"], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def handler_for(root: Path, key: str, state: dict):
    docs = (root / "docs").resolve()
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        server_version = "devdocs-answers"

        def log_message(self, *args) -> None:        # the terminal stays quiet
            return

        def send(self, status: int, body: bytes, kind: str = "application/json; charset=utf-8") -> None:
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def say(self, status: int, **data) -> None:
            self.send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"))

        def local(self) -> bool:
            """Asked for under this computer's own name: a page elsewhere cannot aim a browser here under another."""
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            return host in ("127.0.0.1", "localhost")

        def trusted(self) -> bool:
            return self.local() and secrets.compare_digest(self.headers.get("X-Devdocs-Key") or "", key)

        def do_GET(self) -> None:
            state["used"] = time.time()
            if not self.local():
                return self.say(403, error="not this computer")
            path = unquote(urlsplit(self.path).path)
            if path == "/__answers":
                if not self.trusted():
                    return self.say(403, error="no key")
                return self.say(200, answers=inbox(root))
            target = (docs / path.lstrip("/")).resolve()
            if target.is_dir():
                target = target / "index.html"
            if docs not in (target, *target.parents) or not target.is_file() or "local" in target.relative_to(docs).parts[:1]:
                return self.say(404, error="no such page")
            body = target.read_bytes()
            kind = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if target.suffix.lower() in (".html", ".htm"):
                body = body.replace(PLACE.encode("utf-8"), PLACE.replace('content=""', f'content="{key}"').encode("utf-8"), 1)
                kind = "text/html; charset=utf-8"
            self.send(200, body, kind)

        def do_POST(self) -> None:
            state["used"] = time.time()
            if urlsplit(self.path).path != "/__answers" or not self.trusted():
                return self.say(403, error="no key")
            try:
                size = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                size = -1
            if not 0 < size <= LIMIT:
                return self.say(413, error="too long")
            try:
                sent = json.loads(self.rfile.read(size).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return self.say(400, error="not an answer")
            ident, choice, text = (str(sent.get(name) or "").strip() if isinstance(sent, dict) else "" for name in ("id", "choice", "text"))
            item = waiting_item(root, ident)
            if item is None:
                return self.say(409, error="this item is not waiting any more: open the page again")
            names = [str(option.get("name")) for option in item.get("options") or [] if isinstance(option, dict)]
            if (choice and choice not in names) or len(text) > TEXT:
                return self.say(400, error="not an answer to this item")
            with lock:
                data = inbox(root)
                if choice or text:
                    data[ident] = {"choice": choice, "text": text, "by": state["by"],
                                   "at": datetime.now().astimezone().isoformat(timespec="seconds")}
                else:
                    data.pop(ident, None)
                keep(root, data)
            self.say(200, answers=data)

    return Handler


def cmd_start(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not (root / "docs").is_dir():
        sys.exit("there is no docs/ folder here: start it in the project, or give --root")
    key, state = secrets.token_urlsafe(24), {"used": time.time(), "by": person(root)}
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(root, key, state))
    except OSError as error:
        sys.exit(f"cannot listen on port {args.port}: {error}. Give another with --port, or leave it out")
    port = server.server_address[1]
    first = "index.html" if (root / "docs" / "index.html").is_file() else "decisions/decisions.html"
    print(f"answer here: http://127.0.0.1:{port}/{first}", flush=True)
    print(f"Only this computer reaches it. It stops after {args.idle} minute(s) without use, or with Ctrl+C. Answers are kept in "
          f"{INBOX.as_posix()} until the agent applies them.", flush=True)

    def watch() -> None:
        while time.time() - state["used"] < args.idle * 60:
            time.sleep(5)
        server.shutdown()
    threading.Thread(target=watch, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
    print("stopped", flush=True)
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    data = inbox(root)
    if not data:
        print("no answers given on the page wait to be applied")
        return 0
    for ident in sorted(data):
        answer, item = data[ident], waiting_item(root, ident)
        print(f"\n{ident}  {(item or {}).get('title', '')}" + ("" if item else "  [NOT WAITING ANY MORE: settled meanwhile; tell the user]"))
        if item:
            print(f"  asked: {item.get('question') or item.get('proposal') or ''}")
        print(f"  chosen: {answer.get('choice') or '(none of the options)'}")
        if answer.get("text"):
            print("  remark: " + str(answer["text"]).replace("\n", "\n          "))
        print(f"  by {answer.get('by') or 'unknown'}, {answer.get('at', '')}, on the page")
    print(f"\n{len(data)} answer(s). Apply each as the track-decisions skill says, then 'answer_server.py clear' with its number.")
    return 0


def cmd_clear(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    data = inbox(root)
    gone = [ident for ident in args.ids if data.pop(ident, None) is not None]
    keep(root, data)
    print(f"removed: {', '.join(gone) or 'nothing'}. {len(data)} answer(s) still wait")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start", help="serve docs/ on this computer and take answers")
    start.add_argument("--root", default=".")
    start.add_argument("--port", type=int, default=0, help="a port of your choice; any free one when left out")
    start.add_argument("--idle", type=int, default=60, help="minutes without use after which it stops (default 60)")
    start.set_defaults(run=cmd_start)
    listing = commands.add_parser("list", help="the answers given on the page")
    listing.add_argument("--root", default=".")
    listing.set_defaults(run=cmd_list)
    clear = commands.add_parser("clear", help="remove answers that were applied")
    clear.add_argument("ids", nargs="+", metavar="DEC-001")
    clear.add_argument("--root", default=".")
    clear.set_defaults(run=cmd_clear)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
