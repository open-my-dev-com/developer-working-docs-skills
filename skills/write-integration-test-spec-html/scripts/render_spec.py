#!/usr/bin/env python3
"""Render a test specification (JSON) into HTML, with a Markdown companion.

The integration, system and acceptance test skills carry this same script; LEVEL below says which one a copy is.
<level> in the paths is integration, system or acceptance.

Usage:
    python render_spec.py spec.json --out-dir docs/test/<level>
        writes  docs/test/<level>/<CODE>/<CODE>.html
                docs/test/<level>/<CODE>/<CODE>.md            (index: case list and history)
                docs/test/<level>/<CODE>/md-case/<CASE>.md    (one file per case)
    python render_spec.py spec.json --out-dir docs/test/<level> --no-md   # HTML only
    python render_spec.py spec.json -o spec.html                          # one HTML file, nothing else
    python render_spec.py --extract docs/test/<level>/<CODE>/<CODE>.html -o spec.json
    python render_spec.py --sync docs/test/<level>/<CODE>/<CODE>.html     # after results were saved in the browser
    python render_spec.py spec.json --new-round                           # keep the recorded results as an earlier run

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

# Which test level this copy of the script renders. The integration, system and acceptance skills carry the same
# script; only this line differs.
LEVEL = "integration"
LEVEL_BASE = {"integration": "IT", "system": "ST", "acceptance": "UAT"}
VERDICTS = ("", "accepted", "conditional", "rejected")
HEAD_LISTS = ("scope", "environment", "entry_criteria", "exit_criteria")
KINDS = ("internal", "external")
# Where the internal/external mark goes relative to "IT", and the default marks for each choice.
MARK_DEFAULTS = {
    "none": {"internal": "", "external": ""},        # IT-ORDR
    "suffix": {"internal": "A", "external": "B"},    # ITA-ORDR / ITB-ORDR
    "prefix": {"internal": "C", "external": "S"},    # CIT-ORDR / SIT-ORDR
}
MARK = re.compile(r"^[A-Z0-9]{1,2}$")
RESULTS = ("OK", "NG", "")
SOURCE_ID = "spec-source"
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
@page{size:A4 landscape; margin:12mm}
@media print{
  *{-webkit-print-color-adjust:exact; print-color-adjust:exact}
  body{background:#fff}
  .sheet{max-width:none; margin:0; padding:0; border:0}
  .table-wrap{overflow:visible}
  tr{break-inside:avoid}
}

.chips{display:flex; gap:8px; margin:0; font-size:12px; color:var(--muted)}
.chip{padding:1px 9px; border-radius:999px; border:1px solid var(--line); background:var(--group); font-weight:600}
.ok{color:var(--accent)} .ng{color:#b42318}
td.res,th.res{text-align:center; white-space:nowrap}
td.res{font-weight:700}
td.code,th.code{white-space:nowrap}
td.code{font:600 12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
td.code a{color:inherit; text-decoration:none; border-bottom:1px solid var(--line)}
td.center{text-align:center; white-space:nowrap}
h3{margin:36px 0 12px; font-size:14px; font-weight:700; color:var(--muted)}
.case{margin:0 0 20px}
.case table{table-layout:fixed}
.case th.k{width:112px; padding:5px 6px; background:var(--head); font-weight:600; text-align:center; overflow-wrap:anywhere}
.case td.title{font-weight:600}
.case td.title .cc{
  margin-right:10px; padding:2px 8px; border:1px solid var(--line); border-radius:999px; background:var(--group);
  font:600 12px/18px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
}
.case ul{margin:0; padding-left:18px}
.case th.h{padding:5px 4px; background:var(--group); font-weight:600; text-align:center; overflow-wrap:anywhere}
.case col.c-no{width:112px} .case col.c-res{width:64px}
.case td.no{text-align:center; color:var(--muted)}
.case td.step{vertical-align:top; padding-top:6px}
.rec{display:inline-block; margin-right:28px}
.rec b{margin-right:8px; color:var(--muted); font-size:12px; font-weight:600}
.targets{margin:0; padding:0; list-style:none; display:flex; flex-wrap:wrap; gap:6px}
.targets li{padding:1px 9px; border:1px solid var(--line); border-radius:999px; background:var(--group); font-size:13px}
ul.plain{margin:0; padding-left:18px}
.measure{margin-top:6px; padding:4px 8px; border-left:3px solid var(--line); font-size:13px}
.measure input.measured{width:11em; max-width:100%; padding:1px 5px; border:1px solid var(--line); border-radius:4px; font:inherit; background:transparent; color:inherit}
@media print{.measure input.measured{border:0}}
details.earlier{margin-top:6px; font-size:12.5px}
details.earlier summary{cursor:pointer}
details.earlier ul{margin:4px 0 0; padding-left:16px}
.toolbar{display:flex; align-items:flex-start; justify-content:space-between; gap:16px; margin:28px 0 12px}
.tabs{display:none; flex-wrap:wrap; gap:6px}
.js .tabs{display:flex}
.tabs button{
  padding:3px 10px; border:1px solid var(--line); border-radius:999px; background:var(--paper); color:var(--muted);
  cursor:pointer; font:600 12px/18px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
}
.tabs button.active{background:var(--ink); border-color:var(--ink); color:#fff}
.save{display:none; align-items:center; gap:10px; white-space:nowrap; font-size:12px; color:var(--muted)}
.js .save{display:flex}
.save .dirty{color:#b42318; font-weight:600}
.save button{
  padding:5px 14px; border:1px solid var(--accent); border-radius:6px; background:var(--accent); color:#fff;
  cursor:pointer; font:600 13px/18px inherit;
}
.panel{margin:0 0 20px}
.js .panel{display:none}
.js .panel.active{display:block}
tr.current td{background:#f0f6f5}
.desc{margin-left:10px; color:var(--muted)}
.case col.c-date{width:112px} .case col.c-by{width:88px}
@media (max-width:760px){ .case col.c-no{width:84px} .case col.c-date{width:88px} .case col.c-by{width:60px} .case col.c-res{width:56px} }
.case td.in{padding:0}
.case td.na{background:var(--group)}
.case td.no,.case td.step{vertical-align:top; padding-top:6px}
.case td.in select,.case td.in input{
  width:100%; height:30px; padding:0 4px; border:1px solid var(--line); border-radius:4px; background:#fff; color:var(--ink);
  font:inherit; font-size:12px; text-align:center; outline-offset:-2px;
}
.case td.in input[type="date"]::-webkit-calendar-picker-indicator{margin:0; padding:0; opacity:.45; cursor:pointer}
.case td.in{vertical-align:top}
.case td.step{line-height:1.6}
.case td.in select{font-weight:700; text-align-last:center; cursor:pointer}
td.res.none{color:var(--muted); font-weight:400}
@media print{.case td.in select,.case td.in input{border:0}}
.case td.in select.ok{color:var(--accent)} .case td.in select.ng{color:#b42318}
.case td.in input:focus,.case td.in select:focus{outline:2px solid var(--accent)}
@media (max-width:720px){.toolbar{flex-direction:column}}
@media print{
  .toolbar{display:none !important}
  .js .panel{display:block !important}
  .panel{break-inside:avoid}
  tr.current td{background:transparent}
  body{font-size:12px}
  table{font-size:11.5px}
  .case td.in input[type="date"]::-webkit-calendar-picker-indicator{display:none}
  .case td.in input[value=""]{color:transparent}
}
@media print{.case{break-inside:avoid}}
"""

