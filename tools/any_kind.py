#!/usr/bin/env python3
"""The design skills do not assume one kind of software.

A screen need not be a page that is read from top to bottom, an API need not be HTTP, and a system need not be a
client, a server and a database. This check draws a screen whose parts are placed on a surface inside a frame with
no menus, confirms an API that is called by name over another transport with named outcomes, and renders an
architecture with a client program on a device and a library handed out from a registry. It also renders the
requirements, the register and the plan of a project that has no design documents at all.

    python3 tools/any_kind.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
problems: list[str] = []


def render(root: Path, skill: str, folder: str, *more: str) -> str:
    done = subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / "render_spec.py"), folder, *more], cwd=root,
                          capture_output=True, text=True, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    out = done.stdout + done.stderr
    if done.returncode or "Traceback" in out:
        problems.append(f"{skill}: {' '.join(line for line in out.splitlines() if line.startswith(('ERROR', 'Traceback')) or 'Error' in line)[:400]}")
    return out


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def project(root: Path) -> Path:
    docs = root / "docs"
    docs.mkdir(parents=True)
    (docs / "devdocs.json").write_text(json.dumps({"lang": "en", "initialized": {"on": "x", "by": "k"}}), encoding="utf-8")
    return docs


def screens_and_apis(root: Path) -> None:
    docs = project(root)
    example = SKILLS / "write-screen-design-html" / "assets" / "example"
    for name in ("requirements", "decisions"):
        shutil.copytree(example / name, docs / name)
    for name in ("api", "codes", "screens", "ui"):
        shutil.copytree(example / name, docs / "design" / name)
    frames = load(docs / "design" / "ui" / "source" / "frames.json")
    (frames if isinstance(frames, list) else frames["frames"]).append(
        {"key": "display", "kind": "bare", "name": "Counter display", "use": "A display that shows one thing and has no menu."})
    save(docs / "design" / "ui" / "source" / "frames.json", frames)
    render(root, "define-ui-design", "docs/design/ui")
    area = docs / "design" / "screens" / "source" / "order(ORD)"
    requirement = load(area / "SCR-ORD-010.json")["requirements"][0]
    save(area / "SCR-ORD-090.json", {
        "id": "SCR-ORD-090", "name": "Pick-up counter display", "status": "draft", "frame": "display", "width": 1280, "height": 720,
        "purpose": "People waiting at the counter see which orders are ready.", "actors": ["Member"], "requirements": [requirement],
        "items": [{"key": "ready", "label": "Ready", "kind": "display", "sample": "A-102, A-105"},
                  {"key": "clock", "label": "Time", "kind": "display", "sample": "14:05"}],
        "actions": [{"key": "call", "label": "Call next", "style": "primary", "does": "Moves the next prepared order to Ready."},
                    {"key": "refresh", "label": "Refresh", "does": "Reads the orders again.", "trigger": "Every ten seconds."}],
        "messages": [],
        "layout": [{"type": "stage", "ratio": "16:9", "regions": [
            {"at": "top-right", "blocks": [{"type": "details", "items": ["clock"]}]},
            {"at": "center", "width": "70%", "blocks": [{"type": "area", "name": "Order numbers", "note": "Readable from five metres.",
                                                         "height": 200, "blocks": [{"type": "details", "items": ["ready"]}]}]},
            {"at": "bottom-right", "blocks": [{"type": "actions", "actions": ["call"]}]}]}],
        "states": [{"key": "default", "name": "Default"}], "path": ["Counter"],
        "history": [{"date": "2026-12-16", "by": "Kim", "kind": "new", "changes": ["First version."]}]})
    render(root, "write-screen-design-html", "docs/design/screens")
    page = docs / "design" / "screens" / "screen" / "SCR-ORD-090" / "mock" / "SCR-ORD-090.marked.html"
    text = page.read_text(encoding="utf-8") if page.is_file() else ""
    for needed in ("ui-stage", "ui-region--center", "ui-area-name", "ui-frame--bare", 'class="mk"'):
        if needed not in text:
            problems.append(f"screen design: the placed screen is drawn without {needed}")
    if "ui-header" in text.split("<body", 1)[-1]:
        problems.append("screen design: a bare frame draws a header")
    # a wrong region is refused
    bad = load(area / "SCR-ORD-090.json")
    bad["layout"][0]["regions"][0]["at"] = "somewhere"
    save(area / "SCR-ORD-090.json", bad)
    before = len(problems)
    said = render(root, "write-screen-design-html", "docs/design/screens", "--check")
    del problems[before:]
    if "'at' of a region" not in said:
        problems.append("screen design: a region placed nowhere known is not refused")
    (area / "SCR-ORD-090.json").unlink()

    apis = docs / "design" / "api" / "source" / "apis"
    text = (apis / "API-ORD-021.json").read_text(encoding="utf-8")
    api = json.loads(re.sub(r'"status": (\d{3})', r'"status": "S\1"', text))
    api.update(id="API-ORD-090", title="Cancel an order from the counter", transport="socket", call="order.cancel", operation="cancelFromCounter")
    for name in ("method", "path"):
        api.pop(name)
    for name in ("path", "query"):
        api["request"].pop(name, None)
    (api["request"].get("example") or {}).pop("path", None)
    save(apis / "API-ORD-090.json", api)
    said = render(root, "write-api-design-html", "docs/design/api")
    page = docs / "design" / "api" / "detail" / "API-ORD-090" / "API-ORD-090.md"
    text = page.read_text(encoding="utf-8") if page.is_file() else ""
    if api["status"] != "confirmed" or "`socket`" not in text or "`order.cancel`" not in text or "HTTP/1.1" in text:
        problems.append("API design: an API called by name over another transport is not written as one")
    if "API-ORD-090" in "".join(line for line in said.splitlines() if "lacks" in line or "gap" in line.lower()):
        problems.append("API design: a confirmed API with named outcomes is reported as incomplete")
    api["method"] = "POST"
    save(apis / "API-ORD-090.json", api)
    before = len(problems)
    said = render(root, "write-api-design-html", "docs/design/api", "--check")
    del problems[before:]
    if "belongs to HTTP" not in said:
        problems.append("API design: 'method' on an API that is not HTTP is not refused")


def architecture(root: Path) -> None:
    docs = project(root)
    shutil.copytree(SKILLS / "write-system-architecture-html" / "assets" / "example", docs / "design" / "architecture")
    if (docs / "design" / "architecture" / "decisions").is_dir():
        shutil.move(str(docs / "design" / "architecture" / "decisions"), str(docs / "decisions"))
    source = docs / "design" / "architecture" / "source"
    parts = load(source / "components.json")
    first = parts["components"][0]
    for key, kind, name in (("counter", "client", "Counter display program"), ("sdk", "library", "Order client library")):
        parts["components"].append({"key": key, "kind": kind, "name": name, "technology": first.get("technology"),
                                    "responsibility": "Shown for the check.", "requirements": first.get("requirements") or [],
                                    "decisions": first.get("decisions") or []})
    save(source / "components.json", parts)
    where = load(source / "infrastructure.json")
    where["environments"][0]["nodes"] += [
        {"key": "panel", "kind": "device", "name": "Counter display", "runs": ["counter"], "free": True},
        {"key": "packages", "kind": "distribution", "name": "Package registry", "runs": ["sdk"], "free": True}]
    save(source / "infrastructure.json", where)
    render(root, "write-system-architecture-html", "docs/design/architecture")
    page = docs / "design" / "architecture" / "architecture.md"
    text = page.read_text(encoding="utf-8") if page.is_file() else ""
    for needed in ("Client program", "Library", "Package registry"):
        if needed not in text:
            problems.append(f"architecture: '{needed}' is not in the document")


def nothing_designed(root: Path) -> None:
    docs = project(root)
    shutil.copytree(SKILLS / "write-requirements-spec-html" / "assets" / "example", docs / "requirements")
    if (docs / "requirements" / "decisions").is_dir():
        shutil.move(str(docs / "requirements" / "decisions"), str(docs / "decisions"))
    shutil.copytree(SKILLS / "write-project-plan-html" / "assets" / "example", docs / "plan")
    said = render(root, "write-requirements-spec-html", "docs/requirements") + render(root, "write-project-plan-html", "docs/plan")
    if (docs / "decisions" / "source").is_dir():
        said += render(root, "track-decisions", "docs/decisions")
    devdocs = str(SKILLS / "find-dev-docs" / "scripts" / "devdocs.py")
    for command in (["index", "--root", str(root)], ["untested", "--root", str(root)], ["stale", "--root", str(root)]):
        done = subprocess.run([sys.executable, "-B", devdocs, *command], cwd=root, capture_output=True, text=True)
        said += done.stdout + done.stderr
        if "Traceback" in done.stdout + done.stderr:
            problems.append(f"find-dev-docs {command[0]}: fails in a project with no design documents")
    for line in said.splitlines():
        if line.startswith(("WARNING", "ERROR")) and re.search(r"screen design|API design|database design|design/(screens|api|database)", line):
            problems.append(f"a project with no design documents is told: {line[:200]}")


def main() -> int:
    for work in (screens_and_apis, architecture, nothing_designed):
        with tempfile.TemporaryDirectory() as temp:
            work(Path(temp))
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "a screen that is placed, an API that is not HTTP, a system that is not a server, "
          "and a project with no design documents all render")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
