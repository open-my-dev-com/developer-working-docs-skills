#!/usr/bin/env python3
"""Index and look up the working documents the dev-docs skills keep under docs/.

    devdocs.py index [--root DIR]            write docs/INDEX.md, the index of the documents
    devdocs.py find WORD... [--root DIR] [--kind KIND] [--limit N] [--transcripts]
    devdocs.py impact REQ-ID... [--root DIR] everything that names a requirement, and which of
                                             it was confirmed before the requirement last changed
    devdocs.py stale [--root DIR]            confirmed documents naming a requirement that
                                             changed after they were confirmed
    devdocs.py untested [--root DIR]         requirements that no integration, system or acceptance test case
                                             names, then the modules and operations of the module design
                                             that no unit test specification names
    devdocs.py seen process ID | screen ID | module ID | architecture | database | plan | environment | operation | api [--root DIR]
                                             run when a document is confirmed: records which
                                             state of each requirement it was confirmed against
    devdocs.py who [--fix] [--root DIR]      the name entries are recorded under on this computer; entries that
                                             name an AI tool instead of a person, and --fix to put the name there
    devdocs.py hook                          SessionStart hook: refresh the index and hand it
                                             to the agent (reads the hook event from stdin)

Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass, field
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote

INDEX = Path("docs") / "INDEX.md"
MARK = "<!-- dev-docs index: generated, do not edit -->"
REQUIREMENTS = Path("docs") / "requirements"
DATABASE = Path("docs") / "design" / "database"
CODES = Path("docs") / "design" / "codes"
RULES = Path("docs") / "rules"
PROCESSES = Path("docs") / "processes"
ARCHITECTURE = Path("docs") / "design" / "architecture"
REGISTER = Path("docs") / "decisions"
PLAN = Path("docs") / "plan"
UI = Path("docs") / "design" / "ui"
SCREENS = Path("docs") / "design" / "screens"
ENVIRONMENT = Path("docs") / "design" / "environment"
OPERATION = Path("docs") / "design" / "operation"
API = Path("docs") / "design" / "api"
MODULES = Path("docs") / "design" / "modules"
MEETINGS = Path("docs") / "meetings"
FORMATS = Path("docs") / "formats"
AI = MEETINGS / "ai"
SPECS = {"unit": Path("docs") / "test" / "unit", "integration": Path("docs") / "test" / "integration",
         "system": Path("docs") / "test" / "system", "acceptance": Path("docs") / "test" / "acceptance"}
KINDS = ["requirement", "needed", "process", "component", "entity", "code", "rule", "tool", "task", "screen", "api", "module", "resource", "scenario", "ui", "decision", "open", "proposal", "discussion", "said", "unit", "integration", "system", "acceptance", "meeting"]
ENTRY_KINDS = {"D": "decision", "O": "open", "P": "proposal"}
SESSION = re.compile(r"^## (\d{1,2}:\d{2})\s*(.*)$")
ENTRY = re.compile(r"^#### ([A-Z])(\d+)\.\s*(.+)$")
SAID = re.compile(r"^### (\d{1,2}:\d{2})\s+(.*)$")
MAX_AREAS = 40
DRAFT = "[draft]"


@dataclass
class Item:
    kind: str
    ident: str
    title: str
    path: str
    status: str = ""
    text: str = ""
    extra: dict = field(default_factory=dict)


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def flatten(value) -> str:
    """Every string inside a JSON value, joined, for searching."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(flatten(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(flatten(item) for item in value)
    return ""