JS = r"""
(function () {
  var root = document.documentElement;
  var source = document.getElementById("spec-source");
  var spec = JSON.parse(source.textContent);
  var cases = {};
  spec.scenarios.forEach(function (s) { s.cases.forEach(function (c) { cases[c.code] = c; }); });
  var codes = Object.keys(cases);
  var dirty = false;
  var dirtyMark = document.querySelector(".save .dirty");
  root.classList.add("js");

  function each(selector, fn) { Array.prototype.forEach.call(document.querySelectorAll(selector), fn); }

  function show(code) {
    if (!cases[code]) { code = codes[0]; }
    each(".panel", function (el) { el.classList.toggle("active", el.id === code); });
    each(".tabs button", function (el) { el.classList.toggle("active", el.dataset.case === code); });
    each("tr[data-case]", function (el) { el.classList.toggle("current", el.dataset.case === code); });
  }

  function checksOf(c) {
    var list = [];
    c.steps.forEach(function (s) { (s.checks || []).forEach(function (k) { list.push(k); }); });
    return list;
  }

  function caseResult(c) {
    var results = checksOf(c).map(function (k) { return k.result || ""; });
    if (results.indexOf("NG") >= 0) { return "NG"; }
    return results.length && results.every(function (r) { return r === "OK"; }) ? "OK" : "";
  }

  function refresh() {
    var counts = { OK: 0, NG: 0, "": 0 };
    codes.forEach(function (code) {
      var c = cases[code];
      var result = caseResult(c);
      counts[result] += 1;
      var checks = checksOf(c);
      var dates = checks.map(function (k) { return k.executed_on || ""; }).filter(Boolean).sort();
      var people = [];
      checks.forEach(function (k) {
        if (k.executed_by && people.indexOf(k.executed_by) < 0) { people.push(k.executed_by); }
      });
      var row = document.querySelector('tr[data-case="' + code + '"]');
      var cell = row.querySelector('[data-cell="result"]');
      cell.textContent = result || cell.getAttribute("data-empty") || "";
      cell.className = "res " + (result === "OK" ? "ok" : result === "NG" ? "ng" : "none");
      row.querySelector('[data-cell="date"]').textContent = dates.length ? dates[dates.length - 1] : "";
      row.querySelector('[data-cell="by"]').textContent = people.join(", ");
    });
    each("[data-count]", function (el) { el.textContent = counts[el.dataset.count]; });
  }

  function setDirty(value) {
    dirty = value;
    dirtyMark.hidden = !value;
  }

  each("[data-field]", function (el) {
    el.addEventListener("change", function () {
      var value = el.value.trim();
      var step = cases[el.dataset.case].steps[Number(el.dataset.step)];
      step.checks[Number(el.dataset.check)][el.dataset.field] = value;
      if (el.tagName === "SELECT") {
        Array.prototype.forEach.call(el.options, function (o) {
          if (o.value === value) { o.setAttribute("selected", ""); } else { o.removeAttribute("selected"); }
        });
        el.className = value === "OK" ? "ok" : value === "NG" ? "ng" : "";
      } else {
        el.setAttribute("value", value);
      }
      refresh();
      setDirty(true);
    });
  });

  each(".tabs button", function (el) {
    el.addEventListener("click", function () { show(el.dataset.case); });
  });
  each("td.code a", function (el) {
    el.addEventListener("click", function (event) {
      event.preventDefault();
      var code = el.getAttribute("href").slice(1);
      show(code);
      document.querySelector(".toolbar").scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  function snapshot() {
    source.textContent = "\n" + JSON.stringify(spec, null, 2).replace(/<\//g, "<\\/") + "\n";
    var wasHidden = dirtyMark.hidden;
    dirtyMark.hidden = true;
    root.classList.remove("js");
    var text = "<!DOCTYPE html>\n" + root.outerHTML + "\n";
    root.classList.add("js");
    dirtyMark.hidden = wasHidden;
    return text;
  }

  function download(text, name) {
    var link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([text], { type: "text/html" }));
    link.download = name;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  document.getElementById("save").addEventListener("click", function () {
    var name = this.dataset.name;
    var text = snapshot();
    if (!window.showSaveFilePicker) {
      download(text, name);
      setDirty(false);
      return;
    }
    window.showSaveFilePicker({
      suggestedName: name,
      types: [{ description: "HTML", accept: { "text/html": [".html"] } }]
    }).then(function (handle) {
      return handle.createWritable().then(function (writable) {
        return writable.write(text).then(function () { return writable.close(); });
      });
    }).then(function () {
      setDirty(false);
    }).catch(function (error) {
      if (error && error.name === "AbortError") { return; }
      download(text, name);
      setDirty(false);
    });
  });

  window.addEventListener("beforeunload", function (event) {
    if (dirty) { event.preventDefault(); event.returnValue = ""; }
  });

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

  show(location.hash.slice(1));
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
    return str(text).replace("|", "\\|").replace("\n", "<br>")


def spec_labels(spec: dict) -> dict:
    labels = dict(load_labels(spec["lang"]) or {})
    labels.update(spec.get("labels") or {})
    return labels


def code_base(spec: dict) -> tuple[str | None, str | None]:
    """The part of the spec code before the flow name, e.g. IT, ITA or CIT; or an error message."""
    if LEVEL != "integration":
        return LEVEL_BASE[LEVEL], None
    position = spec.get("code_marker", "none")
    if position not in MARK_DEFAULTS:
        return None, "'code_marker' must be \"none\", \"prefix\" or \"suffix\""
    if position == "none":
        return "IT", None
    marks = dict(MARK_DEFAULTS[position])
    custom = spec.get("code_marks") or {}
    if not isinstance(custom, dict):
        return None, "'code_marks' must be an object with 'internal' and 'external'"
    marks.update({key: value for key, value in custom.items() if key in KINDS})
    for kind in KINDS:
        if not isinstance(marks[kind], str) or not MARK.match(marks[kind]):
            return None, f"code mark for {kind} must be 1 or 2 uppercase letters or digits"
    if marks["internal"] == marks["external"]:
        return None, "the internal and external code marks must differ"
    mark = marks.get(spec.get("kind"), "")
    return (mark + "IT" if position == "prefix" else "IT" + mark), None


def all_cases(spec: dict) -> list[tuple[dict, dict]]:
    """Every case with the scenario it belongs to, in document order."""
    return [(scenario, case) for scenario in spec["scenarios"] for case in scenario["cases"]]


def case_preconditions(scenario: dict, case: dict) -> list:
    """What holds before step 1: what the scenario states for all its cases, then the case's own.

    Each case shows both, so that one case can be handed over and run without the others.
    """
    shared = scenario.get("preconditions") if isinstance(scenario.get("preconditions"), list) else []
    own = case.get("preconditions") or []
    return list(shared) + [item for item in own if item not in shared]


VERIFIED = re.compile(r"^(REQ-[A-Z0-9]{2,4}-\d{3,}|SCR-[A-Z0-9]{2,4}-\d{2,}|API(?:-[A-Z0-9]+)*-\d{2,}|BP-[A-Z0-9]{2,4}-\d{2,}|S-\d{2,}|MOD-[A-Z0-9]{2,4}-\d{3,})$")
INTERNAL_ID = re.compile(r"(?<![A-Za-z0-9_])(?:(?:REQ|SCR|API|DEC|BP|MOD)-[A-Z0-9-]*\d{2,}|(?<!-)S-\d{2,})(?![A-Za-z0-9_])")


def case_verifies(scenario: dict, case: dict) -> list[str]:
    """What a case verifies: what its scenario names (requirements, screens, modules and so on), then its own."""
    shared = [str(ident) for ident in scenario.get("verifies") or []] if isinstance(scenario.get("verifies"), list) else []
    own = [str(ident) for ident in case.get("verifies") or []] if isinstance(case.get("verifies"), list) else []
    return shared + [ident for ident in own if ident not in shared]


def project_names(starts: list) -> dict | None:
    """Titles of the documents of the project the spec belongs to that a case can verify, by id.

    The project is the nearest folder, upwards from where the spec is read or written, that holds
    docs/requirements/source. None when there is none: the spec is then on its own and ids are not checked.
    """
    for start in starts:
        here = Path(start).resolve()
        for folder in [here, *here.parents][:8]:
            if (folder / "docs" / "requirements" / "source").is_dir():
                names = {}
                for pattern, key in (("docs/requirements/source/**/REQ-*.json", "title"), ("docs/design/screens/source/*/SCR-*.json", "name"),
                                     ("docs/design/api/source/apis/API-*.json", "title"), ("docs/processes/source/*/BP-*.json", "name"),
                                     ("docs/design/operation/source/scenarios/S-*.json", "title"),
                                     ("docs/design/modules/source/modules/MOD-*.json", "name")):
                    for path in folder.glob(pattern):
                        try:
                            item = json.loads(path.read_text(encoding="utf-8"))
                        except (OSError, ValueError):
                            continue
                        if isinstance(item, dict) and item.get("id"):
                            names[str(item["id"])] = {"name": str(item.get(key) or item.get("title") or item.get("name") or ""), "status": str(item.get("status") or ""),
                                                      "criteria": [entry.get("text") if isinstance(entry, dict) else str(entry)
                                                                   for entry in item.get("acceptance") or []] if isinstance(item.get("acceptance"), list) else []}
                # Requirement areas by code, under a key no id can have: an acceptance specification is kept per area.
                names["//areas"] = {match.group(1): path.name for path in (folder / "docs" / "requirements" / "source").iterdir()
                                    for match in [re.search(r"\(([A-Z0-9]{2,4})\)$", path.name)] if match and path.is_dir()}
                return names
    return None


def area_folder(spec: dict) -> str:
    """Folder of a specification: its code, and for an acceptance specification the folder name of its requirement area."""
    code = str(spec["code"])
    if LEVEL != "acceptance":
        return code
    return ((spec.get("_names") or {}).get("//areas") or {}).get(code.split("-", 1)[-1], code)


def check_verifies(spec: dict, names: dict | None) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if LEVEL == "acceptance" and names is not None and isinstance(spec.get("code"), str):
        area = spec["code"].split("-", 1)[-1]
        if area not in names["//areas"]:
            errors.append(f"'code' {spec['code']}: {area} is not the code of a requirement area ({', '.join(sorted(names['//areas'])) or 'none found'}). "
                          "An acceptance specification covers one requirement area and is named UAT-<area code>")
    for scenario in spec.get("scenarios") or []:
        for holder, where in [(scenario, f"scenario {scenario.get('title')!r}")] + [(case, str(case.get("code"))) for case in scenario.get("cases") or []]:
            listed = holder.get("verifies")
            if listed is None:
                continue
            if not isinstance(listed, list) or not all(isinstance(ident, str) and VERIFIED.match(ident) for ident in listed):
                errors.append(f"{where}: 'verifies' is a list of ids of requirements (REQ-...), screens (SCR-...), APIs (API-...), "
                              "business processes (BP-...), operation scenarios (S-...) and modules (MOD-...)")
                continue
            for ident in listed:
                if names is not None and ident not in names:
                    errors.append(f"{where}: verifies {ident}, which is not in the documents of this project")
                elif names is not None and names[ident]["status"] in ("retired", "removed"):
                    errors.append(f"{where}: verifies {ident}, which was {names[ident]['status']}")
        for case in scenario.get("cases") or []:
            covers = case.get("covers")
            where = str(case.get("code"))
            if covers is None:
                if LEVEL == "acceptance":
                    errors.append(f"{where}: needs 'covers': the acceptance criteria of the requirements this case lets the customer judge, "
                                  "as [{ 'requirement': 'REQ-...', 'criteria': [1, 2] }]")
                continue
            if not isinstance(covers, list) or not covers:
                errors.append(f"{where}: 'covers' is a non-empty list of {{ 'requirement', 'criteria' }}")
                continue
            for entry in covers:
                ident = entry.get("requirement") if isinstance(entry, dict) else None
                numbers = entry.get("criteria") if isinstance(entry, dict) else None
                if not isinstance(ident, str) or not ident.startswith("REQ-") or not VERIFIED.match(ident):
                    errors.append(f"{where}: each entry of 'covers' names a 'requirement' (REQ-...)")
                    continue
                if not isinstance(numbers, list) or not numbers or not all(isinstance(number, int) and number >= 1 for number in numbers):
                    errors.append(f"{where}: covers {ident} needs 'criteria': the numbers of its acceptance criteria this case shows, counted from 1")
                    continue
                if names is None:
                    continue
                if ident not in names:
                    errors.append(f"{where}: covers {ident}, which is not in the documents of this project")
                elif names[ident]["status"] in ("retired", "removed"):
                    errors.append(f"{where}: covers {ident}, which was {names[ident]['status']}")
                else:
                    beyond = [number for number in numbers if number > len(names[ident]["criteria"])]
                    if beyond:
                        errors.append(f"{where}: covers criterion {', '.join(map(str, beyond))} of {ident}, which has {len(names[ident]['criteria'])}")
        if names is not None:
            for case in scenario.get("cases") or []:
                if case.get("covers"):
                    continue
                if not any(ident.startswith("REQ-") for ident in case_verifies(scenario, case)):
                    warnings.append(f"{case.get('code')}: names no requirement under 'verifies' (its own or its scenario's): "
                                    "nobody can tell from the documents what it is there to show")
    return errors, warnings


def verified_text(spec: dict, scenario: dict, case: dict) -> list[str]:
    """Each thing a case verifies as its name with the id behind it; the id alone when the project is not at hand."""
    names = spec.get("_names") or {}
    return [f"{names[ident]['name']} ({ident})" if names.get(ident, {}).get("name") else ident for ident in case_verifies(scenario, case)]


def covered_text(spec: dict, case: dict) -> list[str]:
    """Each acceptance criterion a case covers: the requirement by name, the number and the text of the criterion."""
    names = spec.get("_names") or {}
    out = []
    for entry in case.get("covers") or []:
        ident = str(entry.get("requirement"))
        known = names.get(ident) or {}
        head = f"{known['name']} ({ident})" if known.get("name") else ident
        for number in entry.get("criteria") or []:
            text = known["criteria"][number - 1] if known.get("criteria") and number <= len(known["criteria"]) else ""
            out.append(f"{head} {number}" + (f": {text}" if text else ""))
    return out


def kind_label(spec: dict, labels: dict) -> str:
    if LEVEL != "integration":
        return labels["kind_" + LEVEL]
    return labels["kind_external" if spec.get("kind") == "external" else "kind_internal"]


def head_lists(spec: dict) -> list[tuple[str, list[str]]]:
    return [(key, [str(item) for item in spec[key]]) for key in HEAD_LISTS if isinstance(spec.get(key), list) and spec[key]]


def signoff_text(spec: dict, labels: dict) -> str:
    signed = spec.get("signoff") if isinstance(spec.get("signoff"), dict) else {}
    if not signed.get("verdict"):
        return ""
    text = f"{labels['verdict_' + signed['verdict']]} ({signed.get('by')}, {signed.get('on')})"
    if signed.get("conditions"):
        text += f". {labels['conditions']}: " + "; ".join(map(str, signed["conditions"]))
    return text


def new_round(spec: dict) -> int:
    """Start another run: what was recorded moves to 'earlier' of each check, and the record is empty again."""
    moved = 0
    for _, case in all_cases(spec):
        for check in case_checks(case):
            if check.get("result") or check.get("executed_on") or check.get("measured"):
                kept = {key: check[key] for key in ("result", "executed_on", "executed_by", "measured") if check.get(key)}
                check.setdefault("earlier", []).append(kept)
                moved += 1
            for key in ("result", "executed_on", "executed_by"):
                check[key] = ""
            if "measured" in check:
                check["measured"] = ""
    return moved


def case_checks(case: dict) -> list[dict]:
    """Every expected result of the case, across its steps."""
    return [check for step in case["steps"] for check in step.get("checks") or []]


def case_result(case: dict) -> str:
    """NG if any expected result failed, OK if all of them passed, otherwise not run yet."""
    results = [check.get("result", "") for check in case_checks(case)]
    if "NG" in results:
        return "NG"
    return "OK" if results and all(result == "OK" for result in results) else ""


def case_run(case: dict) -> tuple[str, str]:
    """Latest run date among the checks, and everyone who recorded one, in order of appearance."""
    checks = case_checks(case)
    dates = sorted(str(check["executed_on"]) for check in checks if check.get("executed_on"))
    people: list[str] = []
    for check in checks:
        person = str(check.get("executed_by") or "")
        if person and person not in people:
            people.append(person)
    return (dates[-1] if dates else ""), ", ".join(people)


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
        missing = [key for key in load_labels("en") if not (custom.get(key) or base.get(key))]
        if missing:
            where = f"labels/{lang}.json is incomplete" if base else f"there is no labels/{lang}.json"
            errors.append(f"{where}; translate these keys in the spec's 'labels': " + ", ".join(missing))

    kind = spec.get("kind") if LEVEL == "integration" else "internal"
    if kind not in KINDS:
        errors.append("'kind' must be \"internal\" or \"external\"")
    base, problem = code_base(spec)
    if problem:
        errors.append(problem)
    spec_code = spec.get("code")
    if base and kind in KINDS:
        if not isinstance(spec_code, str) or not re.fullmatch(rf"{base}-[A-Z0-9]{{1,4}}", spec_code):
            errors.append(f"'code' {spec_code!r} must look like {base}-XXXX for this spec "
                          "(XXXX: 1 to 4 uppercase letters or digits)")
            spec_code = None
    else:
        spec_code = None

    targets = spec.get("targets")
    externals = spec.get("external_systems") or []
    if LEVEL == "integration":
        if not isinstance(targets, list) or len(targets) < 2:
            errors.append("'targets' must list the two or more components whose integration is tested")
        if kind == "external" and not externals:
            errors.append("an external spec must name the 'external_systems' it connects to")
        if kind == "internal" and externals:
            errors.append("'external_systems' is not empty: a spec that involves an external system is external")
    for key in HEAD_LISTS:
        if key in spec and not (isinstance(spec[key], list) and all(isinstance(item, str) and item.strip() for item in spec[key])):
            errors.append(f"'{key}' must be a list of sentences")
    if LEVEL != "integration":
        for key, why in (("scope", "what this specification tests and what it leaves to another one"),
                         ("environment", "where the tests are run and with what data"),
                         ("exit_criteria", "what has to hold for this test to count as finished")):
            if not spec.get(key):
                errors.append(f"'{key}' is required: {why}")
    signed = spec.get("signoff")
    if signed is not None:
        if LEVEL != "acceptance" or not isinstance(signed, dict) or signed.get("verdict", "") not in VERDICTS:
            errors.append("'signoff' belongs to an acceptance specification: { 'verdict': accepted | conditional | rejected, 'by', 'on', 'conditions' }")
        elif signed.get("verdict"):
            if not signed.get("by") or not signed.get("on"):
                errors.append("'signoff': a verdict needs 'by' (the person of the customer who gave it) and 'on'")
            if signed["verdict"] == "conditional" and not signed.get("conditions"):
                errors.append("'signoff': accepted with conditions needs 'conditions'")
            open_checks = [case["code"] for _, case in all_cases(spec) if case_result(case) != "OK"] if isinstance(spec.get("scenarios"), list) else []
            if signed["verdict"] == "accepted" and open_checks:
                errors.append("'signoff': accepted, but these cases are not passed: " + ", ".join(open_checks)
                              + ". Accepting with a case open is 'conditional', with the condition stated")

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

    scenarios = spec.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        errors.append("'scenarios' must be a non-empty list")
        return errors, warnings
    seen: list[str] = []
    for scenario in scenarios:
        title = scenario.get("title") if isinstance(scenario, dict) else None
        if not title:
            errors.append("every scenario needs 'title'")
        elif not scenario.get("description"):
            errors.append(f"scenario {title!r}: needs 'description' (what the scenario is there to verify)")
        cases = scenario.get("cases") if isinstance(scenario, dict) else None
        if not isinstance(scenario.get("preconditions", []), list):
            errors.append(f"scenario {title!r}: 'preconditions' must be a list")
        if not isinstance(cases, list) or not cases:
            errors.append(f"scenario {title!r}: needs at least one case")
            continue
        for case in cases:
            code = case.get("code") if isinstance(case, dict) else None
            if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{2,4}-[A-Z0-9]{1,4}-\d{2,}", code):
                errors.append(f"case code {code!r} must be the spec code plus a 2 or 3 digit number")
                continue
            if spec_code and not re.fullmatch(rf"{re.escape(spec_code)}-\d{{2,3}}", code):
                errors.append(f"case code {code!r} must be the spec code {spec_code!r} plus a number")
            if code in seen:
                errors.append(f"case code {code!r} is used twice")
            seen.append(code)
            if not case.get("title"):
                errors.append(f"{code}: needs 'title'")
            if not isinstance(case.get("preconditions", []), list):
                errors.append(f"{code}: 'preconditions' must be a list")
            steps = case.get("steps")
            if not isinstance(steps, list) or not steps:
                errors.append(f"{code}: needs at least one step")
                continue
            total = 0
            for number, step in enumerate(steps, 1):
                if not isinstance(step, dict) or not step.get("action"):
                    errors.append(f"{code} step {number}: needs 'action'")
                    continue
                if "expected" in step or "result" in step:
                    errors.append(f"{code} step {number}: put expected results in 'checks', "
                                  "a list of {expected, result, executed_on, executed_by}")
                checks = step.get("checks", [])
                if not isinstance(checks, list):
                    errors.append(f"{code} step {number}: 'checks' must be a list")
                    continue
                for index, check in enumerate(checks, 1):
                    where = f"{code} step {number} check {index}"
                    if not isinstance(check, dict) or not check.get("expected"):
                        errors.append(f"{where}: needs 'expected'")
                        continue
                    total += 1
                    if check.get("result", "") not in RESULTS:
                        errors.append(f"{where}: 'result' must be \"OK\", \"NG\", or empty")
                    if check.get("result") and not check.get("executed_on"):
                        warnings.append(f"{where}: has a result but no 'executed_on'")
                    if check.get("target") and check.get("result") and not check.get("measured"):
                        warnings.append(f"{where}: has a target and a result but no 'measured': write the value that was measured")
                    if check.get("measured") and not check.get("target"):
                        errors.append(f"{where}: 'measured' without 'target': say first what value must be reached, with the requirement it comes from")
                    earlier = check.get("earlier", [])
                    if not isinstance(earlier, list) or not all(isinstance(run, dict) and run.get("result") in ("OK", "NG") for run in earlier):
                        errors.append(f"{where}: 'earlier' is the list of earlier runs, each with 'result' OK or NG (use --new-round to start a run)")
                    if LEVEL == "acceptance":
                        named = sorted(set(INTERNAL_ID.findall(str(step.get("action")) + " " + str(check.get("expected")))))
                        if named:
                            warnings.append(f"{where}: names {', '.join(named)}. The customer runs this test: say it in the words of their work, "
                                            "and keep ids to 'covers'")
                    if not check.get("result") and (check.get("executed_on") or check.get("executed_by")):
                        warnings.append(f"{where}: has a run date or tester but no result")
            if not total:
                errors.append(f"{code}: no step has an expected result, so the case verifies nothing")
    return errors, warnings


def block(text: str) -> str:
    """Inline markup, keeping the line breaks the author put in."""
    return "<br>".join(inline(line) for line in str(text).split("\n"))


def result_html(result: str, extra: str = "") -> str:
    cls = {"OK": "ok", "NG": "ng"}.get(result, "")
    return f'<td class="res {cls}"{extra}>{html.escape(result)}</td>'


def render_case(scenario: dict, case: dict, labels: dict, verified: list | None = None, covered: list | None = None) -> str:
    code = html.escape(case["code"])
    rows = [
        f'<tr><th class="k">{html.escape(labels["case_title"])}</th>'
        f'<td class="title" colspan="5"><span class="cc">{code}</span>{inline(case["title"])}</td></tr>',
        f'<tr><th class="k">{html.escape(labels["scenario"])}</th>'
        f'<td colspan="5"><b>{inline(scenario["title"])}</b>'
        f'<span class="desc">{inline(scenario["description"])}</span></td></tr>',
    ]
    if case.get("purpose"):
        rows.append(f'<tr><th class="k">{html.escape(labels["purpose"])}</th>'
                    f'<td colspan="5">{inline(case["purpose"])}</td></tr>')
    if verified:
        rows.append(f'<tr><th class="k">{html.escape(labels["verifies"])}</th>'
                    f'<td colspan="5">{"<br>".join(html.escape(entry) for entry in verified)}</td></tr>')
    if covered:
        rows.append(f'<tr><th class="k">{html.escape(labels["criteria"])}</th>'
                    f'<td colspan="5">{"<br>".join(html.escape(entry) for entry in covered)}</td></tr>')
    preconditions = case_preconditions(scenario, case)
    if preconditions:
        items = "".join(f"<li>{inline(item)}</li>" for item in preconditions)
        rows.append(f'<tr><th class="k">{html.escape(labels["preconditions"])}</th>'
                    f'<td colspan="5"><ul>{items}</ul></td></tr>')
    rows.append(
        f'<tr><th class="h">{html.escape(labels["step_no"])}</th>'
        f'<th class="h">{html.escape(labels["action"])}</th>'
        f'<th class="h">{html.escape(labels["expected"])}</th>'
        f'<th class="h">{html.escape(labels["result"])}</th>'
        f'<th class="h">{html.escape(labels["executed_on"])}</th>'
        f'<th class="h">{html.escape(labels["executed_by"])}</th></tr>'
    )
    def record_cells(check: dict, ref: str) -> str:
        result = check.get("result", "")
        options = "".join(
            f'<option value="{value}"{" selected" if value == result else ""}>{value}</option>'
            for value in RESULTS[::-1])
        cls = {"OK": "ok", "NG": "ng"}.get(result, "")
        extra = ""
        if check.get("target"):
            extra += (f'<div class="measure"><b>{html.escape(labels["target"])}</b> {inline(check["target"])}'
                      f'<br><label><b>{html.escape(labels["measured"])}</b> <input type="text" class="measured" {ref} data-field="measured" '
                      f'value="{html.escape(str(check.get("measured") or ""))}"></label></div>')
        if check.get("earlier"):
            runs = "".join(f'<li>{number}. {html.escape(str(run.get("result")))} · {html.escape(str(run.get("executed_on") or ""))} · '
                           f'{html.escape(str(run.get("executed_by") or ""))}'
                           + (f' · {html.escape(str(run["measured"]))}' if run.get("measured") else "") + "</li>"
                           for number, run in enumerate(check["earlier"], 1))
            extra += f'<details class="earlier"><summary>{html.escape(labels["earlier_runs"])} ({len(check["earlier"])})</summary><ul>{runs}</ul></details>'
        return (
            f'<td class="step">{block(check["expected"])}{extra}</td>'
            f'<td class="in"><select class="{cls}" {ref} data-field="result" '
            f'aria-label="{html.escape(labels["result"])}">{options}</select></td>'
            f'<td class="in"><input type="date" {ref} data-field="executed_on" '
            f'value="{html.escape(str(check.get("executed_on") or ""))}" '
            f'aria-label="{html.escape(labels["executed_on"])}"></td>'
            f'<td class="in"><input type="text" {ref} data-field="executed_by" '
            f'value="{html.escape(str(check.get("executed_by") or ""))}" '
            f'aria-label="{html.escape(labels["executed_by"])}"></td>'
        )

    for index, step in enumerate(case["steps"]):
        checks = step.get("checks") or []
        span = f' rowspan="{len(checks)}"' if len(checks) > 1 else ""
        lead = (f'<td class="no"{span}>{index + 1}</td>'
                f'<td class="step"{span}>{block(step["action"])}</td>')
        if not checks:
            rows.append(f'<tr>{lead}<td class="na"></td><td class="na"></td>'
                        '<td class="na"></td><td class="na"></td></tr>')
        for number, check in enumerate(checks):
            ref = f'data-case="{code}" data-step="{index}" data-check="{number}"'
            rows.append(f'<tr>{lead if number == 0 else ""}{record_cells(check, ref)}</tr>')
    newline = "\n"
    return (
        f'<section class="panel" id="{code}"><div class="table-wrap case"><table>'
        '<colgroup><col class="c-no"><col><col><col class="c-res"><col class="c-date"><col class="c-by"></colgroup>'
        f"<tbody>{newline}{newline.join(rows)}{newline}</tbody></table></div></section>"
    )


def render(spec: dict) -> str:
    labels = spec_labels(spec)
    lang = spec["lang"]
    code = html.escape(spec["code"])
    title = html.escape(str(spec.get("title", "")))
    kind = kind_label(spec, labels)
    author = html.escape(str(spec.get("author") or labels["unknown"]))
    empty = f'<span class="empty">{html.escape(labels["none"])}</span>'
    updated = html.escape(str(spec["updated"])) if spec.get("updated") else empty
    if spec.get("updated_by"):
        updated_by = html.escape(str(spec["updated_by"]))
    else:
        updated_by = html.escape(labels["unknown"]) if spec.get("updated") else empty

    def pills(items: list) -> str:
        return '<ul class="targets">' + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul>"

    meta = [
        f'<dt>{html.escape(labels["date"])}</dt><dd>{html.escape(str(spec.get("date", "")))}</dd>',
        f'<dt>{html.escape(labels["author"])}</dt><dd>{author}</dd>',
        f'<dt>{html.escape(labels["updated"])}</dt><dd>{updated}</dd>',
        f'<dt>{html.escape(labels["updated_by"])}</dt><dd>{updated_by}</dd>',
    ]
    if spec.get("targets"):
        meta.append(f'<dt>{html.escape(labels["targets"])}</dt><dd class="wide">{pills(spec["targets"])}</dd>')
    if spec.get("external_systems"):
        meta.append(f'<dt>{html.escape(labels["external_systems"])}</dt>'
                    f'<dd class="wide">{pills(spec["external_systems"])}</dd>')
    meta.append(f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(spec.get("summary", ""))}</dd>')
    for key, items in head_lists(spec):
        meta.append(f'<dt>{html.escape(labels[key])}</dt><dd class="wide"><ul class="plain">' + "".join(f"<li>{inline(item)}</li>" for item in items) + "</ul></dd>")
    if signoff_text(spec, labels):
        meta.append(f'<dt>{html.escape(labels["signoff"])}</dt><dd class="wide"><b>{html.escape(signoff_text(spec, labels))}</b></dd>')

    cases = all_cases(spec)
    results = [case_result(case) for _, case in cases]
    counts = (results.count("OK"), results.count("NG"), results.count(""))
    overview = []
    tabs = []
    for (scenario, case), result in zip(cases, results):
        case_code = html.escape(case["code"])
        run_date, run_by = case_run(case)
        overview.append(
            f'<tr data-case="{case_code}"><td class="code"><a href="#{case_code}">{case_code}</a></td>'
            f'<td>{inline(scenario["title"])}</td><td>{inline(case["title"])}</td>'
            + (result_html(result, ' data-cell="result" data-empty="' + html.escape(labels["not_run"]) + '"') if result
               else f'<td class="res none" data-cell="result" data-empty="{html.escape(labels["not_run"])}">{html.escape(labels["not_run"])}</td>')
            + f'<td class="center" data-cell="date">{html.escape(run_date)}</td>'
            f'<td class="center" data-cell="by">{html.escape(run_by)}</td></tr>'
        )
        tabs.append(f'<button type="button" data-case="{case_code}">{case_code}</button>')
    details = [render_case(scenario, case, labels, verified_text(spec, scenario, case), covered_text(spec, case)) for scenario, case in cases]

    source = json.dumps({key: value for key, value in spec.items() if not key.startswith("_")}, ensure_ascii=False, indent=2).replace("</", "<\\/")
    newline = "\n"
    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{code} {title}</title>
<style>{CSS}</style>
</head>
<body>
<main class="sheet">
<p class="kind">{html.escape(kind)}<span class="code">{code}</span></p>
<h1>{title}</h1>
<dl class="meta">
{newline.join(meta)}
</dl>
{render_history(spec["history"], labels)}
<div class="bar">
<h2>{html.escape(labels["cases"])}</h2>
<p class="chips"><span class="chip ok">OK <b data-count="OK">{counts[0]}</b></span><span class="chip ng">NG <b data-count="NG">{counts[1]}</b></span><span class="chip">{html.escape(labels["not_run"])} <b data-count="">{counts[2]}</b></span></p>
</div>
<div class="table-wrap">
<table>
<thead><tr>
<th class="code">{html.escape(labels["case_code"])}</th><th>{html.escape(labels["scenario"])}</th><th>{html.escape(labels["case_title"])}</th>
<th class="res">{html.escape(labels["result"])}</th><th>{html.escape(labels["executed_on"])}</th><th>{html.escape(labels["executed_by"])}</th>
</tr></thead>
<tbody>
{newline.join(overview)}
</tbody>
</table>
</div>
<div class="toolbar">
<nav class="tabs">{"".join(tabs)}</nav>
<div class="save"><span class="hint">{html.escape(labels["edit_hint"])}</span><span class="dirty" hidden>{html.escape(labels["unsaved"])}</span><button type="button" id="save" data-name="{code}.html">{html.escape(labels["save"])}</button></div>
</div>
{newline.join(details)}
</main>
<script type="application/json" id="{SOURCE_ID}">
{source}
</script>
<script>{JS}</script>
</body>
</html>
"""


