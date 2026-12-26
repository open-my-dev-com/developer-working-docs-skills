#!/usr/bin/env python3
"""Render a unit test specification (JSON) into HTML, with a Markdown companion.

Usage:
    python render_spec.py spec.json --out-dir docs/test/unit
        writes  docs/test/unit/<CODE>/<CODE>.html
                docs/test/unit/<CODE>/<CODE>.md            (index: case list and history)
                docs/test/unit/<CODE>/md-case/<CASE>.md    (one file per case)
    python render_spec.py spec.json --out-dir docs/test/unit --no-md     # HTML only
    python render_spec.py spec.json -o spec.html                         # one HTML file, nothing else
    python render_spec.py --extract docs/test/unit/<CODE>/<CODE>.html -o spec.json

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

SPEC_CODE = re.compile(r"^UT-[A-Z0-9]{1,4}$")
CASE_CODE = re.compile(r"^UT-[A-Z0-9]{1,4}-\d{2,}$")
SOURCE_ID = "spec-source"
MODULE_ID = re.compile(r"^MOD-[A-Z0-9]{2,4}-\d{3,}$")
MODULE_IN_TEXT = re.compile(r"(?<![A-Za-z0-9_-])MOD-[A-Z0-9]{2,4}-\d{3,}(?![A-Za-z0-9_-])")
GONE = ("retired", "removed")

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"


def load_labels(lang: str) -> dict | None:
    """Return the label set for a language code, or None when labels/ has no file for it."""
    if not re.fullmatch(r"[A-Za-z0-9-]+", lang or ""):
        return None
    for name in (lang, lang.split("-")[0]):  # pt-BR falls back to pt
        path = LABELS_DIR / f"{name}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


JS = """
(function () {
  window.addEventListener("beforeprint", function () {
    Array.prototype.forEach.call(document.querySelectorAll("details:not([open])"), function (el) {
      el.open = true; el.dataset.printOpened = "1";
    });
  });
  window.addEventListener("afterprint", function () {
    Array.prototype.forEach.call(document.querySelectorAll("details[data-print-opened]"), function (el) {
      el.open = false; delete el.dataset.printOpened;
    });
  });
})();
"""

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
td.item .name{display:inline-block;min-width:8em;padding-right:12px;color:var(--muted)}
td.item .pick{margin-left:8px;font-size:11px;font-weight:400;color:var(--muted);border:1px solid var(--line);border-radius:3px;padding:0 5px}
dd.content .part{margin:0 0 12px}
dd.content .part:last-child{margin-bottom:0}
dd.content h3{font-size:13px;margin:0 0 3px;font-weight:600}
dd.content ul{margin:0;padding-left:18px}
table.caselist{width:auto;margin:4px 0 0;border-collapse:collapse}
table.caselist td{border:1px solid var(--line);padding:4px 12px;text-align:left}
table.caselist td.cc{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;white-space:nowrap}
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


# Words of the page that came after the first label sets. A spec that brings its own 'labels' for a language without a
# file was written before them, so for these the English word stands in until that spec is next edited.
LATER_LABELS = ("purpose", "setup", "case_list", "one_of", "modules")


def prepare(raw: dict) -> dict:
    """The spec as the rest of the script reads it: 'cases' as the list of codes, the name of each case beside it. The
    file as it was written is kept, because that is what the page carries."""
    spec = dict(raw)
    spec["_source"] = raw
    cases = raw.get("cases")
    if isinstance(cases, list):
        spec["cases"] = [case.get("code") if isinstance(case, dict) else case for case in cases]
        spec["_case_titles"] = {case.get("code"): str(case.get("title") or "") for case in cases if isinstance(case, dict)}
    return spec


def row_text(node: dict) -> str:
    """A row as one line: its statement, or the name of an attribute with its value."""
    return f"{node['text']}: {node['value']}" if node.get("value") not in (None, "") else str(node["text"])


def is_group(node: dict) -> bool:
    return "children" in node


def row_count(node: dict) -> int:
    if is_group(node):
        return 1 + sum(row_count(child) for child in node["children"])
    return 1


def max_depth(nodes: list[dict], depth: int = 0) -> int:
    deepest = depth
    for node in nodes:
        if is_group(node):
            deepest = max(deepest, max_depth(node["children"], depth + 1))
    return deepest


def group_history(history: list) -> list[dict]:
    """Merge entries that share a date and an author, oldest first."""
    groups: dict[tuple[str, str], dict] = {}
    for entry in history:
        if not isinstance(entry, dict) or not entry.get("date"):
            continue
        key = (str(entry["date"]), str(entry.get("author") or ""))
        group = groups.setdefault(key, {"date": key[0], "author": key[1], "changes": []})
        changes = entry.get("changes")
        group["changes"] += [str(c) for c in changes] if isinstance(changes, list) else []
    return sorted(groups.values(), key=lambda group: group["date"])


def render_history(history: list, labels: dict) -> str:
    groups = group_history(history)
    rows = []
    for group in groups:
        span = len(group["changes"])
        attr = f' rowspan="{span}"' if span > 1 else ""
        for index, change in enumerate(group["changes"]):
            cells = ""
            if index == 0:
                cells = (f'<td class="h-key"{attr}>{html.escape(group["date"])}</td>'
                         f'<td class="h-key"{attr}>{html.escape(group["author"] or labels["unknown"])}</td>')
            rows.append(f"<tr>{cells}<td>{inline(change)}</td></tr>")
    newline = "\n"
    return (
        '<details class="history">'
        f'<summary>{html.escape(labels["history"])}<span class="count">{len(groups)}</span></summary>'
        '<div class="table-wrap"><table>'
        '<colgroup><col class="c-date"><col class="c-author"><col></colgroup>'
        "<thead><tr>"
        f'<th>{html.escape(labels["history_date"])}</th>'
        f'<th>{html.escape(labels["history_author"])}</th>'
        f'<th>{html.escape(labels["history_changes"])}</th>'
        "</tr></thead>"
        f"<tbody>{newline}{newline.join(rows)}{newline}</tbody></table></div></details>"
    )


PACKED_LENGTH = 120
SENTENCE_END = re.compile(r"[.!?。！？](?=\s+\S)")


def validate(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    lang = spec.get("lang")
    custom = spec.get("labels") or {}
    if not isinstance(lang, str) or not lang:
        errors.append("'lang' must be the language code of the document (ko, ja, en, fr, ...)")
    elif not isinstance(custom, dict):
        errors.append("'labels' must be an object")
    else:
        base = load_labels(lang) or {}
        missing = [key for key in load_labels("en") if not (custom.get(key) or base.get(key))
                   and not (key in LATER_LABELS and not base)]
        if missing:
            where = f"labels/{lang}.json is incomplete" if base else f"there is no labels/{lang}.json"
            errors.append(f"{where}; translate these keys in the spec's 'labels': " + ", ".join(missing))
    spec_code = spec.get("code")
    if not isinstance(spec_code, str) or not SPEC_CODE.match(spec_code):
        errors.append(f"'code' {spec_code!r} must look like UT-XXXX "
                      "(UT, then 1 to 4 uppercase letters or digits)")
        spec_code = None
    cases = spec.get("cases")
    if not isinstance(cases, list) or not cases:
        return ["'cases' must be a non-empty list: each case an object with 'code' and 'title'"], warnings
    titles = spec.get("_case_titles") or {}
    unnamed = [str(code) for code in cases if not titles.get(code)]
    if unnamed:
        warnings.append(f"{', '.join(unnamed)}: no 'title'. A reader of the table sees a code and cannot tell what the case is "
                        "there for: write each case as {\"code\": ..., \"title\": what it tests, in a few words}")
    if not isinstance(spec.get("purpose"), list) or not spec.get("purpose"):
        warnings.append("no 'purpose': list what this specification verifies, one point an entry (it takes the place of 'summary')")
    elif any(not isinstance(one, str) or not one.strip() for one in spec["purpose"]):
        errors.append("'purpose' is a list of sentences")
    if "setup" in spec and (not isinstance(spec["setup"], list) or any(not isinstance(one, str) or not one.strip() for one in spec["setup"])):
        errors.append("'setup' is a list of what is set up for the test, a name an entry; the values are in the table")
    target = spec.get("target")
    if target is None:
        warnings.append("no 'target': name what is under test apart from the title, for example "
                        "[{\"name\": \"Module\", \"value\": \"MOD-ORD-002\"}, {\"name\": \"Function\", \"value\": \"`calculateTotal`\"}]")
    elif not isinstance(target, list) or any(not isinstance(one, dict) or not one.get("name") or not one.get("value") for one in target):
        errors.append("'target' is a list of {\"name\": ..., \"value\": ...}")
    modules = spec.get("modules")
    if modules is None:
        worded = list(dict.fromkeys(MODULE_IN_TEXT.findall(" ".join(str(one.get("value")) for one in target)))) if isinstance(target, list) and all(
            isinstance(one, dict) for one in target) else []
        if worded:
            warnings.append(f"'target' names {', '.join(worded)} in words only, so nothing compares the id with the module design and the "
                            "module is listed as one that no unit test specification names. Add 'modules': "
                            + json.dumps([{"id": ident, "operations": ["<each operation tested, by its physical name>"]} for ident in worded])
                            + " ('operations' is left out when the whole module is tested)")
    elif not isinstance(modules, list) or not modules or any(
            not isinstance(one, dict) or not isinstance(one.get("id"), str) or not MODULE_ID.match(one["id"]) for one in modules):
        errors.append("'modules' is a non-empty list of {\"id\": \"MOD-<AREA>-<NNN>\", \"operations\": [...]}: each module of the module design "
                      "this specification tests, by its id")
    else:
        if len({one["id"] for one in modules}) != len(modules):
            errors.append("'modules' names a module twice; a module is one entry with all its operations")
        for one in modules:
            listed = one.get("operations")
            if listed is not None and (not isinstance(listed, list) or not listed or any(not isinstance(key, str) or not key.strip() for key in listed)):
                errors.append(f"'modules': 'operations' of {one['id']} is a non-empty list of the physical names of the operations tested; "
                              "leave it out when the whole module is tested")
    for code in cases:
        if not isinstance(code, str) or not CASE_CODE.match(code):
            errors.append(f"case code {code!r} must look like UT-XXXX-01 "
                          "(UT, 1 to 4 uppercase letters or digits, 2 or 3 digit number)")
        elif spec_code and not code.startswith(spec_code + "-"):
            errors.append(f"case code {code!r} must start with the spec code {spec_code!r}")
    if len(set(cases)) != len(cases):
        errors.append("case codes must be unique")
    known = set(cases)

    history = spec.get("history")
    if not isinstance(history, list) or not history:
        errors.append("'history' must list at least the entry for the first version")
    else:
        for number, entry in enumerate(history, 1):
            if not isinstance(entry, dict) or not entry.get("date"):
                errors.append(f"history entry {number}: needs 'date'")
                continue
            changes = entry.get("changes")
            if not isinstance(changes, list) or not changes or not all(
                    isinstance(c, str) and c.strip() for c in changes):
                errors.append(f"history entry {number}: 'changes' must be a non-empty list of text")
        groups = group_history(history)
        if groups and not errors:
            first, last = groups[0], groups[-1]
            if spec.get("date") and (first["date"], first["author"]) != (
                    str(spec["date"]), str(spec.get("author") or "")):
                warnings.append("the oldest history entry does not match 'date' and 'author'")
            if spec.get("updated") and (last["date"], last["author"]) != (
                    str(spec["updated"]), str(spec.get("updated_by") or "")):
                warnings.append("the newest history entry does not match 'updated' and 'updated_by'")
            if not spec.get("updated") and len(groups) > 1:
                warnings.append("history has later entries but 'updated' is empty")

    def walk(nodes, path, section):
        if not isinstance(nodes, list) or not nodes:
            errors.append(f"{' > '.join(path) or section}: needs at least one row")
            return
        for node in nodes:
            if not isinstance(node, dict):
                errors.append(f"{' > '.join(path) or section}: every row must be an object")
                continue
            if is_group(node):
                title = node.get("title")
                if not title:
                    errors.append(f"{' > '.join(path) or section}: a group needs 'title'")
                if "cases" in node:
                    errors.append(f"{' > '.join(path + [str(title)])}: a group is a heading and "
                                  "cannot carry 'cases'; add a separate row for anything to verify")
                if "choice" in node and not isinstance(node["choice"], bool):
                    errors.append(f"{' > '.join(path + [str(title)])}: 'choice' is true or false")
                walk(node["children"], path + [str(title)], section)
            else:
                text = node.get("text")
                here = " > ".join(path + [str(text)])
                if not text:
                    errors.append(f"{' > '.join(path) or section}: a row needs 'text'")
                elif "value" in node and (not isinstance(node["value"], (str, int, float)) or node["value"] == ""):
                    errors.append(f"{here}: 'value' is the one value of the attribute named in 'text'")
                elif "value" not in node and (
                        len(str(text)) > PACKED_LENGTH or len(SENTENCE_END.findall(str(text))) >= 1):
                    warnings.append(f"{here[:60]}...: this row holds several values or statements in one text. Data is "
                                    "written as structure: a group for each object, a row for each attribute ('text' its "
                                    "name, 'value' its value), so that each value can be found and marked by itself")
                if not isinstance(node.get("cases"), list):
                    errors.append(f"{here}: 'cases' must be a list (use [] when true for no case)")
                    continue
                for code in node["cases"]:
                    if code not in known:
                        errors.append(f"{here}: unknown case code {code!r}")
                if not node["cases"]:
                    warnings.append(f"{here}: true for no case; confirm this is intended")

    for key in ("conditions", "expectations"):
        walk(spec.get(key), [], key)

    def leaves(nodes):
        for node in nodes or []:
            if isinstance(node, dict):
                if is_group(node):
                    yield from leaves(node.get("children"))
                elif isinstance(node.get("cases"), list):
                    yield node

    for key in ("conditions", "expectations"):
        marked = {code for leaf in leaves(spec.get(key)) for code in leaf["cases"]}
        for code in cases:
            if code not in marked:
                warnings.append(f"{code}: no O in {key}")

    def exclusive(nodes, path):
        for node in nodes or []:
            if isinstance(node, dict) and is_group(node):
                children = node["children"] if isinstance(node["children"], list) else []
                here = " > ".join(path + [str(node.get("title"))])
                rows = [c for c in children if isinstance(c, dict) and not is_group(c) and isinstance(c.get("cases"), list)]
                if node.get("choice") is True:
                    if len(rows) != len(children) or len(rows) < 2:
                        warnings.append(f"{here}: 'choice' is for a group of two or more rows of which a case takes one")
                    else:
                        for code in cases:
                            hits = sum(code in c["cases"] for c in rows)
                            if hits > 1:
                                warnings.append(f"{here}: {code} has {hits} of the values marked; of a choice a case takes one")
                exclusive(children, path + [str(node.get("title"))])

    exclusive(spec.get("conditions"), [])
    exclusive(spec.get("expectations"), [])
    return errors, warnings


def project_modules(starts: list) -> dict | None:
    """The modules of the module design of the project the spec belongs to, by id: name, status and the keys of the operations.

    The project is the nearest folder, upwards from where the spec is read or written, that holds
    docs/design/modules/source/modules. None when there is none: the spec is then on its own and nothing is checked.
    """
    for start in starts:
        here = Path(start).resolve()
        for folder in [here, *here.parents][:8]:
            source = folder / "docs" / "design" / "modules" / "source" / "modules"
            if source.is_dir():
                found = {}
                for path in sorted(source.glob("MOD-*.json")):
                    try:
                        item = json.loads(path.read_text(encoding="utf-8"))
                    except (OSError, ValueError):
                        continue
                    if isinstance(item, dict) and item.get("id"):
                        operations = item.get("operations") if isinstance(item.get("operations"), list) else []
                        found[str(item["id"])] = {"name": str(item.get("name") or ""), "status": str(item.get("status") or ""),
                                                  "operations": [str(entry["key"]) for entry in operations if isinstance(entry, dict) and entry.get("key")]}
                return found
    return None


def check_modules(spec: dict, known: dict | None) -> list[str]:
    """What 'modules' names, against the module design of the project. Nothing is checked when the project has none."""
    errors: list[str] = []
    if known is None:
        return errors
    for one in spec.get("modules") or []:
        ident = one["id"]
        if ident not in known:
            errors.append(f"'modules': {ident} is not in the module design of this project")
        elif known[ident]["status"] in GONE:
            errors.append(f"'modules': names {ident}, which was {known[ident]['status']}")
        else:
            for key in one.get("operations") or []:
                if key not in known[ident]["operations"]:
                    errors.append(f"'modules': {ident} has no operation {key!r} in the module design (it has: "
                                  f"{', '.join(known[ident]['operations']) or 'none'}). Write the physical name of the operation, its 'key'")
    return errors


def modules_text(spec: dict) -> list[str]:
    """Each module under test as its name with the id behind it, then its operations; the id alone when the project is
    not at hand."""
    known = spec.get("_modules") or {}
    lines = []
    for one in spec.get("modules") or []:
        ident = one["id"]
        name = known.get(ident, {}).get("name")
        operations = ", ".join(f"`{key}`" for key in one.get("operations") or [])
        lines.append((f"{name} ({ident})" if name else ident) + (f": {operations}" if operations else ""))
    return lines


def vertical_code(code: str) -> str:
    """Stack the code upright, but turn each hyphen so it runs along the column."""
    return html.escape(code).replace("-", '<i class="hy">-</i>')


def render_section(label: str, nodes: list[dict], depth_total: int, cases: list[str], one_of: str = "") -> list[str]:
    rows: list[str] = []
    total = sum(row_count(node) for node in nodes)

    def span_attr(count: int) -> str:
        return f' colspan="{count}"' if count > 1 else ""

    def emit(node: dict, depth: int, lead: list[str]) -> None:
        span = depth_total - depth + 1
        if is_group(node):
            choice = f' <span class="pick">{html.escape(one_of)}</span>' if node.get("choice") is True else ""
            cells = lead + [
                f'<td class="item group"{span_attr(span)}>{inline(node["title"])}{choice}</td>',
                f'<td class="cases-empty"{span_attr(len(cases))}></td>',
            ]
            rows.append("<tr>" + "".join(cells) + "</tr>")
            inner = sum(row_count(child) for child in node["children"])
            for index, child in enumerate(node["children"]):
                gutter = [f'<td class="gutter" rowspan="{inner}"></td>'] if index == 0 else []
                emit(child, depth + 1, gutter)
        else:
            marked = set(node["cases"])
            if node.get("value") not in (None, ""):
                shown = f'<span class="name">{inline(node["text"])}</span><span class="value">{inline(node["value"])}</span>'
            else:
                shown = inline(node["text"])
            cells = lead + [f'<td class="item"{span_attr(span)}>{shown}</td>']
            cells += [f'<td class="mark">{"O" if code in marked else ""}</td>' for code in cases]
            rows.append("<tr>" + "".join(cells) + "</tr>")

    for index, node in enumerate(nodes):
        lead = [f'<td class="section" rowspan="{total}">{html.escape(label)}</td>'] if index == 0 else []
        emit(node, 0, lead)
    return rows


def render(spec: dict) -> str:
    lang = spec["lang"]
    labels = dict(load_labels(lang) or {})
    labels.update(spec.get("labels") or {})
    cases = spec["cases"]
    names = spec.get("_case_titles") or {}
    for key in LATER_LABELS:
        labels.setdefault(key, load_labels("en")[key])
    depth_total = max(max_depth(spec["conditions"]), max_depth(spec["expectations"]))

    cols = ['<col class="c-section">'] + ['<col class="c-gutter">'] * depth_total
    cols += ['<col class="c-item">'] + ['<col class="c-case">'] * len(cases)
    head = (
        "<tr>"
        f'<th rowspan="2">{html.escape(labels["section"])}</th>'
        f'<th rowspan="2" colspan="{depth_total + 1}">{html.escape(labels["item"])}</th>'
        f'<th colspan="{len(cases)}">{html.escape(labels["case_code"])}</th>'
        "</tr><tr>"
        + "".join(f'<th class="case" title="{html.escape(names.get(code, ""), quote=True)}"><span>{vertical_code(code)}</span></th>'
                  for code in cases)
        + "</tr>"
    )
    body = render_section(labels["conditions"], spec["conditions"], depth_total, cases, labels["one_of"])
    body += render_section(labels["expectations"], spec["expectations"], depth_total, cases, labels["one_of"])

    source = json.dumps(spec.get("_source", spec), ensure_ascii=False, indent=2).replace("</", "<\\/")
    title = html.escape(str(spec.get("title", "")))
    author = html.escape(str(spec.get("author") or labels["unknown"]))
    spec_code = html.escape(spec["code"])
    empty = f'<span class="empty">{html.escape(labels["none"])}</span>'
    updated = html.escape(str(spec["updated"])) if spec.get("updated") else empty
    if spec.get("updated_by"):
        updated_by = html.escape(str(spec["updated_by"]))
    else:
        updated_by = html.escape(labels["unknown"]) if spec.get("updated") else empty
    date = html.escape(str(spec.get("date", "")))
    def part(name: str, body: str) -> str:
        return f'<div class="part"><h3>{html.escape(name)}</h3>{body}</div>' if body else ""

    def points(items) -> str:
        return "<ul>" + "".join(f"<li>{inline(one)}</li>" for one in items) + "</ul>" if items else ""

    case_rows = "".join(f'<tr><td class="cc">{html.escape(code)}</td><td>{inline(names[code])}</td></tr>'
                        for code in cases if names.get(code))
    summary = (part(labels["purpose"], points(spec.get("purpose"))) + part(labels["setup"], points(spec.get("setup")))
               + part(labels["case_list"], f'<table class="caselist"><tbody>{case_rows}</tbody></table>' if case_rows else ""))
    if not spec.get("purpose"):
        summary = inline(spec.get("summary", "")) + summary
    target = "".join(f"<dt>{inline(one['name'])}</dt><dd>{inline(one['value'])}</dd>" for one in spec.get("target") or [])
    if spec.get("modules"):
        target += f'\n<dt>{html.escape(labels["modules"])}</dt><dd class="wide">{"<br>".join(inline(line) for line in modules_text(spec))}</dd>'
    newline = "\n"

    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{spec_code} {title}</title>
<style>{CSS}</style>
</head>
<body>
<main class="sheet">
<p class="kind">{html.escape(labels["kind"])}<span class="code">{spec_code}</span></p>
<h1>{title}</h1>
<dl class="meta">
<dt>{html.escape(labels["date"])}</dt><dd>{date}</dd>
<dt>{html.escape(labels["author"])}</dt><dd>{author}</dd>
<dt>{html.escape(labels["updated"])}</dt><dd>{updated}</dd>
<dt>{html.escape(labels["updated_by"])}</dt><dd>{updated_by}</dd>
{target}
<dt>{html.escape(labels["summary"])}</dt><dd class="wide content">{summary}</dd>
</dl>
{render_history(spec["history"], labels)}
<div class="bar">
<h2>{html.escape(labels["cases"])}</h2>
<p class="legend"><b class="o">O</b> = {html.escape(labels["legend_true"])} · <b>{html.escape(labels["legend_blank"])}</b> = {html.escape(labels["legend_false"])}</p>
</div>
<div class="table-wrap">
<table>
<colgroup>{"".join(cols)}</colgroup>
<thead>{head}</thead>
<tbody>
{newline.join(body)}
</tbody>
</table>
</div>
</main>
<script type="application/json" id="{SOURCE_ID}">
{source}
</script>
<script>{JS}</script>
</body>
</html>
"""