def first_heading(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def requirements(root: Path) -> list[Item]:
    items = []
    source = root / REQUIREMENTS / "source"
    # Open questions live in the decision register; a requirement lists the ids it waits for.
    waits = {}
    register_source = root / REGISTER / "source"
    for path in sorted(register_source.rglob("DEC-*.json")) if register_source.is_dir() else []:
        entry = load_json(path)
        if isinstance(entry, dict) and entry.get("id") and entry.get("status") == "waiting":
            waits[str(entry["id"])] = entry
    for path in sorted(source.rglob("REQ-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if not isinstance(data, dict):
            continue
        ident = str(data.get("id") or path.stem)
        asked = [waits[key] for key in data.get("decisions") or [] if key in waits]
        waiting = [str(name) for entry in asked for name in entry.get("waiting_on") or []]
        items.append(Item("requirement", ident, str(data.get("title") or data.get("statement") or ""),
                          path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data),
                          {"area": ident.split("-")[1] if ident.count("-") >= 2 else "", "waiting": waiting,
                           "questions": len(asked)}))
    return items


def entities(root: Path) -> list[Item]:
    """Entities of the database design, one source file each."""
    items = []
    source = root / DATABASE / "source"
    for path in sorted(source.glob("*/*.json")) if source.is_dir() else []:
        data = load_json(path)
        if not isinstance(data, dict) or not data.get("key"):
            continue
        table = (data.get("physical") or {}).get("table")
        title = str(data.get("name") or "") + (f" ({table})" if table else "")
        items.append(Item("entity", str(data["key"]), title, path.relative_to(root).as_posix(), "", flatten(data)))
    return items


def code_sets(root: Path) -> list[Item]:
    """Code sets of the code definitions, one source file each."""
    items = []
    source = root / CODES / "source" / "sets"
    for path in sorted(source.glob("*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("key"):
            items.append(Item("code", str(data["key"]), str(data.get("name") or ""), path.relative_to(root).as_posix(),
                              str(data.get("status") or "draft"), flatten(data)))
    return items


def working_rules(root: Path) -> list[Item]:
    """The working rules and the tools of the team (the shared ones; places under docs/local are not indexed)."""
    items = []
    source = root / RULES / "source"
    rules = load_json(source / "rules.json") if (source / "rules.json").is_file() else []
    for rule in rules if isinstance(rules, list) else []:
        if isinstance(rule, dict) and rule.get("id"):
            agreed = isinstance(rule.get("agreed"), dict) and rule["agreed"].get("by")
            items.append(Item("rule", str(rule["id"]), str(rule.get("rule") or rule.get("undecided") or ""), (source / "rules.json").relative_to(root).as_posix(),
                              "open" if rule.get("undecided") else "agreed" if agreed else "proposed", flatten(rule)))
    for path in sorted((root / RULES / "coding" / "source" / "targets").glob("*.json")):
        target = load_json(path)
        for rule in (target.get("rules") or []) if isinstance(target, dict) else []:
            if isinstance(rule, dict) and rule.get("id"):
                agreed = isinstance(rule.get("agreed"), dict) and rule["agreed"].get("by")
                items.append(Item("rule", str(rule["id"]), str(rule.get("rule") or rule.get("undecided") or ""), path.relative_to(root).as_posix(),
                                  "open" if rule.get("undecided") else "agreed" if agreed else "proposed", flatten(rule)))
    tools = load_json(source / "tools.json") if (source / "tools.json").is_file() else []
    for tool in tools if isinstance(tools, list) else []:
        if isinstance(tool, dict) and tool.get("key"):
            items.append(Item("tool", str(tool["key"]), str(tool.get("name") or ""), (source / "tools.json").relative_to(root).as_posix(), "", flatten(tool)))
    return items


def processes(root: Path) -> list[Item]:
    """Business processes, one source file each."""
    items = []
    source = root / PROCESSES / "source"
    for path in sorted(source.glob("*/BP-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items.append(Item("process", str(data["id"]), str(data.get("title") or ""),
                              path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data)))
    return items


def register(root: Path) -> list[Item]:
    """The decision register: proposals and questions, waiting or settled."""
    items = []
    source = root / REGISTER / "source"
    for path in sorted(source.rglob("DEC-*.json"), key=lambda path: path.name) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items.append(Item("needed", str(data["id"]), str(data.get("title") or ("void number" if data.get("status") == "void" else "")),
                              path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data),
                              {"kind": data.get("kind"), "waiting_on": data.get("waiting_on") or []}))
    return items


def architecture(root: Path) -> list[Item]:
    """The system architecture: its components."""
    items = []
    source = root / ARCHITECTURE / "source"
    path = source / "components.json"
    data = load_json(path) if path.is_file() else None
    for entry in (data.get("components") or []) if isinstance(data, dict) else []:
        if isinstance(entry, dict) and entry.get("key"):
            items.append(Item("component", str(entry["key"]), str(entry.get("name") or ""),
                              path.relative_to(root).as_posix(), "proposed" if entry.get("proposed") else "",
                              flatten(entry)))
    return items


def plan(root: Path) -> list[Item]:
    """The project plan: the tasks of its WBS."""
    items = []
    path = root / PLAN / "source" / "wbs.json"
    data = load_json(path) if path.is_file() else None

    def visit(tasks, phase=""):
        for entry in tasks if isinstance(tasks, list) else []:
            if isinstance(entry, dict) and entry.get("id"):
                own = str(entry.get("phase") or phase)
                items.append(Item("task", str(entry["id"]), str(entry.get("name") or ""),
                                  path.relative_to(root).as_posix(), own,
                                  flatten({key: value for key, value in entry.items() if key != "children"})))
                visit(entry.get("children"), own)

    visit(data)
    return items


def screens(root: Path) -> list[Item]:
    """The screen design: one source file per screen."""
    items = []
    source = root / SCREENS / "source"
    for path in sorted(source.glob("*/SCR-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items.append(Item("screen", str(data["id"]), str(data.get("name") or ""),
                              path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data)))
    return items


def modules(root: Path) -> list[Item]:
    """The module design: one source file per module, with its operations."""
    items = []
    source = root / MODULES / "source" / "modules"
    for path in sorted(source.glob("MOD-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items.append(Item("module", str(data["id"]), str(data.get("name") or ""), path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data)))
    return items


def apis(root: Path) -> list[Item]:
    """The API design: one source file per API, and the rules common to all of them."""
    items = []
    source = root / API / "source"
    for path in sorted((source / "apis").glob("*.json")) if (source / "apis").is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            title = " ".join(part for part in (str(data.get("method") or ""), str(data.get("path") or ""), str(data.get("title") or "")) if part)
            items.append(Item("api", str(data["id"]), title, path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data)))
    for name in ("common.json", "externals.json"):
        data = load_json(source / name)
        if data:
            items.append(Item("api", name[:-5], "API design: " + ("common rules" if name == "common.json" else "outside systems"),
                              (source / name).relative_to(root).as_posix(), "", flatten(data)))
    return items


def environment(root: Path) -> list[Item]:
    """The environment design: one source file per resource, and the files about access, build and release."""
    items = []
    source = root / ENVIRONMENT / "source"
    for path in sorted(source.glob("resources/**/*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("key"):
            items.append(Item("resource", str(data["key"]), str(data.get("title") or data.get("type") or ""), path.relative_to(root).as_posix(), "", flatten(data)))
    for name in ("access.json", "build.json", "deploy.json", "environments.json", "scope.json"):
        data = load_json(source / name)
        if data:
            items.append(Item("resource", name[:-5], "Environment design: " + name[:-5], (source / name).relative_to(root).as_posix(), "", flatten(data)))
    return items


def operation(root: Path) -> list[Item]:
    """The operation scenarios: one source file per scenario, and the organisation and security files."""
    items = []
    source = root / OPERATION / "source"
    for path in sorted((source / "scenarios").glob("*.json")) if (source / "scenarios").is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items.append(Item("scenario", str(data["id"]), str(data.get("title") or ""), path.relative_to(root).as_posix(), str(data.get("status") or ""), flatten(data)))
    for name in ("organisation.json", "security.json"):
        data = load_json(source / name)
        if data:
            items.append(Item("scenario", name[:-5], "Operation: " + name[:-5], (source / name).relative_to(root).as_posix(), "", flatten(data)))
    return items


def ui_design(root: Path) -> list[Item]:
    """The common UI design: colours and type, components, frames."""
    items = []
    source = root / UI / "source"
    for name, title in (("tokens.json", "colours, type and shape"), ("components.json", "components and when each is used"), ("frames.json", "page frames")):
        data = load_json(source / name)
        if data:
            items.append(Item("ui", name[:-5], "Common UI design: " + title, (source / name).relative_to(root).as_posix(), "", flatten(data)))
    return items


def discussions(root: Path, transcripts: bool) -> list[Item]:
    items = []
    folder = root / AI
    # Transcripts are private to the person who held the conversation and live under
    # docs/local/, which git ignores. Older projects may still have them beside the records.
    private = root / "docs" / "local" / "meetings" / "ai"
    paths = (sorted(folder.glob("*.md")) if folder.is_dir() else []) + sorted(private.glob("*.transcript.md"))
    for path in paths:
        rel = path.relative_to(root).as_posix()
        day = path.name.split(".")[0]
        lines = read(path).splitlines()
        if path.name.endswith(".transcript.md"):
            if transcripts:
                items.extend(said(lines, day, rel))
            continue
        session: Item | None = None
        entry: Item | None = None
        for line in lines:
            match = SESSION.match(line)
            if match:
                draft = DRAFT in match.group(2)
                session = Item("discussion", f"{day} {match.group(1)}", match.group(2).replace(DRAFT, "").strip(),
                               rel, "draft" if draft else "", line)
                items.append(session)
                entry = None
                continue
            match = ENTRY.match(line)
            if match and session:
                number = f"{match.group(1)}{match.group(2)}"
                entry = Item(ENTRY_KINDS.get(match.group(1), "decision"), f"{day} {number}", match.group(3),
                             rel, session.status, line)
                items.append(entry)
                continue
            if line.startswith("### "):
                entry = None
            target = entry or session
            if target:
                target.text += "\n" + line
    return items


def said(lines: list[str], day: str, rel: str) -> list[Item]:
    items: list[Item] = []
    current: Item | None = None
    for line in lines:
        match = SAID.match(line)
        if match:
            current = Item("said", f"{day} {match.group(1)}", match.group(2), rel)
            items.append(current)
        elif current and line.startswith(">"):
            current.text += " " + line.lstrip("> ")
    for item in items:
        item.title = f"{item.title}: {item.text.strip()[:80]}"
    return items


def specs(root: Path) -> list[Item]:
    items = []
    for kind, folder in SPECS.items():
        base = root / folder
        for spec in sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
            # An acceptance specification sits in the folder of its requirement area, so the code comes from the file.
            named = sorted(p.stem for p in spec.iterdir() if p.suffix in (".html", ".md") and re.match(r"^[A-Z]+-[A-Z0-9]+$", p.stem))
            code = named[0] if named else spec.name
            index = read(spec / f"{code}.md")
            html = spec / f"{code}.html"
            target = html if html.is_file() else spec / f"{code}.md"
            if not index and not html.is_file():
                continue
            items.append(Item(kind, code, first_heading(index), target.relative_to(root).as_posix(), "", index))
            for case in sorted((spec / "md-case").glob("*.md")) if (spec / "md-case").is_dir() else []:
                text = read(case)
                title = first_heading(text).removeprefix(case.stem).strip()
                items.append(Item(kind, case.stem, title, case.relative_to(root).as_posix(), "", text,
                                  {"case": True}))
    return items


def meetings(root: Path) -> list[Item]:
    folder = root / MEETINGS
    items = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        text = read(path)
        items.append(Item("meeting", path.stem, first_heading(text), path.relative_to(root).as_posix(), "", text))
    return items


# ASCII boundaries: in Korean or Japanese a particle follows the id directly ("REQ-ORD-001과"), and \b sees no boundary there
REQ = re.compile(r"(?<![A-Za-z0-9_])REQ-[A-Z0-9]{2,4}-\d{3,}(?![A-Za-z0-9_])")
SEEN = "requirements_seen"   # written into a document when it is confirmed: requirement id -> number of changes


@dataclass
class Cite:
    """One place where a document names a requirement."""
    req: str
    group: str        # process, architecture, database, plan, register, test, requirement
    where: str        # the id or key of the thing that names it
    title: str
    path: str
    state: str = ""   # confirmed, draft, or the status of a register item
    since: str = ""   # the date the document, or this part of it, was confirmed
    seen: int | None = None   # how many changes the requirement had when the document was confirmed


def named_in(value, where: str = "", title: str = ""):
    """Every requirement id inside a JSON value, with the nearest thing around it that has a name."""
    if isinstance(value, str):
        for ident in REQ.findall(value):
            yield ident, where, title
    elif isinstance(value, list):
        for entry in value:
            yield from named_in(entry, where, title)
    elif isinstance(value, dict):
        own = value.get("id") or value.get("key")
        if isinstance(own, str) and own:
            where, title = own, str(value.get("name") or value.get("title") or value.get("label") or "")
        for key, entry in value.items():
            if key != "history":
                yield from named_in(entry, where, title)


def citations(root: Path) -> list[Cite]:
    found: dict[tuple, Cite] = {}

    def add(value, group: str, path: Path, state: str, since: str, default: str = "", seen=None) -> None:
        for req, where, title in named_in({key: entry for key, entry in value.items() if key != SEEN}
                                          if isinstance(value, dict) else value, default):
            if group == "requirement" and where == req:
                continue
            if where and default and where != default:
                where = f"{default}:{where}"
            cite = Cite(req, group, where or default, title, path.relative_to(root).as_posix(), state, since,
                        seen.get(req) if isinstance(seen, dict) and isinstance(seen.get(req), int) else None)
            found.setdefault((req, group, cite.where, cite.path), cite)

    def confirmed(project) -> tuple[str, str]:
        if isinstance(project, dict) and project.get("status") == "confirmed":
            return "confirmed", str(project.get("confirmed_on") or "")
        return "draft", ""

    source = root / PROCESSES / "source"
    for path in sorted(source.glob("*/BP-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict):
            add(data, "process", path, *confirmed(data), default=str(data.get("id") or path.stem), seen=data.get(SEEN))
    source = root / SCREENS / "source"
    for path in sorted(source.glob("*/SCR-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict):
            add(data, "screen", path, *confirmed(data), default=str(data.get("id") or path.stem), seen=data.get(SEEN))
    source = root / MODULES / "source" / "modules"
    for path in sorted(source.glob("MOD-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict):
            add(data, "module", path, *confirmed(data), default=str(data.get("id") or path.stem), seen=data.get(SEEN))
    for group, folder in (("architecture", ARCHITECTURE), ("plan", PLAN), ("environment", ENVIRONMENT), ("operation", OPERATION), ("api", API)):
        source = root / folder / "source"
        project = load_json(source / "project.json")
        state = confirmed(project)
        for path in sorted(list(source.glob("*.json")) + list(source.glob("resources/**/*.json")) + [path for name in ("scenarios", "blocks", "apis") for path in source.glob(f"{name}/*.json")]) if source.is_dir() else []:
            data = load_json(path)
            # an API and a scenario are confirmed one by one: their own state counts, not that of the whole document
            own = confirmed(data) if path.parent.name in ("apis", "scenarios") and isinstance(data, dict) and data.get("status") else state
            add(data, group, path, *own, default=path.stem,
                seen=project.get(SEEN) if isinstance(project, dict) else None)
    source = root / DATABASE / "source"
    project = (load_json(source / "project.json") or {}) if source.is_dir() else {}
    stages = project.get("stages")
    dates = sorted(str(stage.get("confirmed_on") or "") for stage in (stages or {}).values()
                   if isinstance(stage, dict) and stage.get("status") == "confirmed")
    state = ("confirmed", dates[-1]) if dates else ("draft", "")
    for path in sorted(source.glob("*/*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict):
            add(data, "database", path, *state, default=str(data.get("key") or path.stem), seen=project.get(SEEN))
    source = root / REGISTER / "source"
    for path in sorted(source.rglob("DEC-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            add({key: value for key, value in data.items() if key != "id"}, "register", path,
                str(data.get("status") or ""), "", default=str(data["id"]))
            for cite in found.values():
                if cite.path == path.relative_to(root).as_posix():
                    cite.where, cite.title = str(data["id"]), str(data.get("title") or "")
    source = root / REQUIREMENTS / "source"
    for path in sorted(source.rglob("REQ-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            for entry in data.get("related") or []:
                if isinstance(entry, dict) and REQ.fullmatch(str(entry.get("id") or "")):
                    cite = Cite(str(entry["id"]), "requirement", str(data["id"]), str(data.get("title") or ""),
                                path.relative_to(root).as_posix(), str(data.get("status") or ""))
                    found.setdefault((cite.req, cite.group, cite.where, cite.path), cite)
    for item in specs(root):
        for req in set(REQ.findall(item.text)):
            found.setdefault((req, "test", item.ident, item.path),
                             Cite(req, "test", item.ident, item.title, item.path))
    return list(found.values())


def changes(root: Path) -> dict[str, dict]:
    """For each requirement: its title, status, and the date and text of its last change."""
    out = {}
    source = root / REQUIREMENTS / "source"
    for path in sorted(source.rglob("REQ-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if not isinstance(data, dict) or not data.get("id"):
            continue
        history = [entry for entry in data.get("history") or [] if isinstance(entry, dict) and entry.get("date")]
        # The latest entry; among entries of one day, the one written last.
        last = max(enumerate(history), key=lambda pair: (str(pair[1]["date"]), pair[0]))[1] if history else {}
        built = data.get("built") if isinstance(data.get("built"), dict) else {}
        out[str(data["id"])] = {"title": str(data.get("title") or ""), "status": str(data.get("status") or ""),
                                "revision": len(data.get("history") or []),
                                "built": str(built.get("state") or ""), "built_checked": str(built.get("checked") or ""),
                                "code": [str(ref) for ref in built.get("refs") or []],
                                "changed": str(last.get("date") or ""), "change": str(last.get("change") or ""),
                                "path": path.relative_to(root).as_posix()}
    return out


def behind(cite: Cite, requirement: dict) -> str:
    """Why a confirmed place has to be looked at again, or "" when it does not.

    When the document recorded how many changes the requirement had at confirmation, that
    count decides, exactly. Otherwise only the dates can be compared, and a change on the
    very day of the confirmation counts as after it: looking once too often costs little.
    """
    if cite.state != "confirmed":
        return ""
    if cite.seen is not None:
        if requirement["revision"] > cite.seen:
            return f"{requirement['revision'] - cite.seen} change(s) since it was confirmed"
        return ""
    if requirement["status"] == "retired" and (not cite.since or requirement["changed"] >= cite.since):
        return "the requirement was retired"
    if cite.since and requirement["changed"] > cite.since:
        return "confirmed before the last change"
    if cite.since and requirement["changed"] == cite.since:
        return "confirmed on the day of the last change, order not recorded"
    return ""


CODES_SEEN = "code_sets_seen"   # written into a document when it is confirmed: code set key -> what the set held then


def set_content(found: dict) -> list[str]:
    """What a code set holds, as lines that can be compared later: one per value, one per allowed change."""
    lines = [f"{value.get('code')}\t{value.get('name') or ''}\t{'' if value.get('stored') is None else value.get('stored')}\t{value.get('status', 'in_use')}"
             for value in found.get("values") or [] if isinstance(value, dict)]
    return lines + sorted(f">{step.get('from') or ''}>{step.get('to')}" for step in found.get("transitions") or [] if isinstance(step, dict))


def sets_now(root: Path) -> dict[str, list[str]]:
    source = root / CODES / "source" / "sets"
    out = {}
    for path in sorted(source.glob("*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("key"):
            out[str(data["key"])] = set_content(data)
    return out


def set_pointers(value, where: str = ""):
    """Every place inside a JSON value that points to a code set, with the nearest thing around it that has a name."""
    if isinstance(value, list):
        for entry in value:
            yield from set_pointers(entry, where)
    elif isinstance(value, dict):
        own = value.get("id") or value.get("key") or value.get("name")
        if isinstance(own, str) and own:
            where = own
        if isinstance(value.get("code_set"), str):
            yield value["code_set"], where
        for entry in value.values():
            yield from set_pointers(entry, where)


def set_difference(old: list[str], new: list[str]) -> str:
    """In words, what changed in a code set between two moments."""
    def values(lines):
        return {line.split("\t")[0]: line.split("\t") for line in lines if not line.startswith(">")}
    before, after = values(old), values(new)
    parts = []
    added = [code for code in after if code not in before]
    gone = [code for code in before if code not in after]
    if added:
        parts.append("added " + ", ".join(added))
    if gone:
        parts.append("removed " + ", ".join(gone))
    for code in after:
        if code in before and before[code] != after[code]:
            was, now = before[code], after[code]
            what = ["name" if was[1] != now[1] else "", "stored value" if was[2] != now[2] else "", f"now {now[3]}" if was[3] != now[3] else ""]
            parts.append(f"{code}: " + ", ".join(part for part in what if part))
    if [line for line in old if line.startswith(">")] != [line for line in new if line.startswith(">")]:
        parts.append("the allowed changes are different")
    if not parts and list(before) != list(after):
        parts.append("the order of the values is different")
    return "; ".join(parts) or "changed"


def code_set_users(root: Path):
    """Each source file of the database, screen, API and module designs that points to a code set:
    (group, file, the file that records what was seen, whether it is confirmed, confirmed on)."""
    def confirmed(data) -> tuple[bool, str]:
        return (isinstance(data, dict) and data.get("status") == "confirmed"), str((data or {}).get("confirmed_on") or "") if isinstance(data, dict) else ""
    source = root / DATABASE / "source"
    project = load_json(source / "project.json") if source.is_dir() else None
    stages = (project or {}).get("stages") if isinstance(project, dict) else None
    dates = sorted(str(stage.get("confirmed_on") or "") for stage in (stages or {}).values() if isinstance(stage, dict) and stage.get("status") == "confirmed")
    for path in sorted(source.glob("*/*.json")) if source.is_dir() else []:
        yield "database", path, source / "project.json", bool(dates), dates[-1] if dates else ""
    source = root / SCREENS / "source"
    for path in sorted(source.glob("*/SCR-*.json")) if source.is_dir() else []:
        yield ("screen", path, path, *confirmed(load_json(path)))
    source = root / API / "source"
    for path in sorted(source.glob("apis/API-*.json")) if source.is_dir() else []:
        yield ("api", path, source / "project.json", *confirmed(load_json(path)))
    source = root / MODULES / "source" / "modules"
    for path in sorted(source.glob("MOD-*.json")) if source.is_dir() else []:
        yield ("module", path, path, *confirmed(load_json(path)))


def stale_sets(root: Path) -> list[tuple[str, str, str, str, str]]:
    """Confirmed designs that point to a code set which is not what it was when they were confirmed:
    (group, file, place, code set, what is different)."""
    now = sets_now(root)
    out = []
    for group, path, holder, is_confirmed, since in code_set_users(root):
        if not is_confirmed:
            continue
        data = load_json(path)
        recorded = (load_json(holder) or {}).get(CODES_SEEN) if isinstance(load_json(holder), dict) else None
        for key, where in sorted(set(set_pointers(data))):
            if key not in now:
                continue      # a set that does not exist is refused by the renderer of the design
            if not isinstance(recorded, dict) or key not in recorded:
                what = "what the set held when this was confirmed was not recorded, so a later change cannot be told"
            elif recorded[key] != now[key]:
                what = set_difference(recorded[key], now[key])
            else:
                continue
            out.append((group, path.relative_to(root).as_posix(), where, key, what))
    return out


def stale(root: Path) -> list[tuple[Cite, dict]]:
    """Confirmed documents that name a requirement which changed after they were confirmed."""
    known = changes(root)
    out = []
    for cite in citations(root):
        requirement = known.get(cite.req)
        if requirement and cite.group != "register" and behind(cite, requirement):
            out.append((cite, requirement))
    return sorted(out, key=lambda pair: (pair[0].group, pair[0].path, pair[0].where, pair[0].req))


def collect(root: Path, transcripts: bool = False) -> list[Item]:
    return requirements(root) + register(root) + processes(root) + architecture(root) + plan(root) + screens(root) + apis(root) + modules(root) + environment(root) + operation(root) + ui_design(root) + entities(root) + code_sets(root) + working_rules(root) + discussions(root, transcripts) + specs(root) + meetings(root)


def has_documents(root: Path) -> bool:
    return any((root / folder).is_dir() for folder in (REQUIREMENTS / "source", REGISTER / "source", PROCESSES / "source", ARCHITECTURE / "source", PLAN / "source", UI / "source", SCREENS / "source", DATABASE / "source", CODES / "source", RULES / "source", RULES / "coding" / "source", API / "source", ENVIRONMENT / "source", OPERATION / "source", MEETINGS, AI,
                                                     *SPECS.values())) or bool(own_things(root))


PERSON_KEYS = ("by", "author", "confirmed_by", "approved_by", "updated_by", "resolved_by", "executed_by")
# An entry is recorded by the person in whose session it was made. The name of the tool says nothing about who that
# was, and with several people each running one, it says the same for all of them.
OWN_NAME = Path("docs") / "local" / "person.json"
# A word for a role names nobody: "developer" is every developer. It is what gets written when no name is known.
ROLE_NAME = re.compile(r"(?i)^\s*(?:(?:the|an?)\s+)?(developer|dev|user|owner|admin|administrator|me|myself|author|engineer|programmer|operator|maintainer|"
                       r"개발자|사용자|유저|관리자|담당자|작업자|본인|나|저|開発者|ユーザー|利用者|担当者|管理者|作業者|自分|私)\s*$")
TOOL_NAME = re.compile(r"(?i)^\s*(?:(?:the|an?)\s+)?(claude|codex|gemini|chatgpt|gpt|copilot|cursor|antigravity|openai|anthropic|ai|llm|assistant|agent|bot)"
                       r"([\s\-_/(].*)?$")


def not_a_name(name) -> bool:
    """Whether this is no name of a person: empty, the name of an AI tool, or a word for a role."""
    return not isinstance(name, str) or not name.strip() or bool(TOOL_NAME.match(name)) or bool(ROLE_NAME.match(name))


def skills_updated(root: Path) -> str:
    """A line for the session when the documents were last brought up to an older version of the skills than is installed."""
    plugin = Path(__file__).resolve().parents[3]
    now = ""
    for name in (".claude-plugin", ".codex-plugin", ".antigravity-plugin"):
        data = load_json(plugin / name / "plugin.json")
        if isinstance(data, dict) and isinstance(data.get("version"), str):
            now = data["version"]
            break
    settings = load_json(root / "docs" / "devdocs.json")
    if not now or not isinstance(settings, dict) or not settings.get("initialized"):
        return ""
    was = str((settings.get("skills") or {}).get("version") or "")

    def parts(text: str) -> tuple:
        return tuple(int(part) for part in re.findall(r"\d+", text)[:3])
    if was and parts(was) >= parts(now):
        return ""
    return (f"The skills were updated: the documents of this project were last brought up to {was or 'a version before 0.4.0'}, "
            f"installed is {now}. Tell the user so before other work, and with their word use the upgrade-dev-docs skill: it "
            "goes through what the new version asks of this project and has it done.")


def answers_waiting(root: Path) -> str:
    """A line for the session when the user answered items on the decisions page and nobody applied the answers yet."""
    answers = load_json(root / ".ai" / "tmp" / "answers" / "answers.json")
    if not isinstance(answers, dict) or not answers:
        return ""
    return (f"{len(answers)} answer(s) given on the decisions page wait to be applied ({', '.join(sorted(answers))}). Tell the user, "
            "and apply them as the track-decisions skill says (answer_server.py list).")


WORK = Path(".ai") / "plans"             # one file per job under way, with a page to read beside it; never committed
JOURNAL = WORK / "journal.jsonl"         # what was written, one line per render, kept by the renderers themselves


def is_private(root: Path) -> bool:
    """Whether the plans can be written without a risk of being committed: git ignores them, or there is no git here."""
    try:
        inside = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True, text=True, timeout=10, check=False)
        if inside.returncode != 0:
            return True
        return subprocess.run(["git", "check-ignore", "-q", (WORK / "x.json").as_posix()], cwd=root, capture_output=True,
                              timeout=10, check=False).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return True


def keep_private(root: Path) -> str:
    """The plans are the user's own working notes. When a job is started and git would take them, add the rule and say
    so, so that the user sees the change to .gitignore and is not surprised by it. Never called without a command."""
    rule = "/" + WORK.as_posix() + "/"
    notes = []
    if not is_private(root):
        path = root / ".gitignore"
        old = read(path)
        path.write_text(old + ("" if old.endswith("\n") or not old else "\n") + f"# Plans of jobs under way: the user's own, never committed\n{rule}\n",
                        encoding="utf-8")
        notes.append(f"NOTE: added '{rule}' to .gitignore so that plans are not committed. Tell the user that .gitignore changed")
    if (root / ".svn").is_dir():
        notes.append(f"NOTE: this is a Subversion working copy. Do not 'svn add' {WORK.as_posix()}/; tell the user to put it on svn:ignore")
    return "\n".join(notes)


def journal(root: Path, wrote: str) -> None:
    """One line for a document that was just written. Nobody has to remember to do it: the renderer calls this. It writes
    only where the plans are private already; it never changes .gitignore, because nobody asked for anything here."""
    if not is_private(root):
        return
    line = json.dumps({"at": datetime.now().astimezone().isoformat(timespec="seconds"), "wrote": wrote}, ensure_ascii=False)
    with locked(root):
        with open(root / JOURNAL, "a", encoding="utf-8") as out:
            out.write(line + "\n")
        lines = read(root / JOURNAL).splitlines()
        if len(lines) > 400:     # a journal, not an archive
            write_whole(root / JOURNAL, "\n".join(lines[-300:]) + "\n")


def journal_since(root: Path, since: str, most: int = 12) -> list[str]:
    out = []
    for line in read(root / JOURNAL).splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if str(entry.get("at", "")) >= since:
            out.append(f"{str(entry.get('at', ''))[:16]} {entry.get('wrote', '')}")
    return out[-most:]


def work_path(root: Path, name: str) -> Path:
    """The file of a job. The name may be in any language; what cannot stand in a file name becomes a hyphen."""
    slug = re.sub(r"[^\w-]+", "-", name.strip().lower(), flags=re.UNICODE).strip("-_")[:60]
    if not slug or slug in ("journal", "done"):
        raise ValueError(f"'{name}' cannot name a job: use a few words, such as screens-of-orders")
    return root / WORK / (slug + ".json")


class locked:
    """One writer at a time on the plans: several workers of one session may finish steps at the same moment."""

    def __init__(self, root: Path) -> None:
        self.path = root / WORK / ".lock"

    def __enter__(self) -> "locked":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(200):
            try:
                self.path.mkdir()
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > 30:     # left behind by a writer that was stopped
                        self.path.rmdir()
                        continue
                except OSError:
                    pass
                time.sleep(0.05)
        return self     # after ten seconds go on rather than hang a session

    def __exit__(self, *_) -> None:
        try:
            self.path.rmdir()
        except OSError:
            pass


def write_whole(path: Path, text: str) -> None:
    """Write a file so that a reader never sees half of it and a stop in the middle leaves the old one."""
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def work_jobs(root: Path) -> list[dict]:
    """Every job that was started and not closed, the oldest first."""
    folder = root / WORK
    jobs = [load_json(path) for path in sorted(folder.glob("*.json"))] if folder.is_dir() else []     # journal.jsonl is not one of them
    return sorted((job for job in jobs if isinstance(job, dict) and job.get("name")), key=lambda job: str(job.get("started")))


def work_text(job: dict) -> str:
    steps = job.get("steps") or []
    done = [step for step in steps if step.get("state") == "done"]
    out = [f"{job['name']}: {job.get('goal', '')}", f"  {len(done)} of {len(steps)} steps done; started {job.get('started', '')} by {job.get('by', '')}"]
    out += [f"  [{'x' if step.get('state') == 'done' else ' '}] {step['id']} {step['text']}" + (f"  ({step['note']})" if step.get("note") else "")
            for step in steps]
    out += [f"  note {note.get('at', '')}: {note.get('text', '')}" for note in (job.get("notes") or [])[-5:]]
    return "\n".join(out)


def work_page(job: dict) -> str:
    """The plan as a page the user can open and read."""
    steps = job.get("steps") or []
    out = [f"# {job['name']}", "", job.get("goal", ""), "", f"Started {job.get('started', '')} by {job.get('by', '')}.", ""]
    out += [f"- [{'x' if step.get('state') == 'done' else ' '}] **{step['id']}** {step['text']}"
            + (f" ({step.get('at', '')[:16]}: {step['note']})" if step.get("note") else "") for step in steps]
    if job.get("notes"):
        out += ["", "## Notes", ""] + [f"- {note.get('at', '')[:16]}: {note.get('text', '')}" for note in job["notes"]]
    return "\n".join(out) + "\n"


def work_unfinished(root: Path) -> str:
    """What the session start says when plans of jobs are on disk. A plan can be there for three reasons, and the session
    is told which it looks like, so that it does not take a finished or a running job for a broken one."""
    jobs = work_jobs(root)
    if not jobs:
        return ""
    out = ["Plans of jobs are on disk (`devdocs.py work list` shows them again). Tell the user about each before doing anything "
           "else with it, and ask; do not go on by yourself. A job may be: stopped by a session that ended without warning; "
           "being worked on right now by another session of the user; or finished and never closed."]
    today = datetime.now().astimezone()
    for job in jobs[:6]:
        steps = job.get("steps") or []
        left = [step for step in steps if step.get("state") != "done"]
        try:
            idle = (today - datetime.fromisoformat(str(job.get("touched") or job.get("started")))).days
        except ValueError:
            idle = 0
        if not left:
            hint = "Every step is done and the job was not closed: check its results and close it."
        elif idle >= 14:
            hint = f"Nothing was marked for {idle} days: ask the user whether it is still wanted, and close it with a note if not."
        else:
            hint = ("If the user wants it continued: check in the files the step before the first open one (it may have stopped "
                    "half-way through), then go on from there.")
        out.append(work_text(job) + f"\n  last marked {str(job.get('touched') or job.get('started'))[:16]}. {hint}"
                   + "".join(f"\n  written since it started: {line}" for line in journal_since(root, str(job.get("started", "")), 6)))
    if len(jobs) > 6:
        out.append(f"and {len(jobs) - 6} more: `devdocs.py work list`")
    return "\n".join(out)


def cmd_work(args: argparse.Namespace) -> int:
    """A list of the steps of a job, kept in a file as the job goes, so that a session that stops without warning leaves
    behind what was done and what was next."""
    root = find_root([Path(args.root).resolve() if args.root else Path.cwd()])
    if root is None:
        print("no set-up project found from here", file=sys.stderr)
        return 1
    now = datetime.now().astimezone().isoformat(timespec="minutes")
    if args.action == "list":
        jobs = work_jobs(root)
        print("\n\n".join(work_text(job) for job in jobs) if jobs else "no job is under way")
        return 0
    if not args.name:
        print("name the job", file=sys.stderr)
        return 1
    try:
        path = work_path(root, args.name)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    with locked(root):
        return work_change(root, path, args, now)


def work_change(root: Path, path: Path, args: argparse.Namespace, now: str) -> int:
    job = load_json(path)
    if args.action == "start":
        if isinstance(job, dict) and job.get("steps"):
            print(f"a job named '{args.name}' is under way already:\n{work_text(job)}\nGo on with it, or close it first", file=sys.stderr)
            return 1
        if not args.goal or not args.step:
            print("a job has --goal (what it is for, in the user's words) and at least one --step", file=sys.stderr)
            return 1
        job = {"name": args.name, "goal": args.goal, "started": now, "by": person(root), "notes": [],
               "steps": [{"id": f"S{number:02d}", "text": text, "state": "open"} for number, text in enumerate(args.step, 1)]}
    elif not isinstance(job, dict) or not job.get("steps"):
        print(f"no job named '{args.name}' is under way", file=sys.stderr)
        return 1
    elif args.action == "add":
        last = max(int(step["id"][1:]) for step in job["steps"])
        job["steps"] += [{"id": f"S{last + number:02d}", "text": text, "state": "open"} for number, text in enumerate(args.step or [], 1)]
    elif args.action == "done":
        step = next((step for step in job["steps"] if step["id"] == args.id), None)
        if step is None:
            print(f"{args.id} is not a step of '{args.name}'", file=sys.stderr)
            return 1
        step.update(state="done", at=now, **({"note": args.note} if args.note else {}))
    elif args.action == "note":
        job.setdefault("notes", []).append({"at": now, "text": args.note or ""})
    elif args.action == "close":
        left = [step["id"] for step in job["steps"] if step.get("state") != "done"]
        if left and not args.note:
            print(f"{', '.join(left)} not done. Finish them, or close with --note saying why the job ends here", file=sys.stderr)
            return 1
        job["closed"] = {"at": now, "note": args.note or ""}
        done = path.parent / "done"
        done.mkdir(parents=True, exist_ok=True)
        stamp = now[:10]
        (done / f"{stamp}-{path.stem}.md").write_text(work_page(job) + (f"\nClosed {now}" + (f": {args.note}" if args.note else "") + ".\n"), encoding="utf-8")
        path.unlink()
        path.with_suffix(".md").unlink(missing_ok=True)
        for old in sorted(done.glob("*.md"))[:-40]:     # the last forty are enough to look back on
            old.unlink()
        scratch = root / TMP / path.stem     # the working files of this job: its result is in the documents now
        swept = ""
        if scratch.is_dir():
            count = sum(1 for item in scratch.rglob("*") if item.is_file())
            if left:     # ended early: what is half done may still be wanted
                swept = (f"; its working files are kept, because steps were open ({TMP.as_posix()}/{path.stem}/, {count} file(s)). "
                         f"Ask the user; remove them with: tidy --delete {path.stem}")
            else:
                shutil.rmtree(scratch)
                swept = f"; removed its working files ({TMP.as_posix()}/{path.stem}/, {count} file(s))"
        print(f"closed '{args.name}'; kept as {(done / f'{stamp}-{path.stem}.md').relative_to(root).as_posix()}{swept}")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    told = keep_private(root) if args.action == "start" else ""
    job["touched"] = now
    write_whole(path, json.dumps(job, ensure_ascii=False, indent=2) + "\n")
    write_whole(path.with_suffix(".md"), work_page(job))
    print(work_text(job) + (f"\n{told}" if told else ""))
    return 0


TMP = Path(".ai") / "tmp"                # files a job needs only while it is under way; never committed
KEPT_BY = {"answers": "track-decisions", "upgrade": "upgrade-dev-docs", "survey": "init-dev-docs and extract-requirements"}


def folder_facts(folder: Path) -> tuple[int, int, int]:
    """Files, bytes and the age in days of the newest file of a folder."""
    files = [path for path in folder.rglob("*") if path.is_file()]
    newest = max((path.stat().st_mtime for path in files), default=folder.stat().st_mtime)
    return len(files), sum(path.stat().st_size for path in files), int((time.time() - newest) // 86400)


def tidy_look(root: Path) -> list[dict]:
    """What lies under .ai/tmp, and for each thing whether it may go and why. Nothing is judged by its age alone: a thing
    may go only when what it was for is known to be finished."""
    base = root / TMP
    out: list[dict] = []
    if not base.is_dir():
        return out
    open_jobs = {work_path(root, str(job["name"])).stem: job for job in work_jobs(root)}
    for path in sorted(base.iterdir()):
        if path.name == ".DS_Store":
            continue
        if path.is_file():
            out.append({"name": path.name, "files": 1, "bytes": path.stat().st_size, "days": int((time.time() - path.stat().st_mtime) // 86400),
                        "go": False, "why": "a file directly in .ai/tmp: nothing says what it belongs to. Look at it; name it to remove it"})
            continue
        files, size, days = folder_facts(path)
        row = {"name": path.name, "files": files, "bytes": size, "days": days, "go": False, "why": ""}
        if files == 0:
            row.update(go=True, why="empty")
        elif path.name == "answers":
            answers = load_json(path / "answers.json")
            count = len(answers) if isinstance(answers, dict) else 0
            lost = sorted(key for key in (answers if isinstance(answers, dict) else {})
                          if not any((root / "docs" / "decisions" / "source").glob(f"*/{key}.json")))
            row["why"] = (f"{count} answer(s) of the user wait to be applied. Apply them (track-decisions, answer_server.py list), "
                          "then clear each; an answer is never removed unread"
                          + (f". {', '.join(lost)} name(s) an item that is no longer in the register under that number: find where it "
                             "went (renumbered, merged) and apply the answer there, or tell the user their answer has no item" if lost else "")
                          ) if count else "no answer waits"
            row["go"] = count == 0
        elif path.name == "upgrade":
            work = load_json(path / "work.json")
            left = [item for item in (work.get("items") or []) if item.get("state") == "open"] if isinstance(work, dict) else []
            settings = load_json(root / "docs" / "devdocs.json")
            recorded = str(((settings.get("skills") or {}) if isinstance(settings, dict) else {}).get("version") or "")
            if isinstance(work, dict) and recorded and recorded == str(work.get("to") or ""):
                row.update(go=True, why=f"the upgrade to {recorded} is recorded as done")
            else:
                row["why"] = (f"an upgrade is under way, {len(left)} piece(s) of work open. Finish it (upgrade-dev-docs: upgrade.py look, "
                              "then apply); apply removes the list")
        elif path.name == "survey":
            survey = load_json(path / "survey.json")
            left = [item for item in (survey.get("items") or []) if item.get("status", "todo") in ("todo", "asked")] if isinstance(survey, dict) else []
            row["why"] = (f"the survey has {len(left)} item(s) not dealt with: " + ", ".join(str(item.get("id")) for item in left[:8])
                          + ". Deal with them, then extract.py finish" if left
                          else "every item of the survey is dealt with. Ask the user, then run extract.py finish --delete")
        elif path.name in open_jobs:
            job = open_jobs[path.name]
            left = sum(1 for step in job.get("steps") or [] if step.get("state") != "done")
            row["why"] = f"working files of the job '{job['name']}', which has {left} step(s) open. They go when the job is closed"
        elif (root / WORK / "done").is_dir() and any((root / WORK / "done").glob(f"*-{path.name}.md")):
            last = sorted((root / WORK / "done").glob(f"*-{path.name}.md"))[-1]
            if "- [ ]" in read(last):
                row["why"] = (f"working files of the job '{path.name}', which was ended with steps open. Ask the user whether they "
                              f"are still wanted; remove them by name (tidy --delete {path.name})")
            else:
                row.update(go=True, why="working files of a job that is closed with every step done")
        else:
            row["why"] = ("working files that no job names. If what they were for is in the documents, remove them by name "
                          f"(tidy --delete {path.name}); if it is unfinished, start a job of that name so that it is tracked")
        caches = [cache for cache in path.rglob("__pycache__") if cache.is_dir()]
        if caches and not row["go"]:
            row["caches"] = [cache.relative_to(root).as_posix() for cache in caches]
        out.append(row)
    return out


def tidy_line(row: dict) -> str:
    size = f"{row['bytes'] / 1024:.0f} KB" if row["bytes"] < 1024 * 1024 else f"{row['bytes'] / 1024 / 1024:.1f} MB"
    return (f"{'can go ' if row['go'] else 'stays  '} {TMP.as_posix()}/{row['name']}  ({row['files']} file(s), {size}, "
            f"newest {row['days']} day(s) old): {row['why']}")


def tidy_waiting(root: Path) -> str:
    """One line for the session start when working files lie about: what can go now, and what has waited for days."""
    rows = tidy_look(root)
    go = [row["name"] for row in rows if row["go"] and row["files"]]
    old = [row["name"] for row in rows if not row["go"] and row["days"] >= 2]
    if not go and not old:
        return ""
    return ("Working files under .ai/tmp: " + (f"{', '.join(go)} can be removed now (`devdocs.py tidy --delete`). " if go else "")
            + (f"{', '.join(old)} were not touched for two days or more: `devdocs.py tidy` says what each waits for. Tell the user, "
               "and finish or remove them; do not leave them." if old else ""))


def cmd_requirements(args: argparse.Namespace) -> int:
    """The requirements as a design needs them, so that it does not start with reading every file.

    Without a name: the areas, the actors, the glossary, and every requirement in a line. Nothing is left out of that
    list. With area codes or ids: those requirements exactly as their files hold them, without their history (who
    changed what and when), which a design does not rest on."""
    root = find_root([Path(args.root).resolve() if args.root else Path.cwd()])
    source = (root or Path.cwd()) / "docs" / "requirements" / "source"
    if root is None or not source.is_dir():
        print("no requirements here (docs/requirements/source)", file=sys.stderr)
        return 1
    items = []
    for path in sorted(source.rglob("REQ-*.json")):
        item = load_json(path)
        if isinstance(item, dict) and item.get("id"):
            items.append((path, item))
    areas = load_json(source / "areas.json")
    areas = [area for area in areas if isinstance(area, dict)] if isinstance(areas, list) else []
    if args.name:
        wanted = {name.upper() for name in args.name}
        code = lambda item: (re.match(r"REQ-([A-Z0-9]+)-", str(item["id"])) or [None, ""])[1]
        known = {str(item["id"]).upper() for _, item in items} | {code(item) for _, item in items}
        unknown = sorted(wanted - known)
        if unknown:
            print(f"no area code and no requirement id: {', '.join(unknown)}. Areas: "
                  f"{', '.join(sorted({code(item) for _, item in items}))}", file=sys.stderr)
            return 1
        out = [{"file": path.relative_to(root).as_posix(), **{key: value for key, value in item.items() if key != "history"}}
               for path, item in items if str(item["id"]).upper() in wanted or code(item) in wanted]
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print(f"{len(items)} requirements. In full (without history): requirements AREA-CODE ... or requirements REQ-... ...")
    if areas:
        print("\nareas:")
        for area in areas:
            print(f"  {area.get('code')}  {area.get('name')}: {' '.join(str(area.get('scope', '')).split())}")
    for name, label, first, second in (("actors", "actors", "name", "description"), ("glossary", "glossary (use these words)", "term", "definition")):
        entries = load_json(source / f"{name}.json")
        if isinstance(entries, list) and entries:
            print(f"\n{label}:")
            for entry in entries:
                if isinstance(entry, dict):
                    also = f" (also: {', '.join(map(str, entry['aliases']))})" if entry.get("aliases") else ""
                    print(f"  {entry.get(first)}{also}: {' '.join(str(entry.get(second, '')).split())}")
    print("\nrequirements:")
    for _, item in items:
        marks = [str(item.get("category") or ""), str(item.get("priority") or "")]
        if item.get("decisions"):
            marks.append("decisions " + ", ".join(map(str, item["decisions"])))
        if item.get("design_notes"):
            marks.append("has design notes")
        print(f"  {item['id']}  [{item.get('status', '')}]  {' '.join(str(item.get('title', '')).split())}"
              f"  ({'; '.join(mark for mark in marks if mark)})")
    return 0


def work_log(root: Path) -> str:
    """What a session is told about the work log: where it is, or that the person was not asked yet. Days older than
    the person chose to keep are removed here, once a session."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import worklog
        worklog.prune(root)
        return worklog.told(root)
    except Exception:  # noqa: BLE001 - the log is a convenience and must never block a session
        return ""


def cmd_readme(args: argparse.Namespace) -> int:
    """Write docs/README.md, or its part on what can be asked for. What a person wrote outside that part stays."""
    root = find_root([Path(args.root).resolve() if args.root else Path.cwd()])
    if root is None:
        print("no set-up project found from here", file=sys.stderr)
        return 1
    path = root / README
    before = read(path)
    write_readme(root, add=args.add)
    after = read(path)
    if not before:
        print(f"wrote {README.as_posix()}")
    elif after != before:
        print(f"{README.as_posix()}: the part on what can be asked for was written again; the rest is as it was")
    elif ASK_BEGIN not in after:
        print(f"{README.as_posix()} has no part on what can be asked for and was left alone, because people may have changed it. "
              "Tell the user, and with their word run this again with --add: the part is put at the end and nothing else changes")
    else:
        print(f"{README.as_posix()} is up to date")
    return 0


def cmd_tidy(args: argparse.Namespace) -> int:
    """Say what lies under .ai/tmp and remove what is finished. Without --delete nothing is removed."""
    root = find_root([Path(args.root).resolve() if args.root else Path.cwd()])
    if root is None:
        print("no set-up project found from here", file=sys.stderr)
        return 1
    rows = tidy_look(root)
    if not rows:
        print(f"nothing under {TMP.as_posix()}/")
        return 0
    named = set(args.name or [])
    unknown = named - {row["name"] for row in rows}
    if unknown:
        print(f"not under {TMP.as_posix()}/: {', '.join(sorted(unknown))}", file=sys.stderr)
        return 1
    removed = []
    for row in rows:
        path = root / TMP / row["name"]
        asked = row["name"] in named
        if asked and row["name"] in KEPT_BY and not row["go"]:
            print(f"refused: {TMP.as_posix()}/{row['name']} is kept by {KEPT_BY[row['name']]} and is not finished. {row['why']}", file=sys.stderr)
            return 1
        if args.delete and (row["go"] or asked):
            shutil.rmtree(path) if path.is_dir() else path.unlink()
            removed.append(row["name"])
        elif args.delete:
            for cache in row.get("caches") or []:     # never a reason to keep anything
                shutil.rmtree(root / cache, ignore_errors=True)
    for row in rows:
        print(("removed " + f"{TMP.as_posix()}/{row['name']}: {row['why']}") if row["name"] in removed else tidy_line(row))
    if not args.delete and any(row["go"] for row in rows):
        print("\nrun again with --delete to remove what can go")
    return 0


def own_name(root: Path) -> str:
    """The name this person gave for themselves on this computer (docs/local/person.json, which is never committed)."""
    data = load_json(root / OWN_NAME)
    name = data.get("name") if isinstance(data, dict) else ""
    return name.strip() if isinstance(name, str) and not not_a_name(name) else ""


def git_name(root: Path) -> str:
    try:
        done = subprocess.run(["git", "config", "user.name"], cwd=root, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return ""
    name = done.stdout.strip() if done.returncode == 0 else ""
    return "" if not_a_name(name) else name


def person(root: Path) -> str:
    """The name of the person working on this computer: the one they gave for themselves here, else the one git has for
    them. Empty when neither is known; then they are asked, once.

    Not the one who set the project up: on a team that is somebody else. Not what Subversion shows either: it knows who
    committed last, not who sits here. And never a word for a role ("developer", "user"), which names nobody."""
    return own_name(root) or git_name(root)


def tool_named(root: Path) -> list[tuple[Path, int]]:
    """Source files of the documents in which an entry names an AI tool where a person belongs, with how many."""
    def count(value) -> int:
        if isinstance(value, dict):
            return sum((1 if key in PERSON_KEYS and isinstance(item, str) and item.strip() and not_a_name(item) else count(item))
                       for key, item in value.items())
        return sum(count(item) for item in value) if isinstance(value, list) else 0
    found = []
    for path in sorted((root / "docs").rglob("*.json")) if (root / "docs").is_dir() else []:
        if {"archive", "local"} & set(path.relative_to(root).parts[:2]):
            continue
        number = count(load_json(path))
        if number:
            found.append((path, number))
    return found


def cmd_who(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.set is not None:
        if not_a_name(args.set):
            sys.exit(f"'{args.set}' is not the name of a person: it is empty, the name of an AI tool or a word for a role. Ask the user for the name "
                     "their colleagues know them by, and record that")
        path = root / OWN_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"name": args.set.strip(), "on": f"{datetime.now():%Y-%m-%d}"}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"entries made on this computer are recorded under: {args.set.strip()} (kept in {OWN_NAME.as_posix()}, which is not committed)")
    elif args.unset:
        (root / OWN_NAME).unlink(missing_ok=True)
    name, own, from_git = person(root), own_name(root), git_name(root)
    if args.set is None:
        if own:
            print(f"entries are recorded under: {own} (the name given on this computer)"
                  + (f". git has '{from_git}' for this person; say so when the user wants that one, and set it with --set" if from_git and from_git != own else ""))
        elif from_git:
            print(f"entries are recorded under: {from_git} (the name git has; 'who --set NAME' gives another one for this computer)")
        else:
            print("no name is known for the person working here. Ask them once which name entries are recorded under (the name their "
                  "colleagues know them by), and record it: devdocs.py who --set \"NAME\". Do not write a word for a role "
                  "(developer, user) or the name of a tool in its place")
    found = tool_named(root)
    if not found:
        return 0 if name else 1
    total = sum(number for _, number in found)
    if not args.fix:
        print(f"{total} entr{'y names' if total == 1 else 'ies name'} an AI tool or a role where a person belongs, in {len(found)} file(s), such as "
              f"{found[0][0].relative_to(root).as_posix()}. They were made in sessions on this computer when no name was known. With the user's "
              "word that those entries are theirs, 'devdocs.py who --fix' puts the name above there; then render the documents again")
        return 1
    if not name:
        sys.exit("nothing changed: there is no name to put there")

    field = re.compile(r'("(?:' + "|".join(PERSON_KEYS) + r')"\s*:\s*)("(?:[^"\\\\]|\\\\.)*")')

    def mend(match: re.Match) -> str:                 # the files keep their layout: only the names change
        old = json.loads(match.group(2))
        return match.group(1) + (json.dumps(name, ensure_ascii=False) if old.strip() and not_a_name(old) else match.group(2))
    for path, _ in found:
        path.write_text(field.sub(mend, path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"put {name} in {total} entr{'y' if total == 1 else 'ies'} of {len(found)} file(s). Render the documents they belong to again")
    return 0


def own_things(root: Path) -> list[str]:
    """What the project had before the skills came, and what the user decided about it (docs/devdocs.json)."""
    try:
        settings = json.loads((root / "docs" / "devdocs.json").read_text(encoding="utf-8"))
        findings = [item for item in (settings.get("existing") or {}).get("findings") or [] if item.get("decision")]
    except (OSError, ValueError, AttributeError):
        return []
    left = [item for item in findings if (item.get("done") or item.get("gone")) and item.get("note")]
    findings = [item for item in findings if not item.get("done") and not item.get("gone")]
    keep = [item for item in findings if item["decision"] == "keep"]
    take = [item for item in findings if item["decision"] == "take-over"]
    off = [item for item in findings if item["decision"] == "off"]
    if not (keep or take or off or left):
        return []
    lines = ["", "## What the project had before these skills", "",
             "The user decided this when the project was set up. Hold to it; to change it, ask the user and record the new "
             "decision with `init.py decide` of the init-dev-docs skill."]
    if keep:
        lines += ["", "**Kept as the project's own.** Do not rewrite or replace these, and do not use the skills named with them:", ""]
        lines += [f"- `{item['where']}` ({item['kind']})" + (": not used here: " + ", ".join(f"`{name}`" for name in item["unused"])
                                                              if item.get("unused") else "")
                  + (f". {item['note']}" if item.get("note") else "") for item in keep]
    if take:
        lines += ["", "**To be taken over.** Each is still where it was. When a skill writes the document on the same subject, it starts "
                  "from this material: read it, say what you take from it and where it is unclear, and name the file it came from. Once "
                  "the skill's document carries it, tell the user it can be archived or removed (`init.py decide`, then `init.py apply`):", ""]
        lines += [f"- `{item['where']}` ({item['kind']}, {item['count']} file(s))"
                  + (": for " + ", ".join(f"`{name}`" for name in item.get("touches") or []) if item.get("touches") else "")
                  + (f". {item['note']}" if item.get("note") else "") for item in take]
    if off:
        lines += ["", "**To be turned off by the user.** If one of these still acts in a session (its hook runs, its instruction "
                  "tells you to do something else than a skill does), say so to the user instead of following both:", ""]
        lines += [f"- `{item['where']}` ({item['kind']})" + (f". {item['note']}" if item.get("note") else "") for item in off]
    if left:
        lines += ["", "**No longer in the project, with a note.** Archived, removed or gone; the note says what to do with it "
                  "(where it can still be read, what it is the starting material for):", ""]
        lines += [f"- `{item['where']}` ({item['kind']}). {item['note']}" for item in left]
    return lines


def build_index(root: Path) -> str:
    items = collect(root)
    reqs = [item for item in items if item.kind == "requirement"]
    sessions = [item for item in items if item.kind == "discussion"]
    days = sorted({item.ident.split()[0] for item in sessions})
    unit = [item for item in items if item.kind == "unit" and not item.extra.get("case")]
    integration = [item for item in items if item.kind == "integration" and not item.extra.get("case")]
    system = [item for item in items if item.kind == "system" and not item.extra.get("case")]
    acceptance = [item for item in items if item.kind == "acceptance" and not item.extra.get("case")]
    notes = [item for item in items if item.kind == "meeting"]
    lines = [MARK, "", "# Working documents index", "",
             "An index of the documents under `docs/`, for finding things quickly. It is generated from the",
             "documents themselves; regenerate it instead of editing it.", "",
             "## Where things are", "",
             "| Documents | Location | Read and edit | Count |", "|---|---|---|---|"]
    if reqs:
        lines.append(f"| Requirements | `{REQUIREMENTS.as_posix()}/` | `source/**/REQ-*.json`, one file per "
                     "requirement. `requirements.html`, `requirements.md` and `md/` are generated: do not read "
                     f"them to answer a question and never edit them | {len(reqs)} |")
    flows = [item for item in items if item.kind == "process"]
    if flows:
        lines.append(f"| Business processes | `{PROCESSES.as_posix()}/` | `source/<area>/BP-*.json`, one file per "
                     "process, with its steps, who does each, and what changes from today. `processes.html`, "
                     f"`processes.md` and `md/` are generated | {len(flows)} |")
    parts = [item for item in items if item.kind == "component"]
    needed = [item for item in items if item.kind == "needed"]
    if needed:
        waiting = [item for item in needed if item.status == "waiting"]
        people: dict[str, int] = {}
        for item in waiting:
            for name in item.extra.get("waiting_on") or []:
                people[str(name)] = people.get(str(name), 0) + 1
        who = ", ".join(f"{name} {count}" for name, count in sorted(people.items(), key=lambda pair: -pair[1]))
        lines.append(f"| Decisions needed | `{REGISTER.as_posix()}/` | `source/waiting/DEC-*.json` waits for someone; "
                     "`source/settled/<year-month>/` is closed. Proposals and questions of every document, one "
                     "file each. `decisions.html` and `decisions.md` are generated "
                     f"| {len(needed)} items, {len(waiting)} waiting" + (f" ({who})" if who else "") + " |")
    if parts:
        lines.append(f"| System architecture | `{ARCHITECTURE.as_posix()}/` | `source/`: `components.json`, "
                     "`infrastructure.json`, `concerns.json` (security and operations), `costs.json`. "
                     "`architecture.html` and `architecture.md` are generated "
                     f"| {len(parts)} components |")
    work = [item for item in items if item.kind == "task"]
    if work:
        lines.append(f"| Project plan | `{PLAN.as_posix()}/` | `source/`: `phases.json`, `wbs.json` (tasks, effort in "
                     "person-months, what each is based on), `milestones.json`. `plan.html` and `plan.md` are "
                     f"generated, with the schedule worked out from them | {len(work)} tasks |")
    look = load_json(root / UI / "source" / "project.json")
    if isinstance(look, dict):
        parts = load_json(root / UI / "source" / "components.json")
        lines.append(f"| Common UI design | `{UI.as_posix()}/` | `source/`: `tokens.json` (colours, type, spacing), "
                     "`components.json` (the components in use and the rule for each), `frames.json`. `ui.css` is "
                     "the style sheet every mock-up uses; `ui.html` is the guide | "
                     f"{look.get('status') or 'draft'}, {len(parts) if isinstance(parts, list) else 0} components |")
    shown = [item for item in items if item.kind == "screen"]
    if shown:
        lines.append(f"| Screen design | `{SCREENS.as_posix()}/` | `source/<area folder>/SCR-*.json`: one file per screen "
                     "(items, actions, messages, layout). `screens.html`, `screens.md` and `screen/<id>/` (the document of "
                     f"each screen with its mock-ups) are generated | {len(shown)} screens, "
                     f"{sum(1 for item in shown if item.status == 'confirmed')} confirmed |")
    built = load_json(root / ENVIRONMENT / "source" / "project.json")
    if isinstance(built, dict):
        count = len(list((root / ENVIRONMENT / "source" / "resources").rglob("*.json")))
        lines.append(f"| Environment design | `{ENVIRONMENT.as_posix()}/` | `source/`: `project.json` (naming, how the code is set up), `scope.json`, `environments.json`, "
                     "`types/<type>.json` (the checklist of each resource type), `resources/<area>/<key>.json` (what each "
                     "resource is set to in each environment, and what the setting rests on), `access.json`, `build.json` (the build steps "
                     "with their checks), `deploy.json` (release, taking back, the releases made). `environment.html` and "
                     f"`environment.md` are generated | {built.get('status') or 'draft'}, {count} resources |")
    built = load_json(root / OPERATION / "source" / "project.json")
    if isinstance(built, dict):
        source = root / OPERATION / "source"
        count = len(list((source / "scenarios").glob("*.json")))
        lines.append(f"| Operation scenarios | `{OPERATION.as_posix()}/` | `source/`: `scenarios/S-*.json` (one situation each: a failure, a security incident or "
                     "routine work; how the cause is confirmed and the steps), `organisation.json` (roles, grades, who is called and told), `blocks/` (steps "
                     "several scenarios share), `security.json`. `operation.html`, `operation.md` and `scenario/<id>/` (the document of each scenario) "
                     f"are generated | {built.get('status') or 'draft'}, {count} scenarios |")
    built = load_json(root / API / "source" / "project.json")
    if isinstance(built, dict):
        source = root / API / "source"
        count = len(list((source / "apis").glob("*.json")))
        lines.append(f"| API design | `{API.as_posix()}/` | `source/`: `apis/API-*.json` (one API each: method and path, request, responses and errors, "
                     "the processing flow with the database access and external calls of each step, logs), `common.json` (rules, common "
                     "headers, the error and log formats), `externals.json` (outside systems the APIs call). `api.html`, `api.md`, `detail/<id>/` "
                     f"(the document of each API) and `openapi.json` are generated | {built.get('status') or 'draft'}, {count} APIs |")
    built = load_json(root / MODULES / "source" / "project.json")
    if isinstance(built, dict):
        count = sum(1 for item in items if item.kind == "module")
        lines.append(f"| Module design | `{MODULES.as_posix()}/` | `source/modules/MOD-*.json` (one module each: what it is responsible for, what it "
                     "holds, the modules it uses, and its operations with when they happen, what they take and give back, how they fail and "
                     "their steps). `modules.html`, `modules.md` and `md/<id>.md` are generated. `render_spec.py <folder> --brief` prints "
                     f"every module in a line | {count} modules |")
    tables = [item for item in items if item.kind == "entity"]
    if tables:
        lines.append(f"| Database design | `{DATABASE.as_posix()}/` | `source/<area>/<entity>.json`, one file per "
                     "entity, holding its conceptual, logical and physical definition; `project.json` has the "
                     "stage of the design and the DBMS. `database.html`, `database.md`, `database.sql` and `md/` "
                     f"are generated | {len(tables)} entities |")
    agreed = [item for item in items if item.kind == "rule"]
    if agreed or any(item.kind == "tool" for item in items):
        lines.append(f"| Working rules | `{RULES.as_posix()}/` | `source/`: `rules.json` (each rule with who agreed, and the points not decided), "
                     "`formats.json` (branch names, commit messages), `templates.json`, `tools.json` (the tools of the team, where things are, what an agent may do). "
                     "`rules.html` and `rules.md` are generated; the block in AGENTS.md or CLAUDE.md between the working-rules markers is generated from the same source "
                     f"| {sum(1 for item in agreed if item.status == 'agreed')} agreed, {sum(1 for item in agreed if item.status != 'agreed')} not yet |")
    if (root / RULES / "coding" / "source").is_dir():
        lines.append(f"| Coding rules | `{RULES.as_posix()}/coding/` | `source/targets/<key>.json`, one file per repository: the stack with versions, the commands "
                     "a change has to pass, the rules no tool checks (each with who agreed), business terms and their names in code. `coding.html` and `coding.md` are "
                     "generated; the block between the coding-rules markers in AGENTS.md or CLAUDE.md comes from the same source | |")
    sets = [item for item in items if item.kind == "code"]
    if sets:
        lines.append(f"| Code definitions | `{CODES.as_posix()}/` | `source/sets/<key>.json`, one file per code set: the one place the "
                     "values of a closed list are written (code, stored value, name, meaning, in use or retired, allowed changes). The database, "
                     "screen and API designs point to a set with `code_set`. `codes.html`, `codes.md` and `md/` are generated "
                     f"| {len(sets)} sets |")
    adopted = []
    for path in sorted((root / FORMATS).glob("*/process.md")) if (root / FORMATS).is_dir() else []:
        head = {}
        for line in read(path).split("\n---\n", 1)[0].splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                head[key.strip()] = value.strip()
        adopted.append(f"`{path.parent.name}` ({head.get('applies_to') or '?'}; {head.get('state') or '?'})")
    if adopted:
        lines.append(f"| Company formats | `{FORMATS.as_posix()}/` | `<format id>/process.md`: how a document of that kind is written in "
                     "the customer's own format, with the template beside it. Before delivering a document of a kind listed "
                     f"here, follow its process | {', '.join(adopted)} |")
    if sessions:
        lines.append(f"| AI discussion records | `{AI.as_posix()}/` | `<date>.md`: records of conversations with the assistant, written by "
                     "earlier versions of the skills. Entries of the documents still name them as their source, so they stay. "
                     f"No new ones are written | {len(days)} days, {len(sessions)} sessions |")
    if notes:
        lines.append(f"| Meeting notes | `{MEETINGS.as_posix()}/` | the files themselves | {len(notes)} |")
    for label, found, folder in (("Unit test specifications", unit, SPECS["unit"]),
                                 ("Integration test specifications", integration, SPECS["integration"]),
                                 ("System test specifications", system, SPECS["system"]),
                                 ("Acceptance test specifications", acceptance, SPECS["acceptance"])):
        if found:
            place = "<area folder>" if folder == SPECS["acceptance"] else "<CODE>"
            more = " `acceptance.html` in the base folder is the overview of all areas;" if folder == SPECS["acceptance"] else ""
            lines.append(f"| {label} | `{folder.as_posix()}/{place}/` |{more} `<CODE>.html` is the document; "
                         f"`<CODE>.md` and `md-case/` are generated from it | {len(found)} |")
    lines += ["", "## Reading ids", ""]
    if any(item.kind == "process" for item in items):
        lines.append("- `BP-<AREA>-<NNN>`: a business process, in `docs/processes/source/<area folder>/`.")
    if any(item.kind == "needed" for item in items):
        lines.append("- `DEC-<NNN>`: a proposal or a question in the decision register, `docs/decisions/source/`, "
                     "under `waiting/` or `settled/<year-month>/`. Every other document refers to it by this id.")
    if any(item.kind == "screen" for item in items):
        lines.append("- `SCR-<AREA>-<NNN>`: a screen, in `docs/design/screens/source/<area folder>/`.")
    if any(item.kind == "api" for item in items):
        lines.append("- `API-<AREA>-<NNN>`: an API, in `docs/design/api/source/apis/`.")
    if any(item.kind == "module" for item in items):
        lines.append("- `MOD-<AREA>-<NNN>`: a module, in `docs/design/modules/source/modules/`.")
    if any(item.kind == "task" for item in items):
        lines.append("- `W-<n>`, `W-<n>-<m>`: a task of the project plan, in `docs/plan/source/wbs.json`.")
    if reqs:
        lines.append("- `REQ-<AREA>-<NNN>`: a requirement. The area code never changes and names the folder, "
                     "for example `REQ-ORD-002` is in `source/order(ORD)/`, possibly inside a topic folder.")
    if sessions:
        lines.append("- `<date> D2`, `O1`, `P1`: a decision, an open question, a proposal in that day's "
                     "discussion record. Numbers run through the whole day's file.")
    if unit or integration or system or acceptance:
        lines.append("- `UT-XXXX`, `IT-XXXX` (also `ITA-`, `ITB-`, `CIT-`, `SIT-`), `ST-XXXX`, `UAT-<AREA>`: a test specification "
                     "(unit, integration, system, acceptance); with `-01` at the end, one of its cases.")
    areas = load_json(root / REQUIREMENTS / "source" / "areas.json")
    if reqs and isinstance(areas, list):
        count = Counter(item.extra["area"] for item in reqs)
        questions = Counter()
        for item in reqs:
            questions[item.extra["area"]] += item.extra["questions"]
        lines += ["", "## Requirement areas", "", "| Code | Area | Folder | Requirements | Open questions |",
                  "|---|---|---|---|---|"]
        for area in areas[:MAX_AREAS]:
            if isinstance(area, dict):
                code = str(area.get("code"))
                lines.append(f"| {code} | {area.get('name')} | `source/{area.get('folder')}({code})/` | "
                             f"{count[code]} | {questions[code]} |")
        if len(areas) > MAX_AREAS:
            lines.append(f"\nAnd {len(areas) - MAX_AREAS} more areas: see `source/areas.json`.")
    lines += ["", "## Current state", ""]
    if reqs:
        status = Counter(item.status or "none" for item in reqs)
        lines.append("- Requirements by status: " + ", ".join(f"{name} {n}" for name, n in status.most_common()))
        waiting = Counter(name for item in reqs for name in item.extra["waiting"])
        total = sum(item.extra["questions"] for item in reqs)
        lines.append(f"- Open questions of the requirements: {total}" + (" (waiting on: " + ", ".join(
            f"{name} {n}" for name, n in waiting.most_common()) + ")" if waiting else ""))
    late = stale(root)
    if late:
        documents = Counter(cite.group for cite, _ in late)
        lines.append(f"- Confirmed documents naming a requirement that changed afterwards: {len(late)} place(s) ("
                     + ", ".join(f"{name} {n}" for name, n in documents.most_common())
                     + "). List them with `devdocs.py stale` before relying on those documents.")
    if sessions:
        pending = [item.ident for item in sessions if item.status == "draft"]
        lines.append(f"- Latest discussion: {days[-1]}" + (f"; sections still in draft: {', '.join(pending)}"
                                                           if pending else ""))
    lines += ["", "## Finding things", "",
              "- **By word**: run the lookup command of the `find-dev-docs` skill, `devdocs.py find <words>`. It "
              "answers with ids, titles, states and paths in a few lines. Open only the files it names.",
              "- **By id**: go straight to the file, using the patterns above.",
              "- **Why something was decided**: the requirement's `history` gives what each change was based "
              "on, and the item of the decision register gives who decided, when and why. Where a change rests on a "
              "meeting, follow it to the meeting notes.",
              "- **What a change touches**: before changing a requirement, and after one changed, run "
              "`devdocs.py impact <REQ id>`: it lists every document, task and register item that names it, "
              "and which of them were confirmed before its last change.",
              "- **What is not current**: a requirement with status `retired`, and a discussion section whose "
              "heading carries `[draft]` (not confirmed by the user yet), do not describe what is agreed now. "
              "Say so when you cite one."]
    lines += ["", "## Whose name an entry carries", "",
              "Every entry you write into a document names a person: `by` of a history entry, of a decision, of a confirmation, "
              "the author of a record. That person is the one you are working for in this session, under the name they gave "
              "for themselves on this computer, or else the one git has for them (`devdocs.py who` prints it; the session "
              "start tells you). When no name is known, ask them once which name to record under and keep it with "
              "`devdocs.py who --set \"NAME\"`; it stays the same when version control is set up later. Never write there "
              "the name of an AI tool (Claude, Codex, Gemini, \"AI\", \"assistant\") or a word for a role (\"developer\", "
              "\"user\"): neither says whose work an entry is. What someone else said is recorded under the name of who "
              "said it, as before."]
    lines += ["", "## A job that may stop at any moment", "",
              "A session can end without warning: the usage runs out, the connection drops, the window closes. Nobody can be "
              "asked to save first. So a job of more than three steps is written down before it starts and kept as it goes:",
              "",
              "- Before the first step: `devdocs.py work start <name> --goal \"...\" --step \"...\" --step \"...\"`, one step per "
              "thing that leaves a result on disk (one screen, one area, one document).",
              "- After each step, before the next: `devdocs.py work done <name> S03`. A step is done when its files are "
              "written and rendered, not when you have decided how to do it.",
              "- The moment the user decides or tells you something that is not in a document yet, and the moment you find "
              "something the next step depends on: `devdocs.py work note <name> --note \"...\"`. Then put it where it belongs.",
              "- When all is done: `devdocs.py work close <name>`. A job the user ends early is closed with `--note` saying why.",
              "",
              "A job that keeps a list of its own needs no second one: the upgrade (`upgrade.py`), the survey of a project. A "
              "job of one to three steps needs none either. Close a job when it is done: a plan left open is told to every "
              "session after this one.",
              "",
              "The plan is in `.ai/plans/` (`<name>.json`, and `<name>.md` for the user to read) and is never committed; a "
              "closed plan is kept under `.ai/plans/done/`. Every document a renderer writes is noted in "
              "`.ai/plans/journal.jsonl` by the renderer itself. The next session is told what is unfinished when it "
              "starts, with what was written meanwhile. Do not keep the plan only in the conversation or in a to-do list of the tool: neither is there after a stop.",
              f"The command is `python3 {Path(__file__).resolve()} work ...`."]
    lines += ["", "## Working files are removed when their work is in the documents", "",
              "A file you need only while a job is under way (a script you wrote to change many documents, a draft, a list of "
              "candidates, a prompt for a worker) goes into `.ai/tmp/<name of the job>/`, the name of its plan. Nowhere else, and "
              "not loose in `.ai/tmp/`.",
              "",
              "- **Remove a working file the moment its result is in a document.** A script that has run and whose changes are "
              "rendered is removed then, not at the end of the session. Do not keep it in case it is needed again.",
              "- Closing the job (`devdocs.py work close <name>`) removes its folder. A job is not done while its working "
              "files lie about.",
              "- What a skill keeps there itself (the answers of the user, the list of an upgrade, the survey) is removed by "
              "that skill's own command when its work is applied. Run that command when the work is applied; do not leave "
              "the last step out.",
              "- Before you tell the user a job is finished: `devdocs.py tidy`. It says what lies there, whether it may go and "
              "why. `devdocs.py tidy --delete` removes what is finished and nothing else.",
              "- Never remove what is not applied yet: an answer of the user, a list with open work. Finish it or ask."]
    lines += ["", "## What the user tells you they want is decided", "",
              "The user is the one who decides, unless the project names another party for the matter. When they tell you "
              "what they want, it is decided, however gently it is put: \"I'd like it this way\", \"this would be better\", "
              "\"let's go with that\", and what these are in their own language. People seldom give orders. Do not wait for "
              "\"do it\", do not ask them to confirm their own words, and do not leave what they said as a draft, a proposal "
              "or a waiting item. Record it, act on it, and say in a line what you recorded, so that a misreading is caught.",
              "",
              "- Not decided: what they said they still think over; an option they only weighed; a question they asked "
              "back; a matter another party must decide.",
              "- What **you** proposed is not decided by their silence. It is decided by their yes in any form.",
              "- An answer in the decision register is applied, not asked again (track-decisions).",
              "- When a statement could be read either way and a wrong reading would cost real work, ask once and say "
              "what depends on it. Otherwise take it as decided and say so."]
    lines += ["", "## What you call open is in the decision register", "",
              "Before you tell the user that something is open, undecided, to be settled later or waiting for someone, in "
              "whatever words and in whichever skill, it has an item in the decision register (track-decisions): add it in "
              "the same turn and say its id with it. That holds for a remark in passing and for the list of open points at "
              "the end of a piece of work alike. What the user answers on the spot needs no item: ask, and record the "
              "answer. Do not call a thing open and leave it only in the conversation; the user looks for it in the "
              "register and it is not there.",
              "",
              "An item is one question that the project has to settle and that only a person can settle. So: one matter to "
              "an item, never a list of values to approve in one go; what a requirement already answers is designed, not "
              "asked; a value the design can set (rows on a page, a date format, a default order, a time limit: put right "
              "later by changing one line of the design) is set and written into the design, not asked, also when no "
              "requirement states it; what differs from person to person or from computer to computer (a name, an account, a setting of "
              "one's own) is not a decision of the project and is never an item; and an item holds no name of a person and "
              "nothing personal beyond who has to answer. An item that should not have been one is made void with the "
              "skill, on the user's word; a void number is never a basis for anything."]
    lines += ["", "## How an entry of a change history is worded", "",
              "The `change` of a history entry, in every document, says what is different in the document now. It does not tell "
              "what you did. Write the thing that changed and the result as a short phrase without a verb of doing, in the "
              "language of the document:",
              "",
              "- The first entry of a document is one word for \"new\" (Korean: `신규 작성`). Not \"written for the first time\", "
              "and not where the content came from.",
              "- Not a story of the work: no \"moved\", \"wrote\", \"added\" as a sentence about yourself, no \"reflected the "
              "review\", no order in which things were done. `6 modules added. Wording review applied.` and not \"moved the "
              "whole draft over and wrote 6 modules\".",
              "- One change is one line. Several changes in one entry are written on lines of their own inside the same "
              "`change` text (a line break in the JSON string): a heading line for each kind (added, changed, removed, in the "
              "language of the document) and under it one line for each thing, starting with `- ` and naming the thing with "
              "its id. The page shows the headings in bold and the lines as a list. A line under \"changed\" says what is "
              "different now, not only that the thing changed: `- cart (MOD-CRT-001): quantity limit added`.",
              "- Where a document takes its changes as a list (`changes` in the test specifications, the API and the screen "
              "design), each line is one item of that list, in the same wording.",
              "- A value that changed is written `before → after`.",
              "- Why it changed and on whose word are in the fields for the source and the person, not in this text."]
    lines += ["", "## A project designs what it has", "",
              "The skills do not assume a kind of software. A project has the design documents its product calls for and no "
              "others: screen design where a person looks at and operates a screen (a page, a window, a display, a device), "
              "API design where one program calls another (over HTTP or not), database design where data is kept in a "
              "relational database, module design where a program has work of its own to do inside, business processes where "
              "people's work changes. A document that is absent is not a gap "
              "to fill: do not start one because a list names it, and do not ask the user about a thing the product does not "
              "have. When what must be designed fits no skill, say so and ask where to record it; do not press it into the "
              "form of another document."]
    lines += ["", "## Where a decision lives", "",
              "When the user decides something, in the same turn: settle the item in the decision register if it was waiting "
              "there, or add it there as settled; and write it into every document it changes (the requirement it adds or "
              "changes, the design it fixes), with the reason. A document that gives a decision as its basis names the "
              "decision (DEC-...) or the requirement (REQ-...). A value of a design (a size, a colour) the user chose is "
              "recorded where the value is; it needs no entry of its own."]
    lines += ["", "## A conversation with you is not a meeting", "",
              "Whatever is said between the user and you while work goes on is working talk, however long it is and whatever it "
              "is about. It leaves no record of its own: no file under `docs/meetings/ai/`, no minutes, no notes of the "
              "conversation. What comes out of it goes straight to where it belongs, in the turn it is said:",
              "",
              "- What the user decides: into the requirement or the item of the decision register, with the source "
              "`{ \"kind\": \"interview\", \"label\": \"Conversation with <their name>, <the day>\" }`, and the reason in the entry itself.",
              "- What is left open: an item of the decision register (see above).",
              "- What another party decided and the user passes on: the same, under the name of that party as the one who "
              "decided, and the user as the one who reported it.",
              "",
              "Meeting notes (`docs/meetings/<date>-<words>.md`) are for a meeting that took place between people, when the user "
              "tells you what was said there or gives you its notes (discuss-requirements writes them). What the user adds "
              "afterwards in conversation with you is not part of that meeting: it has the conversation as its source, so that "
              "it can be told later what the other side said and what was decided here.",
              "",
              f"Records under `{AI.as_posix()}/` written by earlier versions stay where they are and stay valid as the source of "
              "the entries that name them. Do not add to them."]
    lines += ["", "## Who asked for it", "",
              "The name on an entry says who was working. It does not say whose idea a thing was. A value, an option or a "
              "change that you came up with is yours: say so in the sentence that describes it (the text of the basis, the "
              "summary, the change), as \"proposed by the AI assistant, not asked for\", and say \"I proposed\" to the user. "
              "The name fields do not change for this: `by` and every other field that names a person still hold the "
              "person you work for, never an AI tool. Write or say that the user asked for, chose or decided something only when a "
              "record holds their own words for it, and name that record. A proposal found in a document without such a "
              "record was not asked for by the user, whoever's name stands on the entry: do not hand it back to them as "
              "\"what you asked for\", and do not make them choose between it and what they have. Take it back, say so in "
              "one sentence, and go on."]
    lines += ["", "## How you ask the user", "",
              "One question at a time, and wait for the answer. When the tool has a way to put a question with answers to pick "
              "from (`AskUserQuestion` in Claude Code, `ask_user` in Gemini CLI, `request_user_input` in Codex where the mode offers it, the question dialog of Antigravity), use it instead of a list of questions in the text. A question has its "
              "context right beside it (what it is about, why it has to be decided, what depends on it) and offers answers that "
              "differ in substance, each with what follows from it; \"as shown\" against \"something else\" is not a choice. "
              "Long material to be read goes into the document and is rendered; in the chat, say where it is and what to look "
              "at. Never send the draft and several questions in one long message."]
    lines += ["", "## The words you use", "",
              "The instructions of these skills are in English; the user and the documents are not. When you speak to the user "
              "or write a document, say the thing in the words a person of that language and trade would use for it. Do not "
              "carry an English turn of phrase from the instructions over word for word (a function \"hung on\" a requirement, "
              "a document that \"follows\"): name the relation plainly, such as which requirement a function is for. If a "
              "sentence would make a native reader stop and wonder what it means, write it again."]
    named = tool_named(root)
    if named:
        lines += ["", f"**{sum(number for _, number in named)} entries in {len(named)} file(s) name an AI tool where a person "
                  "belongs.** Tell the user, and with their word run `devdocs.py who --fix` and render those documents again."]
    lines += own_things(root)
    if reqs:
        lines += ["", "## When you write code here", "",
                  "Asked to implement, build, fix or change something in this project, the work has three parts, "
                  "and the user does not have to ask for each:", "",
                  "1. **Before**: look up the requirements and the designs the work rests on (`devdocs.py find`), "
                  "read their sources, and say which ones you build from. What they do not settle is a question "
                  "for the user, not a guess. When such a point needs an answer from someone else (the "
                  "customer, another team), name it to the user and ask whether it belongs in the decision "
                  "register; register it with the `track-decisions` skill only after the user says yes.",
                  "2. **While**: follow the working rules and the coding rules of the project where they exist "
                  f"(`{RULES.as_posix()}/`)." if (root / RULES).is_dir() else
                  "2. **While**: follow the rules the project has for branches, commits and code.",
                  "3. **After**: finish with the `finish-implementation` skill, in the same turn as the code: it "
                  "checks each acceptance criterion against the code, records on the requirements what is built "
                  "and in which files, and names the test specifications and designs to update. Do not report "
                  "the work as done before that."]
    return "\n".join(lines) + "\n"


NAV = Path("docs") / "index.html"
NAV_MARK = "<!-- dev-docs:navigation -->"
# The pages of one document fold in the menu. A list longer than this starts folded.
NAV_FOLD = 8
NAV_TESTS = ("unit", "integration", "system", "acceptance")
NAV_ORDER = ("plan", "requirements", "decisions", "rules", "design", "test", "meetings")
# The main page of each kind of document: the skill that renders it, the label that names the kind there, and that
# name in three languages for when the skill is not installed beside this one. An entry of the menu is the name of the
# kind, the same in every project, and not the title somebody gave the document (tools/list_names.py keeps the names
# here equal to the labels).
NAV_KINDS = {
    "plan/plan.html": ("write-project-plan-html", "document", {"en": "Project plan", "ko": "프로젝트 일정 계획", "ja": "プロジェクト計画"}),
    "requirements/requirements.html": ("write-requirements-spec-html", "kind", {"en": "Requirements Specification", "ko": "요구사항 정의서", "ja": "要件定義書"}),
    "decisions/decisions.html": ("track-decisions", "document", {"en": "Decisions needed", "ko": "결정 필요 사항", "ja": "決定が必要な事項"}),
    "rules/rules.html": ("define-working-rules", "document_kind", {"en": "Working rules", "ko": "작업 규칙", "ja": "作業ルール"}),
    "rules/coding/coding.html": ("define-coding-rules", "document_kind", {"en": "Coding rules", "ko": "코딩 규칙", "ja": "コーディングルール"}),
    "processes/processes.html": ("write-business-process-html", "document", {"en": "Business Processes", "ko": "업무 프로세스 정의서", "ja": "業務プロセス定義書"}),
    "design/architecture/architecture.html": ("write-system-architecture-html", "document", {"en": "System architecture design", "ko": "시스템 아키텍처 설계서", "ja": "システムアーキテクチャ設計書"}),
    "design/database/database.html": ("write-database-design-html", "document", {"en": "Database Design", "ko": "데이터베이스 설계서", "ja": "データベース設計書"}),
    "design/codes/codes.html": ("write-code-definitions-html", "document_kind", {"en": "Code definitions", "ko": "코드 정의서", "ja": "コード定義書"}),
    "design/ui/ui.html": ("define-ui-design", "document", {"en": "Common UI design", "ko": "공통 UI 디자인", "ja": "共通UIデザイン"}),
    "design/screens/screens.html": ("write-screen-design-html", "document", {"en": "Screen design", "ko": "화면 설계", "ja": "画面設計"}),
    "design/api/api.html": ("write-api-design-html", "document", {"en": "API design", "ko": "API 설계", "ja": "API設計"}),
    "design/modules/modules.html": ("write-module-design-html", "document_kind", {"en": "Module design", "ko": "모듈 설계", "ja": "モジュール設計"}),
    "design/environment/environment.html": ("write-environment-design-html", "document", {"en": "Environment design", "ko": "환경 구축 설계", "ja": "環境構築設計"}),
    "design/operation/operation.html": ("write-operation-scenario-html", "document", {"en": "Operation scenarios", "ko": "운영 시나리오", "ja": "運用シナリオ"}),
    "test/acceptance/acceptance.html": ("write-acceptance-test-spec-html", "uat_index", {"en": "Acceptance test overview", "ko": "인수 테스트 전체 목록", "ja": "受入テスト全体一覧"}),
}
# The head of the menu while no name of the project is recorded: a word that names no project.
NAV_HEAD = {"en": "Documents", "ko": "문서", "ja": "文書", "de": "Dokumente", "es": "Documentos", "fr": "Documents", "id": "Dokumen",
            "it": "Documenti", "pt": "Documentos", "ru": "Документы", "vi": "Tài liệu", "zh": "文档", "zh-TW": "文件"}
NAV_PAGE = """<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
__MARK__
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--ink:#18222d;--muted:#5d6b78;--line:#cdd6dc;--head:#e8eef0;--group:#f3f6f7;--paper:#fff;--bg:#f5f7f8;--accent:#0b6b5d}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{display:flex;font:14px/1.5 system-ui,-apple-system,"Segoe UI","Noto Sans KR","Noto Sans JP",sans-serif;color:var(--ink);background:var(--bg)}
nav{width:272px;flex:none;overflow:auto;background:var(--paper);border-right:1px solid var(--line);padding:16px 0 24px}
nav h1{font-size:15px;margin:0 16px 12px;line-height:1.35}
nav h2{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:16px 16px 4px;font-weight:600}
nav a{display:block;padding:5px 16px;color:var(--ink);text-decoration:none;border-left:3px solid transparent;overflow-wrap:anywhere}
nav a.sub{padding-left:30px;font-size:13px;color:var(--muted)}
nav a:hover{background:var(--group)}
nav a.on{border-left-color:var(--accent);background:var(--head);color:var(--ink);font-weight:600}
nav a.on2{border-left-color:var(--muted);background:var(--group)}
nav input{display:block;width:calc(100% - 32px);margin:0 16px 4px;padding:5px 8px;font:inherit;font-size:13px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:4px}
nav input:focus{outline:0;border-color:var(--accent)}
nav details>summary{display:flex;gap:6px;align-items:baseline;padding:4px 16px 4px 30px;font-size:12px;color:var(--muted);cursor:pointer;list-style:none;user-select:none}
nav details>summary::-webkit-details-marker{display:none}
nav details>summary::before{content:"\\25B8";flex:none;width:10px}
nav details[open]>summary::before{content:"\\25BE"}
nav details>summary:hover{background:var(--group)}
nav details>summary i{font-style:normal;margin-left:auto;font-variant-numeric:tabular-nums}
nav details.has>summary{color:var(--ink);font-weight:600}
nav details a.sub{padding-left:46px}
nav [hidden]{display:none}
nav p{margin:8px 16px;font-size:13px;color:var(--muted)}
main{flex:1;display:flex;min-width:0}
section{flex:1;display:flex;flex-direction:column;min-width:0;border-left:1px solid var(--line)}
section:first-child{border-left:0}
section[hidden]{display:none}
header{display:flex;align-items:center;gap:8px;padding:6px 12px;background:var(--paper);border-bottom:1px solid var(--line);border-top:3px solid transparent;min-height:40px}
section.active header{border-top-color:var(--accent)}
header b{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px}
header a,header button{font:inherit;font-size:15px;line-height:1;color:var(--muted);background:none;border:1px solid var(--line);border-radius:4px;padding:4px 8px;cursor:pointer;text-decoration:none}
header a:hover,header button:hover{color:var(--accent);border-color:var(--accent)}
iframe{flex:1;width:100%;border:0;background:var(--paper)}
@media (max-width:760px){body{flex-direction:column}nav{width:auto;max-height:38%;border-right:0;border-bottom:1px solid var(--line)}main{flex-direction:column}section{border-left:0;border-top:1px solid var(--line)}}
@media print{nav,header{display:none}}
</style>
</head>
<body>
<nav>
<h1>__TITLE__</h1>
<input type="search" id="find" placeholder="&#8981;" aria-label="Find a document by its number, its name or its path" autocomplete="off">
<p id="none" hidden>&#8709;</p>
__LINKS__
</nav>
<main>
<section id="p0" class="active"><header><b></b><button type="button" id="split" title="&#9707;" aria-label="Two documents side by side">&#9707;</button><a target="_blank" rel="noopener" title="&#8599;" aria-label="Open in a new tab">&#8599;</a></header><iframe title=""></iframe></section>
<section id="p1" hidden><header><b></b><button type="button" id="close" title="&#10005;" aria-label="Close this side">&#10005;</button><a target="_blank" rel="noopener" title="&#8599;" aria-label="Open in a new tab">&#8599;</a></header><iframe title=""></iframe></section>
</main>
<script>
(function () {
  var links = Array.prototype.slice.call(document.querySelectorAll("nav a"));
  var panes = [document.getElementById("p0"), document.getElementById("p1")];
  var shown = ["", ""], active = 0;
  // A document with many pages (one page a screen, a test specification, a meeting) has them in a list that folds, so
  // that a hundred pages of one kind do not push every other document out of sight. A long list starts folded. What the
  // reader opened or closed is kept for this browser; the list that holds the page on show opens by itself.
  var folds = Array.prototype.slice.call(document.querySelectorAll("nav details"));
  var kept = {}, store = "devdocs-nav:" + location.pathname;
  try { kept = JSON.parse(localStorage.getItem(store) || "{}") || {}; } catch (error) { kept = {}; }
  folds.forEach(function (fold) {
    if (typeof kept[fold.dataset.key] === "boolean") { fold.open = kept[fold.dataset.key]; }
    fold.addEventListener("toggle", function () {
      // The event comes after the change, so a change made here is told apart by its mark, not by the moment.
      if (fold.dataset.self === String(fold.open)) { delete fold.dataset.self; return; }
      delete fold.dataset.self;
      delete fold.dataset.forPage;
      if (find.value) { return; }
      kept[fold.dataset.key] = fold.open;
      try { localStorage.setItem(store, JSON.stringify(kept)); } catch (error) { /* a browser that keeps nothing */ }
    });
  });
  function set(fold, open) { if (fold.open !== open) { fold.dataset.self = String(open); fold.open = open; } }
  var find = document.getElementById("find"), before = null;
  function sift() {
    var words = find.value.toLowerCase().split(/\\s+/).filter(Boolean), any = false;
    if (words.length && !before) { before = folds.map(function (fold) { return fold.open; }); }
    links.forEach(function (a) {
      var text = (a.textContent + " " + decodeURI(a.getAttribute("href"))).toLowerCase();
      a.hidden = !words.every(function (word) { return text.indexOf(word) >= 0; });
      any = any || !a.hidden;
    });
    folds.forEach(function (fold, i) {
      var left = !!fold.querySelector("a:not([hidden])");
      fold.hidden = !left;
      if (words.length) { set(fold, left); } else if (before) { set(fold, before[i]); }
    });
    // The reader may have opened another page while searching: its list opens again once the search is cleared.
    if (!words.length) { before = null; paint(); }
    Array.prototype.forEach.call(document.querySelectorAll("nav h2"), function (head) {
      var node = head.nextElementSibling, left = false;
      while (node && node.tagName !== "H2") {
        left = left || (node.tagName === "A" ? !node.hidden : (node.tagName === "DETAILS" && !node.hidden));
        node = node.nextElementSibling;
      }
      head.hidden = !left;
    });
    document.getElementById("none").hidden = any;
  }
  find.addEventListener("input", sift);
  find.addEventListener("keydown", function (event) { if (event.key === "Escape") { find.value = ""; sift(); } });
  function known(path) { return links.some(function (a) { return a.getAttribute("href") === path; }); }
  function paint() {
    links.forEach(function (a) {
      var path = a.getAttribute("href");
      a.className = (a.dataset.sub ? "sub " : "") + (path === shown[active] ? "on" : (!panes[1].hidden && path === shown[1 - active] ? "on2" : ""));
    });
    folds.forEach(function (fold) {
      var inside = Array.prototype.map.call(fold.querySelectorAll("a.on, a.on2"), function (a) { return a.getAttribute("href"); }).join("|");
      var holds = !!inside;
      fold.classList.toggle("has", holds);
      if (find.value) { return; }
      // The list that holds the page on show opens for it, and folds again when the reader goes elsewhere, unless the
      // reader opened it by hand. A list the reader folded while its page is on show stays folded.
      if (holds && !fold.open && fold.dataset.held !== inside) { set(fold, true); fold.dataset.forPage = "1"; }
      if (!holds && fold.open && fold.dataset.forPage) { set(fold, false); delete fold.dataset.forPage; }
      if (holds) { fold.dataset.held = inside; } else { delete fold.dataset.held; }
    });
    panes.forEach(function (pane, i) { pane.className = i === active && !panes[1].hidden ? "active" : (panes[1].hidden ? "active" : ""); });
    location.replace("#" + encodeURI(shown[0]) + (panes[1].hidden || !shown[1] ? "" : "|" + encodeURI(shown[1])));
  }
  function show(i, path) {
    if (!known(path)) { return; }
    var link = links.filter(function (a) { return a.getAttribute("href") === path; })[0];
    shown[i] = path;
    panes[i].querySelector("iframe").src = path;
    panes[i].querySelector("iframe").title = link.textContent;
    panes[i].querySelector("b").textContent = link.textContent;
    panes[i].querySelector("header a").href = path;
  }
  links.forEach(function (a) {
    a.addEventListener("click", function (event) {
      if (event.metaKey || event.ctrlKey || event.shiftKey) { return; }
      event.preventDefault();
      show(active, a.getAttribute("href"));
      paint();
    });
  });
  panes.forEach(function (pane, i) { pane.querySelector("header").addEventListener("click", function () { active = i; paint(); }); });
  document.getElementById("split").addEventListener("click", function (event) {
    event.stopPropagation();
    panes[1].hidden = false;
    active = 1;
    if (!shown[1]) { show(1, shown[0]); }
    paint();
  });
  document.getElementById("close").addEventListener("click", function (event) {
    event.stopPropagation();
    panes[1].hidden = true;
    active = 0;
    paint();
  });
  // A link inside a document leads to another document without this page being asked. The document says where it
  // goes (a page opened as a file may not be read from here), and the name and the button of its side follow.
  window.addEventListener("message", function (event) {
    var data = event.data, i = -1, target;
    if (!data || typeof data.devdocsGo !== "string") { return; }
    panes.forEach(function (pane, n) { if (pane.querySelector("iframe").contentWindow === event.source) { i = n; } });
    if (i < 0) { return; }
    try { target = new URL(data.devdocsGo); } catch (error) { return; }
    var base = new URL(".", location.href).href, whole = target.href.split("#")[0];
    if (whole.indexOf(base) !== 0) { return; }
    var path = decodeURI(whole.slice(base.length));
    var link = links.filter(function (a) { return decodeURI(a.getAttribute("href")) === path; })[0];
    if (!link) { return; }
    shown[i] = link.getAttribute("href");
    panes[i].querySelector("iframe").title = link.textContent;
    panes[i].querySelector("b").textContent = link.textContent;
    panes[i].querySelector("header a").href = link.getAttribute("href") + target.hash;
    paint();
  });
  var start = decodeURI(location.hash.slice(1)).split("|");
  if (links.length) {
    show(0, known(start[0]) ? start[0] : links[0].getAttribute("href"));
    if (start[1] && known(start[1])) { panes[1].hidden = false; show(1, start[1]); }
    paint();
    var first = document.querySelector("nav a.on");
    if (first && first.scrollIntoView) { first.scrollIntoView({block: "nearest"}); }
  }
}());
</script>
</body>
</html>
"""


def documents_lang(root: Path) -> str:
    settings = load_json(root / "docs" / "devdocs.json")
    return settings["lang"] if isinstance(settings, dict) and isinstance(settings.get("lang"), str) and settings["lang"] else "en"


def kind_name(path: str, lang: str) -> str:
    """The name of the kind of document whose main page this is, in the language of the documents. Empty for any other
    page, and for a language neither the skill nor this script has the name in: such a page keeps its own title."""
    found = NAV_KINDS.get(path)
    if not found:
        return ""
    skill, key, names = found
    for name in dict.fromkeys((lang, lang.split("-")[0])):
        if not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z]{2,4})?", name):
            continue
        labels = load_json(Path(__file__).resolve().parents[2] / skill / "labels" / f"{name}.json")
        if isinstance(labels, dict) and isinstance(labels.get(key), str) and labels[key].strip():
            return labels[key].strip()
    return names.get(lang) or names.get(lang.split("-")[0]) or ""


def project_name(root: Path) -> str:
    """The name of the project as the user gave it (docs/devdocs.json). Empty until somebody was asked."""
    settings = load_json(root / "docs" / "devdocs.json")
    project = settings.get("project") if isinstance(settings, dict) else None
    name = project.get("name") if isinstance(project, dict) else None
    return " ".join(name.split()) if isinstance(name, str) else ""


def named_as(root: Path) -> tuple[dict[str, list[str]], dict[str, str]]:
    """What the documents call the project. The title of a document is written for that document alone, so the name of
    the project may stand in it in several wordings. Returns each wording with the documents that carry it, and the
    title of each document. A wording is the title without the name of its kind, or what stands before a colon; a title
    that is neither counts with a wording it begins with, and is left out when it begins with none: nothing is
    guessed from it."""
    lang = documents_lang(root)
    titles, sure, rest = {}, {}, {}
    for path, (_, _, names) in NAV_KINDS.items():
        folder = path.rsplit("/", 1)[0]
        data = load_json(root / "docs" / folder / "source" / "project.json")
        title = " ".join(data["title"].split()) if isinstance(data, dict) and isinstance(data.get("title"), str) else ""
        if not title:
            continue
        titles[folder] = title
        kinds = sorted({kind_name(path, lang), *names.values()} - {""}, key=len, reverse=True)
        cut = next((title[:-len(kind)] for kind in kinds if title.casefold().endswith(kind.casefold())), None)
        if cut is None and ":" in title:
            cut = title.rsplit(":", 1)[0]
        if cut is None:
            rest[folder] = title
        elif cut.strip(" :-|/,"):
            sure.setdefault(cut.strip(" :-|/,"), []).append(folder)
    for folder, title in rest.items():
        for wording in sorted(sure, key=len, reverse=True):
            if title.casefold().startswith(wording.casefold()):
                sure[wording].append(folder)
                break
    return sure, titles


def project_unnamed(root: Path) -> str:
    """What a session is told while no name of the project is recorded: the wordings the documents carry, to be shown
    to the user. The script chooses none of them."""
    if project_name(root) or not isinstance(load_json(root / "docs" / "devdocs.json"), dict):
        return ""
    wordings, _ = named_as(root)
    shown = sorted(wordings.items(), key=lambda pair: (-len(pair[1]), pair[0]))[:4]
    carried = ("The documents carry " + "; ".join(f'"{wording}" ({len(folders)})' for wording, folders in shown) + ". Show the user these and ask "
               if shown else "Ask the user ")
    return ("No name of the project is recorded, so the page that lists the documents (docs/index.html) has none at its head. " + carried
            + "what the project is called. Do not choose a name yourself, and do not take the name of the folder or of the repository. "
            f'Record the answer: python3 "{Path(__file__).resolve()}" project --set "NAME"')


def nav_documents(root: Path) -> list[tuple[str, str, str, bool]]:
    """(group, path below docs/, name, nested) for every rendered document: each HTML page that is not a mock-up. The
    main page of a document is named by its kind; every other page by the title it has (the number and name of a
    screen, a test specification, an API)."""
    docs, found, lang = root / "docs", [], documents_lang(root)
    for path in sorted(docs.rglob("*.html")) if docs.is_dir() else []:
        parts = path.relative_to(docs).parts
        if len(parts) < 2 or parts[0] in ("archive", "local") or "mock" in parts or "assets" in parts or "source" in parts:
            continue
        title = kind_name("/".join(parts), lang)
        if not title:
            match = re.search(r"<title[^>]*>(.*?)</title>", read(path)[:4000], re.S | re.I)
            title = re.sub(r"\s+", " ", unescape(match.group(1))).strip() if match else ""
        found.append((parts[0], "/".join(parts), title or path.stem, len(parts) > 3))
    order = {name: number for number, name in enumerate(NAV_ORDER)}
    # The pages of a document (one screen, one test specification) stand right under their document, not after the last
    # document of the group. A document is the folder two levels down (design/screens) or, at the top, one (requirements).
    owner = lambda row: "/".join(row[1].split("/")[:2 if row[1].count("/") >= 2 else 1])
    # The four kinds of test stand in the order they are run in, not in that of the alphabet.
    stage = lambda row: NAV_TESTS.index(owner(row).split("/")[-1]) if owner(row).split("/")[-1] in NAV_TESTS else 0
    return sorted(found, key=lambda row: (order.get(row[0], len(order)), row[0], stage(row), owner(row), row[3], row[1]))


def build_nav(root: Path) -> str:
    """One page to move between the rendered documents, with two of them side by side when wanted."""
    documents = nav_documents(root)
    if not documents:
        return ""
    lang = documents_lang(root)
    # The head is the name the user gave the project. Until they were asked it names no project: the title of one
    # document and the name of the folder are both somebody's guess.
    name = project_name(root) or NAV_HEAD.get(lang) or NAV_HEAD.get(lang.split("-")[0]) or NAV_HEAD["en"]
    links, group, fold = [], None, None

    def close() -> None:
        nonlocal fold
        if fold:
            key, pages = fold
            start = " open" if len(pages) <= NAV_FOLD else ""
            links.append(f'<details data-key="{escape(key, quote=True)}"{start}><summary>{escape(key.split("/")[-1])}'
                         f"<i>{len(pages)}</i></summary>")
            links.extend(pages)
            links.append("</details>")
        fold = None

    for folder, path, title, nested in documents:
        owner = "/".join(path.split("/")[:2 if path.count("/") >= 2 else 1])
        if fold and (not nested or fold[0] != owner):
            close()
        if folder != group:
            links.append(f"<h2>{escape(folder)}</h2>")
            group = folder
        sub = ' data-sub="1" class="sub"' if nested else ""
        link = f'<a href="{escape(quote(path), quote=True)}"{sub} title="{escape(path, quote=True)}">{escape(title)}</a>'
        if nested:
            fold = fold or (owner, [])
            fold[1].append(link)
        else:
            links.append(link)
    close()
    return (NAV_PAGE.replace("__MARK__", NAV_MARK).replace("__LANG__", escape(lang, quote=True))
            .replace("__TITLE__", escape(name)).replace("__LINKS__", "\n".join(links)))


def write_nav(root: Path) -> bool:
    """Write docs/index.html if it changed. A page of that name which is not this one is left alone."""
    path, text = root / NAV, build_nav(root)
    old = read(path)
    if not text or old == text or (old and NAV_MARK not in old):
        return False
    path.write_text(text, encoding="utf-8")
    return True


README = Path("docs") / "README.md"
README_TEXT = {
    "en": """# Project documents

The working documents of this project. The skills of the dev-docs plugin write them.

## Reading the documents

- Open `index.html` in a browser. It lists every document and shows two side by side when wanted.
- In each document folder, the `.html` file is the page to read, the `.md` file holds the same content as text, and
  `source/` holds the source (JSON). The pages are made from the source, so do not edit them by hand. Tell the AI
  what should change.

## Answering the decision register on the page

- Tell the AI: "I want to answer the decision register on the page." It starts a small server that only this computer
  can reach and gives you an address. Open the decision register through that address, pick or write your answers
  and save them.
- Then tell the AI: "I answered on the page. Apply the answers."
- A page opened as a file shows no answer fields. They appear only through that address.

## What else is here

- `INDEX.md`: the index the AI reads to find documents.
- `devdocs.json`: the settings of the documents (language, which skills are on).
- `local/`: material that is not shared. It is not committed.
""",
    "ko": """# 프로젝트 문서

이 프로젝트의 작업 문서입니다. dev-docs 플러그인의 스킬이 작성합니다.

## 문서 보기

- `index.html`을 브라우저로 엽니다. 모든 문서가 목록으로 나오고, 필요하면 두 문서를 나란히 볼 수 있습니다.
- 문서 폴더마다 `.html`은 읽는 화면이고, `.md`는 같은 내용의 텍스트이며, `source/`는 원본(JSON)입니다.
  화면은 원본에서 만들어지므로 직접 고치지 않습니다. 고칠 내용은 AI에게 말합니다.

## 결정 대장에 화면에서 답하기

- AI에게 "결정 대장에 화면에서 답하고 싶어"라고 말합니다. AI가 이 컴퓨터에서만 접속되는 작은 서버를 켜고 주소를
  알려 줍니다. 그 주소로 결정 대장을 열어 답을 고르거나 적고 저장합니다.
- 그다음 AI에게 "화면에서 답 적었어. 반영해 줘"라고 말합니다.
- 파일로 직접 연 화면에는 답을 적는 칸이 나오지 않습니다. 그 주소로 열었을 때만 나옵니다.

## 그 밖의 파일

- `INDEX.md`: AI가 문서를 찾을 때 읽는 색인입니다.
- `devdocs.json`: 문서의 설정입니다(언어, 사용하는 스킬).
- `local/`: 공유하지 않는 자료입니다. 커밋하지 않습니다.
""",
    "ja": """# プロジェクト文書

このプロジェクトの作業文書です。dev-docs プラグインのスキルが作成します。

## 文書を読む

- `index.html` をブラウザで開きます。すべての文書が一覧で表示され、必要なら二つの文書を並べて読めます。
- 文書フォルダごとに、`.html` は読むための画面、`.md` は同じ内容のテキスト、`source/` は原本(JSON)です。
  画面は原本から作られるので、直接編集しません。直したい内容は AI に伝えます。

## 決定台帳に画面で回答する

- AI に「決定台帳に画面で回答したい」と伝えます。AI がこのコンピューターからだけ接続できる小さなサーバーを起動し、
  アドレスを知らせます。そのアドレスで決定台帳を開き、回答を選ぶか書いて保存します。
- 次に AI に「画面で回答しました。反映してください」と伝えます。
- ファイルとして直接開いた画面には回答欄が表示されません。そのアドレスで開いたときだけ表示されます。

## そのほかのファイル

- `INDEX.md`: AI が文書を探すときに読む索引です。
- `devdocs.json`: 文書の設定です(言語、使うスキル)。
- `local/`: 共有しない資料です。コミットしません。
""",
}


ASK_BEGIN, ASK_END = "<!-- dev-docs:ask:begin -->", "<!-- dev-docs:ask:end -->"
ASK_WORDS = {
    "en": {"title": "What you can ask the AI for", "want": "What you want", "say": "For example", "here": "In this project", "yes": "written", "no": "not yet",
           "note": "This table is written by dev-docs and is written again when a document is added. Keep your own notes outside it.",
           "lead": "Each line is one skill of dev-docs. You need neither its name nor these exact words: the sentences are examples, and "
                   "anything that means the same works. Some of this the AI brings up itself when other work needs it, such as a code "
                   "definition while a table is designed, or a question that waits for a decision. \"In this project\" shows whether that "
                   "document is here already.",
           "groups": {"start": "Getting started", "what": "Requirements and decisions", "rules": "Rules of the team", "design": "Design", "test": "Tests", "run": "While the work goes on"}},
    "ko": {"title": "AI에게 요청할 수 있는 일", "want": "하고 싶은 일", "say": "요청 예시", "here": "이 프로젝트", "yes": "작성됨", "no": "아직 없음",
           "note": "이 표는 dev-docs가 작성하며, 문서가 추가되면 다시 작성됩니다. 직접 적는 메모는 이 표 바깥에 둡니다.",
           "lead": "한 줄이 dev-docs의 스킬 하나입니다. 스킬 이름을 몰라도 되고, 아래 문장을 그대로 쓸 필요도 없습니다. 문장은 예시이며, 같은 뜻이면 "
                   "어떤 말로 요청해도 됩니다. 일부는 다른 작업 중에 필요해지면 AI가 먼저 꺼냅니다(예: 테이블을 설계하다가 필요한 코드 정의, 결정을 "
                   "기다리는 질문). \"이 프로젝트\" 칸은 그 문서가 이미 있는지를 보여 줍니다.",
           "groups": {"start": "시작", "what": "요구사항과 결정", "rules": "팀의 규칙", "design": "설계", "test": "테스트", "run": "진행 중에"}},
    "ja": {"title": "AI に依頼できること", "want": "やりたいこと", "say": "依頼の例", "here": "このプロジェクト", "yes": "作成済み", "no": "まだありません",
           "note": "この表は dev-docs が作成し、文書が追加されると書き直されます。自分のメモはこの表の外に書きます。",
           "lead": "一行が dev-docs のスキル一つです。スキル名を知らなくても、下の文をそのまま使わなくてもかまいません。文は例であり、同じ意味であれば"
                   "どのような言い方でも依頼できます。一部は、ほかの作業で必要になったときに AI のほうから提示します(例: テーブル設計の途中で必要になる"
                   "コード定義、決定待ちの質問)。「このプロジェクト」の列は、その文書がすでにあるかどうかを示します。",
           "groups": {"start": "はじめに", "what": "要件と決定", "rules": "チームのルール", "design": "設計", "test": "テスト", "run": "作業の途中で"}},
}
# One line for each skill: the group, the folder that shows the document is here (None when the skill writes no document of its own),
# and what to want and what to say in each language.
ASK = (
    ('start', None, {"en": ('Set up the documents of this project, and put existing documents in order', 'Set up dev-docs for this project.'),
        "ko": ('이 프로젝트의 문서 폴더와 설정을 만들고, 기존 문서를 정리하기', '이 프로젝트에 dev-docs를 설정해 줘.'),
        "ja": ('このプロジェクトの文書フォルダーと設定を作り、既存の文書を整理する', 'このプロジェクトに dev-docs を設定して。')}),
    ('start', None, {"en": ('Write the documents in the format of your company', 'We have a company template for design documents. Write them in that format.'),
        "ko": ('회사 양식에 맞춰 문서를 작성하기', '우리 회사 설계서 양식이 있어. 그 양식으로 만들어 줘.'),
        "ja": ('会社の書式に合わせて文書を作成する', '当社の設計書の書式があるので、その書式で作成して。')}),
    ('what', None, {"en": ('Take requirements out of an existing system or existing material', 'Analyse this project and extract the requirements.'),
        "ko": ('기존 시스템이나 자료에서 요구사항을 뽑아내기', '현재 프로젝트를 분석해서 요구사항을 추출해 줘.'),
        "ja": ('既存のシステムや資料から要件を取り出す', 'このプロジェクトを分析して要件を抽出して。')}),
    ('what', None, {"en": ('Work out a requirement by talking it through', 'I want to settle how cancelling an order should work.'),
        "ko": ('요구사항을 대화로 정리하기', '주문 취소를 어떻게 할지 같이 정리하고 싶어.'),
        "ja": ('要件を対話で整理する', '注文のキャンセルをどうするか一緒に整理したい。')}),
    ('what', 'docs/requirements', {"en": ('Requirements specification', 'Write what we settled so far into the requirements specification.'),
        "ko": ('요구사항 정의서', '지금까지 정한 내용을 요구사항 정의서로 만들어 줘.'),
        "ja": ('要件定義書', 'ここまで決めた内容を要件定義書にまとめて。')}),
    ('what', 'docs/decisions', {"en": ('What waits for a decision: see it and answer it', 'What is waiting for a decision right now?'),
        "ko": ('결정이 필요한 항목을 보고 답하기', '지금 결정을 기다리는 게 뭐가 있어?'),
        "ja": ('決定が必要な項目を確認して回答する', 'いま決定待ちになっているものは何?')}),
    ('rules', 'docs/rules', {"en": ('Working rules: branches, commits, reviews, tools', 'I want to settle how we branch, commit and review.'),
        "ko": ('작업 규칙: 브랜치, 커밋, 리뷰, 도구', '브랜치와 커밋, 리뷰를 어떻게 할지 정하고 싶어.'),
        "ja": ('作業ルール: ブランチ、コミット、レビュー、ツール', 'ブランチやコミット、レビューのやり方を決めたい。')}),
    ('rules', 'docs/rules/coding', {"en": ('Coding rules: stack, checks, naming', 'I want to settle the rules for writing code.'),
        "ko": ('코딩 규칙: 기술 구성, 검사 명령, 이름 짓기', '코드를 어떤 규칙으로 작성할지 정하고 싶어.'),
        "ja": ('コーディング規約: 技術構成、検査コマンド、命名', 'コードの書き方のルールを決めたい。')}),
    ('design', 'docs/processes', {"en": ('Business processes: who does what, in which order', 'Write down who does what when an order comes in.'),
        "ko": ('업무 프로세스: 누가 무엇을 어떤 순서로 하는지', '주문이 들어오면 누가 무엇을 하는지 정리해 줘.'),
        "ja": ('業務プロセス: 誰が何をどの順で行うか', '注文が入ったら誰が何をするのか整理して。')}),
    ('design', 'docs/design/architecture', {"en": ('System architecture: the parts of the system and how they are joined', 'I want to decide what parts the system is made of.'),
        "ko": ('시스템 구조: 시스템을 이루는 부분과 그 연결', '시스템을 어떤 구성으로 만들지 정하고 싶어.'),
        "ja": ('システム構成: システムを構成する部分とそのつながり', 'システムをどういう構成で作るか決めたい。')}),
    ('design', 'docs/design/database', {"en": ('Database design', 'Design the tables that store the orders.'),
        "ko": ('DB 설계', '주문 데이터를 어떤 테이블로 저장할지 설계해 줘.'),
        "ja": ('データベース設計', '注文データをどのテーブルに保存するか設計して。')}),
    ('design', 'docs/design/codes', {"en": ('Code definitions: lists with fixed values, such as a status or a kind', 'Write down which values the order status has.'),
        "ko": ('코드 정의: 상태나 분류처럼 값이 정해진 목록', '주문 상태에 어떤 값이 있는지 정리해 줘.'),
        "ja": ('コード定義: 状態や区分のように値が決まっている一覧', '注文の状態にどんな値があるか整理して。')}),
    ('design', 'docs/design/ui', {"en": ('Common design of the screens: colours, type, components', 'I want the colours and the buttons to be the same on every screen.'),
        "ko": ('화면 공통 디자인: 색, 글자, 부품', '화면마다 색과 버튼 모양을 통일하고 싶어.'),
        "ja": ('画面の共通デザイン: 色、文字、部品', '画面ごとの色やボタンの形を統一したい。')}),
    ('design', 'docs/design/screens', {"en": ('Screen design', 'Design the order list screen.'),
        "ko": ('화면 설계', '주문 목록 화면을 설계해 줘.'),
        "ja": ('画面設計', '注文一覧画面を設計して。')}),
    ('design', None, {"en": ('Draw a designed screen in a design tool', 'Draw this screen in the design tool.'),
        "ko": ('설계한 화면을 디자인 도구에 그리기', '이 화면을 디자인 도구에 그려 줘.'),
        "ja": ('設計した画面をデザインツールに描く', 'この画面をデザインツールに描いて。')}),
    ('design', 'docs/design/api', {"en": ('API design', 'Design the API the order screen calls.'),
        "ko": ('API 설계', '주문 화면이 호출할 API를 설계해 줘.'),
        "ja": ('API 設計', '注文画面が呼び出す API を設計して。')}),
    ('design', 'docs/design/modules', {"en": ('Module design: what each module does, step by step', 'Design the order logic in enough detail to build it.'),
        "ko": ('모듈 설계: 모듈마다 무엇을 어떤 순서로 처리하는지', '주문 처리 로직을 구현할 수 있을 만큼 상세하게 설계해 줘.'),
        "ja": ('モジュール設計: モジュールごとの処理と順序', '注文処理のロジックを実装できる詳しさで設計して。')}),
    ('design', 'docs/design/environment', {"en": ('Environment design: where the system runs', 'I want to decide how the development and production environments are set up.'),
        "ko": ('환경 설계: 시스템이 어디에서 실행되는지', '개발 환경과 운영 환경을 어떻게 구성할지 정하고 싶어.'),
        "ja": ('環境設計: システムをどこで動かすか', '開発環境と本番環境をどう構成するか決めたい。')}),
    ('design', 'docs/design/operation', {"en": ('Operation scenarios: what is done when, once it runs', 'Write down who does what when the system fails.'),
        "ko": ('운영 시나리오: 운영 중에 언제 무엇을 하는지', '장애가 나면 누가 무엇을 하는지 정리해 줘.'),
        "ja": ('運用シナリオ: 運用中にいつ何をするか', '障害が起きたら誰が何をするのか整理して。')}),
    ('test', 'docs/test/unit', {"en": ('Unit test specification', 'List what to test in the order module.'),
        "ko": ('단위 테스트 사양서', '주문 모듈에서 테스트할 항목을 뽑아 줘.'),
        "ja": ('単体テスト仕様書', '注文モジュールでテストする項目を洗い出して。')}),
    ('test', 'docs/test/integration', {"en": ('Integration test specification', 'Write the tests that run from the order to the payment.'),
        "ko": ('통합 테스트 사양서', '주문부터 결제까지 이어지는 테스트를 만들어 줘.'),
        "ja": ('結合テスト仕様書', '注文から決済までつながるテストを作成して。')}),
    ('test', 'docs/test/system', {"en": ('System test specification', 'Write the tests for the system as a whole.'),
        "ko": ('시스템 테스트 사양서', '시스템 전체를 확인하는 테스트를 만들어 줘.'),
        "ja": ('システムテスト仕様書', 'システム全体を確認するテストを作成して。')}),
    ('test', 'docs/test/acceptance', {"en": ('Acceptance test specification', 'I want to prepare the test the customer checks.'),
        "ko": ('인수 테스트 사양서', '고객이 확인할 인수 테스트를 준비하고 싶어.'),
        "ja": ('受入テスト仕様書', 'お客様が確認する受入テストを準備したい。')}),
    ('run', 'docs/plan', {"en": ('Project plan: schedule and effort', 'Work out the schedule and the effort.'),
        "ko": ('프로젝트 계획: 일정과 공수', '일정과 공수를 뽑아 줘.'),
        "ja": ('プロジェクト計画: 日程と工数', '日程と工数を出して。')}),
    ('run', None, {"en": ('Material for a meeting', "Put together what to ask at tomorrow's meeting with the customer."),
        "ko": ('회의 자료', '내일 고객 회의에서 물어볼 것을 정리해 줘.'),
        "ja": ('会議資料', '明日のお客様との会議で確認することを整理して。')}),
    ('run', None, {"en": ('Build from a design, and have the documents record what was built', 'Read the design of the order list screen and build it.'),
        "ko": ('설계서대로 구현하고, 구현한 내용을 문서에 남기기', '주문 목록 화면 설계서를 읽고 구현해 줘.'),
        "ja": ('設計書どおりに実装し、実装した内容を文書に残す', '注文一覧画面の設計書を読んで実装して。')}),
    ('run', None, {"en": ('Find a document, or see what a change touches', 'What is affected when REQ-ORD-002 changes?'),
        "ko": ('문서를 찾거나, 변경이 어디에 영향을 주는지 보기', 'REQ-ORD-002가 바뀌면 어디가 영향을 받아?'),
        "ja": ('文書を探す、変更の影響範囲を見る', 'REQ-ORD-002 が変わるとどこに影響する?')}),
    ('run', None, {"en": ('Bring the documents up to a new version of dev-docs', 'dev-docs was updated. Bring the documents of this project up to the new version.'),
        "ko": ('dev-docs를 업데이트한 뒤 문서를 새 버전에 맞추기', 'dev-docs가 업데이트됐어. 이 프로젝트 문서를 새 버전에 맞춰 줘.'),
        "ja": ('dev-docs の更新後に文書を新しいバージョンに合わせる', 'dev-docs が更新された。このプロジェクトの文書を新しいバージョンに合わせて。')}),
)


def ask_block(root: Path, lang: str) -> str:
    """The part of docs/README.md that tells the people of the project what they can ask for, with whether each document is here."""
    lang = lang if lang in ASK_WORDS else "en"
    words = ASK_WORDS[lang]

    def here(folder) -> str:
        if folder is None:
            return "-"
        place = root / folder
        # A document is here when its folder holds a page or a source at any depth: a test specification lies in a
        # folder of its own under the level, a brief of a meeting under its date.
        inner = [root / other for _, other, _ in ASK if other and other.startswith(folder + "/")]     # a document kept inside this one's folder
        found = place.is_dir() and any(path.suffix in (".html", ".json") and not any(part in path.parents for part in inner)
                                       for path in place.rglob("*") if path.is_file())
        return words["yes"] if found else words["no"]

    lines = [ASK_BEGIN, f"## {words['title']}", "", words["lead"], ""]
    group = None
    for key, folder, texts in ASK:
        if key != group:
            group = key
            lines += ["", f"### {words['groups'][key]}", "", f"| {words['want']} | {words['say']} | {words['here']} |", "|---|---|---|"]
        want, say = texts[lang]
        lines.append(f"| {want} | \"{say}\" | {here(folder)} |")
    lines += ["", f"<sub>{words['note']}</sub>", ASK_END]
    return "\n".join(lines).replace("\n\n\n", "\n\n")


def write_readme(root: Path, add: bool = False) -> bool:
    """Write docs/README.md for the people of the project, once: how to read the documents, how to answer on the page,
    and what they can ask for. Afterwards only the part between the two marks is written again, when it changed; the
    rest may have been translated or extended and is never touched. A file without the marks gets the part at its end
    when nobody changed what was written, or when `add` says so; otherwise it is left alone. English, Korean and Japanese are written as they are; another language
    gets the English text once, which the agent then translates, and that file is not written again."""
    path = root / README
    if not (root / "docs" / "devdocs.json").is_file():
        return False
    settings = load_json(root / "docs" / "devdocs.json")
    lang = (str(settings.get("lang") or "en") if isinstance(settings, dict) else "en").split("-")[0]
    block = ask_block(root, lang)
    if not path.exists():
        path.write_text(README_TEXT.get(lang, README_TEXT["en"]).rstrip("\n") + "\n\n" + block + "\n", encoding="utf-8")
        return True
    old = read(path)
    if ASK_BEGIN in old and ASK_END in old:
        if lang not in ASK_WORDS:
            return False
        new = old[:old.index(ASK_BEGIN)] + block + old[old.index(ASK_END) + len(ASK_END):]
    elif add or old.strip() in {text.strip() for text in README_TEXT.values()}:     # asked for, or nobody changed what was written
        new = old.rstrip("\n") + "\n\n" + block + "\n"
    else:
        return False
    if new != old:
        path.write_text(new, encoding="utf-8")
    return False


# Where the page of an id is: the document of its kind. An id is linked only to a place that exists.
ID_HOME = {"REQ": REQUIREMENTS, "DEC": REGISTER, "BP": PROCESSES, "SCR": SCREENS, "API": API, "MOD": MODULES, "S": OPERATION}
ID_SHAPE = r"(?:REQ|SCR|BP|MOD)-[A-Z0-9]{2,4}-\d{3,}|API(?:-[A-Z0-9]+)*-\d{2,}|DEC-\d{3,}|S-\d{2,}"
ID_IN_TEXT = re.compile(rf"(?<![A-Za-z0-9_/#-])({ID_SHAPE})(?![A-Za-z0-9_/-]|\.[A-Za-z0-9])")
ID_PLACE = re.compile(rf'\bid="((?:[a-z]{{1,3}}-)?({ID_SHAPE}))"')
ID_LINK = re.compile(r'<a class="idlink"[^>]*>(.*?)</a>', re.S)
TAG = re.compile(r"(<[^>]+>)")
# Told to the page that shows the documents side by side, which cannot look into a document opened as a file.
ID_FRAME = ('<script class="idlink-frame">document.addEventListener("click",function(e){var a=e.target&&e.target.closest?e.target.closest("a[href]"):null;'
            'if(a&&window.parent!==window&&a.target!=="_blank"&&!e.metaKey&&!e.ctrlKey&&!e.shiftKey){window.parent.postMessage({devdocsGo:a.href},"*");}});</script>')
ID_FRAME_OLD = re.compile(r'<script class="idlink-frame">.*?</script>', re.S)
NO_LINK_IN = ("a", "script", "style", "pre", "title", "option", "select", "textarea", "button", "svg", "h1")


def id_places(root: Path) -> dict[str, tuple[Path, str]]:
    """id -> (page, anchor): a page named after the id, or the place in the page of its document that carries the id."""
    places: dict[str, tuple[Path, str]] = {}
    for kind, home in ID_HOME.items():
        folder = root / home
        for path in sorted(folder.rglob("*.html")) if folder.is_dir() else []:
            parts = path.relative_to(folder).parts
            if "mock" in parts or "assets" in parts or "source" in parts or "archive" in parts:
                continue
            if re.fullmatch(ID_SHAPE, path.stem) and path.stem.startswith(kind + "-"):
                places[path.stem] = (path, "")
                continue
            for match in ID_PLACE.finditer(read(path)):
                if match.group(2).startswith(kind + "-"):
                    places.setdefault(match.group(2), (path, match.group(1)))
    return places


def link_ids(root: Path) -> int:
    """In every page under docs/, an id of another document is a link to the place of that id: a reader who wonders
    where a requirement named as a basis came from follows it. Run after each render, with the index. A link is only
    made to a place that exists, and never inside another link, a script or a heading of the page. An id of the same
    page is linked too (one module naming another), except inside the item that carries that id: an item does not link
    to itself. Links made at an earlier run are taken out first, so a place that moved or went away leaves nothing
    behind."""
    places = id_places(root)
    written = 0
    # Only the pages of the documents these skills write. A page the user keeps elsewhere under docs/ is theirs and is
    # left alone, and so are the meetings, which record what was said.
    homes = [REQUIREMENTS, DATABASE, CODES, RULES, PROCESSES, ARCHITECTURE, REGISTER, PLAN, UI, SCREENS, ENVIRONMENT, OPERATION, API, MODULES, *SPECS.values()]
    pages = {path for home in homes if (root / home).is_dir() for path in (root / home).rglob("*.html")}
    pages -= {root / SPECS[kind] / f"{kind}.html" for kind in LIST_KINDS}  # the lists of the specifications
    for path in sorted(pages):
        parts = path.relative_to(root).parts
        if "mock" in parts or "assets" in parts or "source" in parts or "archive" in parts:
            continue
        old = read(path)
        if not old:
            continue
        plain = ID_FRAME_OLD.sub("", ID_LINK.sub(lambda match: match.group(1), old))
        out, closed = [], []          # closed: the elements we are inside in which nothing is linked
        inside: list[list] = []       # the items we are inside, innermost last: [tag, id, how many of that tag are open in it]
        for piece in TAG.split(plain):
            if piece.startswith("<"):
                name = re.match(r"</?\s*([A-Za-z0-9]+)", piece)
                tag = name.group(1).lower() if name else ""
                if closed and closed[-1] in ("script", "style") and not (piece.startswith("</") and tag == closed[-1]):
                    out.append(piece)          # what looks like a tag inside a script is text of the script
                    continue
                if inside and tag == inside[-1][0] and not piece.endswith("/>"):
                    if piece.startswith("</"):
                        if inside[-1][2] == 0:
                            inside.pop()
                        else:
                            inside[-1][2] -= 1
                    else:
                        inside[-1][2] += 1
                own = ID_PLACE.search(piece) if not piece.startswith("</") else None
                if own and places.get(own.group(2)) == (path, own.group(1)) and not piece.endswith("/>"):
                    inside.append([tag, own.group(2), 0])
                if tag in NO_LINK_IN and not piece.endswith("/>"):
                    if piece.startswith("</"):
                        if tag in closed:
                            closed.remove(tag)
                    else:
                        closed.append(tag)
                out.append(piece)
                continue
            if closed or not piece.strip():
                out.append(piece)
                continue

            def link(match: re.Match) -> str:
                place = places.get(match.group(1))
                if place is None or (place[0] == path and (not place[1] or any(item[1] == match.group(1) for item in inside))):
                    return match.group(0)
                href = ("" if place[0] == path else quote(os.path.relpath(place[0], path.parent).replace(os.sep, "/"))) + (f"#{place[1]}" if place[1] else "")
                return f'<a class="idlink" href="{href}" style="color:inherit;text-decoration:underline dotted;text-underline-offset:3px">{match.group(1)}</a>'
            out.append(ID_IN_TEXT.sub(link, piece))
        new = "".join(out)
        if "</body>" in new:
            new = new.replace("</body>", ID_FRAME + "</body>", 1)
        if new != old:
            path.write_text(new, encoding="utf-8")
            written += 1
    return written


# One page for each kind of test that lists its specifications: what each one verifies, how many cases it has, when it
# last changed. The menu holds a name only, and with a hundred specifications nobody reads a hundred names.
# The acceptance test has its overview already (acceptance.html, written by its own skill).
LIST_KINDS = ("unit", "integration", "system")
LIST_MARK = "<!-- dev-docs:test-list -->"
LIST_SOURCE = re.compile(r'<script type="application/json" id="spec-source">\s*(.*?)\s*</script>', re.S)
LIST_WORDS = {
    "en": {"unit": "Unit test specifications", "integration": "Integration test specifications",
           "system": "System test specifications",
           "id": "ID", "name": "Specification", "cases": "Cases", "changed": "Last changed", "by": "By",
           "count": "{n} specifications", "find": "Find by number, name or what it verifies", "none": "Nothing matches."},
    "ko": {"unit": "단위 테스트 명세 목록", "integration": "통합 테스트 명세 목록",
           "system": "시스템 테스트 명세 목록",
           "id": "번호", "name": "명세", "cases": "케이스", "changed": "마지막 변경", "by": "작성자",
           "count": "명세 {n}개", "find": "번호, 이름, 검증 내용으로 찾기", "none": "맞는 명세가 없습니다."},
    "ja": {"unit": "単体テスト仕様書一覧", "integration": "結合テスト仕様書一覧",
           "system": "システムテスト仕様書一覧",
           "id": "番号", "name": "仕様書", "cases": "ケース", "changed": "最終変更", "by": "作成者",
           "count": "仕様書 {n}件", "find": "番号、名称、検証内容で探す", "none": "該当する仕様書がありません。"},
}
LIST_PAGE = """<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
__MARK__
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--ink:#18222d;--muted:#5d6b78;--line:#cdd6dc;--head:#e8eef0;--group:#f3f6f7;--paper:#fff;--accent:#0b6b5d}
*{box-sizing:border-box}
body{margin:0;padding:28px 32px 48px;font:14px/1.55 system-ui,-apple-system,"Segoe UI","Noto Sans KR","Noto Sans JP",sans-serif;color:var(--ink);background:var(--paper)}
h1{font-size:22px;margin:0 0 4px}
p.count{margin:0 0 16px;color:var(--muted)}
input{display:block;width:100%;max-width:420px;margin:0 0 14px;padding:7px 10px;font:inherit;color:var(--ink);border:1px solid var(--line);border-radius:4px}
input:focus{outline:0;border-color:var(--accent)}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--head);font-weight:600;white-space:nowrap;cursor:pointer;user-select:none}
th[aria-sort=ascending]::after{content:" \\25B4"}
th[aria-sort=descending]::after{content:" \\25BE"}
td.id{white-space:nowrap;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.d{white-space:nowrap}
td b{display:block}
td span{display:block;color:var(--muted)}
a{color:var(--accent)}
tr[hidden]{display:none}
p.none{color:var(--muted)}
@media print{input{display:none}}
</style>
</head>
<body>
<h1>__TITLE__</h1>
<p class="count">__COUNT__</p>
<input type="search" id="find" placeholder="__FIND__" aria-label="__FIND__" autocomplete="off">
<table>
<thead><tr><th data-kind="text">__ID__</th><th data-kind="text">__NAME__</th><th data-kind="number">__CASES__</th><th data-kind="text">__CHANGED__</th><th data-kind="text">__BY__</th></tr></thead>
<tbody>
__ROWS__
</tbody>
</table>
<p class="none" id="none" hidden>__NONE__</p>
<script>
(function () {
  var body = document.querySelector("tbody"), rows = Array.prototype.slice.call(body.rows);
  var find = document.getElementById("find");
  find.addEventListener("input", function () {
    var words = find.value.toLowerCase().split(/\\s+/).filter(Boolean), any = false;
    rows.forEach(function (row) {
      var text = row.textContent.toLowerCase();
      row.hidden = !words.every(function (word) { return text.indexOf(word) >= 0; });
      any = any || !row.hidden;
    });
    document.getElementById("none").hidden = any;
  });
  Array.prototype.forEach.call(document.querySelectorAll("th"), function (head, column) {
    head.addEventListener("click", function () {
      var down = head.getAttribute("aria-sort") === "ascending", number = head.dataset.kind === "number";
      Array.prototype.forEach.call(document.querySelectorAll("th"), function (other) { other.removeAttribute("aria-sort"); });
      head.setAttribute("aria-sort", down ? "descending" : "ascending");
      rows.sort(function (a, b) {
        var x = a.cells[column].dataset.sort || a.cells[column].textContent, y = b.cells[column].dataset.sort || b.cells[column].textContent;
        var order = number ? Number(x) - Number(y) : x.localeCompare(y);
        return down ? -order : order;
      });
      rows.forEach(function (row) { body.appendChild(row); });
    });
  });
}());
</script>
__FRAME__
</body>
</html>
"""


def test_list_says(spec: dict) -> list[str]:
    """What a specification verifies, as the lines its row shows: the points of its purpose, or, in a specification that
    has none, its summary. The marks that set a name in monospace on the page are left out; here they would be read as
    part of the text."""
    purpose = spec.get("purpose")
    lines = [one for one in purpose if isinstance(one, str)] if isinstance(purpose, list) else []
    if not lines and spec.get("summary"):
        lines = [str(spec["summary"])]
    return [line.replace("`", "").strip() for line in lines if line.strip()]


def spec_sources(folder: Path) -> list[tuple[Path, dict]]:
    """Every specification under one kind of test, as the source its page carries."""
    found = []
    for page in sorted(folder.glob("*/*.html")):
        if page.stem != page.parent.name:
            continue
        match = LIST_SOURCE.search(read(page))
        try:
            spec = json.loads(match.group(1).replace("<\\/", "</")) if match else None
        except ValueError:
            spec = None
        if isinstance(spec, dict):
            found.append((page, spec))
    return found


def spec_modules(spec: dict) -> dict[str, list[str]]:
    """The modules a unit test specification names under 'modules', each with the operations it names; an empty list
    stands for the whole module."""
    named: dict[str, list[str]] = {}
    for one in spec.get("modules") if isinstance(spec.get("modules"), list) else []:
        if isinstance(one, dict) and one.get("id"):
            named[str(one["id"])] = [str(key) for key in one["operations"]] if isinstance(one.get("operations"), list) else []
    return named


def test_list_rows(folder: Path) -> list[dict]:
    """What the list says of each specification under one kind of test, read from the source each page carries."""
    rows = []
    for page, spec in spec_sources(folder):
        scenarios = spec.get("scenarios")
        if isinstance(scenarios, list):
            cases = sum(len(one.get("cases") or []) for one in scenarios if isinstance(one, dict))
        else:
            cases = len(spec.get("cases") or [])
        changed = str(spec.get("updated") or "") or str(spec.get("date") or "")
        rows.append({"code": str(spec.get("code") or page.stem), "href": f"{page.parent.name}/{page.name}",
                     "title": str(spec.get("title") or ""), "summary": test_list_says(spec) + ([", ".join(spec_modules(spec))] if spec_modules(spec) else []),
                     "cases": cases,
                     "changed": changed, "by": str((spec.get("updated") and spec.get("updated_by")) or spec.get("author") or "")})
    return rows


def write_test_lists(root: Path) -> list[Path]:
    """Write docs/test/<kind>/<kind>.html for the unit, integration and system tests that have specifications, and take away the list of a
    kind that has none left. A page of that name which is not this one is left alone."""
    settings = load_json(root / "docs" / "devdocs.json")
    lang = settings.get("lang") if isinstance(settings, dict) and isinstance(settings.get("lang"), str) else "en"
    words = LIST_WORDS.get(lang, LIST_WORDS["en"])
    written = []
    for kind in LIST_KINDS:
        home = SPECS[kind]
        path = root / home / f"{kind}.html"
        old = read(path)
        if old and LIST_MARK not in old:
            continue
        rows = test_list_rows(root / home) if (root / home).is_dir() else []
        if not rows:
            if old:
                path.unlink()
            continue
        cells = "\n".join(
            f'<tr><td class="id"><a href="{escape(quote(row["href"]), quote=True)}">{escape(row["code"])}</a></td>'
            f'<td><b>{escape(row["title"])}</b>{"".join(f"<span>{escape(line)}</span>" for line in row["summary"])}</td>'
            f'<td class="n" data-sort="{row["cases"]}">{row["cases"]}</td><td class="d">{escape(row["changed"])}</td>'
            f'<td>{escape(row["by"])}</td></tr>' for row in rows)
        text = LIST_PAGE
        for key, value in (("MARK", LIST_MARK), ("LANG", escape(lang, quote=True)), ("TITLE", escape(words[kind])),
                           ("COUNT", escape(words["count"].replace("{n}", str(len(rows))))), ("FIND", escape(words["find"], quote=True)),
                           ("ID", escape(words["id"])), ("NAME", escape(words["name"])), ("CASES", escape(words["cases"])),
                           ("CHANGED", escape(words["changed"])), ("BY", escape(words["by"])), ("NONE", escape(words["none"])),
                           ("FRAME", ID_FRAME), ("ROWS", cells)):
            text = text.replace(f"__{key}__", value)
        if text != old:
            path.write_text(text, encoding="utf-8")
            written.append(path)
    return written


def write_index(root: Path) -> bool:
    """Write the index if it changed. Returns True when the file was written."""
    write_test_lists(root)
    write_nav(root)
    write_readme(root)
    link_ids(root)
    text = build_index(root)
    path = root / INDEX
    if read(path) == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def search(root: Path, words: list[str], kind: str | None, limit: int, transcripts: bool) -> list[Item]:
    needles = [word.casefold() for word in words]
    scored = []
    for item in collect(root, transcripts):
        if kind and item.kind != kind:
            continue
        ident, title, body = item.ident.casefold(), item.title.casefold(), item.text.casefold()
        if not all(needle in ident or needle in title or needle in body for needle in needles):
            continue
        score = sum(4 if needle in ident else 2 if needle in title else 1 for needle in needles)
        if item.status in ("retired", "draft") and item.kind != "process":
            score -= 1
        scored.append((-score, KINDS.index(item.kind), item.ident, item))
    return [entry[3] for entry in sorted(scored, key=lambda entry: entry[:3])[:limit]]


def cmd_index(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if getattr(args, "wrote", None):
        try:
            journal(root, str(args.wrote))
        except OSError:
            pass
    if not has_documents(root):
        sys.exit(f"no working documents found under {root / 'docs'}")
    changed = write_index(root)
    print(f"{'wrote' if changed else 'up to date'}: {INDEX.as_posix()}")
    if project_unnamed(root):
        print(project_unnamed(root))
    return 0


def cmd_find(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    found = search(root, args.words, args.kind, args.limit, args.transcripts)
    if not found:
        print("no match")
        return 1
    width = max(len(item.ident) for item in found)
    for item in found:
        state = f"[{item.status}] " if item.status else ""
        title = " ".join(item.title.split())
        print(f"{item.kind:<11} {item.ident:<{width}}  {state}{title[:90]}  {item.path}")
    return 0


GROUPS = (("process", "Business processes"), ("screen", "Screens"), ("architecture", "System architecture"), ("environment", "Environment design"), ("operation", "Operation scenarios"), ("api", "API design"), ("module", "Module design"), ("database", "Database design"),
          ("plan", "Project plan"), ("test", "Test specifications"), ("requirement", "Requirements that refer to it"))


DEC = re.compile(r"(?<![A-Za-z0-9_])DEC-\d{3,}(?![A-Za-z0-9_])")


def decisions_now(root: Path) -> dict[str, dict]:
    """Every item of the register with what holds now: `gone` says why an item is no longer a basis."""
    items = {}
    source = root / REGISTER / "source"
    for path in sorted(source.rglob("DEC-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id"):
            items[str(data["id"])] = {"title": str(data.get("title") or ""), "status": str(data.get("status") or ""), "path": path.relative_to(root).as_posix(),
                                      "supersedes": [str(other) for other in data.get("supersedes") or []] if isinstance(data.get("supersedes"), list) else [],
                                      "gone": f"was {data['status']}" if data.get("status") in ("rejected", "withdrawn") else
                                              "is a void number: it was never a decision, and nothing may rest on it" if data.get("status") == "void" else ""}
    for ident, item in items.items():
        if item["status"] in ("approved", "answered"):
            for old in item["supersedes"]:
                if old in items:
                    items[old]["gone"] = f"was replaced by {ident}"
    return items


def decision_cites(root: Path) -> list[tuple[str, str, str, bool]]:
    """Where a document names an item of the register: (item, file, the thing in the file, only in its history)."""
    found = []
    register = (root / REGISTER).resolve()
    for path in sorted((root / "docs").rglob("*.json")) if (root / "docs").is_dir() else []:
        resolved = path.resolve()
        if "source" not in path.parts or register in resolved.parents or "local" in path.relative_to(root).parts:
            continue
        data = load_json(path)
        if data is None:
            continue
        now, past = set(), set()

        def walk(node, old: bool) -> None:
            if isinstance(node, dict):
                for key, value in node.items():
                    walk(value, old or key in ("history", "progress"))
            elif isinstance(node, list):
                for value in node:
                    walk(value, old)
            elif isinstance(node, str):
                (past if old else now).update(DEC.findall(node))

        walk(data, False)
        name = str(data.get("id") or data.get("key") or path.stem) if isinstance(data, dict) else path.stem
        found += [(ident, path.relative_to(root).as_posix(), name, False) for ident in sorted(now)]
        found += [(ident, path.relative_to(root).as_posix(), name, True) for ident in sorted(past - now)]
    return found


def impact_of_decision(root: Path, ident: str) -> int:
    items = decisions_now(root)
    item = items.get(ident)
    if item is None:
        print(f"{ident}: no such item in the decision register")
        return 1
    print(f"{ident} [{item['status']}] {item['title']}" + (f"  NO LONGER HOLDS: {item['gone']}" if item["gone"] else ""))
    for old in item["supersedes"]:
        print(f"  replaces {old}" + (f" {items[old]['title']}" if old in items else ""))
    cites = [cite for cite in decision_cites(root) if cite[0] == ident]
    live = [cite for cite in cites if not cite[3]]
    if live:
        print("\n  Named as a basis" + (" (each of these must cite what holds now)" if item["gone"] else ""))
        for _, path, name, _ in live:
            print(f"    {name:<22} {path}")
    if len(cites) > len(live):
        print("\n  Named in a history only (stays as it is: that is what happened)")
        for _, path, name, old in cites:
            if old:
                print(f"    {name:<22} {path}")
    if not cites:
        print("\n  no document names it")
    return 0


def cmd_impact(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    known = changes(root)
    cites = citations(root)
    code = 0
    decided = decisions_now(root)

    def in_use(ident: str) -> str:
        """The id as the documents write it now. An id written before its kind was made wider (REQ-ORD-001 for REQ-ORD-0001) is the same id."""
        head, _, digits = ident.rpartition("-")
        if not digits.isdigit():
            return ident
        return next((name for name in (*known, *decided) if name.rpartition("-")[0] == head and name.rpartition("-")[2].isdigit()
                     and int(name.rpartition("-")[2]) == int(digits)), ident)
    for number, ident in enumerate(args.ids):
        if number:
            print()
        if in_use(ident) != ident:
            print(f"({ident} is written {in_use(ident)} now)")
            ident = in_use(ident)
        if DEC.fullmatch(ident):
            code = impact_of_decision(root, ident) or code
            continue
        requirement = known.get(ident)
        if requirement is None:
            print(f"{ident}: no such requirement")
            code = 1
            continue
        print(f"{ident} [{requirement['status']}] {requirement['title']}")
        print(f"  last change {requirement['changed'] or 'unknown'}" + (f": {' '.join(requirement['change'].split())[:160]}" if requirement["change"] else " (the requirement has no history)"))
        mine = [cite for cite in cites if cite.req == ident]
        for group, heading in GROUPS:
            rows = sorted((cite for cite in mine if cite.group == group), key=lambda cite: (cite.path, cite.where))
            if not rows:
                continue
            print(f"\n  {heading}")
            for cite in rows:
                if cite.state == "confirmed":
                    why = behind(cite, requirement)
                    note = f"confirmed {cite.since}" + (f", LOOK AGAIN: {why}" if why else "")
                else:
                    note = cite.state      # the same word the search shows: one document, one status word
                print(f"    {cite.where:<22} {' '.join(cite.title.split())[:50]:<50} {('[' + note + ']') if note else ''}  {cite.path}")
        if requirement["built"]:
            late = requirement["changed"] > requirement["built_checked"] if requirement["built_checked"] else False
            print(f"\n  Code ({requirement['built']}, looked at {requirement['built_checked'] or 'unknown'}"
                  + (", BEFORE the last change: the code may not match the requirement any more" if late else "") + ")")
            for ref in requirement["code"]:
                print(f"    {ref}")
        items = sorted((cite for cite in mine if cite.group == "register"), key=lambda cite: cite.where)
        waiting = [cite for cite in items if cite.state == "waiting"]
        if items:
            print(f"\n  Decision register: {len(waiting)} waiting, {len(items) - len(waiting)} settled")
            for cite in waiting:
                print(f"    {cite.where:<22} {' '.join(cite.title.split())[:50]:<50} [waiting]  {cite.path}")
        if not mine and not requirement["built"]:
            print("\n  nothing names it")
    return code


def cmd_untested(args: argparse.Namespace) -> int:
    """Requirements no integration, system or acceptance test case names, and cases that name a requirement which is gone."""
    root = Path(args.root).resolve()
    known = changes(root)
    folders = {level: SPECS[level].as_posix() + "/" for level in ("integration", "system", "acceptance")}
    by_req: dict[str, list[str]] = {}
    levels: dict[str, set] = {}
    for cite in citations(root):
        for level, folder in folders.items():
            if cite.group == "test" and cite.path.startswith(folder) and "/md-case/" in cite.path:
                by_req.setdefault(cite.req, []).append(cite.where)
                levels.setdefault(level, set()).add(cite.req)
    live = {ident: item for ident, item in known.items() if item["status"] != "retired"}
    missing = [ident for ident in sorted(live) if ident not in by_req]
    print(f"{len(live) - len(missing)} of {len(live)} requirements are named by a test case "
          + ", ".join(f"{level} {len(levels.get(level, set()) & set(live))}" for level in folders))
    if missing:
        print("\nNamed by no case:")
        for ident in missing:
            print(f"  {ident:<14} [{live[ident]['status']}] {live[ident]['title']}")
    gone = sorted((ident, cases) for ident, cases in by_req.items() if ident not in live)
    if gone:
        print("\nCases that name a requirement which was retired or does not exist:")
        for ident, cases in gone:
            print(f"  {ident:<14} {', '.join(sorted(set(cases)))}")
    print("\nA requirement in the first list is not necessarily a gap: one that is checked by a unit test or by a review "
          "has no case here. Go through the list with the user; do not write cases to empty it.")
    untested_modules(root)
    return 0


def untested_modules(root: Path) -> None:
    """The modules of the module design, and their operations, that no unit test specification names under 'modules'.
    A project without a module design prints nothing. A module that is gone is not listed."""
    source = root / MODULES / "source" / "modules"
    live: dict[str, dict] = {}
    for path in sorted(source.glob("MOD-*.json")) if source.is_dir() else []:
        data = load_json(path)
        if isinstance(data, dict) and data.get("id") and data.get("status") not in ("retired", "removed"):
            live[str(data["id"])] = data
    if not live:
        return
    named: dict[str, dict] = {}     # module -> {"by": codes of the specifications, "whole": one names it without operations, "keys": operations named}
    for page, spec in spec_sources(root / SPECS["unit"]) if (root / SPECS["unit"]).is_dir() else []:
        for ident, keys in spec_modules(spec).items():
            entry = named.setdefault(ident, {"by": [], "whole": False, "keys": {}})
            entry["by"].append(str(spec.get("code") or page.stem))
            entry["whole"] = entry["whole"] or not keys
            for key in keys:
                entry["keys"].setdefault(key, []).append(str(spec.get("code") or page.stem))

    def operations(data: dict) -> list[dict]:
        return [one for one in data.get("operations") or [] if isinstance(one, dict) and one.get("key") and one.get("status") not in ("retired", "removed")] \
            if isinstance(data.get("operations"), list) else []

    total = sum(len(operations(data)) for data in live.values())
    left = [(ident, one) for ident, data in live.items() if ident in named and not named[ident]["whole"]
            for one in operations(data) if str(one["key"]) not in named[ident]["keys"]]
    missing = [ident for ident in live if ident not in named]
    unnamed = len(left) + sum(len(operations(live[ident])) for ident in missing)
    print(f"\n{len(live) - len(missing)} of {len(live)} modules are named by a unit test specification, {total - unnamed} of {total} operations")
    if missing:
        print("\nModules named by no unit test specification:")
        for ident in missing:
            keys = ", ".join(str(one["key"]) for one in operations(live[ident]))
            print(f"  {ident:<14} [{live[ident].get('status') or 'draft'}] {live[ident].get('name') or ''}" + (f": {keys}" if keys else ""))
    if left:
        print("\nOperations named by no unit test specification:")
        for ident, one in left:
            print(f"  {ident:<14} {str(one['key']):<18} {one.get('name') or ''}")
    gone = sorted((ident, entry) for ident, entry in named.items()
                  if ident not in live or any(key not in {str(one["key"]) for one in operations(live[ident])} for key in entry["keys"]))
    if gone:
        print("\nUnit test specifications that name a module or an operation which was retired or does not exist:")
        for ident, entry in gone:
            if ident not in live:
                print(f"  {ident:<14} {', '.join(sorted(set(entry['by'])))}")
            else:
                have = {str(one["key"]) for one in operations(live[ident])}
                for key, codes in sorted(entry["keys"].items()):
                    if key not in have:
                        print(f"  {ident:<14} {key:<18} {', '.join(sorted(set(codes)))}")
    print("\nA specification counts when it names the module under 'modules'; one that names it only in words under 'target' "
          "does not, and its render says what to write. A specification that names a module without 'operations' stands for all "
          "of its operations. A module in the list is not necessarily a gap: one with no rule of its own may be shown to work by "
          "an integration test. Go through the list with the user; do not write specifications to empty it.")


def cmd_stale(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    late = stale(root)
    now = decisions_now(root)
    dead = [cite for cite in decision_cites(root) if not cite[3] and cite[0] in now and now[cite[0]]["gone"]]
    if dead:
        print(f"{len(dead)} place(s) name a decision that no longer holds as a basis")
        for ident, path, name, _ in dead:
            print(f"  {name:<22} names {ident} ({now[ident]['gone']})  {path}")
        print()
    moved = stale_sets(root)
    if moved:
        print(f"{len(moved)} place(s) in confirmed designs point to a code set that is not what it was when they were confirmed")
        last = None
        for group, path, where, key, what in moved:
            if path != last:
                print(f"\n{dict(GROUPS).get(group, group)}: {path}")
                last = path
            print(f"  {where:<22} code set {key}: {what}")
        print("\nLook at each place again with its owner (does the screen show the new value, does the API take or give it, is the column wide enough, "
              "does a step of the module say what is done for it), then record that it was seen: devdocs.py seen database | screen <id> | api | module <id>")
        print()
    if not late:
        print("no confirmed document names a requirement that changed after it was confirmed")
        return 0
    print(f"{len(late)} place(s) in confirmed documents name a requirement that changed afterwards")
    last = None
    for cite, requirement in late:
        if (cite.group, cite.path) != last:
            print(f"\n{dict(GROUPS).get(cite.group, cite.group)}: {cite.path} (confirmed {cite.since})")
            last = (cite.group, cite.path)
        print(f"  {cite.where:<22} names {cite.req} ({behind(cite, requirement)}; last change "
              f"{requirement['changed']}): {' '.join(requirement['change'].split())[:100]}")
    return 0


def cmd_seen(args: argparse.Namespace) -> int:
    """Record, in a document that was just confirmed, how many changes each requirement it names has had."""
    root = Path(args.root).resolve()
    known = changes(root)
    if args.document in ("process", "screen", "module"):
        if not args.id:
            sys.exit("say which one: devdocs.py seen process BP-ORD-002, or devdocs.py seen screen SCR-ORD-020, or devdocs.py seen module MOD-ORD-001")
        paths = list((root / {"process": PROCESSES, "screen": SCREENS, "module": MODULES / "source"}[args.document] / "source").glob(f"*/{args.id}.json")) \
            if args.document != "module" else list((root / MODULES / "source" / "modules").glob(f"{args.id}.json"))
        scope = paths
    else:
        folder = {"architecture": ARCHITECTURE, "database": DATABASE, "plan": PLAN, "environment": ENVIRONMENT, "operation": OPERATION, "api": API}[args.document]
        paths = [root / folder / "source" / "project.json"]
        scope = sorted((root / folder / "source").rglob("*.json"))
    if not paths or not paths[0].is_file():
        sys.exit("that document does not exist")
    target = load_json(paths[0])
    if not isinstance(target, dict):
        sys.exit(f"{paths[0]} is not readable")
    named = sorted({req for path in scope for req, _, _ in named_in(
        {key: value for key, value in (load_json(path) or {}).items() if key != SEEN}
        if isinstance(load_json(path), dict) else load_json(path))})
    target[SEEN] = {req: known[req]["revision"] for req in named if req in known}
    held = sets_now(root)
    pointed = sorted({key for path in scope for key, _ in set_pointers(load_json(path))})
    if pointed:
        target[CODES_SEEN] = {key: held[key] for key in pointed if key in held}
    paths[0].write_text(json.dumps(target, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"recorded {len(target[SEEN])} requirement(s)" + (f" and {len(target.get(CODES_SEEN) or {})} code set(s)" if pointed else "")
          + f" in {paths[0].relative_to(root).as_posix()}")
    unknown = [req for req in named if req not in known]
    if unknown:
        print("not found among the requirements: " + ", ".join(unknown))
    return 0


def cmd_project(args: argparse.Namespace) -> int:
    """The name of the project: what is recorded, what the documents carry, and recording what the user said."""
    root = Path(args.root).resolve()
    path = root / "docs" / "devdocs.json"
    settings = load_json(path)
    if not isinstance(settings, dict):
        sys.exit(f"{path} is missing: the project is not set up for the working documents yet (the init-dev-docs skill)")
    if args.set is not None:
        name = " ".join(args.set.split())
        if not name:
            sys.exit("the name of the project is empty. Ask the user what the project is called, and record that")
        settings["project"] = {"name": name, "on": f"{datetime.now():%Y-%m-%d}", **({"by": person(root)} if person(root) else {})}
        path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if has_documents(root):
            write_index(root)
        print(f"the project is called: {name} (recorded in docs/devdocs.json; docs/index.html carries it at its head)")
    name = project_name(root)
    wordings, titles = named_as(root)
    if not name:
        print("no name of the project is recorded.")
        for wording, folders in sorted(wordings.items(), key=lambda pair: (-len(pair[1]), pair[0])):
            print(f'  "{wording}"  {len(folders)} document(s): {", ".join(folders)}')
        print(("The documents carry the wordings above. Show the user these and ask " if wordings else "Ask the user ")
              + "what the project is called. Do not choose a name yourself, and do not take the name of the folder or of the repository. "
              'Record the answer with: project --set "NAME"')
        return 0
    if args.set is None:
        recorded = settings.get("project") or {}
        print(f"the project is called: {name}" + (f" (recorded on {recorded.get('on')}" + (f" by {recorded.get('by')}" if recorded.get("by") else "") + ")"
                                                  if recorded.get("on") else ""))
    other = {wording: folders for wording, folders in wordings.items()
             if name.casefold() not in wording.casefold() and wording.casefold() not in name.casefold()}
    if other:
        print("These documents carry another name of the project in their title:")
        for wording, folders in sorted(other.items()):
            for folder in folders:
                print(f'  docs/{folder}  "{titles[folder]}"')
        print("Tell the user. A title may be meant as it is: change one only on the user's word, in 'title' of source/project.json of that "
              "document, and render the document again.")
    return 0


def find_root(starts: list[str | None]) -> Path | None:
    for start in starts:
        if not start:
            continue
        here = Path(start).resolve()
        for folder in (here, *here.parents):
            if read(folder / INDEX).startswith(MARK):
                return folder
            settings = load_json(folder / "docs" / "devdocs.json")     # set up, and the index not written yet
            if isinstance(settings, dict) and settings.get("initialized"):
                return folder
    return None


# A coding tool caps what one hook hands over (Claude Code: 10,000 characters; what is longer is cut to a preview of the
# first 2,000 and the agent is not told to read the rest). The index with all its standing rules is longer than that, so
# it is handed over in parts, one hook each, each inside the cap. What every session must see comes first in its part.
HOOK_CAP = 9500
RULES_ONE = ("Whose name an entry carries", "What the user tells you they want is decided", "What you call open is in the decision register",
             "Where a decision lives", "A conversation with you is not a meeting", "Who asked for it", "How you ask the user", "The words you use")
RULES_TWO = ("How an entry of a change history is worded", "A job that may stop at any moment", "Working files are removed when their work is in the documents",
             "A project designs what it has", "When you write code here")


def hook_parts(text: str) -> dict:
    """The index as three texts: where things are, and the standing rules in two halves. A section that no half names
    stays with the first text, so that a new rule is never left out."""
    sections = re.split(r"\n(?=## )", text.replace(MARK, "").strip())
    named = {section.split("\n", 1)[0][3:].strip(): section for section in sections if section.startswith("## ")}
    one = [named[title] for title in RULES_ONE if title in named]
    two = [named[title] for title in RULES_TWO if title in named]
    rest = [section for section in sections if section not in one and section not in two]
    return {"index": "\n\n".join(rest).strip(),
            "rules-1": ("# Standing rules of the working documents (1 of 2)\n\nThey hold in every session, with or without a skill.\n\n" + "\n\n".join(one)) if one else "",
            "rules-2": ("# Standing rules of the working documents (2 of 2)\n\n" + "\n\n".join(two)) if two else ""}


def capped(text: str, notes: str) -> str:
    """The first text inside the cap: what this session must be told comes first and is never cut; the index is cut at a
    section when it is too long, with where the rest is."""
    room = HOOK_CAP - len(notes) - 200
    if len(text) > room:
        kept = ""
        for section in re.split(r"\n(?=## )", text):
            if len(kept) + len(section) + 2 > room:
                break
            kept += ("\n\n" if kept else "") + section
        text = (kept or text[:max(room, 0)]) + f"\n\nThe index goes on in {INDEX.as_posix()}: read it there when you need what is not shown here."
    return (notes.strip() + "\n\n" + text).strip()


def run_hook(part: str = "index") -> int:
    """Hand the index to the agent at session start, one part for each hook. Silent when the project has no index."""
    gemini = bool(os.environ.get("GEMINI_PROJECT_DIR") or os.environ.get("GEMINI_SESSION_ID"))
    try:
        event = json.loads(sys.stdin.read() or "{}")
        root = find_root([os.environ.get("CLAUDE_PROJECT_DIR"), os.environ.get("GEMINI_PROJECT_DIR"),
                          event.get("cwd") if isinstance(event, dict) else None, os.getcwd()])
        if root and part != "index":                 # the standing rules: the same in every session, nothing is written
            context = hook_parts(build_index(root)).get(part, "")     # built here, not read: another hook may be writing the file now
            if context:
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}}, ensure_ascii=False))
                return 0
        elif root:
            fresh = write_readme(root)
            write_index(root)
            settings = load_json(root / "docs" / "devdocs.json")
            lang = str(settings.get("lang") or "en") if isinstance(settings, dict) else "en"
            readme = ("" if not fresh else f"\n{README.as_posix()} was just written: it tells the people of the project how to read the "
                      "documents, how to answer the decision register on the page, and what they can ask for with each skill. Tell the user it is there."
                      + ("" if lang.split("-")[0] in README_TEXT else f" It is in English: translate it into the language of the documents ({lang})."))
            notes = ("# This session\n" + readme
                     + f"\nLookup command for this project: python3 \"{Path(__file__).resolve()}\" find <words>"
                     + f"\nThe whole index, with the standing rules, is at {INDEX.as_posix()}. The standing rules are handed to you beside this text; "
                     "when you were not given them, read them there before you work."
                     + (f"\nThe person working in this session, for every `by` you write: {person(root)}" if person(root) else
                        "\nNo name is known for the person working in this session. Before you write an entry that names a person, ask "
                        "them once which name to record under (the name their colleagues know them by) and keep it: python3 "
                        f"\"{Path(__file__).resolve()}\" who --set \"NAME\". Do not write a role (developer, user) or a tool in its place.")
                     + (f"\n{project_unnamed(root)}" if project_unnamed(root) else "")
                     + (f"\n{skills_updated(root)}" if skills_updated(root) else "")
                     + (f"\n{answers_waiting(root)}" if answers_waiting(root) else "")
                     + (f"\n{work_unfinished(root)}" if work_unfinished(root) else "")
                     + (f"\n{tidy_waiting(root)}" if tidy_waiting(root) else "")
                     + (f"\n\n{work_log(root)}" if work_log(root) else ""))
            context = capped(hook_parts(read(root / INDEX))["index"], notes)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": context}}, ensure_ascii=False))
            return 0
    except Exception:  # noqa: BLE001 - the index is a convenience and must never block a session
        pass
    if gemini:
        print("{}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index", help="write docs/INDEX.md")
    index.add_argument("--wrote", default=None, help="the folder a renderer just wrote into: noted in the journal of work")
    index.add_argument("--root", default=".", help="project root (default: current directory)")
    index.set_defaults(run=cmd_index)
    find = commands.add_parser("find", help="look documents up by words; every word must match")
    find.add_argument("words", nargs="+")
    find.add_argument("--root", default=".")
    find.add_argument("--kind", choices=KINDS, help="only this kind of document")
    find.add_argument("--limit", type=int, default=20, help="most results to print (default: 20)")
    find.add_argument("--transcripts", action="store_true", help="also search the exact words in transcripts")
    impact = commands.add_parser("impact", help="everything that names a requirement (REQ-...) or an item of the decision register (DEC-...), and what was confirmed before it changed")
    impact.add_argument("ids", nargs="+", metavar="REQ")
    impact.add_argument("--root", default=".")
    impact.set_defaults(run=cmd_impact)
    untested = commands.add_parser("untested", help="requirements that no integration, system or acceptance test case names, and modules and operations that no unit test specification names")
    untested.add_argument("--root", default=".")
    untested.set_defaults(run=cmd_untested)
    late = commands.add_parser("stale", help="confirmed documents naming a requirement that changed afterwards")
    late.add_argument("--root", default=".")
    late.set_defaults(run=cmd_stale)
    seen = commands.add_parser("seen", help="record in a just-confirmed document which state of its requirements it saw")
    seen.add_argument("document", choices=("process", "screen", "module", "architecture", "database", "plan", "environment", "operation", "api"))
    seen.add_argument("id", nargs="?", help="for a process, a screen or a module: its id")
    seen.add_argument("--root", default=".")
    seen.set_defaults(run=cmd_seen)
    find.set_defaults(run=cmd_find)
    who = commands.add_parser("who", help="the name entries are recorded under; entries that name an AI tool instead")
    who.add_argument("--fix", action="store_true", help="put the person's name where an AI tool or a role is named")
    who.add_argument("--set", metavar="NAME", help="the name of the person working on this computer, kept in docs/local/ (not committed)")
    who.add_argument("--unset", action="store_true", help="forget the name given on this computer; the one git has is used again")
    who.add_argument("--root", default=".")
    who.set_defaults(run=cmd_who)
    project = commands.add_parser("project", help="the name of the project at the head of docs/index.html: what is recorded and what the documents carry")
    project.add_argument("--set", metavar="NAME", help="the name the user gave when asked what the project is called, kept in docs/devdocs.json")
    project.add_argument("--root", default=".")
    project.set_defaults(run=cmd_project)
    work = commands.add_parser("work", help="the steps of a job, kept in a file so that a session that stops leaves them behind")
    work.add_argument("action", choices=("start", "add", "done", "note", "close", "list"))
    work.add_argument("name", nargs="?", help="a short name of the job, such as screens-of-orders")
    work.add_argument("id", nargs="?", help="for done: the step, such as S03")
    work.add_argument("--goal", help="for start: what the job is for")
    work.add_argument("--step", action="append", help="for start and add: one step; repeat for each")
    work.add_argument("--note", help="for done, note and close: what was found, decided or left")
    work.add_argument("--root", default=None)
    work.set_defaults(run=cmd_work)
    wanted = commands.add_parser("requirements", help="the areas, actors, glossary and every requirement in a line; with area codes "
                                                    "or ids, those requirements in full without their history")
    wanted.add_argument("name", nargs="*", help="area codes (ORD) or requirement ids (REQ-ORD-001)")
    wanted.add_argument("--root", default=None)
    wanted.set_defaults(run=cmd_requirements)
    tidy = commands.add_parser("tidy", help="what lies under .ai/tmp, whether it may go and why; with --delete, remove what is finished")
    tidy.add_argument("name", nargs="*", help="with --delete: also remove these, which no job names")
    tidy.add_argument("--delete", action="store_true")
    tidy.add_argument("--root", default=None)
    tidy.set_defaults(run=cmd_tidy)
    readme = commands.add_parser("readme", help="write docs/README.md, or bring its part on what can be asked for up to date; "
                                 "with --add, put that part at the end of a README that does not have it")
    readme.add_argument("--add", action="store_true")
    readme.add_argument("--root", default=None)
    readme.set_defaults(run=cmd_readme)
    hook = commands.add_parser("hook", help="SessionStart hook")
    hook.add_argument("--part", choices=("index", "rules-1", "rules-2"), default="index",
                      help="which part of the index to hand over; a tool caps what one hook hands over, so each part has a hook of its own")
    hook.set_defaults(run=None)
    args = parser.parse_args()
    return run_hook(args.part) if args.command == "hook" else args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