def render_md_index(spec: dict) -> str:
    labels = spec_labels(spec)
    code = spec["code"]
    kind = kind_label(spec, labels)
    updated = spec.get("updated") or labels["none"]
    if spec.get("updated_by"):
        updated_by = spec["updated_by"]
    else:
        updated_by = labels["unknown"] if spec.get("updated") else labels["none"]
    lines = [
        f"# {spec.get('title', '')}",
        "",
        f"{kind} `{code}` · [{labels['html_version']}]({code}.html)",
        "",
        f"| {labels['date']} | {labels['author']} | {labels['updated']} | {labels['updated_by']} |",
        "|---|---|---|---|",
        f"| {md_cell(spec.get('date', ''))} | {md_cell(spec.get('author') or labels['unknown'])} "
        f"| {md_cell(updated)} | {md_cell(updated_by)} |",
        "",
    ]
    if spec.get("targets"):
        lines += [f"**{labels['targets']}**: {', '.join(str(item) for item in spec['targets'])}", ""]
    if spec.get("external_systems"):
        lines += [f"**{labels['external_systems']}**: {', '.join(str(item) for item in spec['external_systems'])}", ""]
    lines += [f"**{labels['summary']}**: {spec.get('summary', '')}", ""]
    for key, items in head_lists(spec):
        lines += [f"**{labels[key]}**", "", *[f"- {item}" for item in items], ""]
    if signoff_text(spec, labels):
        lines += [f"**{labels['signoff']}**: {signoff_text(spec, labels)}", ""]
    lines += [
        f"## {labels['cases']}",
        "",
        f"| {labels['case_code']} | {labels['scenario']} | {labels['case_title']} | {labels['result']} "
        f"| {labels['executed_on']} | {labels['executed_by']} |",
        "|---|---|---|:-:|---|---|",
    ]
    for scenario, case in all_cases(spec):
        run_date, run_by = case_run(case)
        lines.append(
            f"| [{case['code']}](md-case/{case['code']}.md) | {md_cell(scenario['title'])} | {md_cell(case['title'])} "
            f"| {case_result(case) or labels['not_run']} | {md_cell(run_date)} | {md_cell(run_by)} |"
        )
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


