#!/usr/bin/env python3
"""Render a requirements specification from its source folder into HTML and Markdown.

The source is the only place requirements are edited:

    docs/requirements/source/
        project.json, areas.json, actors.json, glossary.json
        <area-name>(<CODE>)/[<topic>/]REQ-<CODE>-001.json      one file per requirement

Usage:
    python render_spec.py docs/requirements              # write requirements.html, requirements.md, md/
    python render_spec.py docs/requirements --no-md      # HTML only
    python render_spec.py docs/requirements --check      # validate, write nothing
    python render_spec.py docs/requirements --next-id MEM   # print the next unused id of an area

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import shutil
import sys
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"

CSS = """
:root{
  --ink:#18222d; --muted:#5d6b78; --line:#cdd6dc; --head:#e8eef0;
  --group:#f3f6f7; --paper:#ffffff; --bg:#f5f7f8; --accent:#0b6b5d;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; background:var(--bg); color:var(--ink);
  font:14px/1.6 "Pretendard","Noto Sans KR","Noto Sans JP",-apple-system,BlinkMacSystemFont,
       "Segoe UI","Hiragino Sans","Yu Gothic UI","Malgun Gothic",sans-serif;
  -webkit-font-smoothing:antialiased;
}
.sheet{
  max-width:1200px; margin:40px auto; padding:40px 44px 48px;
  background:var(--paper); border:1px solid var(--line); border-radius:10px;
}
.kind{
  display:flex; align-items:center; margin:0 0 8px; color:var(--accent); font-size:12px; font-weight:600; letter-spacing:.08em;
}
.kind .code{
  margin-left:10px; padding:2px 9px; border:1px solid var(--line); border-radius:999px;
  color:var(--ink); background:var(--group); letter-spacing:.02em;
  font:600 12px/18px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
}
.meta .empty{color:var(--muted)}
.history{margin:0 0 32px}
.history summary{
  display:inline-flex; align-items:center; gap:10px; padding:4px 0;
  cursor:pointer; list-style:none; font-size:16px; font-weight:700; user-select:none;
}
.history summary::-webkit-details-marker{display:none}
.history summary::before{
  content:""; width:7px; height:7px; margin:0 3px 2px 2px;
  border-right:2px solid var(--muted); border-bottom:2px solid var(--muted);
  transform:rotate(-45deg); transition:transform .15s ease;
}
.history[open] summary::before{transform:rotate(45deg)}
.history .count{
  padding:0 8px; border-radius:999px; background:var(--group); border:1px solid var(--line);
  color:var(--muted); font-size:12px; font-weight:600; line-height:18px;
}
.history .table-wrap{margin-top:12px}
.history col.c-date{width:104px}
.history col.c-author{width:128px}
.history td.h-key{background:var(--group); text-align:center; white-space:nowrap}
h1{margin:0 0 24px; font-size:26px; line-height:1.3; font-weight:700; letter-spacing:-.01em}
.meta{
  display:grid; grid-template-columns:max-content 1fr max-content 1fr; gap:10px 20px;
  margin:0 0 20px; padding:18px 0; border-top:1px solid var(--line); border-bottom:1px solid var(--line);
}
.meta dt{color:var(--muted); font-size:12px; font-weight:600; line-height:22px}
.meta dd{margin:0; line-height:22px}
.meta .wide{grid-column:2 / -1}
.bar{display:flex; align-items:baseline; justify-content:space-between; gap:16px; margin:0 0 12px}
h2{margin:0; font-size:16px; font-weight:700}
.legend{margin:0; color:var(--muted); font-size:12px}
.legend b{color:var(--ink)}
.legend .o{color:var(--accent)}
.table-wrap{overflow-x:auto}
table{
  border-collapse:collapse; width:100%; border:1px solid var(--line);
  font-size:13px; line-height:20px;
}
th,td{
  border:1px solid var(--line); padding:5px 10px; height:32px;
  vertical-align:middle; text-align:left; font-weight:400;
}
thead th{background:var(--head); font-weight:600; text-align:center; white-space:nowrap}
col.c-section{width:88px}
col.c-gutter{width:24px}
col.c-case{width:44px}
th.case{padding:8px 0; vertical-align:top}
th.case span{
  display:inline-block; writing-mode:vertical-rl; text-orientation:upright; white-space:nowrap;
  font:600 12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
  letter-spacing:-.04em;
}
th.case .hy{font-style:normal; text-orientation:sideways; margin-inline:3px}
td.mark{padding-left:0; padding-right:0}
td.section{background:var(--head); font-weight:600; text-align:center; white-space:nowrap}
td.gutter{padding:0; background:var(--group); border-top-style:hidden}
td.gutter::before{content:""; display:block; width:23px}
td.item{min-width:260px}
td.group{background:var(--group); font-weight:600}
td.cases-empty{background:var(--group)}
td.mark{text-align:center; font-weight:700; color:var(--accent)}
code{
  font:12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
  padding:1px 5px; border-radius:4px; background:var(--group); border:1px solid var(--line);
}
td.group code{background:var(--paper)}
@media (max-width:720px){
  .sheet{margin:0; padding:24px 16px 32px; border:0; border-radius:0}
  .meta{grid-template-columns:max-content 1fr}
  .meta .wide{grid-column:2}
  .bar{flex-direction:column; gap:4px}
}
@page{size:A4; margin:12mm}
@media print{
  *{-webkit-print-color-adjust:exact; print-color-adjust:exact}
  body{background:#fff}
  .sheet{max-width:none; margin:0; padding:0; border:0}
  .table-wrap{overflow:visible}
  tr{break-inside:avoid}
}

h2 .shown{margin-left:8px; color:var(--muted); font-size:12px; font-weight:400}
.chips{display:flex; flex-wrap:wrap; gap:6px; margin:0; font-size:12px; color:var(--muted)}
.chip{padding:1px 9px; border-radius:999px; border:1px solid var(--line); background:var(--group)}
.chip b{color:var(--ink)}
.tools{display:flex; flex-wrap:wrap; gap:8px; margin:0 0 12px}
.tools input,.tools select{
  height:34px; padding:0 10px; border:1px solid var(--line); border-radius:6px; background:var(--paper);
  color:var(--ink); font:inherit; font-size:13px;
}
.tools input{flex:1 1 260px; min-width:200px}
.tools input:focus,.tools select:focus{outline:2px solid var(--accent); outline-offset:-1px}
td.code{white-space:nowrap; font:600 12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
td.code a,a.ref{color:inherit; text-decoration:none; border-bottom:1px solid var(--line)}
a.ref{font:600 12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
td.center{text-align:center} td.nowrap,td.center{white-space:nowrap}
table.list tbody tr{cursor:pointer}
table.list tbody tr:hover td{background:#f7fafa}
table.list tr.current td{background:#eef5f4}
table.list .sub{display:block; color:var(--muted); font-size:12px; line-height:18px}
.none{margin:12px 0; color:var(--muted); font-size:13px}
.pill{display:inline-block; padding:0 8px; border-radius:999px; border:1px solid var(--line); background:var(--group); font-size:12px; line-height:18px; white-space:nowrap}
.status-agreed,.cover-covered{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-retired{color:var(--muted); text-decoration:line-through}
.status-on_hold,.cover-unconfirmed{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.priority-must{color:#b42318; border-color:#f0c4bf; background:#fdf1f0}
.fold{margin:0 0 6px; font-size:13px}
.fold summary{display:inline-flex; align-items:center; gap:10px; padding:4px 0; cursor:pointer; list-style:none; font-weight:600; user-select:none}
.fold summary::-webkit-details-marker{display:none}
.fold summary::before{content:""; width:6px; height:6px; margin:0 3px 2px 2px; border-right:2px solid var(--muted); border-bottom:2px solid var(--muted); transform:rotate(-45deg); transition:transform .15s ease}
.fold[open] summary::before{transform:rotate(45deg)}
.fold .count{padding:0 8px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--muted); font-size:12px; font-weight:600; line-height:18px}
.fold .table-wrap{margin:8px 0 14px}
.meta{grid-template-columns:max-content 1fr}
.meta .wide{grid-column:2}
.meta ul{margin:0; padding-left:18px}
.bar{margin-top:28px}
.panel{margin:28px 0 0; padding-top:20px; border-top:1px solid var(--line)}
.js .panel{display:none}
.js .panel.active{display:block}
.panel h3{display:flex; align-items:center; gap:10px; margin:0 0 12px; font-size:16px}
.panel h3 .cc{padding:2px 9px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 12px/18px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
.panel h4{margin:18px 0 8px; font-size:13px; color:var(--muted)}
table.detail th.k{width:132px; background:var(--head); font-weight:600; text-align:center; overflow-wrap:anywhere}
table.detail ul,table.hist ul{margin:0; padding-left:18px}
.statement{font-size:14px; font-weight:600}
.wait{display:block; color:var(--muted); font-size:12px}
ul.progress{margin:4px 0 0; padding-left:16px; color:var(--muted); font-size:12px; line-height:18px}
ul.progress b{color:var(--ink); font-weight:600}
h4.party{display:flex; align-items:center; gap:8px; margin:14px 0 0; font-size:13px; color:var(--ink)}
h4.party:first-of-type{margin-top:10px}
.fold h4.party + .table-wrap{margin:6px 0 4px}
table.questions th:first-child{width:128px}
.wait b{color:var(--ink); font-weight:600}
.hint{margin:6px 0 0; color:var(--muted); font-size:12px}
.status-reviewing,.status-unreviewed{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.generated{margin:32px 0 0; color:var(--muted); font-size:12px}
@media print{.tools{display:none} .js .panel{display:block !important; break-inside:avoid}}
"""

JS = r"""
(function () {
  var root = document.documentElement;
  root.classList.add("js");
  var rows = Array.prototype.slice.call(document.querySelectorAll("table.list tbody tr"));
  var query = document.getElementById("q");
  var selects = Array.prototype.slice.call(document.querySelectorAll("[data-filter]"));
  var shown = document.querySelector("[data-shown]");
  var none = document.querySelector(".none");

  function each(selector, fn) { Array.prototype.forEach.call(document.querySelectorAll(selector), fn); }

  function apply() {
    var words = query.value.toLowerCase().split(/\s+/).filter(Boolean);
    var count = 0;
    rows.forEach(function (row) {
      var ok = words.every(function (word) { return row.dataset.text.indexOf(word) >= 0; });
      selects.forEach(function (select) {
        if (!select.value) { return; }
        var have = row.dataset[select.dataset.filter];
        var hit = select.dataset.filter === "waiting" ? have.split("|").indexOf(select.value) >= 0 : have === select.value;
        if (!hit) { ok = false; }
      });
      row.hidden = !ok;
      if (ok) { count += 1; }
    });
    shown.textContent = count;
    none.hidden = count > 0;
  }

  function show(id, scroll) {
    var panel = document.getElementById(id);
    if (!panel || !panel.classList.contains("panel")) { return; }
    each(".panel", function (el) { el.classList.toggle("active", el === panel); });
    rows.forEach(function (row) { row.classList.toggle("current", row.dataset.id === id); });
    if (scroll) { panel.scrollIntoView({ behavior: "smooth", block: "start" }); }
    if (history.replaceState) { history.replaceState(null, "", "#" + id); }
  }

  query.addEventListener("input", apply);
  selects.forEach(function (select) { select.addEventListener("change", apply); });
  rows.forEach(function (row) {
    row.addEventListener("click", function (event) { event.preventDefault(); show(row.dataset.id, true); });
  });
  each("a.ref", function (link) {
    link.addEventListener("click", function (event) {
      event.preventDefault();
      show(link.getAttribute("href").slice(1), true);
    });
  });
  window.addEventListener("beforeprint", function () {
    each("details:not([open])", function (el) { el.open = true; el.dataset.printOpened = "1"; });
  });
  window.addEventListener("afterprint", function () {
    each("details[data-print-opened]", function (el) { el.open = false; delete el.dataset.printOpened; });
  });
  if (location.hash.length > 1) { show(location.hash.slice(1), false); }
  // A link inside the page to another requirement changes the address and nothing else: show that requirement too.
  window.addEventListener("hashchange", function () { if (location.hash.length > 1) { show(location.hash.slice(1), true); } });
})();
"""


def load_labels(lang: str) -> dict | None:
    """Return the label set for a language code, or None when labels/ has no file for it."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", lang or ""):
        return None
    for name in (lang, lang.split("-")[0]):  # pt-BR falls back to pt
        path = LABELS_DIR / f"{name}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


CSS += """
/* narrow windows: a table wider than the page shows a shade at its right edge until it is scrolled to the end */
.table-wrap{overflow-x:auto;
  background:linear-gradient(to left, var(--paper, #fff), var(--paper, #fff)) right center / 24px 100% no-repeat local,
             linear-gradient(to left, rgba(24,34,45,.26), rgba(24,34,45,0)) right center / 14px 100% no-repeat scroll}
@media (max-width:760px){
  .tabs{flex-wrap:wrap; row-gap:4px}
  td.center, td.nowrap, td.code.nowrap, a.ref{white-space:normal}
  td, th{overflow-wrap:break-word}
  thead th, td.num, th.num, td.who, td .pill{white-space:normal}
  th, td{padding-left:8px; padding-right:8px}
  td.item{min-width:150px}
  td.name, table.sum td.name{min-width:110px}
  table.steps th:nth-child(3), table.steps td:nth-child(3){min-width:150px}
  table.steps th:nth-child(6), table.steps td:nth-child(6){min-width:110px}
  table.wide td.w{min-width:130px}
  table.wait td.q{min-width:170px}
  table.sum, table.wbs, .table-wrap>table, .detail .card .table-wrap>table, table.cost.short{min-width:0}
  table.sum td.num .sub, table.wbs td.num .sub{min-width:0}
  .browse>*, .detail, .detail .card{min-width:0}
  pre.ddl, pre{max-width:100%; overflow-x:auto}
}
@media print{.table-wrap{background:none}}
"""


def fail(errors: list[str]) -> None:
    for message in errors:
        print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def inline(text: str) -> str:
    """Escape text and turn `backticks` into <code>."""
    parts = str(text).split("`")
    out = []
    for index, part in enumerate(parts):
        escaped = html.escape(part)
        if index % 2 == 0:
            out.append(escaped)
        elif index < len(parts) - 1:
            out.append(f"<code>{escaped}</code>")
        else:
            out.append("`" + escaped)  # unmatched backtick stays literal
    return "".join(out)


def changed(text) -> str:
    """What changed, for the cell of a change history. One line stays as it is. Of several lines, a line that starts
    with "- " is an item of a list and any other line is a heading over the items that follow it."""
    lines = [line.strip() for line in str(text or "").split("\n") if line.strip()]
    if len(lines) < 2:
        return inline(text)
    out, items = [], []

    def close() -> None:
        if items:
            out.append('<ul style="margin:2px 0 6px;padding-left:18px">' + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul>")
            items.clear()
    for line in lines:
        if line.startswith(("- ", "* ")):
            items.append(line[2:].strip())
        else:
            close()
            out.append(f'<div style="font-weight:700">{inline(line)}</div>')
    close()
    return "".join(out)


def block(text: str) -> str:
    """Inline markup, keeping the line breaks the author put in."""
    return "<br>".join(inline(line) for line in str(text).split("\n"))


def md_cell(text: str) -> str:
    """Make text safe inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", "<br>")


CATEGORIES = ("business", "functional", "nonfunctional", "interface", "domain", "constraint")
STATUSES = ("unreviewed", "reviewing", "agreed", "on_hold", "retired")
PRIORITIES = ("must", "should", "could", "wont", "unset")
RELATIONS = ("depends", "conflicts", "related")
# Every field a requirement file may hold. A field outside this list is not read, so what was written in it
# would be missing from the page without anyone noticing: the render says so.
ITEM_FIELDS = ("id", "title", "actor", "statement", "reason", "category", "quality", "priority", "phase", "built",
               "status", "acceptance", "decisions", "design_notes", "related", "supersedes", "history")
# Non-functional checklist: the ISO/IEC 25010:2023 product quality characteristics other than
# functional suitability, plus three areas the IPA non-functional requirements grades add.
QUALITIES = (
    "performance", "compatibility", "interaction", "reliability", "security",
    "maintainability", "flexibility", "safety", "operations", "migration", "environment",
)
ITEM_ID = re.compile(r"^REQ-([A-Z0-9]{2,4})-(\d{3,})$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
AREA_FOLDER = re.compile(r"^(.+)\(([A-Z0-9]{2,4})\)$")


def read_json(path: Path):
    _SOURCE_READ.append(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail([f"missing file: {path}"])
    except json.JSONDecodeError as error:
        fail([f"{path}: not valid JSON ({error})"])


def load(root: Path) -> dict:
    """Read source/ into one structure. Area and topic of an item come from where its file sits."""
    source = root / "source"
    if not source.is_dir():
        fail([f"{source} does not exist; requirements live in <root>/source/"])
    data = {
        "project": read_json(source / "project.json"),
        "areas": read_json(source / "areas.json"),
        "actors": read_json(source / "actors.json"),
        "stakeholders": read_json(source / "stakeholders.json"),
        "glossary": read_json(source / "glossary.json") if (source / "glossary.json").exists() else [],
        "items": [],
        "problems": [],
    }
    for folder in sorted(p for p in source.iterdir() if p.is_dir()):
        match = AREA_FOLDER.match(folder.name)
        if not match:
            data["problems"].append(f"{folder}: area folders are named <name>(<CODE>), e.g. member(MEM)")
            continue
        code = match.group(2)
        for path in sorted(folder.rglob("*.json")):
            relative = path.relative_to(folder)
            if len(relative.parts) > 2:
                data["problems"].append(f"{path}: topics go one level deep inside an area")
                continue
            item = read_json(path)
            item["_path"] = path
            item["_area"] = code
            item["_folder"] = folder.name
            item["_topic"] = relative.parts[0] if len(relative.parts) == 2 else ""
            data["items"].append(item)
    data["items"].sort(key=lambda item: str(item.get("id", "")))
    attach_register(root, data)
    return data


def attach_register(root: Path, data: dict) -> None:
    """Give each requirement the waiting items of the decision register it lists.

    Open questions are not kept in a requirement. They are items of the register (the
    track-decisions skill), questions and proposals alike, and a requirement lists their ids
    under 'decisions'. Here the waiting ones are attached as the requirement's open
    questions, so the rest of this script can show them and who they wait on.
    """
    project = data["project"] if isinstance(data["project"], dict) else {}
    base = str(project.get("decisions_root") or "docs/decisions")
    register = {}
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        if (candidate / "source").is_dir():
            for path in sorted((candidate / "source").rglob("DEC-*.json"), key=lambda path: path.name):
                entry = read_json(path)
                if isinstance(entry, dict) and entry.get("id"):
                    register[entry["id"]] = entry
            break
    data["register"] = register
    for item in data["items"]:
        ident = item.get("id")
        if item.get("open_questions"):
            data["problems"].append(
                f"{ident}: 'open_questions' is not kept in a requirement. Register each question with the "
                "track-decisions skill and list its id under 'decisions'")
        listed = item.get("decisions") if isinstance(item.get("decisions"), list) else []
        asked = []
        for key in listed:
            entry = register.get(key)
            if entry is None:
                data["problems"].append(f"{ident}: {key} is not in the decision register")
            elif entry.get("status") == "waiting":
                asked.append({"id": key, "kind": str(entry.get("kind") or "question"), "text": str(entry.get("question") or entry.get("summary") or ""),
                              "question": f'{key} ' + str(entry.get("question") or entry.get("summary") or ""),
                              "waiting_on": entry.get("waiting_on") or [], "progress": entry.get("progress") or []})
        item["open_questions"] = asked


def criterion(entry) -> tuple[str, str]:
    """One acceptance criterion as (text, the register item it waits on).

    A plain string comes from the requirement's own source. A criterion the material does not give
    is written `{ "text": ..., "proposed": true, "decision": "DEC-..." }`: it is shown as proposed
    until the item is settled.
    """
    if isinstance(entry, dict):
        return str(entry.get("text") or ""), str(entry.get("decision") or "") if entry.get("proposed") else ""
    return str(entry), ""


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors = list(data["problems"])
    warnings: list[str] = []
    project = data["project"]

    lang = project.get("lang")
    custom = project.get("labels") or {}
    if not isinstance(lang, str) or not lang:
        errors.append("project.json: 'lang' must be the language code of the document")
    else:
        base = load_labels(lang) or {}
        missing = [key for key in load_labels("en") if not (custom.get(key) or base.get(key))]
        if missing:
            where = f"labels/{lang}.json is incomplete" if base else f"there is no labels/{lang}.json"
            errors.append(f"{where}; translate these keys in project.json 'labels': " + ", ".join(missing))
    for key in ("title", "summary"):
        if not project.get(key):
            errors.append(f"project.json: needs '{key}'")
    for entry in project.get("not_applicable", []):
        if not isinstance(entry, dict) or entry.get("quality") not in QUALITIES or not entry.get("reason"):
            errors.append("project.json: each 'not_applicable' entry needs a known 'quality' and a 'reason'")
        elif not entry.get("by") or not DATE.match(str(entry.get("on") or "")):
            errors.append(f"project.json: not_applicable '{entry['quality']}' needs 'by' (who said it does not apply) and 'on' (YYYY-MM-DD). "
                          "That a quality does not apply is somebody's statement, not a conclusion of the writer: ask, and until then leave it out, "
                          "which shows it as unconfirmed")

    areas: dict[str, dict] = {}
    for area in data["areas"]:
        code = area.get("code")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{2,4}", code):
            errors.append(f"areas.json: area code {code!r} must be 2 to 4 uppercase letters or digits")
            continue
        if code in areas:
            errors.append(f"areas.json: area code {code} is defined twice")
        for key in ("folder", "name", "scope"):
            if not area.get(key):
                errors.append(f"areas.json: area {code} needs '{key}'")
        areas[code] = area
    actors = {actor.get("name") for actor in data["actors"] if actor.get("name")}
    for actor in data["actors"]:
        if not actor.get("name") or not actor.get("description"):
            errors.append("actors.json: every actor needs 'name' and 'description'")

    stakeholders = {person.get("name") for person in data["stakeholders"] if person.get("name")}
    for person in data["stakeholders"]:
        if not person.get("name") or not person.get("answers"):
            errors.append("stakeholders.json: every entry needs 'name' and 'answers' "
                          "(what kind of question goes to them)")

    seen: dict[str, Path] = {}
    statements: dict[str, str] = {}
    for item in data["items"]:
        path = item["_path"]
        ident = item.get("id")
        match = ITEM_ID.match(ident) if isinstance(ident, str) else None
        if not match:
            errors.append(f"{path}: 'id' {ident!r} must look like REQ-MEM-001")
            continue
        if path.stem != ident:
            errors.append(f"{path}: the file name must be the id ({ident}.json)")
        if ident in seen:
            errors.append(f"{ident}: defined in two files ({seen[ident]} and {path})")
        seen[ident] = path
        code = match.group(1)
        if code != item["_area"]:
            errors.append(f"{ident}: sits in the folder of area {item['_area']}; an id never changes area")
        area = areas.get(item["_area"])
        if not area:
            errors.append(f"{ident}: area {item['_area']} is not defined in areas.json")
        else:
            if area.get("folder") and item["_folder"] != f"{area['folder']}({area['code']})":
                errors.append(f"{ident}: folder {item['_folder']!r} should be "
                              f"{area['folder']}({area['code']}) as defined in areas.json")
            topics = {topic.get("key") for topic in area.get("topics", [])}
            if item["_topic"] and item["_topic"] not in topics:
                errors.append(f"{ident}: topic folder {item['_topic']!r} is not listed under area "
                              f"{area['code']} in areas.json")
        for key in ("title", "statement"):
            if not item.get(key):
                errors.append(f"{ident}: needs '{key}'")
        actor = item.get("actor")
        if actor not in actors:
            errors.append(f"{ident}: 'actor' {actor!r} is not in actors.json; "
                          "every requirement names who acts, using a defined actor")
        elif item.get("statement") and actor not in item["statement"]:
            errors.append(f"{ident}: the statement must name its actor ({actor}) so it reads "
                          "as who must do what")
        if item.get("category") not in CATEGORIES:
            errors.append(f"{ident}: 'category' must be one of {', '.join(CATEGORIES)}")
        if item.get("category") == "nonfunctional" and item.get("quality") not in QUALITIES:
            errors.append(f"{ident}: a non-functional requirement needs 'quality', one of "
                          + ", ".join(QUALITIES))
        if item.get("category") != "nonfunctional" and item.get("quality"):
            errors.append(f"{ident}: 'quality' is only for non-functional requirements")
        if item.get("status") not in STATUSES:
            errors.append(f"{ident}: 'status' must be one of {', '.join(STATUSES)}")
        item.setdefault("priority", "unset")
        if item.get("priority") not in PRIORITIES:
            errors.append(f"{ident}: 'priority' must be one of {', '.join(PRIORITIES[:-1])}, or left out while nobody has said")
        built = item.get("built")
        if built is not None:
            if not isinstance(built, dict) or built.get("state") not in ("built", "partial", "not_built") \
                    or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(built.get("checked", ""))):
                errors.append(f"{ident}: 'built' says whether the requirement is implemented: 'state' (built, partial, "
                              "not_built) and 'checked' (the date the code was looked at), with 'refs' (paths) "
                              "when it is built or partly built")
            elif built["state"] != "not_built" and not (isinstance(built.get("refs"), list) and built["refs"]):
                errors.append(f"{ident}: 'built.refs' lists the files the implementation was found in")
        if item.get("phase") is not None and not re.match(r"^[a-z][a-z0-9_]*$", str(item["phase"])):
            errors.append(f"{ident}: 'phase' is the key of a phase of the project plan (lowercase, such as phase1); "
                          "leave it out while no phase was agreed")
        history = item.get("history")
        if not isinstance(history, list) or not history:
            errors.append(f"{ident}: needs 'history' with at least the entry that introduced it")
        else:
            for number, entry in enumerate(history, 1):
                if not entry.get("date") or not entry.get("change"):
                    errors.append(f"{ident} history {number}: needs 'date' and 'change'")
                source = entry.get("source") or {}
                if not source.get("kind") or not source.get("label"):
                    errors.append(f"{ident} history {number}: needs 'source' with 'kind' and 'label' "
                                  "(what the change is based on)")
        for field in ("acceptance", "open_questions", "design_notes"):
            if not isinstance(item.get(field, []), list):
                errors.append(f"{ident}: '{field}' must be a list")
        for question in item.get("open_questions", []) if isinstance(item.get("open_questions"), list) else []:
            asked_of = question.get("waiting_on") if isinstance(question, dict) else None
            if not isinstance(question, dict) or not question.get("question"):
                errors.append(f"{ident}: each open question needs 'question'")
            elif not isinstance(asked_of, list) or not asked_of or not all(
                    isinstance(name, str) and name for name in asked_of):
                errors.append(f"{ident}: 'waiting_on' of an open question is a list of "
                              "stakeholder names: who has to answer it")
            else:
                names = waiting(question)
                if len(set(names)) != len(names):
                    errors.append(f"{ident}: an open question lists the same name twice in 'waiting_on'")
                for name in names:
                    if name not in stakeholders:
                        errors.append(f"{ident}: open question waits on {name!r}, "
                                      "who is not in stakeholders.json")
                for step in question.get("progress", []):
                    if not isinstance(step, dict) or not step.get("date") or not step.get("note"):
                        errors.append(f"{ident}: each progress entry of an open question needs 'date' and 'note'")
                    elif step.get("by") and step["by"] not in stakeholders:
                        errors.append(f"{ident}: progress entry by {step['by']!r}, who is not in stakeholders.json")
        for note in item.get("design_notes", []) if isinstance(item.get("design_notes"), list) else []:
            source = note.get("source") if isinstance(note, dict) else None
            if not isinstance(note, dict) or not note.get("text") or not source or not source.get("label"):
                errors.append(f"{ident}: each design note needs 'text' and a 'source'")
        for number, entry in enumerate(item.get("acceptance", []) if isinstance(item.get("acceptance"), list) else [], 1):
            if isinstance(entry, str):
                continue
            where = f"{ident} acceptance {number}"
            if not isinstance(entry, dict) or not entry.get("text"):
                errors.append(f"{where}: a criterion is a sentence, or {{ 'text', 'proposed': true, 'decision': 'DEC-...' }} when the material does not give it")
                continue
            if entry.get("proposed") is not True:
                errors.append(f"{where}: written as an object but not marked 'proposed': true. A criterion from the requirement's source is a plain sentence")
                continue
            asked = data.get("register", {}).get(str(entry.get("decision") or ""))
            if asked is None:
                errors.append(f"{where}: a proposed criterion names in 'decision' the item of the decision register that asks whether it holds "
                              "(register it with the track-decisions skill)")
            elif asked.get("status") in ("approved", "answered"):
                errors.append(f"{where}: {asked['id']} is settled. Write the criterion as it was decided, as a plain sentence, add a history entry "
                              "citing the item, and take the mark off; or remove the criterion")
            elif item.get("status") == "agreed":
                errors.append(f"{where}: the requirement is agreed while this criterion is still proposed and {asked['id']} waits")
        if item.get("status") == "unreviewed" and item.get("open_questions"):
            errors.append(f"{ident}: status 'unreviewed', but {', '.join(str(q.get('id')) for q in item['open_questions'])} of the decision register "
                          "wait on it: someone has to decide or answer, so the status is 'reviewing'")
        if item.get("status") == "reviewing" and not item.get("open_questions"):
            warnings.append(f"{ident}: status 'reviewing' with no waiting item of the decision register listed under 'decisions': "
                            "say what is being decided and who is asked, or the status is 'unreviewed'")
        if item.get("status") == "agreed":
            asked = [q["id"] for q in item.get("open_questions", []) if q.get("kind") == "question"]
            proposed = [q["id"] for q in item.get("open_questions", []) if q.get("kind") != "question"]
            if asked:
                errors.append(f"{ident}: status 'agreed', but {', '.join(asked)} of the decision register still "
                              f"{'waits' if len(asked) == 1 else 'wait'} on it. A requirement with a question waiting on it is "
                              "'reviewing', also when the people who decide said they want it: set the status to 'reviewing' "
                              "and write in the history what they said; it becomes 'agreed' when its questions are answered")
            if proposed:
                warnings.append(f"{ident}: agreed, and {', '.join(proposed)} of the decision register "
                                f"{'proposes' if len(proposed) == 1 else 'propose'} a change to it that nobody has answered yet")
            if not item.get("acceptance"):
                warnings.append(f"{ident}: agreed but has no acceptance criteria")
        if item.get("status") == "retired" and item.get("open_questions"):
            warnings.append(f"{ident}: retired but still has open questions; remove them, "
                            "nobody should be asked about a retired requirement")
        text = " ".join(str(item.get("statement", "")).split())
        if text and item.get("status") != "retired":
            if text in statements:
                errors.append(f"{ident}: same statement as {statements[text]}; "
                              "one requirement is written once")
            statements[text] = ident
    for item in data["items"]:
        for key in item:
            if key.startswith("_") or key in ITEM_FIELDS or key == "open_questions":
                continue
            near = difflib.get_close_matches(key, ITEM_FIELDS, n=1, cutoff=0.6)
            warnings.append(f"{item.get('id')}: field '{key}' is not a field of a requirement and is not shown"
                            + (f"; did you mean '{near[0]}'?" if near else "")
                            + f". The fields are: {', '.join(ITEM_FIELDS)} (references/source.md)")
        links = item.get("related", [])
        if not isinstance(links, list) or any(not isinstance(link, dict) for link in links):
            errors.append(f"{item.get('id')}: 'related' is a list of objects, each "
                          f'{{"id": "REQ-...", "relation": "{RELATIONS[0]}"}} with a relation of {", ".join(RELATIONS)}')
            item["related"] = []
            continue
        for link in links:
            if link.get("id") not in seen or link.get("relation") not in RELATIONS:
                errors.append(f"{item.get('id')}: related entry {link!r} needs an existing 'id' and a "
                              f"'relation' of {', '.join(RELATIONS)}")
    history = project.get("history")
    if not isinstance(history, list) or not history:
        errors.append("project.json: needs 'history', the list of material reflected so far")
    for number, entry in enumerate(history if isinstance(history, list) else [], 1):
        if not isinstance(entry, dict) or not entry.get("date") or not entry.get("summary") or not isinstance(entry.get("source"), dict):
            errors.append(f"project.json history[{number}]: needs 'date', 'summary' and 'source' (an object with 'kind' and 'label')")
    if not isinstance(data.get("glossary"), list):
        errors.append("glossary.json: a list of terms")
    for number, term in enumerate(data["glossary"] if isinstance(data.get("glossary"), list) else [], 1):
        if not isinstance(term, dict) or not term.get("term") or not term.get("definition"):
            errors.append(f"glossary.json [{number}]: needs 'term' and 'definition'")
        elif not isinstance(term.get("aliases", []), list):
            errors.append(f"glossary.json [{number}]: 'aliases' is a list")
    for name in ("scope_in", "scope_out"):
        if name in project and not isinstance(project[name], list):
            errors.append(f"project.json: '{name}' is a list of sentences")
    return errors, warnings


def labels_of(data: dict) -> dict:
    labels = dict(load_labels(data["project"]["lang"]) or {})
    labels.update(data["project"].get("labels") or {})
    return labels


def area_of(data: dict, item: dict) -> dict:
    return next(area for area in data["areas"] if area["code"] == item["_area"])


def topic_name(area: dict, key: str) -> str:
    for topic in area.get("topics", []):
        if topic.get("key") == key:
            return str(topic.get("name") or key)
    return ""


def kind_prefix(source: dict, labels: dict) -> str:
    """The kind of a source, to stand before its label; empty when the label already says it ("Email from Tanaka")."""
    kind = str(labels.get("source_" + str(source.get("kind")), source.get("kind") or ""))
    said = str(source.get("label") or "").lower()
    return "" if not kind or kind.lower().split()[0] in said else f"{kind}: "


def source_text(source: dict) -> str:
    return f"{source['label']} ({source['ref']})" if source.get("ref") else str(source["label"])


def source_html(source: dict) -> str:
    label = inline(source["label"])
    ref = str(source.get("ref") or "")
    if re.match(r"https?://", ref):
        return f'<a href="{html.escape(ref)}">{label}</a>'
    return f"{label} <code>{html.escape(ref)}</code>" if ref else label


def quality_cover(data: dict) -> list[tuple[str, str, str]]:
    """For each non-functional quality: covered (with ids), not applicable (with reason), or unconfirmed."""
    skipped = {entry["quality"]: f'{entry["reason"]} ({entry.get("by")}, {entry.get("on")})' if entry.get("by") else entry["reason"]
               for entry in data["project"].get("not_applicable", [])}
    rows = []
    for quality in QUALITIES:
        ids = [item["id"] for item in data["items"]
               if item.get("quality") == quality and item["status"] != "retired"]
        if ids:
            rows.append((quality, "covered", ", ".join(ids)))
        elif quality in skipped:
            rows.append((quality, "na", skipped[quality]))
        else:
            rows.append((quality, "unconfirmed", ""))
    return rows


def waiting(question: dict) -> list[str]:
    """Names of everyone an open question waits on."""
    value = question.get("waiting_on")
    return [str(name) for name in value] if isinstance(value, list) else []


def progress_html(question: dict) -> str:
    """What has happened on an open question so far: partial answers, redirections."""
    steps = question.get("progress") or []
    if not steps:
        return ""
    lines = []
    for step in steps:
        who = f"<b>{inline(step['by'])}</b>: " if step.get("by") else ""
        based = f" ({source_html(step['source'])})" if step.get("source") else ""
        lines.append(f'<li>{html.escape(str(step["date"]))} {who}{inline(step["note"])}{based}</li>')
    return f'<ul class="progress">{"".join(lines)}</ul>'


def open_questions(data: dict) -> list[tuple[str, dict]]:
    return [(item["id"], question) for item in data["items"] if item["status"] != "retired"
            for question in item.get("open_questions", [])]


def pill(kind: str, value: str, labels: dict) -> str:
    return f'<span class="pill {kind}-{value}">{html.escape(labels[f"{kind}_{value}"])}</span>'



def by_day(entries: list[dict], middle) -> str:
    """History rows in which entries of one day by one person share the date and the name.

    Each entry keeps its own line and its own source; the date and the person are shown once for the run, so that a
    day on which a requirement was written from three sources reads as one day."""
    rows, at = [], 0
    while at < len(entries):
        key = (str(entries[at].get("date")), str(entries[at].get("by") or ""))
        end = at
        while end + 1 < len(entries) and (str(entries[end + 1].get("date")), str(entries[end + 1].get("by") or "")) == key:
            end += 1
        span = f' rowspan="{end - at + 1}"' if end > at else ""
        for number in range(at, end + 1):
            first = number == at
            rows.append("<tr>" + (f'<td class="center"{span}>{html.escape(key[0])}</td>' if first else "") + middle(entries[number])
                        + (f'<td class="center"{span}>{html.escape(key[1])}</td>' if first else "") + "</tr>")
        at = end + 1
    return "".join(rows)

def render_item(data: dict, item: dict, labels: dict) -> str:
    area = area_of(data, item)
    topic = topic_name(area, item["_topic"])
    where = area["name"] + (f" / {topic}" if topic else "")
    category = labels[f"category_{item['category']}"]
    if item.get("quality"):
        category += f" · {labels['quality_' + item['quality']]}"

    def row(label: str, body: str) -> str:
        return f'<tr><th class="k">{html.escape(labels[label])}</th><td>{body}</td></tr>'

    def bullets(values: list) -> str:
        out = []
        for value in values:
            text, asked = criterion(value)
            mark = f'<span class="pill status-reviewing">{html.escape(labels["proposed"])}</span> ' if isinstance(value, dict) else ""
            out.append(f"<li>{mark}{inline(text)}" + (f" <code>{html.escape(asked)}</code>" if asked else "") + "</li>")
        return "<ul>" + "".join(out) + "</ul>"

    rows = [
        row("statement", f'<span class="statement">{inline(item["statement"])}</span>'),
        row("actor", inline(item["actor"])),
        row("area", html.escape(where)),
        row("category", html.escape(category)),
        row("priority", pill("priority", item["priority"], labels)),
        row("status", pill("status", item["status"], labels)),
    ]
    if item.get("phase"):
        rows.append(row("phase", f'<code>{html.escape(str(item["phase"]))}</code>'))
    if isinstance(item.get("built"), dict):
        built = item["built"]
        refs = " ".join(f"<code>{html.escape(str(ref))}</code>" for ref in built.get("refs") or [])
        rows.append(row("built", f'<b>{html.escape(labels["built_" + built["state"]])}</b> '
                                 f'({html.escape(str(built.get("checked", "")))}) {refs}'))
    if item.get("reason"):
        rows.append(row("reason", inline(item["reason"])))
    if item.get("acceptance"):
        rows.append(row("acceptance", bullets(item["acceptance"])))
    if item.get("open_questions"):
        asked = "".join(
            f'<li>{inline(question["question"])}'
            + f'<span class="wait">{html.escape(labels["waiting_on"])}: '
              f'<b>{", ".join(inline(name) for name in waiting(question))}</b></span>'
            + f'{progress_html(question)}</li>'
            for question in item["open_questions"])
        rows.append(row("open_questions", f"<ul>{asked}</ul>"))
    if item.get("related"):
        links = "".join(
            f'<li>{html.escape(labels["relation_" + link["relation"]])}: '
            f'<a class="ref" href="#{html.escape(link["id"])}">{html.escape(link["id"])}</a></li>'
            for link in item["related"])
        rows.append(row("related", f"<ul>{links}</ul>"))
    if item.get("design_notes"):
        notes = "".join(f'<li>{inline(note["text"])}<span class="wait">{source_html(note["source"])}</span></li>'
                        for note in item["design_notes"])
        rows.append(row("design_notes", f'<ul>{notes}</ul><p class="hint">{html.escape(labels["design_notes_hint"])}</p>'))
    history = by_day(item["history"], lambda entry: (
        f'<td>{changed(entry["change"])}</td><td>{html.escape(kind_prefix(entry["source"], labels))}{source_html(entry["source"])}</td>'))
    ident = html.escape(item["id"])
    return (
        f'<section class="panel" id="{ident}">'
        f'<h3><span class="cc">{ident}</span>{inline(item["title"])}</h3>'
        f'<div class="table-wrap"><table class="detail"><tbody>{"".join(rows)}</tbody></table></div>'
        f'<h4>{html.escape(labels["history"])}</h4>'
        '<div class="table-wrap"><table class="hist"><thead><tr>'
        f'<th>{html.escape(labels["date"])}</th><th>{html.escape(labels["change"])}</th>'
        f'<th>{html.escape(labels["source"])}</th><th>{html.escape(labels["by"])}</th>'
        f"</tr></thead><tbody>{history}</tbody></table></div></section>"
    )


def search_text(data: dict, item: dict, labels: dict) -> str:
    area = area_of(data, item)
    parts = [item["id"], item["title"], item["statement"], item["actor"], area["name"], area["code"],
             topic_name(area, item["_topic"]), item.get("reason", ""),
             *[criterion(entry)[0] for entry in item.get("acceptance", [])],
             *[f"{question['question']} "
               + " ".join(waiting(question)) + " "
               + " ".join(f"{step.get('by', '')} {step['note']}" for step in question.get("progress", []))
               for question in item.get("open_questions", [])],
             *[note["text"] for note in item.get("design_notes", [])]]
    for entry in item["history"]:
        parts += [entry["change"], source_text(entry["source"]), str(entry.get("by") or ""), str(entry["date"])]
    return html.escape(" ".join(str(part) for part in parts if part).lower())


def render(data: dict) -> str:
    labels = labels_of(data)
    project = data["project"]
    items = data["items"]

    def options(name: str, values: list[tuple[str, str]]) -> str:
        body = f'<option value="">{html.escape(labels[name])}: {html.escape(labels["all"])}</option>'
        body += "".join(f'<option value="{html.escape(value)}">{html.escape(text)}</option>'
                        for value, text in values)
        return f'<select data-filter="{name}" aria-label="{html.escape(labels[name])}">{body}</select>'

    filters = (
        options("area", [(area["code"], f"{area['name']} ({area['code']})") for area in data["areas"]])
        + options("category", [(value, labels[f"category_{value}"]) for value in CATEGORIES])
        + options("status", [(value, labels[f"status_{value}"]) for value in STATUSES])
        + options("priority", [(value, labels[f"priority_{value}"]) for value in PRIORITIES])
        + options("waiting", [(person["name"], person["name"]) for person in data["stakeholders"]])
    )
    rows = []
    for item in items:
        area = area_of(data, item)
        ident = html.escape(item["id"])
        rows.append(
            f'<tr data-id="{ident}" data-area="{area["code"]}" data-category="{item["category"]}" '
            f'data-status="{item["status"]}" data-priority="{item["priority"]}" '
            f'data-waiting="{html.escape("|".join(sorted({name for q in item.get("open_questions", []) for name in waiting(q)})))}" '
            f'data-text="{search_text(data, item, labels)}">'
            f'<td class="code"><a href="#{ident}">{ident}</a></td>'
            f'<td><b>{inline(item["title"])}</b><span class="sub">{inline(item["statement"])}</span></td>'
            f'<td class="center">{inline(item["actor"])}</td>'
            f'<td class="center">{html.escape(labels["category_" + item["category"]])}</td>'
            f'<td class="center">{pill("priority", item["priority"], labels)}</td>'
            f'<td class="center">{pill("status", item["status"], labels)}</td></tr>'
        )
    panels = [render_item(data, item, labels) for item in items]

    def fold(label: str, count: int, body: str) -> str:
        return (f'<details class="fold"><summary>{html.escape(labels[label])}'
                f'<span class="count">{count}</span></summary>{body}</details>')

    def table(heads: list[str], body_rows: list[str], classes: str = "") -> str:
        head = "".join(f"<th>{html.escape(labels[key])}</th>" for key in heads)
        return (f'<div class="table-wrap"><table class="{classes}"><thead><tr>{head}</tr></thead>'
                f'<tbody>{"".join(body_rows)}</tbody></table></div>')

    area_rows = []
    for area in data["areas"]:
        topics = ", ".join(str(topic.get("name") or topic.get("key")) for topic in area.get("topics", []))
        count = sum(1 for item in items if item["_area"] == area["code"])
        area_rows.append(f'<tr><td class="code">{area["code"]}</td><td>{html.escape(area["name"])}</td>'
                         f'<td>{inline(area["scope"])}</td><td>{html.escape(topics)}</td>'
                         f'<td class="center">{count}</td></tr>')
    actor_rows = [f'<tr><td class="nowrap"><b>{inline(actor["name"])}</b></td><td>{inline(actor["description"])}</td></tr>'
                  for actor in data["actors"]]
    glossary_rows = [
        f'<tr><td class="nowrap"><b>{inline(term["term"])}</b></td><td>{inline(term["definition"])}</td>'
        f'<td>{html.escape(", ".join(term.get("aliases", [])))}</td></tr>' for term in data["glossary"]]
    cover = quality_cover(data)
    cover_rows = [
        f'<tr><td class="nowrap">{html.escape(labels["quality_" + quality])}</td>'
        f'<td class="center"><span class="pill cover-{state}">{html.escape(labels["cover_" + state])}</span></td>'
        f"<td>{inline(note)}</td></tr>" for quality, state, note in cover]
    questions = open_questions(data)
    # One line per person asked: a question waiting on two parties shows under both.
    asked = [(person["name"], ident, question) for person in data["stakeholders"]
             for ident, question in questions if person["name"] in waiting(question)]
    stakeholder_rows = [
        f'<tr><td class="nowrap"><b>{inline(person["name"])}</b></td><td>{inline(person["answers"])}</td>'
        f'<td class="center">{sum(1 for name, _, _ in asked if name == person["name"])}</td></tr>'
        for person in data["stakeholders"]]

    # One small table per party asked. A question that waits on several parties is listed in
    # each of their tables, with the others shown as tags.
    question_tables = []
    for person in data["stakeholders"]:
        mine = [(ident, question) for name, ident, question in asked if name == person["name"]]
        if not mine:
            continue
        body = [
            f'<tr><td class="code">{html.escape(str(question.get("id") or ""))}</td>'
            f'<td>{inline(question.get("text") or question["question"])}{progress_html(question)}</td>'
            f'<td class="code"><a class="ref" href="#{ident}">{ident}</a></td></tr>'
            for ident, question in mine]
        question_tables.append(
            f'<h4 class="party">{inline(person["name"])}<span class="count">{len(mine)}</span></h4>'
            + table(["id", "question", "requirement"], body, "questions"))
    history_rows = [by_day(project["history"], lambda entry: (
        f'<td>{changed(entry["summary"])}</td><td>{source_html(entry["source"])}</td>'))]

    def scope(values: list) -> str:
        return "<ul>" + "".join(f"<li>{inline(value)}</li>" for value in values) + "</ul>"

    chips = "".join(
        f'<span class="chip">{html.escape(labels["status_" + status])} '
        f'<b>{sum(1 for item in items if item["status"] == status)}</b></span>' for status in STATUSES)
    title = html.escape(project["title"])
    return f"""<!DOCTYPE html>
<html lang="{html.escape(project["lang"])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<main class="sheet">
<p class="kind">{html.escape(labels["kind"])}</p>
<h1>{title}</h1>
<dl class="meta">
<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project["summary"])}</dd>
<dt>{html.escape(labels["scope_in"])}</dt><dd class="wide">{scope(project.get("scope_in", []))}</dd>
<dt>{html.escape(labels["scope_out"])}</dt><dd class="wide">{scope(project.get("scope_out", []))}</dd>
</dl>
{fold("areas", len(data["areas"]), table(["code", "area", "scope", "topics", "count"], area_rows))}
{fold("actors", len(data["actors"]), table(["actor", "description"], actor_rows))}
{fold("stakeholders", len(data["stakeholders"]), table(["stakeholder", "answers", "open_count"], stakeholder_rows))}
{fold("glossary", len(data["glossary"]), table(["term", "definition", "aliases"], glossary_rows))}
{fold("quality_checklist", len(cover), table(["quality", "cover", "note"], cover_rows))}
{fold("open_questions", len(questions), "".join(question_tables))}
{fold("document_history", len(project["history"]), table(["date", "change", "source", "by"], history_rows))}
<div class="bar">
<h2>{html.escape(labels["requirements"])} <span class="shown"><b data-shown>{len(items)}</b> / {len(items)}</span></h2>
<p class="chips">{chips}</p>
</div>
<div class="tools">
<input type="search" id="q" placeholder="{html.escape(labels["search"])}" aria-label="{html.escape(labels["search"])}">
{filters}
</div>
<div class="table-wrap">
<table class="list">
<thead><tr><th>{html.escape(labels["id"])}</th><th>{html.escape(labels["requirement"])}</th><th>{html.escape(labels["actor"])}</th>
<th>{html.escape(labels["category"])}</th><th>{html.escape(labels["priority"])}</th><th>{html.escape(labels["status"])}</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
<p class="none" hidden>{html.escape(labels["no_match"])}</p>
</div>
{chr(10).join(panels)}
<p class="generated">{html.escape(labels["generated"])}</p>
</main>
<script>{JS}</script>
</body>
</html>
"""


def md_item(data: dict, item: dict, labels: dict) -> str:
    area = area_of(data, item)
    topic = topic_name(area, item["_topic"])
    up = "../../" if item["_topic"] else "../"
    category = labels[f"category_{item['category']}"]
    if item.get("quality"):
        category += f" · {labels['quality_' + item['quality']]}"
    lines = [
        f"# {item['id']} {item['title']}",
        "",
        f"[{labels['requirements']}]({up}../requirements.md) / [{area['name']}]({up}{item['_folder']}/README.md)"
        + (f" / {topic}" if topic else ""),
        "",
        f"> {item['statement']}",
        "",
        f"- **{labels['actor']}**: {item['actor']}",
        f"- **{labels['category']}**: {category}",
        f"- **{labels['priority']}**: {labels['priority_' + item['priority']]}",
        f"- **{labels['status']}**: {labels['status_' + item['status']]}",
    ]
    if item.get("phase"):
        lines.append(f"- **{labels['phase']}**: `{item['phase']}`")
    if isinstance(item.get("built"), dict):
        built = item["built"]
        lines.append(f"- **{labels['built']}**: {labels['built_' + built['state']]} ({built.get('checked', '')}) "
                     + " ".join(f"`{ref}`" for ref in built.get("refs") or []))
    if item.get("reason"):
        lines.append(f"- **{labels['reason']}**: {item['reason']}")
    if item.get("acceptance"):
        lines += ["", f"## {labels['acceptance']}", "", *[f"- {criterion(value)[0]}" + (f" ({labels['proposed']}, {criterion(value)[1]})" if isinstance(value, dict) else "") for value in item["acceptance"]]]
    if item.get("open_questions"):
        lines += ["", f"## {labels['open_questions']}", ""]
        for question in item["open_questions"]:
            lines.append(f"- {question['question']}")
            lines.append(f"  - {labels['waiting_on']}: {', '.join(f'**{name}**' for name in waiting(question))}")
            for step in question.get("progress", []):
                who = f"{step['by']}: " if step.get("by") else ""
                based = f" ({source_text(step['source'])})" if step.get("source") else ""
                lines.append(f"  - {step['date']} {who}{step['note']}{based}")
    if item.get("design_notes"):
        lines += ["", f"## {labels['design_notes']}", "", f"_{labels['design_notes_hint']}_", ""]
        lines += [f"- {note['text']} ({source_text(note['source'])})" for note in item["design_notes"]]
    if item.get("related"):
        lines += ["", f"## {labels['related']}", ""]
        lines += [f"- {labels['relation_' + link['relation']]}: {link['id']}" for link in item["related"]]
    lines += ["", f"## {labels['history']}", "",
              f"| {labels['date']} | {labels['change']} | {labels['source']} | {labels['by']} |", "|---|---|---|---|"]
    for entry in item["history"]:
        lines.append(f"| {entry['date']} | {md_cell(entry['change'])} | {kind_prefix(entry['source'], labels)}"
                     f"{md_cell(source_text(entry['source']))} | {md_cell(entry.get('by') or '')} |")
    lines += ["", f"<!-- {labels['generated']} -->"]
    return "\n".join(lines) + "\n"


def md_area(data: dict, area: dict, labels: dict) -> str:
    items = [item for item in data["items"] if item["_area"] == area["code"]]
    lines = [f"# {area['name']} ({area['code']})", "", f"[{labels['requirements']}](../../requirements.md)", "",
             str(area["scope"]), ""]
    groups = [("", "")] + [(topic["key"], str(topic.get("name") or topic["key"])) for topic in area.get("topics", [])]
    for key, name in groups:
        chosen = [item for item in items if item["_topic"] == key]
        if not chosen:
            continue
        if name:
            lines += [f"## {name}", ""]
        lines += [f"| {labels['id']} | {labels['requirement']} | {labels['actor']} | {labels['priority']} | {labels['status']} |",
                  "|---|---|---|---|---|"]
        for item in chosen:
            path = (f"{key}/" if key else "") + f"{item['id']}.md"
            lines.append(f"| [{item['id']}]({path}) | {md_cell(item['title'])} | {md_cell(item['actor'])} "
                         f"| {labels['priority_' + item['priority']]} | {labels['status_' + item['status']]} |")
        lines.append("")
    lines.append(f"<!-- {labels['generated']} -->")
    return "\n".join(lines) + "\n"


def md_index(data: dict, labels: dict) -> str:
    project = data["project"]
    lines = [f"# {project['title']}", "", f"{labels['kind']} · [HTML](requirements.html)", "", str(project["summary"]), ""]
    for key in ("scope_in", "scope_out"):
        if project.get(key):
            lines += [f"**{labels[key]}**", "", *[f"- {value}" for value in project[key]], ""]
    lines += [f"## {labels['areas']}", "",
              f"| {labels['code']} | {labels['area']} | {labels['scope']} | {labels['count']} |", "|---|---|---|:-:|"]
    for area in data["areas"]:
        folder = f"{area['folder']}({area['code']})"
        count = sum(1 for item in data["items"] if item["_area"] == area["code"])
        link = f"[{area['name']}](md/{folder.replace('(', '%28').replace(')', '%29')}/README.md)" if count else area["name"]
        lines.append(f"| {area['code']} | {link} | {md_cell(area['scope'])} | {count} |")
    if data["actors"]:
        lines += ["", f"## {labels['actors']}", "", f"| {labels['actor']} | {labels['description']} |", "|---|---|"]
        lines += [f"| {md_cell(actor['name'])} | {md_cell(actor['description'])} |" for actor in data["actors"]]
    if data["stakeholders"]:
        lines += ["", f"## {labels['stakeholders']}", "", f"| {labels['stakeholder']} | {labels['answers']} |", "|---|---|"]
        lines += [f"| {md_cell(person['name'])} | {md_cell(person['answers'])} |" for person in data["stakeholders"]]
    if data["glossary"]:
        lines += ["", f"## {labels['glossary']}", "", f"| {labels['term']} | {labels['definition']} | {labels['aliases']} |", "|---|---|---|"]
        lines += [f"| {md_cell(term['term'])} | {md_cell(term['definition'])} | {md_cell(', '.join(term.get('aliases', [])))} |" for term in data["glossary"]]
    lines += ["", f"## {labels['quality_checklist']}", "",
              f"| {labels['quality']} | {labels['cover']} | {labels['note']} |", "|---|---|---|"]
    for quality, state, note in quality_cover(data):
        lines.append(f"| {labels['quality_' + quality]} | {labels['cover_' + state]} | {md_cell(note)} |")
    questions = open_questions(data)
    if questions:
        lines += ["", f"## {labels['open_questions']}"]
        for person in data["stakeholders"]:
            asked = [(ident, question) for ident, question in questions if person["name"] in waiting(question)]
            if asked:
                lines += ["", f"### {person['name']}", ""]
                for ident, question in asked:
                    lines.append(f"- {question['question']} ({labels['requirement']} {ident})")
                    for step in question.get("progress", []):
                        who = f"{step['by']}: " if step.get("by") else ""
                        lines.append(f"  - {step['date']} {who}{step['note']}")
    lines += ["", f"## {labels['document_history']}", "",
              f"| {labels['date']} | {labels['change']} | {labels['source']} | {labels['by']} |", "|---|---|---|---|"]
    for entry in project["history"]:
        lines.append(f"| {entry['date']} | {md_cell(entry['summary'])} | {md_cell(source_text(entry['source']))} "
                     f"| {md_cell(entry.get('by') or '')} |")
    lines += ["", f"<!-- {labels['generated']} -->"]
    return "\n".join(lines) + "\n"


def write_outputs(root: Path, data: dict, with_md: bool) -> list[Path]:
    labels = labels_of(data)
    written = [root / "requirements.html"]
    written[0].write_text(render(data), encoding="utf-8")
    md_root = root / "md"
    if md_root.exists():
        # md/ holds generated files only, so it is rebuilt from scratch. Refuse if anything else is in there.
        strangers = [path for path in md_root.rglob("*") if path.is_file() and path.suffix != ".md"]
        if strangers:
            fail([f"{md_root} contains files this script did not write, e.g. {strangers[0]}; move them out"])
        shutil.rmtree(md_root)
    index = root / "requirements.md"
    if not with_md:
        if index.exists():
            index.unlink()
        return written
    index.write_text(md_index(data, labels), encoding="utf-8")
    written.append(index)
    for area in data["areas"]:
        if not any(item["_area"] == area["code"] for item in data["items"]):
            continue
        folder = md_root / f"{area['folder']}({area['code']})"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "README.md").write_text(md_area(data, area, labels), encoding="utf-8")
        written.append(folder / "README.md")
    for item in data["items"]:
        folder = md_root / item["_folder"] / item["_topic"] if item["_topic"] else md_root / item["_folder"]
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{item['id']}.md"
        path.write_text(md_item(data, item, labels), encoding="utf-8")
        written.append(path)
    return written


def numbered(prefix: str, number: int, ids, least: int = 3) -> str:
    """The next id, as wide as the ids of this kind are. A number that no longer fits is not given out: every id of the
    kind is widened first (001 becomes 0001), so that the ids of one kind keep one width and sort as they count."""
    width = max([len(str(ident).rsplit("-", 1)[1]) for ident in ids] + [least])
    if len(str(number)) > width:
        kind = prefix.split("-")[0]
        sys.exit(f"{prefix}{number} needs {len(str(number))} digits and the {kind} ids have {width}. Tell the user, then widen every {kind} id first: "
                 f"python3 <find-dev-docs skill>/scripts/ids.py widen {kind}   (it lists what would change; --write does it). Then ask for the id again")
    return f"{prefix}{number:0{width}d}"


def next_id(data: dict, code: str) -> str:
    if code not in {area["code"] for area in data["areas"]}:
        fail([f"area {code} is not defined in areas.json"])
    numbers = [int(match.group(2)) for item in data["items"]
               if (match := ITEM_ID.match(str(item.get("id", "")))) and match.group(1) == code]
    return numbered(f"REQ-{code}-", max(numbers, default=0) + 1, [item["id"] for item in data["items"] if ITEM_ID.match(str(item.get("id", "")))])



def decisions_out_of_force(root, project) -> list:
    """Citations of a decision that no longer holds: replaced by a later one, rejected or withdrawn.

    A decision that was overturned must not go on being cited as if it applied. The history of a thing keeps the
    old id (that is what happened); everything else that names it is an error until it cites what holds now.
    """
    source = Path(root) / "source"
    base = str((project or {}).get("decisions_root") or "docs/decisions")
    here = Path(root).resolve()
    register = next((place / "source" for place in [Path(base), *(up / base for up in [here, *here.parents][:6])] if (place / "source").is_dir()), None)
    if register is None or not source.is_dir() or register.resolve() == source.resolve():
        return []
    items = []
    for path in register.rglob("DEC-*.json"):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(item, dict) and item.get("id"):
            items.append(item)
    gone = {str(item["id"]): f"was {item['status']}" for item in items if item.get("status") in ("rejected", "withdrawn", "void")}
    for item in items:
        if item.get("status") in ("approved", "answered"):
            for old in item.get("supersedes") or []:
                gone[str(old)] = f"was replaced by {item['id']}"
    if not gone:
        return []
    cited = re.compile(r"(?<![A-Za-z0-9_])DEC-\d{3,}(?![A-Za-z0-9_])")

    def walk(node, found):
        if isinstance(node, dict):
            for key, value in node.items():
                if key not in ("history", "progress"):
                    walk(value, found)
        elif isinstance(node, list):
            for value in node:
                walk(value, found)
        elif isinstance(node, str):
            found.update(ident for ident in cited.findall(node) if ident in gone)

    problems = []
    for path in sorted(source.rglob("*.json")):
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(content, dict) and content.get("status") in ("retired", "removed"):
            continue
        found = set()
        walk(content, found)
        for ident in sorted(found):
            problems.append(f"{path.relative_to(source)}: cites {ident}, which {gone[ident]}. A decision that no longer holds is not a basis: "
                            "cite the decision that replaced it or the requirement it led to, or take the citation out (the history keeps the old id)")
    return problems


def set_up_or_stop(args: argparse.Namespace) -> None:
    """Write nothing into a project that was not set up.

    The setup (init-dev-docs) is where files the project already keeps in the folders of the working documents
    are found and moved aside, so writing before it could overwrite them. A path outside any docs/ folder, such
    as an example, is not a project and is left alone.
    """
    if getattr(args, "check", False):
        return
    for value in vars(args).values():
        if not isinstance(value, (str, Path)) or not str(value):
            continue
        try:
            path = Path(value).resolve()
        except OSError:
            continue
        for folder in (path, *path.parents):
            if folder.name == "docs":
                try:
                    done = json.loads((folder / "devdocs.json").read_text(encoding="utf-8")).get("initialized")
                except (OSError, ValueError, AttributeError):
                    done = None
                if not done:
                    sys.exit(f"ERROR: this project is not set up for the working documents ({folder / 'devdocs.json'} does "
                             "not say so). Set it up first with the init-dev-docs skill: it looks for files the project "
                             "already has in the folders this skill writes into. Nothing was written.")
                return



_INDEX_SCRIPT = Path(__file__).resolve().parents[2] / "find-dev-docs" / "scripts" / "devdocs.py"


def _index_again() -> None:
    """A document was written: write the index of all documents again, so that a new document is listed at once and not
    only when the next session starts. The index is the work of the find-dev-docs skill, which stands beside this one."""
    import os
    import subprocess
    if {"--check", "--kit", "-h", "--help"} & set(sys.argv[1:]) or os.environ.get("DEVDOCS_NO_INDEX"):
        return
    script = _INDEX_SCRIPT
    folder = next((Path(arg) for arg in sys.argv[1:] if not arg.startswith("-") and Path(arg).is_dir()), None)
    root = next((up for up in [folder.resolve(), *folder.resolve().parents] if (up / "docs" / "devdocs.json").is_file()), None) if folder else None
    if not script.is_file() or root is None:
        return
    try:
        wrote = folder.resolve().relative_to(root).as_posix()
        subprocess.run([sys.executable, "-B", str(script), "index", "--root", str(root), "--wrote", wrote], capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


# Where a source document holds names the author chose, not fields. Under the keys of UNREAD_MAPS the names are
# chosen and what they hold is checked; under the keys of UNREAD_FREE everything is data of the author.
# UNREAD_NOTES are fields the references give that no script reads: a note for whoever writes the document.
UNREAD_MAPS = ()
UNREAD_FREE = ("labels",)
UNREAD_NOTES = ()

# --- fields that no script of this skill reads: the same lines in every render_spec.py (tools/unknown_fields_everywhere.py) ---
_FIELD_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")
_NAMES_READ: list = []
_SOURCE_READ: list = []


def _names_read() -> tuple:
    """(names, starts, ends, own, kept): every name a script can read from a source document of this skill.

    Taken once per run from the text of the scripts themselves, because a list kept by hand falls behind them. `own`
    is each lowercase word the scripts of this skill hold in quotes, and where a script of the page parses the source
    it carries, each word after a dot as well (it reads fields as `.name`). `kept` is the same for the scripts of the
    skills that have no document of their own: they read and write the documents of the others (the id of a drawing,
    what a document had seen of the requirements). `names` is both, with the keys of the label files (a document may
    give its own labels). `starts` and `ends` are the quoted pieces a name is put together from (a kind after
    type_, an end before _card). A field outside all of these is certainly not read.
    """
    if not _NAMES_READ:
        own, kept, starts, ends = set(), set(), set(), set()
        folder = Path(__file__).resolve().parent
        parses = "JSON" + ".parse("
        others = [path for path in sorted(folder.parent.parent.glob("*/scripts/*.py"))
                  if path.parent != folder and not (path.parent / "render_spec.py").is_file()]
        for path in sorted(folder.glob("*.py")) + others:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, ValueError):
                continue
            found = kept if path.parent != folder else own
            found.update(re.findall(r"""["']([a-z][a-z0-9_]*)["']""", text))
            starts.update(re.findall(r"""["']([a-z][a-z0-9_]+_)(?:["']|\{)""", text))
            ends.update(re.findall(r"""(?:\}|\+\s*["']|endswith\(\s*["'])(_[a-z0-9_]{2,})["']""", text))
            if parses in text:
                found.update(re.findall(r"\.([a-z][a-z0-9_]*)\b", text))
        names = own | kept | set(UNREAD_NOTES)
        for path in sorted((folder.parent / "labels").glob("*.json")):
            try:
                content = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(content, dict):
                names.update(key for key in content if isinstance(key, str))
        _NAMES_READ.append((names, tuple(sorted(starts)), tuple(sorted(ends)), own, kept - own))
    return _NAMES_READ[0]


def unread_fields(documents: list) -> list:
    """One warning for each field of the source documents that no script reads.

    `documents` is a list of (where, content, top): the file, what was read from it, and whether the fields of the
    document itself are looked at (false when another check names them already; what they hold is looked at either
    way). A wrong warning costs more than a missing one, since it gets what the user wrote deleted, so nothing is
    said where there is doubt:
    - an object any of whose keys is not a plain lowercase name (an id, a code, a number) is keyed by data;
    - so is one where the names that are not read are two or more and outnumber the rest;
    - a name that is the `key` or the `id` of something in the documents was chosen by the author;
    - what stands under a field that only a script of another skill keeps is that script's;
    - UNREAD_MAPS and UNREAD_FREE name the places this script knows to hold the author's own names, and
      UNREAD_NOTES the fields the references give although nothing draws them.
    """
    import difflib
    names, starts, ends, own, kept = _names_read()
    chosen, levels, found = set(), {}, []

    def collect(value) -> None:
        if isinstance(value, dict):
            chosen.update(value[name] for name in ("key", "id") if isinstance(value.get(name), str))
            for inner in value.values():
                collect(inner)
        elif isinstance(value, list):
            for inner in value:
                collect(inner)

    def walk(where: str, value, path: str, level: tuple, check: bool) -> None:
        if isinstance(value, list):
            for index, inner in enumerate(value):
                walk(where, inner, f"{path}[{index}]", level, check)
            return
        if not isinstance(value, dict):
            return
        keys = [key for key in value if isinstance(key, str) and not key.startswith("_")]
        unread = [key for key in keys if not (key in names or key in chosen or key.startswith(starts) or key.endswith(ends))]
        plain = check and all(_FIELD_NAME.match(key) for key in keys) and not (len(unread) > 1 and 2 * len(unread) > len(keys))
        if plain:
            levels.setdefault(level, set()).update(key for key in keys if key in own)
            found.extend((where, path, level, key) for key in unread)
        for key in keys:
            if key not in UNREAD_FREE and key not in kept:
                walk(where, value[key], f"{path}.{key}" if path else key, level + (key if plain else "*",), key not in UNREAD_MAPS)

    for where, content, top in documents:
        collect(content)
    for where, content, top in documents:
        if top or not isinstance(content, dict):
            walk(str(where), content, "", (), True)
            continue
        for key, inner in content.items():      # the fields of the document itself are named by another check
            if isinstance(key, str) and not key.startswith("_") and key not in UNREAD_FREE and key not in kept:
                walk(str(where), inner, key, (key,), key not in UNREAD_MAPS)
    warnings = []
    for where, path, level, key in found:
        near = (difflib.get_close_matches(key, sorted(levels.get(level, ())), n=1, cutoff=0.75)
                or difflib.get_close_matches(key, sorted(own), n=1, cutoff=0.85))
        warnings.append(f"{where}: field '{key}'" + (f" in {path}" if path else "") + " is not read by this render and is not shown"
                        + (f"; did you mean '{near[0]}'? " if near else ". ")
                        + "What it holds is missing from the page: keep it, under the name the references of this skill give. "
                        "A field kept on purpose for something else (a customer's own format) starts with '_' and is left alone")
    return warnings


def unread_source(root, top=None) -> list:
    """The warnings of unread_fields for the files this run read from the source folder of the document."""
    source, documents = (Path(root) / "source").resolve(), []
    for path in dict.fromkeys(_SOURCE_READ):
        try:
            place = path.resolve().relative_to(source).as_posix()
            documents.append((f"source/{place}", json.loads(path.read_text(encoding="utf-8")), top(place) if top else True))
        except (OSError, ValueError):
            continue
    return unread_fields(documents)
# --- end of the fields that no script of this skill reads ---


def main() -> None:
    import atexit
    atexit.register(_index_again)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", type=Path, help="the requirements folder, e.g. docs/requirements")
    parser.add_argument("--no-md", action="store_true", help="write the HTML only")
    parser.add_argument("--check", action="store_true", help="validate source/ without writing anything")
    parser.add_argument("--next-id", metavar="AREA", help="print the next unused id for an area code and exit")
    args = parser.parse_args()
    set_up_or_stop(args)

    data = load(args.root)
    if args.next_id:
        print(next_id(data, args.next_id))
        return
    errors, warnings = validate(data)
    warnings += unread_source(args.root, lambda place: "/" not in place)      # the fields of a requirement itself: ITEM_FIELDS
    errors += decisions_out_of_force(args.root, data["project"])
    if errors:
        fail(errors)
    if not args.check:
        for path in write_outputs(args.root, data, with_md=not args.no_md):
            print(f"wrote {path}")
    labels = labels_of(data)
    print(f"\n{len(data['items'])} requirements")
    unconfirmed = [labels["quality_" + quality] for quality, state, _ in quality_cover(data) if state == "unconfirmed"]
    if unconfirmed:
        print("non-functional areas not confirmed yet: " + ", ".join(unconfirmed))
    questions = open_questions(data)
    if questions:
        print(f"open questions: {len(questions)}")
    for message in warnings:
        print(f"WARNING: {message}")


if __name__ == "__main__":
    main()
