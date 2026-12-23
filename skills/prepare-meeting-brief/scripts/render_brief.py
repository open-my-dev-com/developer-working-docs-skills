#!/usr/bin/env python3
"""Render the material for one meeting as slides: a self-contained HTML deck and, where a
Chromium-based browser is installed, a PDF of it.

    python3 render_brief.py docs/local/meetings/2026-12-15/payment.json           # HTML, and PDF if possible
    python3 render_brief.py docs/local/meetings/2026-12-15/payment.json --check   # validate only
    python3 render_brief.py docs/local/meetings/2026-12-15/payment.json --no-pdf

Standard library only. Everything on a slide comes from the working documents and names
where: a slide whose references do not exist in the project is an error.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
KINDS = ("problem", "new", "decision", "status")
TYPES = ("ask", "facts", "change", "gaps", "timeline", "text", "image")
IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REF = re.compile(r"^(REQ-[A-Z0-9]{2,4}-\d{3,}|DEC-\d{3,}|BP-[A-Z0-9]{2,4}-\d{3,}|W-\d+(-\d+){0,2})$")
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
            "microsoft-edge", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

CSS = """
:root{--ink:#16202b; --muted:#5d6b78; --line:#d5dde3; --paper:#fff; --soft:#f4f7f8; --accent:#0b6b5d;
  --warn:#b42318; --amber:#a15c00}
*{box-sizing:border-box}
html,body{margin:0; background:#e9edf0; color:var(--ink);
  font-family:system-ui,-apple-system,"Segoe UI","Noto Sans KR","Noto Sans JP","Apple SD Gothic Neo","Malgun Gothic",sans-serif}
.deck{display:flex; flex-direction:column; align-items:center; gap:24px; padding:24px 0 80px}
.slide{position:relative; width:1280px; height:720px; background:var(--paper); padding:56px 72px 64px;
  box-shadow:0 2px 18px rgba(20,30,40,.14); overflow:hidden; display:flex; flex-direction:column}
.slide h2{margin:0 0 14px; font-size:40px; line-height:1.25; letter-spacing:-.01em}
.eyebrow{margin:0 0 10px; color:var(--accent); font-size:15px; font-weight:800; letter-spacing:.06em; text-transform:uppercase}
.foot{position:absolute; left:72px; right:72px; bottom:22px; display:flex; justify-content:space-between; gap:16px;
  color:var(--muted); font-size:13px}
.foot .refs{overflow:hidden; white-space:nowrap; text-overflow:ellipsis}
.body>.line+.points{margin-top:-22px}
.body{flex:1; min-height:0; display:flex; flex-direction:column; justify-content:safe center; gap:22px; padding-bottom:28px; font-size:25px; line-height:1.5}
.body ul{margin:0; padding-left:26px} .body li{margin:4px 0}
code{font-family:ui-monospace,Menlo,Consolas,monospace; font-size:.86em; background:var(--soft); padding:1px 6px; border-radius:5px}
.cover{justify-content:center; background:linear-gradient(135deg,#0b6b5d 0%,#0a4f5e 100%); color:#fff}
.cover h1{margin:0 0 18px; font-size:54px; line-height:1.15; letter-spacing:-.02em}
.cover .eyebrow{color:#bfe9e1} .cover p{margin:4px 0; font-size:22px; opacity:.92}
.cover .purpose{margin-top:26px; padding-top:22px; border-top:1px solid rgba(255,255,255,.35); font-size:24px; max-width:900px}
.cover .foot{color:rgba(255,255,255,.75)}
ol.agenda{margin:0; padding:0; list-style:none; counter-reset:n; display:flex; flex-direction:column; gap:12px}
ol.agenda li{counter-increment:n; display:flex; gap:20px; align-items:baseline; padding:22px 24px; background:var(--soft);
  border-radius:14px; font-size:28px}
ol.agenda li::before{content:counter(n); flex:none; width:36px; height:36px; border-radius:50%; background:var(--accent);
  color:#fff; font-weight:800; font-size:18px; display:flex; align-items:center; justify-content:center; transform:translateY(4px)}
ol.agenda .due{margin-left:auto; flex:none; color:var(--muted); font-size:19px}
.question{padding:24px 28px; border-left:6px solid var(--accent); background:#f1f8f6; border-radius:0 12px 12px 0;
  font-size:32px; font-weight:700; line-height:1.4}
.options{display:grid; grid-template-columns:repeat(auto-fit,minmax(0,1fr)); gap:14px}
.option{padding:22px 24px; border:2px solid var(--line); border-radius:16px; font-size:22px; line-height:1.45}
.option h3{margin:0 0 8px; font-size:26px}
.option.rec{border-color:var(--accent); background:#f6fbfa}
.option .tag{display:inline-block; margin-bottom:8px; padding:2px 10px; border-radius:999px; background:var(--accent); color:#fff;
  font-size:15px; font-weight:800}
.option .effect{margin-top:8px; padding-top:8px; border-top:1px dashed var(--line); color:var(--muted); font-size:19px}
.strip{display:flex; flex-wrap:wrap; gap:10px 30px; font-size:21px; color:var(--muted)}
.strip b{color:var(--ink)} .strip .late{color:var(--warn); font-weight:800}
table.facts{width:100%; border-collapse:collapse; font-size:25px}
table.facts td{padding:18px 14px; border-bottom:1px solid var(--line); vertical-align:top}
table.facts td.ref{width:1%; white-space:nowrap; color:var(--muted); font-size:17px}
table.facts td.state{width:1%; white-space:nowrap}
.pill{display:inline-block; padding:2px 12px; border-radius:999px; background:var(--soft); border:1px solid var(--line);
  font-size:17px; font-weight:700}
.pill.ok{background:#e9f6ee; border-color:#b9dfc6; color:#1c6b3c} .pill.wait{background:#fdf3e0; border-color:#f0d39a; color:var(--amber)}
.pill.bad{background:#fdecea; border-color:#f0c4bf; color:var(--warn)}
.change{display:grid; grid-template-columns:1fr 64px 1fr; align-items:stretch; gap:0}
.change .side{padding:26px 28px; border-radius:16px; background:var(--soft); font-size:26px; line-height:1.45}
.change .side.after{background:#f1f8f6; border:2px solid var(--accent)}
.change .side small{display:block; margin-bottom:8px; color:var(--muted); font-size:14px; font-weight:800; letter-spacing:.05em}
.change .arrow{display:flex; align-items:center; justify-content:center; color:var(--accent)}
.gaps{display:grid; grid-template-columns:repeat(2,1fr); gap:14px}
.gap{padding:22px 24px; border:2px dashed #c9d3da; border-radius:16px; font-size:25px; line-height:1.4}
.gap small{display:block; margin-top:8px; color:var(--muted); font-size:19px}
.line{position:relative; margin:20px 20px 0; height:6px; background:var(--line); border-radius:3px}
.points{display:grid; margin:0 20px; gap:0}
.point{position:relative; padding-top:30px; text-align:center; font-size:21px; line-height:1.4}
.point::before{content:""; position:absolute; top:-16px; left:50%; width:22px; height:22px; margin-left:-11px; border-radius:50%;
  background:var(--paper); border:5px solid var(--accent)}
.point.fixed::before{background:var(--accent)} .point.late::before{border-color:var(--warn); background:var(--warn)}
.point b{display:block; font-size:25px} .point .d{color:var(--muted); font-variant-numeric:tabular-nums}
.point.late .d{color:var(--warn); font-weight:800} .point small{display:block; color:var(--muted); font-size:18px}
.picture{flex:1; min-height:0; display:flex; align-items:center; justify-content:center}
.picture img{max-width:100%; max-height:100%; object-fit:contain; border:1px solid var(--line); border-radius:10px}
.caption{flex:none; color:var(--muted); font-size:19px; text-align:center}
.bar{position:fixed; right:18px; bottom:16px; display:flex; gap:8px; align-items:center; font-size:13px; color:var(--muted)}
@media (max-width:760px){ .bar span{display:none} }
.bar button{height:30px; padding:0 12px; border:1px solid var(--line); border-radius:8px; background:var(--paper); cursor:pointer; font:inherit}
@media screen{ body:not(.present) .deck{zoom:var(--z,1)} }      /* a window narrower than a slide shows the slides smaller, whole */
body.present{background:#000; overflow:hidden} body.present .deck{padding:0; gap:0}
body.present .slide{display:none; position:fixed; left:50%; top:50%; box-shadow:none; transform-origin:center}
body.present .slide.on{display:flex}
body.present .bar{opacity:.25} body.present .bar span{display:none}
@page{size:1280px 720px; margin:0}
@media print{
  html,body{background:#fff} .deck{display:block; padding:0} .bar{display:none}
  .slide{box-shadow:none; break-after:page; page-break-after:always; margin:0}
  *{-webkit-print-color-adjust:exact; print-color-adjust:exact}
}
"""

JS = r"""
(function(){
  var slides=[].slice.call(document.querySelectorAll('.slide')), at=0, body=document.body;
  var button=document.getElementById('present');
  function fit(){var s=Math.min(window.innerWidth/1280, window.innerHeight/720);
    slides.forEach(function(el){el.style.transform=body.classList.contains('present')?'translate(-50%,-50%) scale('+s+')':'';});
    document.documentElement.style.setProperty('--z', Math.min(1,(document.documentElement.clientWidth-24)/1280).toFixed(4));}
  function show(n){at=Math.max(0,Math.min(slides.length-1,n)); slides.forEach(function(el,i){el.classList.toggle('on',i===at);});}
  function toggle(on){body.classList.toggle('present',on); document.documentElement.style.background=on?'#000':''; if(on){show(at); if(document.documentElement.requestFullscreen){
    document.documentElement.requestFullscreen().catch(function(){});}} else if(document.fullscreenElement){document.exitFullscreen();} fit();}
  button.addEventListener('click',function(){toggle(!body.classList.contains('present'));});
  document.addEventListener('keydown',function(e){
    if(!body.classList.contains('present')){return;}
    if(e.key==='ArrowRight'||e.key===' '||e.key==='PageDown'){e.preventDefault(); show(at+1);}
    else if(e.key==='ArrowLeft'||e.key==='PageUp'){e.preventDefault(); show(at-1);}
    else if(e.key==='Escape'){toggle(false);}
  });
  document.addEventListener('click',function(e){if(body.classList.contains('present')&&e.target!==button){show(at+(e.clientX<window.innerWidth/3?-1:1));}});
  document.addEventListener('fullscreenchange',function(){if(!document.fullscreenElement&&body.classList.contains('present')){toggle(false);}});
  window.addEventListener('resize',fit); fit();
})();
"""


def fail(errors: list[str]) -> None:
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    sys.exit(1)


def load_labels(lang: str) -> dict | None:
    for name in (lang, lang.split("-")[0]):
        path = LABELS_DIR / f"{name}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def inline(text) -> str:
    out = []
    for index, part in enumerate(str(text if text is not None else "").split("`")):
        out.append(f"<code>{html.escape(part)}</code>" if index % 2 else html.escape(part))
    return "".join(out)


def project_root(path: Path) -> Path | None:
    for folder in path.resolve().parents:
        if (folder / "docs").is_dir() and folder.name != "docs" and "docs" not in folder.relative_to(folder.anchor).parts[-3:]:
            return folder
    for folder in path.resolve().parents:
        if (folder / "docs").is_dir():
            return folder
    return None


def known_ids(root: Path | None) -> dict[str, str]:
    """Every id the working documents define, with its state where it has one."""
    found: dict[str, str] = {}
    if root is None:
        return found
    docs = root / "docs"
    for pattern, key in (("requirements/source/**/REQ-*.json", "status"), ("decisions/source/**/DEC-*.json", "status"),
                         ("processes/source/**/BP-*.json", "status")):
        for path in docs.glob(pattern):
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(item, dict) and item.get("id"):
                found[str(item["id"])] = str(item.get(key) or "")

    def walk(tasks):
        for task in tasks if isinstance(tasks, list) else []:
            if isinstance(task, dict) and task.get("id"):
                found[str(task["id"])] = ""
                walk(task.get("children"))
    try:
        walk(json.loads((docs / "plan" / "source" / "wbs.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    return found


def refs_of(slide: dict) -> list[str]:
    refs = [str(ref) for ref in slide.get("refs") or []]
    for key in ("items", "points"):
        for entry in slide.get(key) or []:
            if isinstance(entry, dict) and entry.get("ref"):
                refs.append(str(entry["ref"]))
    return list(dict.fromkeys(refs))


def validate(brief: dict, known: dict[str, str], has_docs: bool, folder: Path) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    for number, entry in enumerate(brief.get("brought") or [], 1):
        if not isinstance(entry, dict) or not entry.get("file") or not entry.get("use"):
            errors.append(f"brought {number}: a file the user brought needs 'file' and 'use' (what it is used for here)")
    for name in ("title", "lang", "date", "purpose", "by"):
        if not brief.get(name):
            errors.append(f"'{name}' is required")
    if brief.get("date") and not DATE.match(str(brief["date"])):
        errors.append("'date' is the day of the meeting, YYYY-MM-DD")
    if not isinstance(brief.get("with"), list) or not brief["with"]:
        errors.append("'with' lists who the meeting is with")
    kinds = brief.get("kind")
    if not isinstance(kinds, list) or not kinds or any(kind not in KINDS for kind in kinds):
        errors.append(f"'kind' lists what the meeting is for, one or more of {', '.join(KINDS)}")
    slides = brief.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("'slides' is required")
        return errors, warnings
    for number, slide in enumerate(slides, 1):
        where = f"slide {number}"
        if not isinstance(slide, dict) or slide.get("type") not in TYPES:
            errors.append(f"{where}: 'type' must be one of {', '.join(TYPES)}")
            continue
        kind = slide["type"]
        if kind != "ask" and not slide.get("title"):
            errors.append(f"{where}: 'title' is required")
        refs = refs_of(slide)
        if not refs and not slide.get("basis"):
            errors.append(f"{where}: name where it comes from: 'refs' (ids of requirements, register items, processes, "
                          "plan tasks), or 'basis' (a file or meeting, for what the documents do not hold yet)")
        for ref in refs:
            if not REF.match(ref):
                errors.append(f"{where}: '{ref}' is not an id of the working documents")
            elif has_docs and ref not in known:
                errors.append(f"{where}: {ref} does not exist in the documents")
            elif known.get(ref) in ("retired", "rejected", "withdrawn", "void"):
                warnings.append(f"{where}: {ref} is {known[ref]}")
        if kind == "ask":
            if not slide.get("question"):
                errors.append(f"{where}: 'question' is required: what the other side is asked to answer or decide")
            if not any(ref.startswith("DEC-") for ref in refs):
                errors.append(f"{where}: a question put to someone is tracked in the decision register; register it "
                              "and name its id in 'refs'")
            for ref in refs:
                if ref.startswith("DEC-") and known.get(ref) not in ("", "waiting", None):
                    warnings.append(f"{where}: {ref} is already {known[ref]}; is it still to be asked?")
            options = slide.get("options") or []
            if len(options) > 3:
                errors.append(f"{where}: at most three options fit a slide; put the rest on a slide of their own")
            for option in options:
                if not isinstance(option, dict) or not option.get("name") or not option.get("detail"):
                    errors.append(f"{where}: an option needs 'name' and 'detail'")
            if slide.get("needed_by") and not DATE.match(str(slide["needed_by"])):
                errors.append(f"{where}: 'needed_by' is a date, YYYY-MM-DD")
        elif kind in ("facts", "gaps"):
            items = slide.get("items")
            if not isinstance(items, list) or not items or any(not isinstance(item, dict) or not item.get("text") for item in items):
                errors.append(f"{where}: 'items' is a list, each with 'text'")
            elif len(items) > (6 if kind == "facts" else 6):
                errors.append(f"{where}: more than six items do not fit a slide; split it")
            elif kind == "facts" and any(not item.get("ref") for item in items):
                errors.append(f"{where}: every fact names the requirement or item it is taken from, in 'ref'")
        elif kind == "change":
            for side in ("before", "after"):
                if not isinstance(slide.get(side), dict) or not slide[side].get("text"):
                    errors.append(f"{where}: '{side}' needs 'text'")
        elif kind == "timeline":
            points = slide.get("points")
            if not isinstance(points, list) or not 2 <= len(points) <= 6 or any(
                    not isinstance(point, dict) or not point.get("name") or not point.get("date") for point in points):
                errors.append(f"{where}: 'points' holds two to six entries, each with 'name' and 'date'")
        elif kind == "image":
            image = folder / str(slide.get("file") or "")
            if not slide.get("file") or image.suffix.lower() not in IMAGES:
                errors.append(f"{where}: 'file' is a picture beside the brief ({', '.join(sorted(IMAGES))})")
            elif not image.is_file():
                errors.append(f"{where}: {slide['file']} is not in {folder}")
            elif image.stat().st_size > 5_000_000:
                errors.append(f"{where}: {slide['file']} is larger than 5 MB; make it smaller")
            if not slide.get("basis"):
                errors.append(f"{where}: a picture says in 'basis' where it is from (whose file, which version)")
        elif kind == "text":
            if not isinstance(slide.get("points"), list) or not slide["points"] or len(slide["points"]) > 6:
                errors.append(f"{where}: 'points' holds one to six sentences")
    if not any(isinstance(slide, dict) and slide.get("type") == "ask" for slide in slides) and \
            set(kinds or []) & {"problem", "new", "decision"}:
        warnings.append("the meeting is to settle something, but no slide asks a question")
    return errors, warnings


def state_pill(state: str, labels: dict) -> str:
    if not state:
        return ""
    cls = {"agreed": "ok", "built": "ok", "approved": "ok", "answered": "ok", "confirmed": "ok",
           "waiting": "wait", "reviewing": "wait", "unreviewed": "wait", "partial": "wait", "draft": "wait",
           "on_hold": "wait", "not_built": "bad", "late": "bad"}.get(state, "")
    return f'<span class="pill {cls}">{html.escape(labels.get("state_" + state, state))}</span>'


def body_of(slide: dict, labels: dict, today: str) -> tuple[str, str, str]:
    """The eyebrow, the heading and the body of one slide."""
    kind = slide["type"]
    if kind == "ask":
        parts = [f'<div class="question">{inline(slide["question"])}</div>']
        if slide.get("background"):
            parts.append("<ul>" + "".join(f"<li>{inline(text)}</li>" for text in slide["background"]) + "</ul>")
        options = slide.get("options") or []
        if options:
            cards = []
            for option in options:
                rec = bool(option.get("recommended"))
                cards.append(f'<div class="option{" rec" if rec else ""}">'
                             + (f'<span class="tag">{html.escape(labels["our_proposal"])}</span>' if rec else "")
                             + f'<h3>{inline(option["name"])}</h3>{inline(option["detail"])}'
                             + (f'<div class="effect">{inline(option["effect"])}</div>' if option.get("effect") else "") + "</div>")
            parts.append(f'<div class="options">{"".join(cards)}</div>')
        strip = []
        if slide.get("blocked"):
            strip.append(f'<span><b>{html.escape(labels["blocked"])}</b> {inline("; ".join(map(str, slide["blocked"])))}</span>')
        if slide.get("needed_by"):
            late = str(slide["needed_by"]) < today
            strip.append(f'<span class="{"late" if late else ""}"><b>{html.escape(labels["needed_by"])}</b> '
                         f'{html.escape(str(slide["needed_by"]))}</span>')
        if strip:
            parts.append(f'<div class="strip">{"".join(strip)}</div>')
        return labels["to_decide"], str(slide.get("title") or ""), "".join(parts)
    if kind == "facts":
        rows = "".join(f'<tr><td>{inline(item["text"])}</td><td class="state">{state_pill(str(item.get("state") or ""), labels)}</td>'
                       f'<td class="ref">{html.escape(str(item.get("ref") or ""))}</td></tr>' for item in slide["items"])
        return labels["as_it_stands"], slide["title"], f'<table class="facts"><tbody>{rows}</tbody></table>'
    if kind == "change":
        before, after = slide["before"], slide["after"]
        arrow = ('<svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
                 'stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m13 6 6 6-6 6"/></svg>')
        parts = [f'<div class="change"><div class="side"><small>{inline(before.get("label") or labels["now"])}</small>'
                 f'{inline(before["text"])}</div><div class="arrow">{arrow}</div>'
                 f'<div class="side after"><small>{inline(after.get("label") or labels["proposed"])}</small>{inline(after["text"])}</div></div>']
        if slide.get("reason"):
            parts.append(f'<div><b>{html.escape(labels["why"])}</b> {inline(slide["reason"])}</div>')
        if slide.get("effects"):
            parts.append(f'<div><b>{html.escape(labels["touches"])}</b><ul>'
                         + "".join(f"<li>{inline(text)}</li>" for text in slide["effects"]) + "</ul></div>")
        return labels["change"], slide["title"], "".join(parts)
    if kind == "gaps":
        cards = "".join(f'<div class="gap">{inline(item["text"])}'
                        + (f'<small>{inline(item["why"])}</small>' if item.get("why") else "") + "</div>" for item in slide["items"])
        return labels["not_settled"], slide["title"], f'<div class="gaps">{cards}</div>'
    if kind == "timeline":
        points = slide["points"]
        cells = "".join(f'<div class="point {html.escape(str(point.get("state") or ""))}"><b>{inline(point["name"])}</b>'
                        f'<span class="d">{html.escape(str(point["date"]))}</span>'
                        + (f'<small>{inline(point["note"])}</small>' if point.get("note") else "") + "</div>" for point in points)
        return labels["schedule"], slide["title"], (f'<div class="line"></div><div class="points" style="grid-template-columns:'
                                                    f'repeat({len(points)},1fr)">{cells}</div>')
    if kind == "image":
        image = Path(slide["_folder"]) / slide["file"]
        data = base64.b64encode(image.read_bytes()).decode("ascii")
        return str(slide.get("eyebrow") or ""), slide["title"], (
            f'<div class="picture"><img alt="{html.escape(str(slide.get("caption") or slide["title"]))}" '
            f'src="data:{IMAGES[image.suffix.lower()]};base64,{data}"></div>'
            + (f'<div class="caption">{inline(slide["caption"])}</div>' if slide.get("caption") else ""))
    return str(slide.get("eyebrow") or ""), slide["title"], "<ul>" + "".join(f"<li>{inline(text)}</li>" for text in slide["points"]) + "</ul>"


def render(brief: dict, labels: dict, today: str) -> str:
    asks = [slide for slide in brief["slides"] if slide["type"] == "ask"]
    pages = [f'<section class="slide cover"><p class="eyebrow">{html.escape(" · ".join(labels["kind_" + kind] for kind in brief["kind"]))}</p>'
             f'<h1>{inline(brief["title"])}</h1><p>{html.escape(str(brief["date"]))}</p>'
             f'<p>{inline(", ".join(map(str, brief["with"])))}</p><p class="purpose">{inline(brief["purpose"])}</p>'
             f'<div class="foot"><span>{inline(brief["by"])}</span><span></span></div></section>']
    if asks:
        rows = "".join(f'<li><span>{inline(slide.get("title") or slide["question"])}</span>'
                       + (f'<span class="due">{html.escape(labels["needed_by"])} {html.escape(str(slide["needed_by"]))}</span>'
                          if slide.get("needed_by") else "") + "</li>" for slide in asks)
        pages.append(f'<section class="slide"><p class="eyebrow">{html.escape(labels["today"])}</p>'
                     f'<h2>{html.escape(labels["agenda_title"])}</h2><div class="body"><ol class="agenda">{rows}</ol></div></section>')
    show_ids = brief.get("show_ids", True)
    for slide in brief["slides"]:
        slide["_folder"] = brief.get("_folder", ".")
        eyebrow, title, body = body_of(slide, labels, today)
        refs = ", ".join(refs_of(slide)) if show_ids else ""
        basis = str(slide.get("basis") or "")
        foot = " · ".join(part for part in (refs, basis) if part)
        pages.append('<section class="slide">' + (f'<p class="eyebrow">{html.escape(eyebrow)}</p>' if eyebrow else "")
                     + (f"<h2>{inline(title)}</h2>" if title else "") + f'<div class="body">{body}</div>'
                     f'<div class="foot"><span class="refs">{html.escape(labels["based_on"] + " " + foot) if foot else ""}</span>'
                     f'<span>{len(pages) + 1}</span></div></section>')
    if asks:
        rows = "".join(f'<tr><td>{inline(slide["question"])}</td><td class="state">'
                       + (html.escape(str(slide["needed_by"])) if slide.get("needed_by") else "") + "</td></tr>" for slide in asks)
        pages.append(f'<section class="slide"><p class="eyebrow">{html.escape(labels["wrap_up"])}</p>'
                     f'<h2>{html.escape(labels["closing_title"])}</h2><div class="body"><table class="facts"><tbody>{rows}'
                     f'</tbody></table></div><div class="foot"><span></span><span>{len(pages) + 1}</span></div></section>')
    return (f'<!doctype html>\n{MADE_HERE}\n<html lang="{html.escape(str(brief["lang"]))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=1280">\n<title>{html.escape(str(brief["title"]))}</title>\n'
            f'<style>{CSS}</style>\n</head>\n<body>\n<main class="deck">\n' + "\n".join(pages) + "\n</main>\n"
            f'<div class="bar"><span>{html.escape(labels["hint"])}</span>'
            f'<button id="present" type="button">{html.escape(labels["present"])}</button></div>\n'
            f'<script>{JS}</script>\n</body>\n</html>\n')


def to_pdf(page: Path, target: Path) -> str:
    """Print the deck to PDF with a Chromium-based browser, if one is installed. Returns "" on success."""
    browser = next((found for found in (shutil.which(name) or (name if Path(name).is_file() else None)
                                        for name in BROWSERS) if found), None)
    if not browser:
        return "no Chromium-based browser found"
    # The browser keeps its sandbox; it is given up only where the browser cannot start with one (as root, in some containers).
    for extra in ([], ["--no-sandbox"]):
        with tempfile.TemporaryDirectory() as profile:
            try:
                done = subprocess.run([browser, "--headless=new", "--disable-gpu", *extra, f"--user-data-dir={profile}",
                                       "--no-pdf-header-footer", f"--print-to-pdf={target}", page.resolve().as_uri()],
                                      capture_output=True, text=True, timeout=120, check=False)
            except (OSError, subprocess.SubprocessError) as error:
                return str(error)
        if target.is_file() and target.stat().st_size > 0:
            break
    return "" if target.is_file() and target.stat().st_size > 0 else (done.stderr.strip().splitlines() or ["no file written"])[-1]


MADE_HERE = "<!-- meeting brief rendered by prepare-meeting-brief: generated, change the source and render again -->"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="the brief's JSON file")
    parser.add_argument("--check", action="store_true", help="validate and write nothing")
    parser.add_argument("--no-pdf", action="store_true", help="write only the HTML")
    parser.add_argument("--today", help=argparse.SUPPRESS)
    args = parser.parse_args()
    source = Path(args.source)
    try:
        brief = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        fail([f"{source}: {error}"])
    if not isinstance(brief, dict):
        fail([f"{source}: must hold an object"])
    lang = str(brief.get("lang") or "en")
    labels = load_labels(lang) or {}
    labels.update(brief.get("labels") or {})
    missing = sorted(set(load_labels("en") or {}) - set(labels))
    if missing:
        fail([f"labels for language '{lang}' lack: {', '.join(missing)}. Give them in a 'labels' object in the brief, "
              "using labels/en.json as the list of keys"])
    root = project_root(source)
    known = known_ids(root)
    errors, warnings = validate(brief, known, bool(known), source.parent)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    if not known:
        print("WARNING: no working documents found above this file; references were not checked", file=sys.stderr)
    print(f"slides: {len(brief['slides'])}, questions: {sum(1 for slide in brief['slides'] if slide['type'] == 'ask')}")
    if args.check:
        return
    import datetime
    page = source.with_suffix(".html")
    target = source.with_suffix(".pdf")
    try:
        existing = page.read_text(encoding="utf-8", errors="replace") if page.exists() else ""
        ours = not existing or MADE_HERE in existing[:400] or ('class="deck"' in existing and 'class="slide' in existing)   # the second form: briefs rendered before the mark existed
    except OSError:
        ours = False
    if not ours:
        fail([f"{page.name} is already in this folder and was not made by this renderer. It is not overwritten: the folder also holds "
              "the user's own files. Give the brief another file name, or move that file away with the user's agreement"])
    if target.exists() and not page.exists() and not args.no_pdf:
        fail([f"{target.name} is already in this folder and no brief of this name was rendered before. It is not overwritten. "
              "Give the brief another file name, or move that file away with the user's agreement"])
    brief["_folder"] = str(source.parent)
    page.write_text(render(brief, labels, args.today or datetime.date.today().isoformat()), encoding="utf-8")
    print(f"wrote {page}")
    if not args.no_pdf:
        problem = to_pdf(page, target)
        print(f"wrote {target}" if not problem else
              f"no PDF ({problem}). Open {page.name} in a browser and print it to PDF: the page size is already set.")


if __name__ == "__main__":
    main()