def render_md_case(spec: dict, scenario: dict, case: dict) -> str:
    labels = spec_labels(spec)
    code = spec["code"]
    lines = [
        f"# {case['code']} {case['title']}",
        "",
        f"[{code} {spec.get('title', '')}](../{code}.md)",
        "",
        f"- {labels['scenario']}: **{scenario['title']}**" + (f": {scenario['description']}" if scenario.get("description") else ""),
    ]
    if case.get("purpose"):
        lines.append(f"- {labels['purpose']}: {case['purpose']}")
    if verified_text(spec, scenario, case):
        lines.append(f"- {labels['verifies']}: {', '.join(verified_text(spec, scenario, case))}")
    for entry in covered_text(spec, case):
        lines.append(f"- {labels['criteria']}: {entry}")
    lines += [f"- {labels['result']}: {case_result(case) or labels['not_run']}", ""]
    preconditions = case_preconditions(scenario, case)
    if preconditions:
        lines += [f"## {labels['preconditions']}", "", *[f"- {item}" for item in preconditions], ""]
    lines += [f"## {labels['action']}", ""]
    for number, step in enumerate(case["steps"], 1):
        first, *rest = str(step["action"]).split("\n")
        marker = f"{number}. "
        pad = " " * len(marker)
        body = [marker + first] + [pad + line for line in rest]
        # Two trailing spaces keep the author's line breaks inside the list item.
        lines += [line + "  " for line in body[:-1]] + [body[-1]]
        checks = step.get("checks") or []
        for index, check in enumerate(checks, 1):
            label = labels["expected"] + (f" {index}" if len(checks) > 1 else "")
            expected = str(check["expected"]).replace("\n", "<br>")
            lines.append(f"{pad}- **{label}**: {expected}")
            if check.get("target"):
                lines.append(f"{pad}  - **{labels['target']}**: {check['target']}")
                lines.append(f"{pad}  - **{labels['measured']}**: {check.get('measured') or ''}".rstrip())
            for key in ("result", "executed_on", "executed_by"):
                lines.append(f"{pad}  - **{labels[key]}**: {check.get(key) or ''}".rstrip())
            for number, run in enumerate(check.get("earlier") or [], 1):
                lines.append(f"{pad}  - {labels['earlier_runs']} {number}: {run.get('result')} · {run.get('executed_on') or ''} · {run.get('executed_by') or ''}"
                             + (f" · {run['measured']}" if run.get("measured") else ""))
        lines.append("")
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines) + "\n"