def case_summary(spec: dict) -> str:
    def collect(nodes, path, code, out):
        for node in nodes:
            if is_group(node):
                collect(node["children"], path + [str(node["title"])], code, out)
            elif code in node["cases"]:
                out.append(" > ".join(path + [row_text(node)]))

    lines = []
    for code in spec["cases"]:
        given: list[str] = []
        then: list[str] = []
        collect(spec["conditions"], [], code, given)
        collect(spec["expectations"], [], code, then)
        lines.append(f"{code}  {(spec.get('_case_titles') or {}).get(code, '')}".rstrip())
        lines += [f"  given  {item}" for item in given] or ["  given  (nothing marked)"]
        lines += [f"  expect {item}" for item in then] or ["  expect (nothing marked)"]
    return "\n".join(lines)


def extract(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    match = re.search(
        rf'<script type="application/json" id="{SOURCE_ID}">\s*(.*?)\s*</script>', text, re.S)
    if not match:
        fail([f"{path}: no embedded spec source found; rebuild the JSON by reading the table"])
    data = json.loads(match.group(1).replace("<\\/", "</"))
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def md_cell(text: str) -> str:
    """Make text safe inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def single_choice(node: dict, code: str, all_cases: list[str]) -> str | None:
    """Return the chosen value when a group is a list of alternative values.

    A group counts as alternatives when it has two or more plain rows and every case
    marks exactly one of them. Anything else is a set of independent checks and is
    listed row by row, so that a row that must be false stays visible.
    """
    children = node["children"]
    if len(children) < 2 or any(is_group(child) for child in children):
        return None
    if node.get("choice") is True:
        return next((row_text(child) for child in children if code in child["cases"]), None)
    if any(sum(case in child["cases"] for child in children) != 1 for case in all_cases):
        return None
    return next(row_text(child) for child in children if code in child["cases"])


def md_tree(nodes: list[dict], code: str, all_cases: list[str], depth: int = 0) -> list[str]:
    lines: list[str] = []
    pad = "  " * depth
    for node in nodes:
        if is_group(node):
            choice = single_choice(node, code, all_cases)
            if choice is not None:
                lines.append(f"{pad}- {node['title']}: {choice}")
            else:
                lines.append(f"{pad}- {node['title']}")
                lines += md_tree(node["children"], code, all_cases, depth + 1)
        else:
            mark = "x" if code in node["cases"] else " "
            lines.append(f"{pad}- [{mark}] {row_text(node)}")
    return lines


def condition_summary(nodes: list[dict], code: str, all_cases: list[str], owner: str = "") -> list[str]:
    parts: list[str] = []
    for node in nodes:
        if is_group(node):
            choice = single_choice(node, code, all_cases)
            if choice is not None:
                parts.append(f"{node['title']} = {choice}")
            else:
                parts += condition_summary(node["children"], code, all_cases, str(node["title"]))
        elif code in node["cases"]:
            # An attribute alone ("Quantity: 3") does not say whose it is.
            parts.append(f"{owner} {row_text(node)}" if owner and node.get("value") not in (None, "") else row_text(node))
    return parts


def spec_labels(spec: dict) -> dict:
    labels = dict(load_labels(spec["lang"]) or {})
    labels.update(spec.get("labels") or {})
    for key in LATER_LABELS:
        labels.setdefault(key, load_labels("en")[key])
    return labels


def render_md_index(spec: dict) -> str:
    labels = spec_labels(spec)
    code = spec["code"]
    updated = spec.get("updated") or labels["none"]
    if spec.get("updated_by"):
        updated_by = spec["updated_by"]
    else:
        updated_by = labels["unknown"] if spec.get("updated") else labels["none"]
    lines = [
        f"# {spec.get('title', '')}",
        "",
        f"{labels['kind']} `{code}` · [{labels['html_version']}]({code}.html)",
        "",
        f"| {labels['date']} | {labels['author']} | {labels['updated']} | {labels['updated_by']} |",
        "|---|---|---|---|",
        f"| {md_cell(spec.get('date', ''))} | {md_cell(spec.get('author') or labels['unknown'])} "
        f"| {md_cell(updated)} | {md_cell(updated_by)} |",
        "",
        *([f"**{labels['summary']}**: {spec.get('summary', '')}", ""] if not spec.get("purpose") else []),
        *[f"- **{one['name']}**: {one['value']}" for one in spec.get("target") or []],
        *[f"- **{labels['modules']}**: {line}" for line in modules_text(spec)],
        *([""] if spec.get("target") or spec.get("modules") else []),
        *([f"## {labels['purpose']}", "", *[f"- {one}" for one in spec["purpose"]], ""] if spec.get("purpose") else []),
        *([f"## {labels['setup']}", "", *[f"- {one}" for one in spec["setup"]], ""] if spec.get("setup") else []),
        f"## {labels['cases']}",
        "",
        f"| {labels['case_code']} | {labels['condition_summary']} |",
        "|---|---|",
    ]
    for case in spec["cases"]:
        summary = ", ".join(condition_summary(spec["conditions"], case, spec["cases"]))
        name = (spec.get("_case_titles") or {}).get(case, "")
        lines.append(f"| [{case}](md-case/{case}.md){' ' + md_cell(name) if name else ''} | {md_cell(summary)} |")
    lines += [
        "",
        f"## {labels['history']}",
        "",
        f"| {labels['history_date']} | {labels['history_author']} | {labels['history_changes']} |",
        "|---|---|---|",
    ]
    for group in group_history(spec["history"]):
        changes = "<br>".join(md_cell(change) for change in group["changes"])
        lines.append(f"| {group['date']} | {md_cell(group['author'] or labels['unknown'])} | {changes} |")
    return "\n".join(lines) + "\n"


def render_md_case(spec: dict, case: str) -> str:
    labels = spec_labels(spec)
    code = spec["code"]
    name = (spec.get("_case_titles") or {}).get(case, "")
    lines = [
        f"# {case}{' ' + name if name else ''}",
        "",
        f"[{code} {spec.get('title', '')}](../{code}.md)",
        "",
        f"`[x]` = {labels['legend_true']} · `[ ]` = {labels['legend_false']}",
        "",
        f"## {labels['conditions']}",
        "",
        *md_tree(spec["conditions"], case, spec["cases"]),
        "",
        f"## {labels['expectations']}",
        "",
        *md_tree(spec["expectations"], case, spec["cases"]),
    ]
    return "\n".join(lines) + "\n"


def write_folder(spec: dict, out_dir: Path, with_md: bool) -> list[Path]:
    code = spec["code"]
    folder = out_dir / code
    folder.mkdir(parents=True, exist_ok=True)
    written = [folder / f"{code}.html"]
    written[0].write_text(render(spec), encoding="utf-8")
    if not with_md:
        return written
    index = folder / f"{code}.md"
    index.write_text(render_md_index(spec), encoding="utf-8")
    written.append(index)
    case_dir = folder / "md-case"
    case_dir.mkdir(exist_ok=True)
    for case in spec["cases"]:
        path = case_dir / f"{case}.md"
        path.write_text(render_md_case(spec, case), encoding="utf-8")
        written.append(path)
    # A retired case leaves a file behind; remove only files this script could have written.
    stale = re.compile(rf"^{re.escape(code)}-\d{{2,3}}\.md$")
    for path in case_dir.iterdir():
        if stale.match(path.name) and path.stem not in spec["cases"]:
            path.unlink()
            print(f"removed {path} (case no longer in the spec)")
    return written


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
    parser.add_argument("input", type=Path, help="spec JSON, or a rendered HTML file with --extract")
    parser.add_argument("--out-dir", type=Path,
                        help="base folder; output goes to <out-dir>/<CODE>/ (HTML, plus Markdown)")
    parser.add_argument("--no-md", action="store_true", help="with --out-dir, write the HTML only")
    parser.add_argument("-o", "--output", type=Path,
                        help="write a single HTML file here (or the JSON, with --extract)")
    parser.add_argument("--extract", action="store_true", help="recover the spec JSON from rendered HTML")
    args = parser.parse_args()
    set_up_or_stop(args)

    if args.extract:
        if not args.output:
            parser.error("--extract needs -o")
        args.output.write_text(extract(args.input), encoding="utf-8")
        print(f"wrote {args.output}")
        return
    if bool(args.out_dir) == bool(args.output):
        parser.error("give exactly one of --out-dir or -o")

    spec = prepare(json.loads(args.input.read_text(encoding="utf-8")))
    errors, warnings = validate(spec)
    warnings += unread_fields([(args.input.name, spec.get("_source"), True)])
    if not errors:
        spec["_modules"] = project_modules([place for place in (args.out_dir, args.output and args.output.parent, args.input.parent, Path.cwd()) if place])
        errors += check_modules(spec, spec["_modules"])
    if errors:
        fail(errors)
    if args.out_dir:
        written = write_folder(spec, args.out_dir, with_md=not args.no_md)
    else:
        args.output.write_text(render(spec), encoding="utf-8")
        written = [args.output]
    for path in written:
        print(f"wrote {path}")
    print("\nRead each case top to bottom and confirm it matches the source material:\n")
    print(case_summary(spec))
    for message in warnings:
        print(f"\nWARNING: {message}", end="")
    if warnings:
        print()
    if spec.get("_modules") and spec.get("modules"):
        # The page of a module is written when the module design is rendered, so it does not know of this one yet.
        named = ", ".join(str(one.get("id")) for one in spec["modules"] if isinstance(one, dict))
        print(f"\nNEXT: render the module design once more (render_spec.py of write-module-design-html on docs/design/modules), "
              f"so that the page of {named} lists this specification; until then it shows the specifications it knew before.")


if __name__ == "__main__":
    main()