def write_folder(spec: dict, out_dir: Path, with_md: bool) -> list[Path]:
    code = spec["code"]
    folder = out_dir / area_folder(spec)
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
    codes = []
    for scenario, case in all_cases(spec):
        path = case_dir / f"{case['code']}.md"
        path.write_text(render_md_case(spec, scenario, case), encoding="utf-8")
        written.append(path)
        codes.append(case["code"])
    # A retired case leaves a file behind; remove only files this script could have written.
    stale = re.compile(rf"^{re.escape(code)}-\d{{2,3}}\.md$")
    for path in case_dir.iterdir():
        if stale.match(path.name) and path.stem not in codes:
            path.unlink()
            print(f"removed {path} (case no longer in the spec)")
    return written


def case_summary(spec: dict) -> str:
    lines = []
    for scenario, case in all_cases(spec):
        lines.append(f"{case['code']}  [{scenario['title']}] {case['title']}")
        lines += [f"  given  {item}" for item in case_preconditions(scenario, case)]
        for number, step in enumerate(case["steps"], 1):
            lines.append(f"  {number}. {step['action']}")
            for check in step.get("checks") or []:
                lines.append(f"     expect {check['expected']}")
    return "\n".join(lines)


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
    parser.add_argument("--new-round", action="store_true",
                        help="input is the spec JSON: move every recorded result to 'earlier' and empty the record, for another run")
    parser.add_argument("--sync", action="store_true",
                        help="input is a spec HTML saved from the browser: re-render its folder from it")
    args = parser.parse_args()
    set_up_or_stop(args)

    if args.sync:
        spec = json.loads(extract(args.input))
        errors, warnings = validate(spec)
        spec["_names"] = project_names([args.input.parent, Path.cwd()])
        more, notes = check_verifies(spec, spec["_names"])
        errors, warnings = errors + more, warnings + notes
        if errors:
            fail(errors)
        for path in write_folder(spec, args.input.resolve().parent.parent, with_md=not args.no_md):
            print(f"wrote {path}")
        for message in warnings:
            print(f"WARNING: {message}")
        return

    if args.new_round:
        spec = json.loads(args.input.read_text(encoding="utf-8"))
        errors, _ = validate(spec)
        if errors:
            fail(errors)
        moved = new_round(spec)
        args.input.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{args.input}: {moved} recorded result(s) moved to 'earlier'; the record is empty for the next run. Render the specification again")
        return

    if args.extract:
        if not args.output:
            parser.error("--extract needs -o")
        args.output.write_text(extract(args.input), encoding="utf-8")
        print(f"wrote {args.output}")
        return
    if bool(args.out_dir) == bool(args.output):
        parser.error("give exactly one of --out-dir or -o")

    spec = json.loads(args.input.read_text(encoding="utf-8"))
    unread = unread_fields([(args.input.name, spec, True)])
    errors, warnings = validate(spec)
    warnings += unread
    spec["_names"] = project_names([place for place in (args.out_dir, args.output and args.output.parent, args.input.parent, Path.cwd()) if place])
    more, notes = check_verifies(spec, spec["_names"])
    errors, warnings = errors + more, warnings + notes
    if errors:
        fail(errors)
    if args.out_dir:
        written = write_folder(spec, args.out_dir, with_md=not args.no_md)
    else:
        args.output.write_text(render(spec), encoding="utf-8")
        written = [args.output]
    for path in written:
        print(f"wrote {path}")
    print("\nRead each case against the source material: are the steps in a workable order,")
    print("and does every expected result name something that can be observed?\n")
    print(case_summary(spec))
    for message in warnings:
        print(f"\nWARNING: {message}", end="")
    if warnings:
        print()


if __name__ == "__main__":
    main()
