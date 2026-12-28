#!/usr/bin/env python3
"""Render the screen design of a project from its JSON source.

    python3 render_spec.py docs/design/screens              # the index, one document per screen, and the mock-ups
    python3 render_spec.py docs/design/screens --check      # validate only
    python3 render_spec.py docs/design/screens --no-images  # skip the PNG screenshots

One screen, one folder: screen/<id>/<id>.html (and .md), with its mock-ups in screen/<id>/mock/. screens.html is the index over them:
the list, the flow between screens, and the traceability to requirements. A mock-up is a page of
its own, and the documents show its picture rather than carry its markup.

Standard library only. A screen is defined once (what it shows, what can be done on it, where
it leads) and its mock-up is assembled from that definition with the components of the
project's common UI design (docs/design/ui/ui.css), so that definition and picture cannot drift apart.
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
import unicodedata
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
SCREEN_ID = re.compile(r"^SCR-[A-Z0-9]{2,4}-\d{3,}$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# The kinds of item the plugin draws. A product made of other things lists them as components of its own in the common
# UI design, and an item takes the kind of one of those (OWN_KINDS, read with the common UI design).
ITEM_KINDS = ("display", "input", "password", "number", "date", "select", "textarea", "checkbox", "radio", "badge", "link")
ACTION_STYLES = ("primary", "default", "danger", "quiet")
MESSAGE_WHERE = ("field", "top", "toast", "dialog")
BLOCKS = ("heading", "text", "alert", "breadcrumb", "tabs", "toolbar", "form", "table", "card", "actions", "pagination",
          "empty", "details", "modal", "area", "stage")
# Where a region of a stage sits. A stage is a surface of a fixed shape on which things are placed, not stacked.
ANCHORS = ("top-left", "top", "top-right", "left", "center", "right", "bottom-left", "bottom", "bottom-right", "fill")
LENGTH = re.compile(r"^\d{1,4}(%|px)$")
RATIO = re.compile(r"^(\d{1,4}):(\d{1,4})$")
# The component of the common UI design each block or item is drawn with.
NEEDS = {"alert": "alert", "breadcrumb": "breadcrumb", "tabs": "tabs", "toolbar": "toolbar", "table": "table", "card": "card",
         "pagination": "pagination", "empty": "empty", "modal": "modal", "form": "field", "actions": "button"}
ITEM_NEEDS = {"input": "input", "password": "input", "number": "input", "date": "input", "select": "select",
              "textarea": "textarea", "checkbox": "checkbox", "radio": "radio", "badge": "badge", "link": "link"}
IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
SIZES = {"app": (1280, 800), "plain": (1280, 800), "bare": (1280, 720), "mobile": (375, 760)}


def fixed(frame: dict, screen: dict) -> bool:
    """Whether the screen is on a surface that shows only what fits: its frame says that it does not scroll, and the
    screen is the size of the frame."""
    return frame.get("scroll") is False and bool(frame.get("width") and frame.get("height")) and not screen.get("height")


def surface(frame: dict, screen: dict) -> tuple[int, int]:
    """The size a screen is drawn at: its own where it gives one, else the size its frame gives in the common UI design,
    else the size usual for the kind of frame."""
    width, height = SIZES.get(frame.get("kind"), SIZES["app"])
    given = lambda value: isinstance(value, int) and not isinstance(value, bool) and value > 0
    if given(frame.get("width")) and given(frame.get("height")):
        width, height = frame["width"], frame["height"]
    return int(screen.get("width") or width), int(screen.get("height") or height)
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

CSS = """:root{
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
  max-width:1400px; margin:40px auto; padding:40px 44px 48px;
  background:var(--paper); border:1px solid var(--line); border-radius:10px;
}
.kind{
  display:flex; align-items:center; margin:0 0 8px; color:var(--accent); font-size:12px; font-weight:600; letter-spacing:.08em;
}

.backbtn{display:inline-flex; align-items:center; gap:6px; margin-left:auto; padding:6px 12px; border:1px solid var(--line); border-radius:8px; background:#fff;
  color:var(--ink, #1c2530); font-size:13px; font-weight:600; letter-spacing:0; text-transform:none; text-decoration:none; white-space:nowrap}
.backbtn:hover{background:#eef2f6}
.backbtn:focus-visible{outline:2px solid var(--accent); outline-offset:2px}
@media print{.backbtn{display:none}}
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
.status-reviewing,.status-proposed{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.generated{margin:32px 0 0; color:var(--muted); font-size:12px}
@media print{.tools{display:none} .js .panel{display:block !important; break-inside:avoid}}
.stages{display:flex; flex-wrap:wrap; gap:6px}
.stage-confirmed{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.stage-draft{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.stage-not_started{color:var(--muted)}
.tabs{display:flex; gap:4px; margin:28px 0 0; border-bottom:1px solid var(--line)}
.tabs button{
  padding:9px 16px; border:1px solid transparent; border-bottom:0; border-radius:8px 8px 0 0; background:none;
  color:var(--muted); font:inherit; font-weight:600; cursor:pointer; margin-bottom:-1px;
}
.tabs button.on{color:var(--ink); background:var(--paper); border-color:var(--line)}
.tabs button .pill{margin-left:6px}
.js .tab{display:none}
.js .tab.on{display:block}
.tab{padding-top:8px}
.tab>h2.stage-title{margin:24px 0 4px; font-size:18px}
.no-js-only{display:block} .js .no-js-only{display:none}
.diagram{margin:12px 0 8px; padding:8px; border:1px solid var(--line); border-radius:8px; background:#fcfdfd; overflow:auto}
.diagram svg{display:block; margin:0 auto; max-width:100%; height:auto}
.diagram.full svg{max-width:none}
.diagram-bar{display:flex; justify-content:flex-end; margin:12px 0 -6px}
table .sub{display:block; color:var(--muted); font-size:12px; line-height:18px; font-weight:400}
table td.name{font-weight:600}
.mono{font:12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
.diagram-title{margin:20px 0 0; font-size:13px; color:var(--muted); font-weight:600}
.erd{font-family:inherit}
.erd .bx{fill:#fff; stroke:#b8c4cb}
.erd .ghost .bx{stroke-dasharray:4 3; fill:#fafbfb}
.erd .tt{font-size:13px; font-weight:700; fill:#18222d}
.erd .st{font-size:11px; fill:#5d6b78; font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace}
.erd .at{font-size:12px; fill:#18222d}
.erd .at.k{font-weight:600}
.erd .ty{font-size:11px; fill:#7b8794}
.erd .km{font-size:9px; font-weight:700; fill:#0b6b5d}
.erd .sep{stroke:#cdd6dc}
.erd .ln{fill:none; stroke:#6b7a86; stroke-width:1.2}
.erd .dashed .ln{stroke-dasharray:5 4}
.erd .mk{fill:none; stroke:#6b7a86; stroke-width:1.2}
.erd .mk.o{fill:#fff}
.erd .lb{font-size:11px; fill:#5d6b78; paint-order:stroke; stroke:#fcfdfd; stroke-width:4px}
.erd a{cursor:pointer}
.erd.focus .edge,.erd.focus .ent{opacity:.22}
.erd.focus .edge.hit,.erd.focus .ent.hit{opacity:1}
.erd .edge.hit .ln,.erd .edge.hit .mk{stroke:var(--accent); stroke-width:1.8}
.note{margin:6px 0 0; color:var(--muted); font-size:12px}
.index{display:flex; flex-wrap:wrap; gap:6px 14px; margin:10px 0 0; font-size:12px}
.index .area{color:var(--muted); font-weight:600}
.index .area::after{content:":"}
.index a{margin-right:8px}
.index a{color:var(--ink); text-decoration:none; border-bottom:1px solid var(--line)}
.browse{display:grid; grid-template-columns:300px minmax(0,1fr); gap:22px; margin-top:22px; align-items:start}
.picker{position:sticky; top:12px; border:1px solid var(--line); border-radius:8px; background:var(--paper)}
.picker .tools{margin:0; padding:10px; border-bottom:1px solid var(--line); flex-direction:column}
.picker .tools input,.picker .tools select{flex:none; width:100%; min-width:0}
.picker .shown{padding:6px 12px; color:var(--muted); font-size:12px; border-bottom:1px solid var(--line)}
.picks{max-height:62vh; overflow:auto; margin:0; padding:4px 0; list-style:none}
.pick{display:block; padding:7px 12px; border-left:3px solid transparent; color:var(--ink); text-decoration:none; cursor:pointer}
.pick:hover{background:#f7fafa}
.pick.on{background:#eef5f4; border-left-color:var(--accent)}
.pick b{display:block; font-size:13px; line-height:18px}
.pick .pmeta{display:flex; gap:8px; color:var(--muted); font-size:11px; line-height:16px}
.pick .hitline{display:none; color:var(--accent); font-size:11px; line-height:16px}
.pick.sub-hit .hitline{display:block}
.picks .group{padding:8px 12px 2px; color:var(--muted); font-size:11px; font-weight:700; letter-spacing:.04em}
.picks .nothing{display:none; padding:10px 12px; color:var(--muted); font-size:12px}
.js .detail .card{display:none; margin-top:0}
.js .detail .card.on{display:block}
tr.hit td{background:#fff8e1}
@media (max-width:900px){.browse{grid-template-columns:1fr} .picker{position:static} .picks{max-height:240px}}
.card{margin:22px 0 0; padding:16px 18px 18px; border:1px solid var(--line); border-radius:8px; scroll-margin-top:12px}
.card:target{border-color:var(--accent); box-shadow:0 0 0 2px #d9ece8}
.card h3{display:flex; flex-wrap:wrap; align-items:center; gap:10px; margin:0 0 6px; font-size:16px}
.card h3 .cc{padding:2px 9px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 12px/18px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
.card h3 .right{margin-left:auto; display:flex; gap:6px; font-weight:400}
.card .def{margin:0 0 12px; color:var(--ink)}
.card h3 .mono{font-size:15px; font-weight:700}
.card h4{margin:16px 0 6px; font-size:13px; color:var(--muted)}
.card table td.n{text-align:center; color:var(--muted); width:36px}
.card table td.k{text-align:center; white-space:nowrap; font:700 11px/20px ui-monospace,"SF Mono",Menlo,Consolas,monospace; color:var(--accent)}
.card table td.mono,.mono{font:12px/20px ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
.card table td.name{font-weight:600}
.card table .sub{display:block; color:var(--muted); font-size:12px; line-height:18px; font-weight:400}
.dep{margin:0; padding-left:18px}
.dep .arrow{color:var(--muted); padding:0 6px}
pre.ddl{margin:6px 0 0; padding:12px 14px; border:1px solid var(--line); border-radius:6px; background:#f8fafa; overflow:auto; font:12px/1.55 ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace}
button.copy{height:26px; padding:0 10px; border:1px solid var(--line); border-radius:6px; background:var(--paper); color:var(--ink); font:inherit; font-size:12px; cursor:pointer}
button.copy.done{color:var(--accent); border-color:#b9d8d2}
.warn{color:#8a5a00}
.proposed{margin:16px 0 4px; padding:12px 14px 14px; border:1px solid #ead9b0; border-radius:8px; background:#fffbf0}
.proposed h2{font-size:14px}
.proposed .note{margin:2px 0 8px}
@media print{
  .tabs,.tools,button.copy{display:none}
  .js .tab{display:block}
  .tab{break-before:page}
  .card{break-inside:avoid}
  .diagram{overflow:visible; border:0; padding:0}
  .diagram-bar{display:none}
  .browse{display:block}
  .picker{display:none}
  .js .detail .card{display:block; margin-top:22px}
}
@page{size:A4 landscape; margin:12mm}
.swim{font-family:inherit}
.browse{display:block}
.picker{position:static; margin-bottom:18px}
.picker .tools{flex-direction:row}
.picker .tools input{flex:1 1 260px; width:auto}
.picker .tools select{flex:0 0 220px; width:auto}
.picks{display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); max-height:176px; padding:4px 6px 8px}
.picks .group,.picks .nothing{grid-column:1 / -1}
.pick{border-left:0; border:1px solid transparent; border-radius:6px}
.pick.on{border-color:var(--accent)}
.pick .pmeta{align-items:center; flex-wrap:wrap}
.pick .chg{font-size:11px; line-height:16px; padding:0 6px}
td code{white-space:nowrap}
table.steps th:nth-child(3),table.steps td:nth-child(3){min-width:280px}
table.steps th:nth-child(6),table.steps td:nth-child(6){min-width:220px}
.card dl.facts{display:grid; grid-template-columns:max-content 1fr; gap:4px 16px; margin:0 0 4px; font-size:13px}
.card dl.facts dt{color:var(--muted); font-size:12px; font-weight:600}
.card dl.facts dd{margin:0}
.ask-line b{display:inline-block; margin-right:4px; padding:0 6px; border-radius:999px; background:#f0a92b; color:#fff; font-size:11px; line-height:16px}
.ask-line{display:block; color:#6b4b00; font-size:12px; line-height:18px}
.who-waits{color:var(--muted)}
.asking h4.party{margin:12px 0 4px; font-size:13px}
.asking h4.party .count{margin-left:6px; color:var(--muted); font-weight:400}
.chg.ask-n{display:inline-block; padding:0 7px; border-radius:999px; color:#fff; background:#f0a92b; font-size:11px; line-height:16px}
.status-approved,.status-decided,.status-ok{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-proposed,.status-open,.status-concern,.status-unverified{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.status-rejected,.status-superseded,.status-not_needed{color:var(--muted)}
.plain{margin:0 0 12px; padding:10px 14px; border-left:3px solid var(--accent); background:#f4f9f8; border-radius:0 6px 6px 0}
.plain b{display:block; font-size:11px; color:var(--accent); letter-spacing:.04em}
table.opts td.pick-yes{background:#eef7f5}
table.opts ul{margin:0; padding-left:16px}
table.cost td.num,table.cost th.num{text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums}
table.cost tr.sum td{background:var(--group); font-weight:700}
table.cost tr.total td{background:var(--head); font-weight:700; font-size:14px}
table.cost tr.total.local td{background:#eef7f5; color:var(--accent)}
table.cost td.unk{color:#8a5a00}
tr:target td{background:#eef5f4}
table td.name{font-weight:600}
table.wide td.w{min-width:240px}
.except{margin-top:6px; padding:4px 0 0 10px; border-left:3px solid #ead9b0; font-size:13px}
.except b{margin-right:8px}
.env{margin-top:26px} .env h3{margin:0 0 2px; font-size:15px}
.envs{display:none; align-items:center; gap:6px; margin:26px 0 -8px}
.js .envs{display:flex}
.envs span{color:var(--muted); font-size:12px; font-weight:600; margin-right:4px}
.envs button{padding:5px 14px; border:1px solid var(--line); border-radius:999px; background:var(--paper); color:var(--muted); font:inherit; font-size:13px; cursor:pointer}
.envs button.on{color:#fff; background:var(--accent); border-color:var(--accent); font-weight:600}
.js .envs~.env{display:none} .js .envs~.env.on{display:block}
table.compare tr.differs td{background:#fffbf0}
table.compare td.absent{color:var(--muted); background:var(--group) !important}
a.plainlink{color:inherit; text-decoration:none}
table.cost.short{width:auto; min-width:520px}
@media print{.envs{display:none !important} .js .envs~.env{display:block}}
.credit{margin:6px 0 0; color:var(--muted); font-size:11px}
.sec-h{margin:26px 0 6px; font-size:15px; font-weight:700}
.kindpill{display:inline-block; padding:0 8px; border-radius:999px; font-size:11px; line-height:18px; font-weight:700; color:#fff}
.kind-proposal{background:#0b6b5d} .kind-question{background:#f0a92b}
.status-waiting{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.status-approved,.status-answered{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-rejected,.status-withdrawn{color:var(--muted)}
.party{margin:26px 0 6px; font-size:15px; font-weight:700}
.party .count{margin-left:8px; padding:0 8px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--muted); font-size:12px; font-weight:600}
.outcome{margin:0 0 12px; padding:10px 14px; border-left:3px solid var(--accent); background:#f4f9f8; border-radius:0 6px 6px 0}
.outcome b{display:block; font-size:11px; color:var(--accent); letter-spacing:.04em}
.ask{margin:0 0 12px; padding:10px 14px; border-left:3px solid #f0a92b; background:#fffbf0; border-radius:0 6px 6px 0; font-size:15px}
.ask b{display:block; font-size:11px; color:#8a5a00; letter-spacing:.04em}
.tab table.wait{width:100%} table.wait td.q{min-width:360px}
table.wait .follow{display:block; margin-top:2px; color:#8a5a00; font-size:12px; line-height:18px}
.mock{border:1px solid var(--line); border-radius:10px; overflow:hidden; margin:8px 0 14px; background:#fff}
.mock-bar{display:flex; gap:10px; align-items:center; padding:6px 12px; background:var(--head); border-bottom:1px solid var(--line); font-size:12px; color:var(--muted)}
.mock-bar b{color:var(--ink)}
.mock-stage{overflow:auto; background:#eef1f4}
.mock-stage>.ui{margin:0 auto}
.mock-stage img{display:block; max-width:100%; margin:0 auto; border:0}
.mock-stage iframe{display:block; width:100%; height:520px; border:0; background:#fff}
.screen{margin:0 0 34px; padding-top:6px}
.screen>h3{display:flex; flex-wrap:wrap; gap:8px 12px; align-items:baseline; margin:18px 0 6px; font-size:17px}
.screen>h3 .cc{font-family:ui-monospace,Menlo,Consolas,monospace; font-size:12px; color:var(--muted)}
.doc-title{margin:6px 0 14px; font-size:24px} .doc-title .cc{font-family:ui-monospace,Menlo,Consolas,monospace; font-size:14px; color:var(--muted); font-weight:400}
h2.sec{margin:30px 0 10px; padding-bottom:6px; border-bottom:2px solid var(--ink); font-size:16px}
table.docinfo{width:100%; border-collapse:collapse; margin:0 0 6px}
table.docinfo th{width:150px; padding:7px 10px; border:1px solid var(--line); background:var(--head); text-align:left; font-size:12px; vertical-align:top}
table.docinfo td{padding:7px 10px; border:1px solid var(--line)}
.mk{display:inline-flex; align-items:center; justify-content:center; min-width:20px; height:20px; padding:0 5px; border-radius:10px; background:#d6336c; color:#fff; font-size:11px; font-weight:700}
.mk.act{background:#1c7ed6}
.flow text{font-family:inherit}
.flow .box{fill:#fff; stroke:#3b4a57; stroke-width:1.4}
.flow .box.draft{stroke-dasharray:5 4}
.flow .name{font-size:13px; font-weight:700; fill:#18222d}
.flow .code{font-size:11px; fill:#5d6b78}
.flow .edge{fill:none; stroke:#5d6b78; stroke-width:1.3}
.flow .elabel{font-size:11px; fill:#0b6b5d; paint-order:stroke; stroke:#fff; stroke-width:4px}
.statechips{display:flex; flex-wrap:wrap; gap:6px; margin:6px 0}
.statechips button{height:26px; padding:0 10px; border:1px solid var(--line); border-radius:999px; background:var(--paper); font:inherit; font-size:12px; cursor:pointer}
.statechips button.on{background:var(--accent); border-color:var(--accent); color:#fff}
.js .mock[hidden]{display:none}
"""

JS = r"""
(function(){
  document.documentElement.classList.add('js');
  var tabs=[].slice.call(document.querySelectorAll('.tabs button'));
  function show(name){
    tabs.forEach(function(b){b.classList.toggle('on',b.dataset.tab===name);});
    [].forEach.call(document.querySelectorAll('.tab'),function(t){t.classList.toggle('on',t.id==='tab-'+name);});
  }
  tabs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.tab);history.replaceState(null,'','#tab-'+b.dataset.tab);});});
  function route(){
    var id=location.hash.slice(1); if(!id){show(tabs.length?tabs[0].dataset.tab:'');return;}
    var el=document.getElementById(id); if(!el){show(tabs.length?tabs[0].dataset.tab:'');return;}
    var tab=el.classList.contains('tab')?el:el.closest('.tab');
    var card=el.classList.contains('card')?el:el.closest('.card');
    if(tab){show(tab.id.slice(4)); if(card){pick(card);} if(el!==tab){el.scrollIntoView({block:'center'});}}
  }
  function pick(card){
    var tab=card.closest('.tab');
    [].forEach.call(tab.querySelectorAll('.detail .card'),function(c){c.classList.toggle('on',c===card);});
    [].forEach.call(tab.querySelectorAll('.pick'),function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+card.id);});
    var chosen=tab.querySelector('.pick.on');      // keep the chosen entry in sight inside its list
    var list=chosen&&(chosen.closest('.picks')||chosen.parentNode);
    if(list){var r=chosen.getBoundingClientRect(), l=list.getBoundingClientRect();
      if(r.height&&(r.top<l.top||r.bottom>l.bottom)){list.scrollTop+=r.top-l.top-8;}}
  }
  [].forEach.call(document.querySelectorAll('.browse'),function(box){
    var first=box.querySelector('.detail .card'); if(first){pick(first);}
    var input=box.querySelector('input.filter'), area=box.querySelector('select.area'), shown=box.querySelector('.shown b');
    function apply(){
      var words=input.value.toLowerCase().split(/\s+/).filter(Boolean), code=area?area.value:'', count=0, firstHit=null;
      [].forEach.call(box.querySelectorAll('.pick'),function(a){
        var own=a.dataset.own||'', all=a.dataset.search||'';
        var ok=(!code||a.dataset.area===code)&&words.every(function(w){return all.indexOf(w)>=0;});
        a.parentNode.style.display=ok?'':'none';
        var inside=ok&&words.length&&!words.every(function(w){return own.indexOf(w)>=0;});
        a.classList.toggle('sub-hit',!!inside);
        if(inside){
          var names=(a.dataset.parts||'').split('|').filter(function(part){return words.some(function(w){return part.toLowerCase().indexOf(w)>=0;});});
          a.querySelector('.hitline').textContent=names.slice(0,4).join(', ');
        }
        if(ok){count++; if(!firstHit){firstHit=a;}}
      });
      [].forEach.call(box.querySelectorAll('.picks .group'),function(g){
        var any=false, n=g.nextElementSibling;
        while(n&&!n.classList.contains('group')&&!n.classList.contains('nothing')){if(n.style.display!=='none'){any=true;} n=n.nextElementSibling;}
        g.style.display=any?'':'none';
      });
      box.querySelector('.nothing').style.display=count?'none':'block';
      if(shown){shown.textContent=count;}
      [].forEach.call(box.querySelectorAll('.detail tr[data-part]'),function(row){
        row.classList.toggle('hit',words.length>0&&words.some(function(w){return row.dataset.part.indexOf(w)>=0;}));
      });
      var current=box.querySelector('.pick.on');
      if(firstHit&&(!current||current.parentNode.style.display==='none')){pick(document.getElementById(firstHit.getAttribute('href').slice(1)));}
    }
    input.addEventListener('input',apply); if(area){area.addEventListener('change',apply);}
    [].forEach.call(box.querySelectorAll('.pick'),function(a){
      a.addEventListener('click',function(event){
        event.preventDefault(); pick(document.getElementById(a.getAttribute('href').slice(1)));
        history.replaceState(null,'',a.getAttribute('href'));
      });
    });
  });
  [].forEach.call(document.querySelectorAll('.statechips'),function(chips){
    var buttons=[].slice.call(chips.querySelectorAll('button'));
    buttons.forEach(function(button){button.addEventListener('click',function(){
      buttons.forEach(function(other){other.classList.toggle('on',other===button);
        var mock=document.getElementById(other.dataset.mock); if(mock){mock.hidden=other!==button;}});
    });});
  });
  window.addEventListener('hashchange',route); route();
  [].forEach.call(document.querySelectorAll('button.copy'),function(button){
    button.addEventListener('click',function(){
      var source=document.getElementById(button.dataset.copy); if(!source||!navigator.clipboard){return;}
      navigator.clipboard.writeText(source.textContent).then(function(){
        var old=button.textContent; button.textContent=button.dataset.done; button.classList.add('done');
        setTimeout(function(){button.textContent=old; button.classList.remove('done');},1200);
      });
    });
  });
})();
"""


CSS += """
.apicall{margin:0 0 14px; padding:14px 16px; border:1px solid var(--line); border-radius:8px; background:#fff}
.apicall-h{margin:0 0 10px; font-size:14px}
.apicall-h code{margin-left:6px}
.apicall-w{margin:8px 0}
.apicall .table-wrap{margin:6px 0}
.arrowtxt{margin:0 6px; color:var(--muted)}
.sub-inline{margin-left:6px; color:var(--muted); font-size:12px}
"""

CSS += """
.screen .lead{margin:0 0 4px; font-size:15px; line-height:1.75}
.screen .toc{position:sticky; top:0; z-index:5; display:flex; flex-wrap:wrap; gap:6px; margin:18px 0 0; padding:10px 0; background:var(--paper); border-bottom:1px solid var(--line)}
.screen .toc a{padding:3px 12px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--ink); text-decoration:none; font-size:12.5px; line-height:20px; white-space:nowrap}
.screen .toc a b{margin-right:5px; color:var(--muted)}
.screen .history{margin:22px 0 0}
.screen .history summary{font-size:15px}
.screen h2.sec{margin:48px 0 16px; padding-bottom:10px; border-bottom:2px solid #1f2933; font-size:18px; scroll-margin-top:60px}
.screen .history + h2.sec{margin-top:30px}
.screen h2.sec .num{display:inline-block; width:22px; height:22px; margin-right:8px; border-radius:50%; background:#1f2933; color:#fff; font-size:12px; line-height:22px; text-align:center; vertical-align:2px}
.screen .table-wrap{margin:6px 0; border:1px solid var(--line); border-radius:10px}
.screen .table-wrap table{border:0; font-size:13px; line-height:1.6}
.screen .table-wrap th,.screen .table-wrap td{border:0; border-bottom:1px solid #e8ecef; padding:9px 12px; height:auto; vertical-align:top}
.screen .table-wrap thead th{background:#f3f6f8; border-bottom:1px solid var(--line); text-align:left; font-size:12.5px; color:#52606d}
.screen .table-wrap tbody tr:last-child > td,.screen .table-wrap tbody tr:last-child > th{border-bottom:0}
.screen .table-wrap td.center,.screen .table-wrap th.center{text-align:center}
.screen .table-wrap.basics th{width:200px; padding:11px 16px; background:#f3f6f8; border-right:1px solid var(--line); border-bottom:1px solid var(--line); color:#3e4c59; font-size:13px; text-align:left}
.screen .table-wrap.basics td{padding:11px 16px; border-bottom:1px solid var(--line); line-height:1.7}
.screen .table-wrap.basics tr:last-child > th,.screen .table-wrap.basics tr:last-child > td{border-bottom:0}
.screen .table-wrap td.group{background:#f8fafb; font-size:12.5px}
.screen ul.bare{margin:0; padding-left:18px} .screen ul.bare li{margin:3px 0}
.screen .sw{display:inline-block; padding:1px 10px; border-radius:999px; border:1px solid var(--line); font-size:12px; line-height:20px; white-space:nowrap}
.screen .sw-shown{background:#eef7f5; border-color:#b9d9d1}
.screen .sw-hidden{background:#f3f6f8; color:#7b8794}
.screen .sw-disabled{background:#fff3d6; border-color:#e6c27a}
.screen .sw-placeholder{background:#eef4fb; border-color:#b5cdea}
.screen .sw-readonly{background:#f6f1fb; border-color:#cdbbe6}
.screen table.shows thead th .sub{font-weight:400}
.screen .codes{margin:6px 0 0; padding:0; list-style:none; font-size:12.5px}
.screen .codes li{display:flex; flex-wrap:wrap; gap:6px; align-items:baseline; margin:2px 0}
.screen .codes .arrowtxt{margin:0}
.screen .msgline{display:block; margin-top:6px; font-size:12.5px}
.screen .apicall{margin:0 0 34px; padding:0; border:0; background:none; scroll-margin-top:60px}
.screen h3.apicall-h{margin:22px 0 10px; padding:10px 14px; border-left:4px solid #5b8dc9; border-radius:0 8px 8px 0; background:#f3f6f8; font-size:14px; font-weight:400; line-height:1.7}
.screen .pill.must{margin-left:4px; background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f; font-size:11px}
.screen .sub b{font-weight:600; color:#52606d; margin-right:4px}
.screen ol{margin:4px 0; padding-left:20px}
.screen a.ref{font:inherit; font-weight:600}
.screen .apicall-w{margin:10px 0; line-height:1.7}
@media (max-width:720px){
  .screen .table-wrap.basics th{width:116px; padding:10px 12px}
  .screen .table-wrap.basics td{padding:10px 12px}
  .screen h2.sec{margin-top:36px; font-size:17px}
  .screen .toc{gap:4px}
}
@media print{.screen .toc{position:static}}
"""

SHOWN = ("shown", "hidden", "disabled", "readonly", "placeholder")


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
td.brk, td.brk code{overflow-wrap:anywhere; white-space:normal}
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


NAMES: dict[str, str] = {}      # id of a screen, an API, a requirement or a register item -> its name; filled by load()
WIDE = [False]                  # Korean and Japanese put no space before the bracket
IDENT = re.compile(r"(?<![A-Za-z0-9_/(#\"'-])((?:SCR|REQ|BP)-[A-Z0-9]{2,4}-\d{3,}|API(?:-[A-Z0-9]+)*-\d{2,}|DEC-\d{3,})(?![A-Za-z0-9_/\"'-]|\.[A-Za-z0-9])")


def ref(ident) -> str:
    """An id of another document as people read it: its name with the id in brackets. A reader should not have to look an id up."""
    name = NAMES.get(str(ident))
    return f'{name}{"" if WIDE[0] else " "}({ident})' if name else str(ident)


def named(text: str) -> str:
    """Free text with every id it mentions followed by nothing the reader must look up: 'Order list (SCR-ORD-010)'."""
    def swap(match):
        name = NAMES.get(match.group(1))
        rest = match.string[match.end():]
        if not name or rest.lstrip().startswith(name):
            return match.group(0)
        return ref(match.group(1))
    return IDENT.sub(swap, text)


def inline(text) -> str:
    out = []
    for index, part in enumerate(str(text if text is not None else "").split("`")):
        out.append(f"<code>{html.escape(part)}</code>" if index % 2 else html.escape(named(part)))
    return "".join(out)


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


def read_json(path: Path, default=None):
    _SOURCE_READ.append(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except ValueError as error:
        fail([f"{path}: not valid JSON ({error})"])


def find_root(root: Path, base: str) -> Path | None:
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3]), root.parent / Path(base).name):
        if (candidate / "source").is_dir():
            return candidate
    return None


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "screens": [], "problems": [], "requirements": {}, "register": {},
            "frames": {}, "components": set(), "css": ""}
    for path in sorted(source.glob("*/SCR-*.json")):
        screen = read_json(path)
        if isinstance(screen, dict):
            screen["_path"] = path
            data["screens"].append(screen)
        else:
            data["problems"].append(f"{path}: must hold an object")
    base = find_root(root, str(project.get("requirements_root") or "docs/requirements"))
    for path in sorted((base / "source").rglob("REQ-*.json")) if base else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            data["requirements"][item["id"]] = item
    base = find_root(root, str(project.get("decisions_root") or "docs/decisions"))
    for path in sorted((base / "source").rglob("DEC-*.json")) if base else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            data["register"][item["id"]] = item
    data["db"] = {}      # the database design, when there is one: entity -> names of its attributes and columns
    data["db_sets"] = {}  # entity.attribute -> the code set the database design gives it
    db_root = find_root(root, str(project.get("database_root") or "docs/design/database"))
    for path in sorted((db_root / "source").glob("*/*.json")) if db_root else []:
        entity = read_json(path)
        if isinstance(entity, dict) and entity.get("key") and isinstance(entity.get("attributes"), list):
            names = {str(attribute.get("key")) for attribute in entity["attributes"] if isinstance(attribute, dict)}
            names |= {str(column.get("name")) for column in (entity.get("physical") or {}).get("columns") or [] if isinstance(column, dict)}
            data["db"][str(entity["key"])] = names
            data["db_sets"].update({f'{entity["key"]}.{attribute.get("key")}': str(attribute["code_set"])
                                    for attribute in entity["attributes"] if isinstance(attribute, dict) and attribute.get("code_set")})
    base = find_root(root, str(project.get("api_root") or "docs/design/api"))
    data["api_root"], data["apis"], data["api_common"] = base, {}, {}
    if base:
        common = read_json(base / "source" / "common.json", {}) or {}
        data["api_common"] = common if isinstance(common, dict) else {}
        for path in sorted((base / "source" / "apis").glob("*.json")) if (base / "source" / "apis").is_dir() else []:
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["apis"][str(item["id"])] = item
    attach_codes(data)
    base = find_root(root, str(project.get("ui_root") or "docs/design/ui"))
    data["ui"] = base
    if base:
        for frame in read_json(base / "source" / "frames.json", []) or []:
            if isinstance(frame, dict) and frame.get("key"):
                data["frames"][frame["key"]] = frame
        parts, wrong = kit.read(base / "source")
        KIT.clear()
        KIT.update(parts)
        OWN_KINDS.clear()
        OWN_KINDS.update(kit.own_components(base / "source"))
        data["problems"] += [f"the common UI design: {text}. Correct it there and render the common UI design again" for text in wrong]
        data["components"] = {entry.get("kind") for entry in read_json(base / "source" / "components.json", []) or []
                              if isinstance(entry, dict)}
        try:
            # Inside a style element: nothing in the file can close the element.
            data["css"] = (base / "ui.css").read_text(encoding="utf-8").replace("</", "<\\/")
        except OSError:
            data["css"] = ""
    NAMES.clear()
    NAMES.update({str(screen.get("id")): str(screen.get("name") or "") for screen in data["screens"]})
    NAMES.update({str(key): str(value.get("title") or "") for key, value in data["requirements"].items() if isinstance(value, dict)})
    NAMES.update({str(key): str(value.get("title") or "") for key, value in data["register"].items() if isinstance(value, dict)})
    NAMES.update({str(key): str(value.get("title") or "") for key, value in data["apis"].items() if isinstance(value, dict)})
    WIDE[0] = str(project.get("lang")) in ("ko", "ja")
    return data


def api_facts(data: dict, ident) -> dict | None:
    """What a screen needs to know of an API of the API design: its endpoint, what it takes, and every answer it can give."""
    api = data["apis"].get(str(ident))
    if api is None:
        return None
    part = lambda value: value if isinstance(value, dict) else {}
    rows = lambda value: [entry for entry in value or [] if isinstance(entry, dict)] if isinstance(value, list) else []
    common = part(data["api_common"])
    shared = {str(entry.get("code")): entry for entry in rows(part(common.get("errors")).get("codes"))}
    request, responses = part(api.get("request")), part(api.get("responses"))
    errors = {str(entry.get("code")): {**shared.get(str(entry.get("code")), {}), **entry} for entry in rows(responses.get("errors")) if entry.get("code")}
    for step in rows(api.get("flow")):
        for way in rows(step.get("exits")):
            code = str(way.get("error") or "")
            if code in shared and code not in errors:
                errors[code] = shared[code]
    taken = rows(request.get("path")) + rows(request.get("query")) + rows(part(request.get("body")).get("items"))
    return {"id": str(api["id"]), "title": str(api.get("title") or ""), "method": str(api.get("method") or ""),
            "path": str(part(common.get("base")).get("path") or "").rstrip("/") + str(api.get("path") or ""),
            "success": {str(entry.get("status")): str(entry.get("when") or "") for entry in rows(responses.get("success"))},
            "errors": errors, "takes": {str(item.get("name")) for item in taken if item.get("name")},
            "required": {str(item.get("name")) for item in taken if item.get("required")},
            "gives": {str(item.get("name")) for item in rows(part(responses.get("body")).get("items")) if item.get("name")},
            "enums": {str(item.get("name")): [str(value) for value in item["enum"]] for item in rows(part(responses.get("body")).get("items")) if isinstance(item.get("enum"), list)},
            "rules": {str(item.get("name")): str(item["rule"]) for item in taken if item.get("rule")},
            "max_seconds": part(api.get("response_time")).get("max_seconds")}


def changes_of(entry: dict) -> list[str]:
    """What one history entry changed: 'changes' (a list), or the older single 'summary'."""
    given = entry.get("changes") if entry.get("changes") else entry.get("summary")
    return [str(text) for text in (given if isinstance(given, list) else [given]) if text]


def after_of(data: dict, result: dict) -> tuple:
    """What the screen is like after an answer: ('to', screen id), ('after', text), ('common', text of a common message) or ('', '')."""
    if result.get("to"):
        return "to", str(result["to"])
    if result.get("after"):
        return "after", result["after"]
    common = {entry.get("key"): entry for entry in data["project"].get("messages") or [] if isinstance(entry, dict)}
    then = (common.get(result.get("message")) or {}).get("then")
    return ("common", str(then)) if then else ("", "")


def wait_of(data: dict, call: dict):
    value = call.get("wait_seconds", data["project"].get("wait_seconds"))
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def calls_of(screen: dict) -> list[tuple[str, str, dict]]:
    """The API calls of a screen: (where it is written, what starts it, the call)."""
    found = [(f"loads[{number}]", "", entry) for number, entry in enumerate(screen.get("loads") or [], 1) if isinstance(entry, dict)]
    for action in screen.get("actions") or []:
        if isinstance(action, dict) and isinstance(action.get("api"), dict):
            found.append((f"action {action.get('key')}", str(action.get("key")), action["api"]))
    return found


def moves_of(data: dict) -> list[tuple[str, str, str]]:
    """Every way from one screen to another: (from, to, what leads there). An action's own target, its other outcomes, and
    where an answer of an API sends the user."""
    known = {str(screen.get("id")) for screen in data["screens"]}
    found = []
    for screen in data["screens"]:
        labels_of = {str(action.get("key")): str(action.get("label") or action.get("key")) for action in screen.get("actions") or [] if isinstance(action, dict)}
        for action in screen.get("actions") or []:
            if not isinstance(action, dict):
                continue
            found.append((screen["id"], action.get("to"), str(action.get("label"))))
            found += [(screen["id"], branch.get("to"), f'{action.get("label")}: {branch.get("when", "")}') for branch in action.get("otherwise") or [] if isinstance(branch, dict)]
        for _, key, call in calls_of(screen):
            for result in call.get("results") or []:
                if isinstance(result, dict) and result.get("to"):
                    found.append((screen["id"], result["to"], f'{labels_of.get(key, key)}: {result.get("on")}' if key else f'{call.get("id")}: {result.get("on")}'))
    seen, out = set(), []
    for source, target, label in found:
        if target in known and target != source and (source, target, label) not in seen:
            seen.add((source, target, label))
            out.append((source, str(target), label))
    return out


def source_checks(data: dict) -> list[str]:
    """An item that names its data as entity.attribute is compared with the database design, when the project has one."""
    found, absent = [], {}
    for screen in data["screens"] if data.get("db") else []:
        for item in screen.get("items") or []:
            source = item.get("source") if isinstance(item, dict) else None
            match = re.fullmatch(r"([a-z][a-z0-9_]*)\.([a-z][a-z0-9_]*)", source) if isinstance(source, str) else None
            if not match:
                continue
            entity, name = match.groups()
            if entity not in data["db"]:
                absent.setdefault(entity, []).append(f"{screen.get('id')} {item.get('key')}")
            elif name not in data["db"][entity]:
                found.append(f"{screen.get('id')} item {item.get('key')}: 'source' {source}: entity '{entity}' of the database design has no attribute or column '{name}'")
    found += [f"the database design has no entity '{entity}', which 'source' names on {len(places)} item(s): {', '.join(places[:4])}"
              + (" ..." if len(places) > 4 else "") for entity, places in sorted(absent.items())]
    return found


def code_sets(root, project) -> dict | None:
    """The code sets of the project by key, from its code definitions (docs/design/codes). None when the project has none.

    A closed list of values is written once, there. A design points to a set with 'code_set' and reads the values from it,
    so the same list cannot be written differently in two documents.
    """
    base = str((project or {}).get("codes_root") or "docs/design/codes")
    here = Path(root).resolve()
    for place in [Path(base), *(up / base for up in [here, *here.parents][:6]), here.parent / Path(base).name]:
        folder = place / "source" / "sets"
        if folder.is_dir():
            found = {}
            for path in sorted(folder.glob("*.json")):
                try:
                    item = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if isinstance(item, dict) and item.get("key"):
                    found[str(item["key"])] = item
            return found
    return None


def code_values(found: dict, retired: bool) -> list[dict]:
    """The values of a set. Retired values are no longer given to new data but stay in data that has them,
    so what stores or shows a value takes them and what lets a person choose one does not."""
    return [value for value in found.get("values") or [] if isinstance(value, dict) and value.get("code") not in (None, "")
            and (retired or value.get("status", "in_use") == "in_use")]


def code_set_of(sets, key, where: str, problems: list) -> dict | None:
    if sets is None:
        problems.append(f"{where}: points to the code set '{key}', and the project has no code definitions (docs/design/codes). "
                        "Write the set with the write-code-definitions-html skill first")
    elif str(key) not in sets:
        problems.append(f"{where}: the code set '{key}' is not in the code definitions ({', '.join(sorted(sets)) or 'no set yet'})")
    else:
        return sets[str(key)]
    return None


def set_name(found: dict) -> str:
    return f'{found.get("name")}{"" if WIDE[0] else " "}({found.get("key")})'


def attach_codes(data: dict) -> None:
    """Fill what an item shows or offers from the code set it points to, and the codes of the API fields the screens read."""
    sets = data["codes"] = code_sets(data["root"], data["project"])
    for api in data["apis"].values():      # the API design is read as it is written: its fields point to code sets too
        responses = api.get("responses") if isinstance(api.get("responses"), dict) else {}
        body = responses.get("body") if isinstance(responses.get("body"), dict) else {}
        for field in body.get("items") or []:
            if isinstance(field, dict) and field.get("code_set") and not isinstance(field.get("enum"), list) and sets and str(field["code_set"]) in sets:
                field["enum"] = [value["code"] for value in code_values(sets[str(field["code_set"])], True)]
    for screen in data["screens"]:
        for item in screen.get("items") or []:
            if not isinstance(item, dict) or item.get("code_set") is None:
                continue
            where = f"{screen.get('id')} item {item.get('key')}"
            found = code_set_of(sets, item["code_set"], where, data["problems"])
            if not found:
                continue
            item["_set"] = found
            chosen = item.get("kind") in ("select", "radio", "checkbox")
            values = code_values(found, not chosen)
            codes = [value["code"] for value in values]
            given = {str(entry.get("code")): entry for entry in item.get("values") or [] if isinstance(entry, dict)}
            for code, entry in given.items():
                if code not in codes:
                    data["problems"].append(f"{where}: 'values' names the code {code}, which the set '{found['key']}' does not have")
                if entry.get("label"):
                    data["problems"].append(f"{where}: the word shown for {code} is the 'name' in the code definitions; remove 'label' here and change the name there if it is wrong")
            if chosen:
                names = [str(value.get("name")) for value in values]
                doubled = [str(option) for option in item.get("options") or [] if str(option) in names]
                if doubled:
                    data["problems"].append(f"{where}: 'options' repeats values of the set '{found['key']}' ({', '.join(doubled)}); list there only choices that are not values of the set, such as All")
                item["options"] = [option for option in item.get("options") or [] if str(option) not in names] + names
                item.pop("values", None)
            else:
                item["values"] = [dict({"code": value["code"], "label": value.get("name", "")},
                                       **({"tone": given[value["code"]]["tone"]} if given.get(value["code"], {}).get("tone") else {})) for value in values]


def api_checks(data: dict) -> tuple[list[str], list[str]]:
    """Whether each call names an API that exists, sends what it takes, and says what the screen does for every answer."""
    errors, warnings = [], []
    shared_messages = {entry.get("key") for entry in data["project"].get("messages") or [] if isinstance(entry, dict)}
    for screen in data["screens"]:
        where = str(screen.get("id"))
        strict = screen.get("status") == "confirmed"
        messages = {entry.get("key") for entry in screen.get("messages") or [] if isinstance(entry, dict)} | shared_messages
        called = set()
        for place, _, call in calls_of(screen):
            ident = str(call.get("id") or "")
            if not ident:
                errors.append(f"{where} {place}: an API call needs 'id', the id of the API in the API design")
                continue
            called.add(ident)
            for number, result in enumerate([entry for entry in call.get("results") or [] if isinstance(entry, dict)], 1):
                kind, value = after_of(data, result)
                if not result.get("on") or not (result.get("does") or kind in ("to", "common")):
                    errors.append(f"{where} {place} results[{number}]: 'on' (the answer) is required, and 'does' (what the screen does) unless the result has 'to' or shows a common message that says what happens")
                if kind == "to" and value not in {str(other.get("id")) for other in data["screens"]}:
                    errors.append(f"{where} {place} results[{number}]: 'to' names {value}, which is not a screen")
                if not kind:
                    (errors if strict else warnings).append(f"{where} {place} results[{number}] ({result.get('on')}): does not say what the screen is like afterwards: 'to' (the screen it goes to) or 'after' (which buttons and inputs can be used again, what stays shown)")
                if result.get("message") and result["message"] not in messages:
                    errors.append(f"{where} {place} results[{number}]: message '{result['message']}' is not defined")
            if wait_of(data, call) is None:
                (errors if strict else warnings).append(f"{where} {place}: how long the screen waits for the answer is not given ('wait_seconds' here, or once in project.json)")
            if data["api_root"] is None:
                continue
            facts = api_facts(data, ident)
            if facts is None:
                errors.append(f"{where} {place}: {ident} is not in the API design")
                continue
            for entry in [entry for entry in call.get("sends") or [] if isinstance(entry, dict)]:
                if str(entry.get("to")) not in facts["takes"]:
                    errors.append(f"{where} {place}: sends '{entry.get('to')}', which {ident} does not take")
            sent = {str(entry.get("to")) for entry in call.get("sends") or [] if isinstance(entry, dict)}
            given = [str(result.get("on")) for result in call.get("results") or [] if isinstance(result, dict)]
            known = set(facts["success"]) | set(facts["errors"]) | {"no_response", "other"}
            for name in given:
                if name not in known:
                    errors.append(f"{where} {place}: result '{name}' is not an answer of {ident} (its answers: {', '.join(sorted(set(facts['success']) | set(facts['errors'])))}; also no_response, other)")
            limit, longest = wait_of(data, call), facts.get("max_seconds")
            if limit is not None and isinstance(longest, (int, float)) and limit < longest:
                (errors if strict else warnings).append(f"{where} {place}: the screen waits {limit:g} s, but {ident} may take up to {longest:g} s: the screen would give up on a call that still succeeds")
            # one wording for one error: what the API design says the user sees and what this screen shows must be the same message
            texts = {entry.get("key"): str(entry.get("text") or "") for entry in (data["project"].get("messages") or []) + (screen.get("messages") or []) if isinstance(entry, dict)}
            for result in [entry for entry in call.get("results") or [] if isinstance(entry, dict)]:
                said = str((facts["errors"].get(str(result.get("on"))) or {}).get("message") or "").strip()
                key = result.get("message")
                if not said or not key or key not in texts:
                    continue
                named = re.findall(r"`([A-Za-z0-9_]+)`", said)
                squeeze = lambda text: re.sub(r"\s+", " ", text).strip().rstrip(".").lower()
                if named and key not in named:
                    warnings.append(f"{where} {place}: for {result.get('on')} this screen shows message '{key}', and {ident} names message {', '.join(named)}")
                elif not named and squeeze(said) != squeeze(texts[key]):
                    warnings.append(f"{where} {place}: for {result.get('on')} this screen shows \"{texts[key]}\" and {ident} says \"{said}\". Keep one wording: "
                                    "the API design can name the message key of the screen instead of repeating the text")
            lacking = [f"request item '{name}'" for name in sorted(facts["required"] - sent)]
            lacking += [f"answer {name}" for name in sorted(facts["success"]) if name not in given]
            if "other" not in given:
                lacking += [f"error {name}" for name in facts["errors"] if name not in given]
            if "no_response" not in given:
                lacking.append("no_response (no answer or no connection)")
            if lacking:
                (errors if strict else warnings).append(f"{where} {place}: the call of {ident} does not cover " + "; ".join(lacking))
        for item in screen.get("items") or []:
            source = item.get("from") if isinstance(item, dict) else None
            if isinstance(source, dict):
                if str(source.get("api")) not in called:
                    errors.append(f"{where} item {item.get('key')}: takes its value from {source.get('api')}, which the screen does not call")
                elif data["api_root"] is not None and api_facts(data, source.get("api")) and str(source.get("field")) not in api_facts(data, source.get("api"))["gives"]:
                    errors.append(f"{where} item {item.get('key')}: {source.get('api')} does not return '{source.get('field')}'")
            if isinstance(item, dict) and not item.get("_set"):
                plain = [where_ for where_ in [f"{where} item {item.get('key')}"] if item.get("values") is not None]
                from_db = data["db_sets"].get(str(item.get("source")))
                if from_db:
                    (errors if strict else warnings).append(f"{where} item {item.get('key')}: {item.get('source')} is the code set '{from_db}' in the database design; "
                                                            f"give the item 'code_set': '{from_db}' so that it shows the same values")
                elif plain:
                    (errors if strict or data.get("codes") is not None else warnings).append(
                        f"{plain[0]}: lists the codes and what is shown for them here. A closed list of values is written once, in the code definitions "
                        "(the write-code-definitions-html skill); give the item 'code_set' with the key of the set, and keep in 'values' only the 'tone' of a code")
            if isinstance(item, dict) and item.get("values") is not None:
                given = [entry for entry in item["values"] if isinstance(entry, dict)] if isinstance(item["values"], list) else []
                if not given or any(entry.get("code") in (None, "") or not entry.get("label") for entry in given):
                    errors.append(f"{where} item {item.get('key')}: 'values' is a list of {{code, label}}: the code received and what the screen shows for it")
            codes = (api_facts(data, source.get("api")) or {}).get("enums", {}).get(str(source.get("field"))) if isinstance(source, dict) and data["api_root"] is not None else None
            if codes:
                named = [str(entry.get("code")) for entry in item.get("values") or [] if isinstance(entry, dict)]
                lacking = [code for code in codes if code not in named]
                extra = [code for code in named if code not in codes]
                if lacking:
                    (errors if strict else warnings).append(f"{where} item {item.get('key')}: {source.get('api')} gives the codes {', '.join(codes)} in '{source.get('field')}'; 'values' does not say what is shown for {', '.join(lacking)}")
                if extra:
                    errors.append(f"{where} item {item.get('key')}: 'values' names {', '.join(extra)}, which {source.get('api')} never gives in '{source.get('field')}'")
        for check in [entry for entry in screen.get("checks") or [] if isinstance(entry, dict)]:
            same = check.get("same_as")
            if same is None:
                continue
            if not isinstance(same, dict) or not same.get("api") or not same.get("field"):
                errors.append(f"{where} check {check.get('key')}: 'same_as' needs 'api' and 'field'")
            elif str(same["api"]) not in called:
                errors.append(f"{where} check {check.get('key')}: 'same_as' names {same['api']}, which the screen does not call")
            elif data["api_root"] is None or not api_facts(data, same["api"]):
                warnings.append(f"{where} check {check.get('key')}: the rule is taken from {same['api']} '{same['field']}', but the API design "
                                "was not found, so the document shows no rule for it")
            elif data["api_root"] is not None and api_facts(data, same["api"]) and str(same["field"]) not in api_facts(data, same["api"])["rules"]:
                errors.append(f"{where} check {check.get('key')}: {same['api']} gives no rule for '{same['field']}'; write the rule in the API design first, or write 'rule' here")
        shows = screen.get("shows")
        if shows is not None:
            cases = [entry for entry in shows.get("cases") or [] if isinstance(entry, dict)] if isinstance(shows, dict) else []
            parts = [entry for entry in shows.get("parts") or [] if isinstance(entry, dict)] if isinstance(shows, dict) else []
            if not cases or not parts:
                errors.append(f"{where} shows: needs 'cases' (the conditions the screen can be in) and 'parts' (what is shown how in each)")
                continue
            keys = [str(case.get("key")) for case in cases]
            for case in cases:
                if not case.get("key") or not case.get("name") or not (case.get("when") or case.get("values")):
                    errors.append(f"{where} shows case {case.get('key')}: 'key', 'name' and either 'when' (a sentence) or 'values' (codes of the field named in 'by') are required")
            if len(set(keys)) != len(keys):
                errors.append(f"{where} shows: a case key is used twice")
            item_keys = {item.get("key") for item in screen.get("items") or [] if isinstance(item, dict)}
            action_keys = {action.get("key") for action in screen.get("actions") or [] if isinstance(action, dict)}
            placed_items, placed_actions = placed(screen)
            areas = {area for _, area in placed_items + placed_actions if area}
            for part in parts:
                named = [name for name in ("item", "action", "area") if part.get(name)]
                label = part.get("item") or part.get("action") or part.get("area")
                if len(named) != 1:
                    errors.append(f"{where} shows part: name exactly one of 'item', 'action' or 'area'")
                    continue
                if (named[0] == "item" and label not in item_keys) or (named[0] == "action" and label not in action_keys) or (named[0] == "area" and label not in areas):
                    errors.append(f"{where} shows part {label}: there is no such {named[0]} on the screen" + (f" (areas: {', '.join(sorted(areas))})" if named[0] == "area" else ""))
                given = part.get("in") if isinstance(part.get("in"), dict) else {}
                for key in keys:
                    if given.get(key) not in SHOWN:
                        errors.append(f"{where} shows part {label}: case '{key}' needs one of {', '.join(SHOWN)}")
                for key in given:
                    if key not in keys:
                        errors.append(f"{where} shows part {label}: '{key}' is not a case")
            by = shows.get("by")
            if isinstance(by, dict):
                if str(by.get("api")) not in called:
                    errors.append(f"{where} shows: 'by' names {by.get('api')}, which the screen does not call")
                elif data["api_root"] is not None and api_facts(data, by.get("api")):
                    codes = api_facts(data, by["api"])["enums"].get(str(by.get("field")))
                    covered = [str(value) for case in cases for value in case.get("values") or []]
                    if codes is None:
                        errors.append(f"{where} shows: {by.get('api')} gives no fixed set of codes in '{by.get('field')}'")
                    else:
                        if [code for code in codes if code not in covered]:
                            (errors if strict else warnings).append(f"{where} shows: no case covers the code(s) {', '.join(code for code in codes if code not in covered)} of {by.get('api')} '{by.get('field')}'")
                        if [code for code in covered if code not in codes]:
                            errors.append(f"{where} shows: {', '.join(code for code in covered if code not in codes)} is not a code of {by.get('api')} '{by.get('field')}'")
            elif any(case.get("values") for case in cases):
                errors.append(f"{where} shows: cases with 'values' need 'by' (api, field): the field whose codes they are")
    # the other direction: the API design names an action of a confirmed screen as its caller, and the screen does not say how it calls it
    by_id = {str(screen.get("id")): screen for screen in data["screens"]}
    for ident, api in sorted(data["apis"].items()):
        for caller in api.get("called_from") or [] if isinstance(api, dict) else []:
            screen = by_id.get(str(caller.get("screen"))) if isinstance(caller, dict) else None
            if not screen or screen.get("status") != "confirmed" or not caller.get("action"):
                continue
            action = next((entry for entry in screen.get("actions") or [] if isinstance(entry, dict) and entry.get("key") == caller["action"]), None)
            if action is not None and str((action.get("api") or {}).get("id") or "") != ident:
                state = str(api.get("status") or "candidate")
                warnings.append(f"{screen.get('id')} action '{caller['action']}': confirmed, but {ident} ({state}) of the API design names it as its caller and the action "
                                f"has no 'api' for it: what the screen sends and does for each answer is not designed yet")
    return list(dict.fromkeys(errors)), list(dict.fromkeys(warnings))


def waiting(data: dict, holder: dict) -> list[dict]:
    return [data["register"][ident] for ident in holder.get("decisions") or []
            if (data["register"].get(ident) or {}).get("status") == "waiting"]


def all_waiting(data: dict, screen: dict) -> list[tuple[dict, str]]:
    found = [(item, "") for item in waiting(data, screen)]
    for group in ("items", "actions"):
        for entry in screen.get(group) or []:
            found += [(item, str(entry.get("key"))) for item in waiting(data, entry)]
    return found


def blocks_of(blocks):
    for block in blocks if isinstance(blocks, list) else []:
        if isinstance(block, dict):
            yield block
            yield from blocks_of(block.get("blocks"))
            for region in block.get("regions") if isinstance(block.get("regions"), list) else []:
                if isinstance(region, dict):
                    yield from blocks_of(region.get("blocks"))
            for inner in (block.get("panels") or {}).values() if isinstance(block.get("panels"), dict) else []:
                yield from blocks_of(inner)


def placed(screen: dict, modal_word: str = "") -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Items and actions in the order the layout shows them, each with the area of the screen it is in."""
    items: list[tuple[str, str]] = []
    actions: list[tuple[str, str]] = []

    def under(area: str, title) -> str:
        return " > ".join(part for part in (area, str(title or "")) if part)

    def go(blocks, area: str) -> None:
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict):
                continue
            kind = block.get("type")
            for key in (block.get("fields") or []) + (block.get("columns") or []) + (block.get("items") or [] if kind == "details" else []):
                if key not in [seen for seen, _ in items]:
                    items.append((key, area))
            for key in block.get("actions") or []:
                if key not in [seen for seen, _ in actions]:
                    actions.append((key, area))
            if kind == "card":
                go(block.get("blocks"), under(area, block.get("title")))
            elif kind == "modal":
                go(block.get("blocks"), under(area, f'{modal_word}: {block.get("title") or ""}'.strip(": ")))
            elif kind == "tabs" and isinstance(block.get("panels"), dict):
                for name, inner in block["panels"].items():
                    go(inner, under(area, name))
            elif kind == "area":
                go(block.get("blocks"), under(area, block.get("name")))
            elif kind == "stage":
                for region in block.get("regions") or []:
                    if isinstance(region, dict):
                        go(region.get("blocks"), under(area, region.get("name") or region.get("at")))
            else:
                go(block.get("blocks"), area)

    go(screen.get("layout"), "")
    return items, actions


def designed(screen: dict) -> bool:
    """Whether the picture of the screen comes from a design tool instead of being assembled here."""
    return isinstance(screen.get("design"), dict) and screen["design"].get("source") in ("figma", "image")


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    ids = {screen.get("id") for screen in data["screens"]}
    needs_ui = any(not designed(screen) for screen in data["screens"])
    if needs_ui and not data["ui"]:
        errors.append("the common UI design (docs/design/ui) is missing: mock-ups are assembled from it. Define it with "
                      "define-ui-design first, or give every screen a 'design' taken from the design tool")
    elif needs_ui and not data["css"]:
        errors.append("docs/design/ui/ui.css is missing: render the common UI design first")
    if not data["screens"]:
        errors.append("no screens under source/<area folder>/SCR-*.json")
    seen = set()
    for screen in data["screens"]:
        ident = screen.get("id")
        where = str(ident or screen["_path"].name)
        if not SCREEN_ID.match(str(ident or "")) or ident in seen or screen["_path"].stem != ident:
            errors.append(f"{where}: 'id' looks like SCR-ORD-010, is used once, and is the file name")
            continue
        seen.add(ident)
        area = ident.split("-")[1]
        if not screen["_path"].parent.name.endswith(f"({area})"):
            errors.append(f"{where}: belongs in a folder whose name ends with ({area})")
        for name in ("name", "purpose"):
            if not screen.get(name):
                errors.append(f"{where}: '{name}' is required")
        if screen.get("status") not in STATUSES:
            errors.append(f"{where}: 'status' must be one of {', '.join(STATUSES)}")
        if screen.get("status") == "confirmed":
            if not (screen.get("confirmed_by") and DATE.match(str(screen.get("confirmed_on", "")))):
                errors.append(f"{where}: confirmed but has no 'confirmed_by' and 'confirmed_on'")
            waits = all_waiting(data, screen)
            if waits:
                errors.append(f"{where}: confirmed, but still waits for " + ", ".join(sorted({item['id'] for item, _ in waits})))
        built = screen.get("built")
        if built is not None:
            files = built.get("files") if isinstance(built, dict) else None
            differs = built.get("differs", []) if isinstance(built, dict) else None
            if not (isinstance(files, list) and files and all(isinstance(name, str) and name for name in files)) \
                    or not DATE.match(str(built.get("read_on", ""))) \
                    or not (isinstance(differs, list) and all(isinstance(text, str) and text for text in differs)):
                errors.append(f"{where}: 'built' says the screen is already built: 'files' (the files of the code it was read "
                              "from, as paths from the project root), 'read_on' (the date they were read) and, when the "
                              "design departs from the built screen on purpose, 'differs' (one sentence per difference)")
        reqs = screen.get("requirements") or []
        if not reqs and not waiting(data, screen):
            errors.append(f"{where}: 'requirements' says which requirements the screen serves; a screen that no "
                          "requirement asks for is a proposal for the decision register")
        items = {entry.get("key"): entry for entry in screen.get("items") or [] if isinstance(entry, dict)}
        actions = {entry.get("key"): entry for entry in screen.get("actions") or [] if isinstance(entry, dict)}
        messages = {entry.get("key"): entry for entry in screen.get("messages") or [] if isinstance(entry, dict)}
        for group, entries in (("items", screen.get("items")), ("actions", screen.get("actions")), ("messages", screen.get("messages"))):
            keys = [entry.get("key") for entry in entries or [] if isinstance(entry, dict)]
            for key in keys:
                if not KEY.match(str(key or "")) or keys.count(key) > 1:
                    errors.append(f"{where}: {group}: '{key}' must be lowercase and used once")
        holders = [(where, screen)] + [(f"{where} item {key}", entry) for key, entry in items.items()] \
            + [(f"{where} action {key}", entry) for key, entry in actions.items()]
        for place, holder in holders:
            for req in holder.get("requirements") or []:
                if not REQ_ID.match(str(req)):
                    errors.append(f"{place}: '{req}' is not a requirement id")
                elif data["requirements"] and req not in data["requirements"]:
                    errors.append(f"{place}: requirement {req} does not exist")
                elif (data["requirements"].get(req) or {}).get("status") == "retired":
                    errors.append(f"{place}: requirement {req} is retired")
            for ref in holder.get("decisions") or []:
                entry = data["register"].get(ref)
                if entry is None:
                    errors.append(f"{place}: {ref} is not in the decision register")
                elif entry.get("status") in ("rejected", "withdrawn"):
                    errors.append(f"{place}: {ref} was {entry['status']}; take out what waited for it")
        for key, item in items.items():
            if not item.get("label") or (item.get("kind") not in ITEM_KINDS and item.get("kind") not in OWN_KINDS):
                errors.append(f"{where} item {key}: needs 'label' and 'kind' ({', '.join(ITEM_KINDS)}"
                              + (f"; or a component of this project's own: {', '.join(sorted(OWN_KINDS))})" if OWN_KINDS else
                                 "; or a component of the project's own, once the common UI design lists it in components.json)"))
            elif item["kind"] in OWN_KINDS:
                takes = OWN_KINDS[item["kind"]].get("takes") if isinstance(OWN_KINDS[item["kind"]].get("takes"), dict) else {}
                given = item.get("with", {})
                if item.get("io") not in ("in", "out", "both"):
                    errors.append(f"{where} item {key}: '{item['kind']}' is a component of the project's own, so the item says in 'io' "
                                  "whether the person gives it a value (in), only reads it (out) or both")
                if not isinstance(given, dict) or any(name not in takes for name in given):
                    errors.append(f"{where} item {key}: 'with' gives the component '{item['kind']}' what it takes"
                                  + (f" ({', '.join(takes)})" if takes else " (it takes nothing besides the label and the value)")
                                  + "; what a component takes is named in components.json of the common UI design")
            elif "with" in item:
                errors.append(f"{where} item {key}: 'with' is for an item whose kind is a component of the project's own")
            elif item["kind"] in ("select", "radio") and not item.get("options") and not item.get("options_from"):
                errors.append(f"{where} item {key}: a {item['kind']} lists its 'options', or says in 'options_from' where they come from")
            if "lead" in item and not (isinstance(item["lead"], list) and item["lead"] and all(isinstance(text, str) and text for text in item["lead"])
                                       and item.get("kind") in ("input", "number")):
                errors.append(f"{where} item {key}: 'lead' is the choice joined to the front of an input (kind input or number) (how the "
                              "text is matched, a unit): a list of its options, the first being the one shown")
        for key, action in actions.items():
            if not action.get("label") or not action.get("does"):
                errors.append(f"{where} action {key}: needs 'label' and 'does' (what happens when it is used)")
            if action.get("style", "default") not in ACTION_STYLES:
                errors.append(f"{where} action {key}: 'style' is one of {', '.join(ACTION_STYLES)}")
            known = set(re.findall(r"\.ui-icon--([a-z][a-z0-9-]*)\{", data.get("css") or ""))
            if action.get("icon") and not designed(screen) and action["icon"] not in known:
                errors.append(f"{where} action {key}: icon '{action['icon']}' is not an icon of the common UI design"
                              + (f" ({', '.join(sorted(known))})" if known else ": render the common UI design again with this "
                                 "version of the skills; its style sheet has no icons yet"))
            for target in [action.get("to")] + [branch.get("to") for branch in action.get("otherwise") or [] if isinstance(branch, dict)]:
                if target and target not in ids:
                    errors.append(f"{where} action {key}: leads to {target}, which is not a screen")
            for message in action.get("messages") or []:
                if message not in messages:
                    errors.append(f"{where} action {key}: message '{message}' is not defined on the screen")
        for key, message in messages.items():
            if not message.get("text") or message.get("tone", "info") not in ("info", "success", "warning", "danger"):
                errors.append(f"{where} message {key}: needs 'text', and 'tone' is info, success, warning or danger")
            if message.get("where") not in (None,) + MESSAGE_WHERE:
                errors.append(f"{where} message {key}: 'where' is one of {', '.join(MESSAGE_WHERE)}")
            need = {"toast": "toast", "dialog": "modal", "top": "alert"}.get(message.get("where"))
            if need and data["components"] and need not in data["components"]:
                errors.append(f"{where} message {key}: shown as {message['where']}, which needs the component '{need}'; the common UI "
                              "design does not list it. Add it there, with the rule for when it is used")
        checks = {entry.get("key"): entry for entry in screen.get("checks") or [] if isinstance(entry, dict)}
        for key, check in checks.items():
            if not KEY.match(str(key or "")) or not (check.get("rule") or check.get("same_as")):
                errors.append(f"{where} check {key}: needs a lowercase 'key' and 'rule' (what is checked), or 'same_as' (the item of an API whose rule it is)")
            for name in check.get("items") or []:
                if name not in items:
                    errors.append(f"{where} check {key}: item '{name}' is not defined")
            if check.get("message") and check["message"] not in messages:
                errors.append(f"{where} check {key}: message '{check['message']}' is not defined")
            elif not check.get("message"):
                errors.append(f"{where} check {key}: 'message' says what the user is told when the check fails")
        for key, action in actions.items():
            for name in action.get("checks") or []:
                if name not in checks:
                    errors.append(f"{where} action {key}: check '{name}' is not defined")
        for key, item in items.items():
            if item.get("io") not in (None, "in", "out", "both"):
                errors.append(f"{where} item {key}: 'io' is in, out or both")
        if screen.get("shown_as") not in (None, "page", "modal"):
            errors.append(f"{where}: 'shown_as' is page or modal")
        if screen.get("over") and screen["over"] not in ids:
            errors.append(f"{where}: 'over' names {screen['over']}, which is not a screen")
        for entry in screen.get("access") or []:
            if not isinstance(entry, dict) or not entry.get("who") or not entry.get("can"):
                errors.append(f"{where}: an 'access' entry needs 'who' and 'can'")
        if designed(screen):
            design = screen["design"]
            if not design.get("ref") and not design.get("files"):
                errors.append(f"{where}: 'design' names where the picture is: 'ref' (a link) and, to show it here, "
                              "'files' (exported pictures beside the screen file)")
            for name in design.get("files") or []:
                path = screen["_path"].parent / str(name)
                if path.suffix.lower() not in IMAGES or not path.is_file():
                    errors.append(f"{where}: design file {name} is not a picture beside the screen file")
            continue
        if screen.get("frame") not in data["frames"]:
            errors.append(f"{where}: 'frame' must be a frame of the common UI design ({', '.join(data['frames']) or 'none defined'})")
        layout = screen.get("layout")
        if not isinstance(layout, list) or not layout:
            errors.append(f"{where}: 'layout' lists the blocks of the screen from top to bottom")
            continue
        placed_items, placed_actions = set(), set()
        for block in blocks_of(layout):
            kind = block.get("type")
            if kind not in BLOCKS:
                errors.append(f"{where}: layout block '{kind}' is not one of {', '.join(BLOCKS)}")
                continue
            need = NEEDS.get(kind)
            if need and data["components"] and need not in data["components"]:
                errors.append(f"{where}: the block '{kind}' needs the component '{need}', which the common UI design does "
                              "not list. Add it there, with the rule for its use, before using it here")
            levels = block.get("levels")
            if levels is not None and not (isinstance(levels, list) and levels and all(isinstance(level, int) and not isinstance(level, bool)
                                                                                    and 0 <= level <= 6 for level in levels)):
                errors.append(f"{where}: 'levels' of a table drawn as a tree gives the depth of each row, from 0, one number per row")
            if isinstance(block.get("order"), list) and sorted(map(str, block["order"])) != sorted(map(str, (block.get("fields") or []) + (block.get("actions") or []))):
                errors.append(f"{where}: 'order' of a toolbar names each of its fields and actions once, in the order they are shown")
            if any(key not in (block.get("fields") or []) for key in block.get("wide") or []):
                errors.append(f"{where}: 'wide' names fields of this form that take a whole row")
            for key in (block.get("fields") or []) + (block.get("columns") or []) + (block.get("items") or [] if kind == "details" else []):
                if key not in items:
                    errors.append(f"{where}: layout names item '{key}', which is not defined")
                else:
                    placed_items.add(key)
                    need = ITEM_NEEDS.get(items[key].get("kind"))
                    if kind in ("form", "toolbar") and need and data["components"] and need not in data["components"]:
                        errors.append(f"{where} item {key}: needs the component '{need}', which the common UI design does not list")
            for key in block.get("actions") or []:
                if key not in actions:
                    errors.append(f"{where}: layout names action '{key}', which is not defined")
                else:
                    placed_actions.add(key)
            if kind == "tabs" and block.get("panels") is not None:
                if not isinstance(block["panels"], dict) or set(block["panels"]) - set(map(str, block.get("tabs") or [])):
                    errors.append(f"{where}: 'panels' of a tabs block gives the blocks of each tab, by the names in 'tabs'")
            if kind == "area":
                if not str(block.get("name") or "").strip():
                    errors.append(f"{where}: an 'area' block has a 'name': what is shown there, in the words of the users")
                if block.get("height") is not None and not (isinstance(block["height"], int) and 20 <= block["height"] <= 4000):
                    errors.append(f"{where}: 'height' of an area is a number of pixels")
            if kind == "stage":
                if block.get("ratio") is not None and not RATIO.match(str(block["ratio"])):
                    errors.append(f"{where}: 'ratio' of a stage is width:height in whole numbers, for example 16:9")
                regions = block.get("regions")
                if not isinstance(regions, list) or not regions or not all(isinstance(region, dict) for region in regions):
                    errors.append(f"{where}: a 'stage' block has 'regions': what is placed where on it")
                for region in regions if isinstance(regions, list) else []:
                    if not isinstance(region, dict):
                        continue
                    if region.get("at") not in ANCHORS:
                        errors.append(f"{where}: 'at' of a region of a stage is one of {', '.join(ANCHORS)}")
                    if not isinstance(region.get("blocks"), list) or not region["blocks"]:
                        errors.append(f"{where}: a region of a stage has 'blocks': what is shown there")
                    for side in ("width", "height"):
                        if region.get(side) is not None and not LENGTH.match(str(region[side])):
                            errors.append(f"{where}: '{side}' of a region is a length such as 30% or 240px")
            if kind == "alert" and block.get("message") and block["message"] not in messages:
                errors.append(f"{where}: layout names message '{block['message']}', which is not defined")
        for key in items:
            if key not in placed_items:
                errors.append(f"{where}: item '{key}' is defined but placed nowhere in the layout")
        for key in actions:
            if key not in placed_actions and not actions[key].get("trigger"):
                errors.append(f"{where}: action '{key}' is placed nowhere in the layout; place it, or say in 'trigger' "
                              "what starts it (opening the screen, a timer)")
        if isinstance(screen.get("built"), dict):
            # Nothing of the built screen may be missing from the design, and nothing may be in the design that the built
            # screen does not have unless it is named as added. Both directions are checked by key.
            built = screen["built"]
            parts = built.get("parts")
            added = built.get("added") or []
            if not isinstance(parts, list) or not parts:
                errors.append(f"{where}: 'built.parts' lists everything the built screen shows, read from its code one by one "
                              "(each search condition, column, button, icon, text, list of values), with 'what' it is and "
                              "'at' saying where the design has it")
                parts = []
            named = set()
            for number, part in enumerate(parts, 1):
                at = str(part.get("at") or "") if isinstance(part, dict) else ""
                kind, _, key = at.partition(":")
                if not isinstance(part, dict) or not part.get("what") or kind not in ("item", "action", "message", "layout", "frame", "none"):
                    errors.append(f"{where}: built.parts[{number}]: needs 'what' and 'at' (item:<key>, action:<key>, message:<key>, "
                                  "layout for something a block draws, frame for something of the frame, none when it is not drawn)")
                elif kind == "none" and not part.get("why"):
                    errors.append(f"{where}: built.parts[{number}] ({part['what']}): not drawn, so 'why' says what prevents it")
                elif kind == "none":
                    warnings.append(f"{where}: the built screen has '{part['what']}', which the mock-up does not draw: {part['why']}. Tell the user")
                elif kind in ("item", "action", "message"):
                    pool = {"item": items, "action": actions, "message": messages}[kind]
                    if key not in pool:
                        errors.append(f"{where}: built.parts[{number}] ({part['what']}): {kind} '{key}' is not defined on the screen")
                    named.add((kind, key))
            if not (isinstance(added, list) and all(isinstance(key, str) for key in added)):
                errors.append(f"{where}: 'built.added' lists the keys of items and actions the design adds to the built screen")
                added = []
            # What a user may type is decided in the code of a built screen. An item to type into that states no rule was
            # not read: the rule is there (in the form, in what the server accepts, in the column) or the code sets none,
            # and either is written down.
            every = screen.get("checks") or []
            checked = {key for check in (every.values() if isinstance(every, dict) else every) if isinstance(check, dict) for key in check.get("items") or []}
            for key in sorted(placed_items):
                item = items.get(key) or {}
                if item.get("kind") in ("input", "number", "date", "password", "textarea") and not item.get("readonly") \
                        and not item.get("rules") and not item.get("format") and key not in checked:
                    warnings.append(f"{where}: item '{key}' of a built screen states no rule. Read what the code allows for it (the "
                                    "checks of the form, what the server accepts, the column it is stored in: length, characters, "
                                    "pattern, range) and write the rule in 'rules', short and without file names; when the code sets "
                                    "no limit, write that (\"Length: no limit.\"); what looks wrong goes to the decision register")
            if parts:
                for kind, keys in (("item", placed_items), ("action", placed_actions)):
                    for key in sorted(keys):
                        if (kind, key) not in named and key not in added:
                            errors.append(f"{where}: {kind} '{key}' is in the design but in no part of the built screen. If the built "
                                          "screen has it, add the part; if the design adds it, name it in 'built.added' and say why "
                                          "in 'built.differs'; otherwise take it out")

        for state in screen.get("states") or []:
            if not isinstance(state, dict) or not KEY.match(str(state.get("key") or "")) or not state.get("name"):
                errors.append(f"{where}: a state needs 'key' and 'name'")
                continue
            for key in state.get("open") or [] if isinstance(state.get("open"), list) else ["?"] if state.get("open") else []:
                if key not in items or items[key].get("kind") != "select":
                    errors.append(f"{where} state {state['key']}: 'open' lists the selects shown with their list open; '{key}' is not a select of the screen")
            for key in state.get("show") or []:
                if key not in messages:
                    errors.append(f"{where} state {state['key']}: message '{key}' is not defined")
            for key, message in (state.get("errors") or {}).items():
                if key not in items or message not in messages:
                    errors.append(f"{where} state {state['key']}: error on '{key}' with message '{message}': both must be defined")
    covered = {req for screen in data["screens"] for req in screen.get("requirements") or []}
    skipped = {entry.get("id") for entry in project.get("no_screen") or [] if isinstance(entry, dict)}
    for ident, requirement in sorted(data["requirements"].items()):
        if requirement.get("category") == "functional" and requirement.get("status") != "retired" \
                and requirement.get("priority") != "wont" and ident not in covered and ident not in skipped:
            warnings.append(f"{ident} ({requirement.get('title', '')}) is served by no screen; give it one, or list it under "
                            "'no_screen' in project.json with the reason")
    more_errors, more_warnings = api_checks(data)
    return errors + more_errors, warnings + more_warnings + source_checks(data)


def value_text(item: dict, row: int | None = None) -> str:
    samples = item.get("samples")
    if row is not None and isinstance(samples, list) and samples:
        return str(samples[row % len(samples)])
    return str(item.get("sample") if item.get("sample") is not None else "")


NO_SANDBOX = [False]    # set once the browser is found to start only without its sandbox
MARKS: dict[str, str] = {}   # filled while a numbered mock-up is drawn, empty otherwise
# The blocks that place things instead of stacking them. They are drawn here and not from ui.css, so that a project
# need not render its common UI design again to use them; they take their colours from its tokens.
PLACE_CSS = (".ui-area{display:flex; flex-direction:column; gap:calc(var(--ui-space,4px)*2); padding:calc(var(--ui-space,4px)*3); border:1px dashed var(--ui-border,#c9ced6); "
             "border-radius:var(--ui-radius,6px); background:var(--ui-surface,#fff); box-sizing:border-box} "
             ".ui-area-name{font-weight:600} .ui-area-note{color:var(--ui-muted,#6b7280); font-size:.9em} "
             ".ui-stage{position:relative; width:100%; overflow:hidden; border:1px solid var(--ui-border,#c9ced6); "
             "border-radius:var(--ui-radius,6px); background:var(--ui-bg,#f5f6f8); box-sizing:border-box} "
             ".ui-region{position:absolute; display:flex; flex-direction:column; gap:calc(var(--ui-space,4px)*2); padding:calc(var(--ui-space,4px)*2); max-width:100%; max-height:100%; box-sizing:border-box} "
             ".ui-region-name{font-size:.8em; color:var(--ui-muted,#6b7280)} "
             ".ui-region--top-left{top:0; left:0} .ui-region--top{top:0; left:50%; transform:translateX(-50%)} .ui-region--top-right{top:0; right:0} "
             ".ui-region--left{top:50%; left:0; transform:translateY(-50%)} .ui-region--center{top:50%; left:50%; transform:translate(-50%,-50%)} "
             ".ui-region--right{top:50%; right:0; transform:translateY(-50%)} "
             ".ui-region--bottom-left{bottom:0; left:0} .ui-region--bottom{bottom:0; left:50%; transform:translateX(-50%)} "
             ".ui-region--bottom-right{bottom:0; right:0} .ui-region--fill{inset:0; padding:0} .ui-region--fill>*{flex:1} "
             ".ui-region--fill>.ui-area{justify-content:center; align-items:center; text-align:center; border-style:none} "
             # A stage that is all a frame without menus holds is the surface itself: it reaches the edges.
             ".ui-frame--bare>.ui-main>.ui-stage:only-child{width:auto; margin:calc(var(--ui-space,4px)*-6); border:0; border-radius:0}")
# The number of an item is as large as the type around it allows: on a surface with large type it is still read.
MARK_CSS = (".mk{display:inline-flex; align-items:center; justify-content:center; min-width:1.64em; height:1.64em; padding:0 .36em; margin-right:.45em; "
            "border-radius:999px; background:#d6336c; color:#fff; font:700 max(11px,.45em)/1 system-ui,sans-serif; vertical-align:middle} "
            ".mk.act{background:#1c7ed6} "
            ".ui-button--icon{position:relative; overflow:visible} "
            ".ui-button--icon>.mk{position:absolute; top:-9px; left:-9px; min-width:15px; height:15px; padding:0 3px; margin:0; border-radius:8px; "
            "font-size:9px; z-index:2}")


def mark(kind: str, key) -> str:
    number = MARKS.get(f"{kind}:{key}")
    return f'<span class="mk{" act" if kind == "action" else ""}">{number}</span>' if number else ""


KIT: dict = {}     # the parts the project draws its own way (docs/design/ui/source/kit.html); empty: the default kit
OWN_KINDS: dict = {}     # the components of the project's own, by kind (components.json of the common UI design)


def kind_name(item: dict, labels: dict) -> str:
    """What the kind of an item is called: the plugin's word, or the name the project gave a component of its own."""
    kind = str(item.get("kind"))
    return str(labels.get("kind_" + kind) or (OWN_KINDS.get(kind) or {}).get("name") or kind)
S = kit.Safe


def icon(name) -> str:
    return kit.icon(KIT, name)


def control(item: dict, error: str = "", opened: bool = False) -> str:
    kind, sample = item.get("kind"), value_text(item)
    disabled = bool(item.get("readonly"))
    if kind in OWN_KINDS:     # a component of the project's own: its part, or a box with its name while it has none
        own = OWN_KINDS[kind]
        return kit.part(KIT, kind, name=str(own.get("name") or kind), label=item.get("label") or "", value=sample, tone=item.get("tone") or "",
                        disabled=disabled, **kit.own_values(own, item.get("with") if isinstance(item.get("with"), dict) else {}))
    if kind == "display":
        return kit.part(KIT, "display", value=sample)
    if kind == "badge":
        return kit.part(KIT, "badge", value=sample, tone=item.get("tone") or "info")
    if kind == "link":
        return kit.part(KIT, "link", value=sample or item.get("label"))
    if kind == "textarea":
        return kit.part(KIT, "textarea", value=sample, placeholder=item.get("placeholder") or "", disabled=disabled)
    if kind == "select":
        options = [str(option) for option in item.get("options") or ([sample] if sample else [])]
        return kit.part(KIT, "select", shown=sample or item.get("placeholder") or "", empty=not sample, disabled=disabled, open=opened,
                        options=[{"label": option, "selected": option == sample} for option in options])
    if kind in ("checkbox", "radio"):
        options = item.get("options") or [item.get("label")]
        return kit.part(KIT, "checks", type=kind, options=[
            {"label": str(option), "checked": str(option) == sample or (kind == "checkbox" and sample == "on"), "disabled": disabled} for option in options])
    kinds = {"password": "password", "number": "text", "date": "text"}
    box = kit.part(KIT, "input", type=kinds.get(kind, "text"), value=sample, placeholder=item.get("placeholder") or "", disabled=disabled)
    if isinstance(item.get("lead"), list) and item["lead"]:     # a choice joined to the front of the input: how the text is matched, a unit
        lead = kit.part(KIT, "select", shown=str(item["lead"][0]), options=[{"label": str(option), "selected": number == 0}
                                                                         for number, option in enumerate(item["lead"])])
        return kit.part(KIT, "joined", lead=lead, input=box)
    return box


def field(item: dict, error: str = "", opened: bool = False) -> str:
    if item.get("kind") == "checkbox" and not item.get("options"):
        return kit.part(KIT, "field_check", mark=S(mark("item", item.get("key"))), control=control(item), error=error)
    return kit.part(KIT, "field", label=item.get("label") or "", required=bool(item.get("required")), mark=S(mark("item", item.get("key"))),
                    control=control(item, opened=opened), help=item.get("help") or "", error=error)


def button(action: dict, bare: bool = False) -> str:
    """A button. With an icon it shows the icon before its label; `bare` (the row of a table) shows the icon alone."""
    style = action.get("style", "default")
    bare = bare and bool(action.get("icon"))
    shown = ("danger" if style == "danger" else "") if bare else ("" if style == "default" else style)
    return kit.part(KIT, "button", label=action.get("label") or "", style=shown, bare=bare, icon=icon(action.get("icon")),
                    mark=S(mark("action", action.get("key"))))


def draw(blocks: list, screen: dict, state: dict) -> str:
    """The blocks of a screen, each drawn by its part of the kit."""
    items = {entry["key"]: entry for entry in screen.get("items") or []}
    actions = {entry["key"]: entry for entry in screen.get("actions") or []}
    messages = {entry["key"]: entry for entry in screen.get("messages") or []}
    errors = {key: messages[name]["text"] for key, name in (state.get("errors") or {}).items()}
    opened = set(state.get("open") or [])     # selects shown with their list open in this state
    one = lambda key: field(items[key], errors.get(key, ""), key in opened)
    out = []
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            out.append(kit.part(KIT, "heading", text=block.get("text") or "", level=2 if block.get("level") == 2 else 1, note=block.get("note") or "",
                                buttons=S("".join(button(actions[key]) for key in block.get("actions") or []))))
        elif kind == "text":
            out.append(kit.part(KIT, "text", text=block.get("text") or "", muted=bool(block.get("muted"))))
        elif kind == "alert":
            message = messages.get(block.get("message")) or {"text": block.get("text"), "tone": block.get("tone", "info")}
            tone = message.get("tone", "info")
            out.append(kit.part(KIT, "alert", text=message.get("text") or "", tone="" if tone == "info" else tone))
        elif kind == "breadcrumb":
            out.append(kit.part(KIT, "breadcrumb", path=[{"label": str(entry)} for entry in block.get("path") or []]))
        elif kind == "tabs":
            names = [str(entry) for entry in block.get("tabs") or []]
            current = state.get("tab") if state.get("tab") in names else block.get("current") or (names[0] if names else "")
            out.append(kit.part(KIT, "tabs", tabs=[{"label": name, "current": name == current} for name in names]))
            if isinstance(block.get("panels"), dict):
                out.append(draw(block["panels"].get(current) or [], screen, state))
        elif kind == "toolbar":
            bare = block.get("labels") is False      # a row of small controls that need no label: page size, density
            fields, acts = list(block.get("fields") or []), list(block.get("actions") or [])
            order = fields + acts
            if block.get("actions_at") == "start":
                order = acts + fields
            if isinstance(block.get("order"), list):     # fields and actions mixed, in the order the product shows them
                order = [key for key in block["order"] if key in fields or key in acts]
            parts = [{"field": True, "html": one(key)} if key in fields
                     else {"field": False, "html": button(actions[key], bare=bool(actions[key].get("icon_only")))} for key in order]
            out.append(kit.part(KIT, "toolbar", plain=bool(block.get("plain")), bare=bare, text=block.get("text") or "", parts=parts))
        elif kind == "form":
            wide = set(block.get("wide") or [])     # fields that take the whole row of a form with more than one column
            out.append(kit.part(KIT, "form", columns=int(block.get("columns_count") or 1),
                                fields=[{"html": one(key), "wide": key in wide} for key in block.get("fields") or []]))
        elif kind == "details":
            named = block.get("labels") is not False      # false: the items stand without their labels, each drawn by what shows it
            rows = [{"html": kit.part(KIT, "detail", label=(items[key].get("label") or "") if named else "", mark=S(mark("item", key)),
                                      control=control(items[key]))} for key in block.get("items") or []]
            out.append(kit.part(KIT, "details", columns=int(block.get("columns_count") or 2), rows=rows))
        elif kind == "table":
            columns = [items[key] for key in block.get("columns") or []]
            if state.get("empty"):
                out.append(kit.part(KIT, "empty", text=block.get("empty_text") or ""))
                continue
            head = [{"label": column.get("label") or "", "num": column.get("align") == "right", "mark": S(mark("item", column.get("key"))),
                     "sort": icon("sort") if column.get("sort") else S("")} for column in columns]
            levels = [int(level) for level in block.get("levels") or []]     # a tree: the depth of each row, in the first column
            rows = []
            for row in range(int(block.get("rows") or len(levels) or 3)):
                cells = []
                for number, column in enumerate(columns):
                    shown = dict(column, sample=value_text(column, row))
                    inner = S(esc(shown["sample"])) if column.get("kind") == "display" else control(shown)
                    cell = {"html": inner, "num": column.get("align") == "right", "tree": False}
                    if levels and number == 0:
                        level = levels[row] if row < len(levels) else 0
                        cell.update(tree=True, level=level, twist=icon("down") if row + 1 < len(levels) and levels[row + 1] > level else S(""))
                    cells.append(cell)
                acts = S("".join(button(dict(actions[key], style=actions[key].get("style", "quiet")), bare=True) for key in block.get("actions") or []))
                rows.append({"cells": cells, "actions": acts})
            has, first = bool(block.get("actions")), block.get("actions_at") == "start"
            out.append(kit.part(KIT, "table", head=head, rows=rows, actions_first=has and first, actions_last=has and not first,
                                actions_label=block.get("actions_label") or ""))
        elif kind == "card":
            out.append(kit.part(KIT, "card", title=block.get("title") or "", ruled=block.get("rule") is True, plain=block.get("rule") is False,
                                body=S(draw(block.get("blocks") or [], screen, state)), fold=bool(block.get("fold")), fold_icon=icon("up")))
        elif kind == "actions":
            out.append(kit.part(KIT, "actions", align=block.get("align") if block.get("align") in ("end", "between") else "",
                                buttons=S("".join(button(actions[key]) for key in block.get("actions") or []))))
        elif kind == "pagination":
            out.append(kit.part(KIT, "pagination", arrows=block.get("style") == "arrows"))
        elif kind == "empty":
            out.append(kit.part(KIT, "empty", text=block.get("text") or ""))
        elif kind == "area":
            out.append(kit.part(KIT, "area", name=block.get("name") or "", note=block.get("note") or "", height=int(block.get("height") or 0),
                                body=S(draw(block.get("blocks") or [], screen, state))))
        elif kind == "stage":
            ratio = RATIO.match(str(block.get("ratio") or "16:9"))
            regions = "".join(str(kit.part(KIT, "region", at=region["at"], width=str(region.get("width") or ""), height=str(region.get("height") or ""),
                                           name=region.get("name") or "", body=S(draw(region.get("blocks") or [], screen, state))))
                              for region in block.get("regions") or [])
            out.append(kit.part(KIT, "stage", ratio=f"{ratio.group(1)} / {ratio.group(2)}", body=S(regions)))
        elif kind == "modal":
            if state.get("key") in (block.get("in_states") or [state.get("key")]):
                out.append(kit.part(KIT, "modal", title=block.get("title") or "", note=block.get("note") or "", close=bool(block.get("close")),
                                    close_icon=icon("close"), width=int(block["width"]) if block.get("width") else 0,
                                    body=S(draw(block.get("blocks") or [], screen, state))))
    return "".join(out)


def mock(data: dict, screen: dict, state: dict) -> str:
    """One screen in one state, inside its frame."""
    frame = data["frames"][screen["frame"]]
    kind = frame.get("kind")
    width, height = surface(frame, screen)
    messages = {entry["key"]: entry for entry in screen.get("messages") or []}
    shown = over = ""
    for key in state.get("show") or []:
        message = messages[key]
        tone = message.get("tone", "info")
        tone = "" if tone == "info" else tone
        if message.get("where") == "toast":
            over += kit.part(KIT, "toast", text=message["text"], tone=tone)
        elif message.get("where") == "dialog":
            over += kit.part(KIT, "dialog", text=message["text"], button=message.get("button") or data.get("ok") or "OK")
        else:
            shown += kit.part(KIT, "alert", text=message["text"], tone=tone)
    body = shown + draw(screen["layout"], screen, state) + over
    if screen.get("shown_as") == "modal":
        behind = ""
        parent = next((other for other in data["screens"] if other["id"] == screen.get("over")), None)
        if parent and not designed(parent):
            kept = dict(MARKS)
            MARKS.clear()
            behind = draw(parent["layout"], parent, {"key": "default"})
            MARKS.update(kept)
            frame = data["frames"][parent["frame"]]
            kind = frame.get("kind")
        body = behind + kit.part(KIT, "modal", title=screen.get("title") or "", note=screen.get("note") or "", close=bool(screen.get("close")),
                                 close_icon=icon("close"), width=int(screen["width"]) if screen.get("width") else 0, body=S(body))
    labels_of = [entry["label"] for entry in kit.nav_entries(frame)]
    current = screen.get("nav") or (labels_of[0] if labels_of else "")
    if screen.get("shown_as") == "modal" and screen.get("over"):
        current = next((other.get("nav") for other in data["screens"] if other["id"] == screen["over"]), None) or current
    drawn = kit.frame(KIT, frame, current, body, f"width:{width}px; min-height:{height}px; position:relative")     # a dialog covers the whole page
    # A frame with type or shape of its own is drawn under its class. A surface that does not scroll shows what fits:
    # the rest is cut off in the picture, as it is on the product, and the render says how much that is.
    under, fits = kit.frame_class(frame), fixed(frame, screen)
    if not under and not fits:
        return drawn
    return S(f'<div class="{" ".join(name for name in (under, "ui-surface" if fits else "") if name)}"'
             + (f' style="width:{width}px; height:{height}px; overflow:hidden"' if fits else "") + f">{drawn}</div>")


def states_of(screen: dict, labels: dict) -> list[dict]:
    return [{"key": "default", "name": labels["state_default"]}] + list(screen.get("states") or [])


def picture(path: Path) -> str:
    return f"data:{IMAGES[path.suffix.lower()]};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


FIT = 560     # px the columns of a table may ask for together: what a pane about 675 px wide shows


def table(headers: list[str], rows: list[str], mins: tuple = ()) -> str:
    """A table that keeps each column at least `mins` wide and scrolls sideways when the page is narrower."""
    total = sum(width for width in mins if width)
    if total > FIT:     # wider than a narrow window: keep the proportions, so the table is read without scrolling sideways
        mins = tuple(max(56, int(width * FIT / total)) if width else width for width in mins)
    head = "".join((f'<th style="min-width:{mins[index]}px">' if index < len(mins) and mins[index] else "<th>") + f"{html.escape(text)}</th>"
                   for index, text in enumerate(headers))
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


OWN: list = []     # the single requirement of the screen being rendered: said once in its basics, not on every row


def reqs_of(holder: dict) -> list:
    return [req for req in holder.get("requirements") or [] if req not in OWN]


def reqs_html(holder: dict) -> str:
    return "<br>".join(esc(ref(req)) for req in reqs_of(holder))


def asks_html(data: dict, holder: dict, labels: dict) -> str:
    return "".join(f'<span class="ask-line"><b>?</b> <code>{item["id"]}</code> {inline(item.get("question") or item.get("summary") or "")} '
                   f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, item.get("waiting_on") or [])))}</span></span>'
                   for item in waiting(data, holder))


def flow(data: dict, labels: dict) -> str:
    """Screens and the ways between them, laid out in columns by how far they are from an entry."""
    screens = {screen["id"]: screen for screen in data["screens"]}
    edges = moves_of(data)
    incoming = {target for _, target, _ in edges}
    depth: dict[str, int] = {}
    # Start from the screens nothing leads to; a group that only leads round in a circle starts at its first screen.
    for start in [ident for ident in screens if ident not in incoming] + list(screens):
        if start in depth:
            continue
        depth[start] = 0
        queue = [start]
        while queue:
            here = queue.pop(0)
            for source, target, _ in edges:
                if source == here and target not in depth:
                    depth[target] = depth[here] + 1
                    queue.append(target)
    columns: dict[int, list[str]] = {}
    for ident in screens:
        columns.setdefault(depth[ident], []).append(ident)
    box_w, gap_y = 190, 44
    names = {ident: wrap_wide(str(screen.get("name") or ""), box_w - 24, 13, 2) for ident, screen in screens.items()}
    box_h = 70 if any(len(lines) > 1 for lines in names.values()) else 54
    column_of = {ident: column for column, members in columns.items() for ident in members}
    row_of = {ident: row for members in columns.values() for row, ident in enumerate(members)}
    last = max(columns)
    # A label stands at the end of its line that it shares with the fewest others: where a way forward arrives (the ways
    # out of one screen leave from one point), and where a way back leaves. The space on that side of the screen is as
    # wide as the widest label in it.
    said = [wrap_wide(label, 170, 11, 2) for _, _, label in edges]
    space = [110.0] * (last + 2)                      # space[n] is to the left of column n; the last one is the right edge
    for (source, target, _), lines in zip(edges, said):
        wide = max((text_wide(line, 11) for line in lines), default=0) + 40
        back = column_of[target] < column_of[source]
        if column_of[target] != column_of[source]:
            beside = column_of[source] if back else column_of[target]
            space[beside] = max(space[beside], wide)
        else:
            space[column_of[source] + 1] = max(space[column_of[source] + 1], wide + box_w / 2 - 60)
    left = [30.0]
    for column in range(1, last + 1):
        left.append(left[-1] + box_w + space[column])
    position = {ident: (left[column_of[ident]], 40 + row_of[ident] * (box_h + gap_y)) for ident in screens}
    width = left[-1] + box_w + (space[last + 1] if space[last + 1] > 110 else 30)
    height = 80 + max(len(members) for members in columns.values()) * (box_h + gap_y) - gap_y
    out = [f'<svg class="flow" viewBox="0 0 {width:.0f} {height}" width="{width:.0f}" height="{height}" xmlns="http://www.w3.org/2000/svg" role="img">'
           '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           '<path d="M0 0L10 5L0 10z" fill="#5d6b78"/></marker></defs>']
    texts, taken = [], []
    for (source, target, _), lines in zip(edges, said):
        (x1, y1), (x2, y2) = position[source], position[target]
        apart = column_of[target] - column_of[source]
        anchor = "middle"
        if apart > 0:
            a, b = (x1 + box_w, y1 + box_h / 2 - 10), (x2, y2 + box_h / 2 - 10)
            lx, ly, anchor = b[0] - (20 if apart > 1 else 12), b[1] - 6, "end"
        elif apart < 0:
            a, b = (x1, y1 + box_h / 2 + 12), (x2 + box_w, y2 + box_h / 2 + 12)
            lx, ly, anchor = a[0] - (20 if apart < -1 else 12), a[1] + 15, "end"
        else:
            a, b = (x1 + box_w / 2 + 20, y1 + (box_h if y2 > y1 else 0)), (x2 + box_w / 2 + 20, y2 + (0 if y2 > y1 else box_h))
            lx, ly, anchor = a[0] + 8, (a[1] + b[1]) / 2 + 4, "start"
        if abs(apart) > 1:                            # past the screens in between: along the space above or below the rows, not through them
            side = 1 if apart > 0 else -1
            track = y2 - gap_y / 2 if apart > 0 else y2 + box_h + gap_y / 2
            path = (f"M{a[0]:.0f} {a[1]:.0f} H{a[0] + side * 14:.0f} V{track:.0f} H{b[0] - side * 14:.0f} V{b[1]:.0f} H{b[0]:.0f}")
        elif apart:
            middle = (a[0] + b[0]) / 2
            path = f"M{a[0]:.0f} {a[1]:.0f} C{middle:.0f} {a[1]:.0f} {middle:.0f} {b[1]:.0f} {b[0]:.0f} {b[1]:.0f}"
        else:
            path = f"M{a[0]:.0f} {a[1]:.0f} L{b[0]:.0f} {b[1]:.0f}"
        out.append(f'<path class="edge" d="{path}" marker-end="url(#arrow)"/>')
        if not lines:
            continue
        wide, tall = max(text_wide(line, 11) for line in lines), len(lines) * 13
        ly -= (len(lines) - 1) * 13 if apart > 0 else 0
        for _ in range(12):                           # two labels in one place: the later one moves away from the line, up or down
            box = (lx - (wide if anchor == "end" else 0), ly - 11, wide, tall)
            if not any(box[0] < other[0] + other[2] and other[0] < box[0] + box[2] and box[1] < other[1] + other[3] and other[1] < box[1] + box[3] for other in taken):
                break
            ly += -tall - 2 if apart > 0 else tall + 2
        taken.append(box)
        texts.append(f'<text class="elabel" x="{lx:.0f}" y="{ly:.0f}" text-anchor="{anchor}">'
                     + "".join(f'<tspan x="{lx:.0f}" dy="{13 if index else 0}">{esc(line)}</tspan>' for index, line in enumerate(lines)) + "</text>")
    for ident, (x, y) in position.items():
        screen = screens[ident]
        out.append(f'<a href="screen/{ident}/{ident}.html"><rect class="box {esc(screen.get("status"))}" x="{x:.0f}" y="{y}" width="{box_w}" height="{box_h}" rx="8"/>'
                   + "".join(f'<text class="name" x="{x + 12:.0f}" y="{y + 23 + index * 16}">{esc(line)}</text>' for index, line in enumerate(names[ident]))
                   + f'<text class="code" x="{x + 12:.0f}" y="{y + box_h - 13}">{ident}</text></a>')
    out += texts                                      # over the lines and the boxes, so that no label is hidden behind one
    out.append("</svg>")
    return "".join(out)


def text_wide(text: str, size: float = 11) -> float:
    return sum(1.0 if unicodedata.east_asian_width(char) in "WF" else 0.58 for char in str(text)) * size


def wrap_wide(text: str, width: float, size: float = 11, lines: int = 2) -> list[str]:
    """The text on lines no wider than the width, broken at spaces where it has them and between characters where a word is
    too long. What does not fit on the lines allowed ends with an ellipsis."""
    out, current = [], ""
    for word in str(text or "").split():
        parts = [word] if text_wide(word, size) <= width else list(word)
        for index, part in enumerate(parts):
            joined = current + (" " if current and (len(parts) == 1 or not index) else "") + part
            if current and text_wide(joined, size) > width:
                out.append(current)
                current = part
            else:
                current = joined
    if current:
        out.append(current)
    if len(out) > lines:
        out = out[:lines]
        while out[-1] and text_wide(out[-1] + "…", size) > width:
            out[-1] = out[-1][:-1]
        out[-1] = out[-1].rstrip() + "…"
    return out


RULES_OPEN = '<ul style="margin:0; padding-left:16px">'


def numbers_of(screen: dict) -> dict[str, str]:
    """The number each item and the letter each action carries, in the pictures and in the tables alike:
    in the order the layout shows them, so that a picture reads from top to bottom."""
    shown_items, shown_actions = placed(screen)
    order = [key for key, _ in shown_items] + [item["key"] for item in screen.get("items") or [] if item["key"] not in dict(shown_items)]
    marks = {f"item:{key}": str(number) for number, key in enumerate(order, 1)}
    order = [key for key, _ in shown_actions] + [action["key"] for action in screen.get("actions") or [] if action["key"] not in dict(shown_actions)]
    for number, key in enumerate(order):
        marks[f"action:{key}"] = (chr(ord("A") + number) if number < 26 else f"A{number - 25}")
    return marks


def transitions(data: dict, screen: dict) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """Where a screen is reached from, and where it leads: (screen id, action label, condition)."""
    came, goes = [], []
    for other in data["screens"]:
        for action in other.get("actions") or []:
            ways = [(action.get("to"), action.get("condition") or "")] + [
                (branch.get("to"), branch.get("when") or "") for branch in action.get("otherwise") or [] if isinstance(branch, dict)]
            for target, condition in ways:
                if not target:
                    continue
                if target == screen["id"] and other["id"] != screen["id"]:
                    came.append((other["id"], str(action.get("label") or ""), str(condition)))
                if other["id"] == screen["id"]:
                    goes.append((target, str(action.get("label") or ""), str(condition)))
    return came, goes


def bullets(entries) -> str:
    entries = [entry for entry in entries or [] if entry]
    return RULES_OPEN + "".join(f"<li>{inline(entry)}</li>" for entry in entries) + "</ul>" if entries else ""


def steps_html(entries) -> str:
    entries = [entry for entry in entries or [] if entry]
    return '<ol style="margin:0; padding-left:18px">' + "".join(f"<li>{inline(entry)}</li>" for entry in entries) + "</ol>" if entries else ""


def render_screen(data: dict, screen: dict, labels: dict, images: dict[str, list[tuple[str, str]]]) -> str:
    ident, status = screen["id"], screen.get("status", "draft")
    marks = numbers_of(screen)
    history = [entry for entry in screen.get("history") or [] if isinstance(entry, dict)]
    state_pill = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    person = lambda entry: f'{inline(entry.get("by", ""))} <span class="sub-inline">{esc(entry.get("date"))}</span>'
    OWN[:] = list(screen.get("requirements") or []) if len(screen.get("requirements") or []) == 1 else []
    count = [0]
    toc: list[tuple[int, str]] = []

    def sec(title: str, extra: str = "") -> str:
        count[0] += 1
        toc.append((count[0], title))
        return f'<h2 class="sec" id="{ident}-sec-{count[0]}"><span class="num">{count[0]}</span>{html.escape(title)}{extra}</h2>'

    out = [f'<section class="screen" id="{ident}"><h1 class="doc-title">{inline(screen["name"])} <span class="cc">{ident}</span></h1>'
           f'<p class="lead">{inline(screen["purpose"])}</p>', "\x00TOC"]
    if history:
        rows = [f'<tr><td class="nowrap">{esc(entry.get("date"))}</td><td class="nowrap">{html.escape(labels["hist_" + entry["kind"]]) if entry.get("kind") in ("new", "change") else ""}</td>'
                f'<td><ul class="bare">{"".join(f"<li>{inline(change)}</li>" for change in changes_of(entry))}</ul></td><td class="nowrap">{inline(entry.get("by", ""))}</td></tr>' for entry in reversed(history)]
        out.append(f'<details class="history"><summary>{html.escape(labels["history"])}<span class="count">{len(history)}</span></summary>'
                   + table([labels["date"], labels["hist_kind"], labels["change_text"], labels["by"]], rows, (100, 70, 420, 90)) + "</details>")

    # 1. What the document is about
    info: list[tuple[str, str]] = [
        (labels["status"], state_pill),
        (labels["confirmed_by"], f'{inline(screen.get("confirmed_by", ""))} <span class="sub-inline">{esc(screen.get("confirmed_on", ""))}</span>' if status == "confirmed" else ""),
        (labels["written_by"], person(history[0]) if history else ""), (labels["changed_by"], person(history[-1]) if len(history) > 1 else ""),
        (labels["version"], str(len(history)) if history else ""),
        (labels["actors"], inline(", ".join(map(str, screen.get("actors") or [])))),
        (labels["path"], inline(screen.get("path") or "")),
        (labels["shown_as"], (html.escape(labels["shown_modal"]) + (f' · <a class="ref" href="../{screen["over"]}/{screen["over"]}.html">{esc(ref(screen["over"]))}</a>' if screen.get("over") else ""))
         if screen.get("shown_as") == "modal" else ""),
        (labels["frame"], esc((data["frames"].get(screen.get("frame")) or {}).get("name") or (screen.get("design") or {}).get("tool") or "")),
        (labels["requirements"], "<br>".join(esc(ref(req)) for req in screen.get("requirements") or [])),
        (labels["processes"], " ".join(f"<code>{esc(ref)}</code>" for ref in screen.get("processes") or [])),
    ]
    built = screen.get("built") or {}
    if built:
        info.append((labels["built"], "<br>".join(f"<code>{esc(name)}</code>" for name in built.get("files") or [])
                     + f' <span class="sub-inline">{esc(built.get("read_on", ""))}</span>'))
        gaps = list(built.get("differs") or []) + [f'{part.get("what")}: {part.get("why")}' for part in built.get("parts") or []
                                                   if isinstance(part, dict) and str(part.get("at")) == "none"]
        if gaps:
            info.append((labels["built_differs"], "<ul style=\"margin:0; padding-left:18px\">"
                         + "".join(f"<li>{inline(text)}</li>" for text in gaps) + "</ul>"))
    out.append(sec(labels["basics"]) + '<div class="table-wrap basics"><table><tbody>' + "".join(f'<tr><th>{html.escape(name)}</th><td>{body}</td></tr>' for name, body in info if body)
               + "</tbody></table></div>" + asks_html(data, screen, labels))
    if screen.get("access"):
        rows = [f'<tr><td>{inline(entry.get("who"))}</td><td>{inline(entry.get("can"))}</td><td>{inline(entry.get("note") or "")}</td></tr>'
                for entry in screen["access"] if isinstance(entry, dict)]
        out.append(sec(labels["access"]) + table([labels["who"], labels["can"], labels["note"]], rows, (140, 240, 140)))

    # 2. The picture
    out.append(sec(labels["layout"]))
    if designed(screen):
        design = screen["design"]
        out.append(f'<p class="note">{html.escape(labels["design_from"])}: {inline(design.get("tool") or design["source"])}'
                   + (f' <a class="ref" href="{esc(design["ref"])}">{esc(design["ref"])}</a>' if design.get("ref") else "") + "</p>")
        for name in design.get("files") or []:
            out.append(f'<div class="mock"><div class="mock-bar"><b>{esc(name)}</b></div><div class="mock-stage">'
                       f'<img alt="{esc(screen["name"])}" src="{picture(screen["_path"].parent / name)}"></div></div>')
    else:
        states = states_of(screen, labels)
        shots = dict(images.get(ident, []))
        out.append(f'<p class="note">{html.escape(labels["layout_note"])}</p>')
        if len(states) > 1:
            out.append('<div class="statechips">' + "".join(
                f'<button type="button" class="{"on" if index == 0 else ""}" data-mock="{ident}-{state["key"]}">{inline(state["name"])}</button>'
                for index, state in enumerate(states)) + "</div>")
        for index, state in enumerate(states):
            name = ident + ("" if state["key"] == "default" else f"-{state['key']}")
            page = f"mock/{name}.html"
            shown = state["key"] + ".marked" if state["key"] + ".marked" in shots else state["key"]
            shot = shots[shown] if shown in shots else ""
            view = (f'<a href="{page}" target="_blank" rel="noopener"><img loading="lazy" alt="{esc(screen["name"])}: {esc(state["name"])}" src="{shot}"></a>'
                    if shot else f'<iframe loading="lazy" title="{esc(screen["name"])}" src="{page}"></iframe>')
            out.append(f'<div class="mock" id="{ident}-{state["key"]}"{" hidden" if index else ""}><div class="mock-bar"><b>{inline(state["name"])}</b>'
                       + (f'<span>{inline(state["note"])}</span>' if state.get("note") else "")
                       + f'<span style="margin-left:auto"><a class="ref" href="{page}" target="_blank" rel="noopener">{html.escape(labels["open_mock"])}</a>'
                       + (f' · <code>mock/{name}.png</code>' if state["key"] in shots else "") + f'</span></div><div class="mock-stage">{view}</div></div>')

    # 2b. What is shown in which condition
    shows = screen.get("shows") if isinstance(screen.get("shows"), dict) else None
    if shows:
        cases = [entry for entry in shows.get("cases") or [] if isinstance(entry, dict)]
        item_names = {item["key"]: item.get("label") for item in screen.get("items") or []}
        action_names = {action["key"]: action.get("label") for action in screen.get("actions") or []}
        head = f'<th style="min-width:130px">{html.escape(labels["shows_part"])}</th>' + "".join(
            f'<th class="center" style="min-width:84px">{inline(case.get("name"))}</th>' for case in cases)
        legend = "".join(f'<tr><td><b>{inline(case.get("name"))}</b></td><td>'
                         + (" ".join(f"<code>{esc(value)}</code>" for value in case.get("values") or []) or inline(case.get("when") or "")) + "</td></tr>" for case in cases)
        rows, notes = [], [str(entry) for entry in shows.get("notes") or []]
        for part in [entry for entry in shows.get("parts") or [] if isinstance(entry, dict)]:
            if part.get("item"):
                name = f'<b>{inline(item_names.get(part["item"], part["item"]))}</b><span class="sub">{html.escape(labels["item"])} <code>{esc(part["item"])}</code></span>'
            elif part.get("action"):
                name = f'<b>{inline(action_names.get(part["action"], part["action"]))}</b><span class="sub">{html.escape(labels["action"])} <code>{esc(part["action"])}</code></span>'
            else:
                name = f'<b>{inline(part.get("area"))}</b><span class="sub">{html.escape(labels["shows_area"])}</span>'
            cells = "".join(f'<td class="center"><span class="sw sw-{esc((part.get("in") or {}).get(case.get("key"), ""))}">{html.escape(labels.get("show_" + str((part.get("in") or {}).get(case.get("key"))), ""))}</span></td>' for case in cases)
            rows.append(f'<tr><td>{name}</td>{cells}</tr>')
            if part.get("note"):
                notes.append(f'{part.get("item") or part.get("action") or part.get("area")}: {part["note"]}')
        by = shows.get("by") if isinstance(shows.get("by"), dict) else None
        out.append(sec(labels["shows"]) + f'<p class="note">{html.escape(labels["shows_note"])}</p>'
                   + f'<div class="table-wrap"><table><thead><tr><th style="min-width:130px">{html.escape(labels["state"])}</th><th style="min-width:300px">{html.escape(labels["condition"])}'
                   + (f' <span class="sub-inline">{esc(ref(by.get("api")))} <code>{esc(by.get("field"))}</code></span>' if by else "") + f'</th></tr></thead><tbody>{legend}</tbody></table></div>'
                   + f'<div class="table-wrap" style="margin-top:14px"><table class="shows"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
                   + bullets(notes))

    # 3. What happens when the screen opens
    if screen.get("opening"):
        out.append(sec(labels["opening"]) + steps_html(screen["opening"]))

    # 4. Items
    items = screen.get("items") or []
    shown_items, shown_actions = placed(screen, labels["modal_word"])
    areas = dict(shown_items)
    need = f' <span class="pill must">{html.escape(labels["required"])}</span>'
    line = lambda label, value: f'<span class="sub"><b>{html.escape(label)}</b> {value}</span>'
    if items:
        rows = []
        last = None
        for item in sorted(items, key=lambda entry: int(marks["item:" + entry["key"]])):
            area = areas.get(item["key"], "")
            if area != last and (area or last is not None):
                rows.append(f'<tr><td class="group" colspan="5">{inline(area or labels["area_main"])}</td></tr>')
            last = area
            io = item.get("io") or ("out" if item.get("kind") in ("display", "badge", "link") else "in")
            options = ", ".join(map(str, item.get("options") or [])) or str(item.get("options_from") or "")
            size = " ".join(str(part) for part in ("" if (item.get("type") == "text" and item.get("kind") in ("input", "textarea", "password")) or (item.get("type") in ("integer", "decimal") and item.get("kind") == "number") or (item.get("type") == item.get("kind")) else labels.get("type_" + str(item.get("type")), item.get("type") or ""), f'({item["length"]})' if item.get("length") else "") if part)
            rules = (bullets(item.get("rules"))
                     + (line(labels["default"], inline(item["default"])) if item.get("default") is not None else "")
                     + (line(labels["format"], inline(item["format"])) if item.get("format") else "")
                     + (line(labels["options"], inline(options)) if options else "")
                     + (f'<span class="sub">{html.escape(set_name(item["_set"]))}</span>' if item.get("_set") else "")
                     + (line(labels["editable"], inline(item["editable"])) if item.get("editable") else "")
                     + (f'<span class="sub">{inline(item["note"])}</span>' if item.get("note") else "")
                     + ('<ul class="codes">' + "".join(f'<li><code>{esc(entry.get("code"))}</code><span class="arrowtxt">→</span>{inline(entry.get("label"))}'
                                                       + (f'<span class="sub-inline">{html.escape(labels["tone_" + entry["tone"]])}</span>' if entry.get("tone") and "tone_" + str(entry["tone"]) in labels else "") + "</li>"
                                                       for entry in item["values"] if isinstance(entry, dict)) + "</ul>" if isinstance(item.get("values"), list) else ""))
            rows.append(
                f'<tr><td class="center"><span class="mk">{marks["item:" + item["key"]]}</span></td>'
                f'<td><b>{inline(item.get("label"))}</b>{need if item.get("required") else ""}<span class="sub"><code>{esc(item["key"])}</code></span>'
                + (f'<span class="sub">{reqs_html(item)}</span>' if reqs_of(item) else "") + f'{asks_html(data, item, labels)}</td>'
                f'<td>{html.escape(kind_name(item, labels))}<span class="sub">{html.escape(labels["io_" + io])}{" · " + esc(size) if size else ""}</span></td>'
                f'<td>{rules}</td>'
                f'<td class="brk">{inline(item.get("source") or "")}'
                + (f'<span class="sub">{esc(ref(item["from"].get("api")))} <code>{esc(item["from"].get("field"))}</code></span>' if isinstance(item.get("from"), dict) else "")
                + '</td></tr>')
        out.append(sec(labels["items"]) + table([labels["no"], labels["item"], labels["kind"], labels["rules"], labels["data_source"]], rows, (40, 150, 84, 200, 130)))

    # 5. Actions
    messages = {entry["key"]: entry for entry in screen.get("messages") or []}
    checks = {entry["key"]: entry for entry in screen.get("checks") or [] if isinstance(entry, dict)}
    actions = screen.get("actions") or []
    if actions:
        rows = []
        action_areas = dict(shown_actions)
        for action in sorted(actions, key=lambda entry: list(marks).index("action:" + entry["key"])):
            leads = [f'<a class="ref" href="../{action["to"]}/{action["to"]}.html">{esc(ref(action["to"]))}</a>'] if action.get("to") else []
            leads += [f'{inline(branch.get("when", ""))}: ' + (f'<a class="ref" href="../{branch["to"]}/{branch["to"]}.html">{esc(ref(branch["to"]))}</a>' if branch.get("to") else inline(branch.get("stays", "")))
                      for branch in action.get("otherwise") or []]
            if isinstance(action.get("api"), dict):
                leads.append(f'{html.escape(labels["api_calls"])}: <a class="ref" href="#{ident}-call-{esc(action["key"])}">{esc(ref(action["api"].get("id")))}</a>')
            does = f'<b>{inline(action.get("does"))}</b>' + steps_html(action.get("steps"))
            if action.get("trigger"):
                does += line(labels["trigger"], inline(action["trigger"]))
            if action.get("condition"):
                does += line(labels["condition"], inline(action["condition"]))
            if action.get("checks"):
                does += line(labels["checks"], " ".join(f"<code>{esc(key)}</code>" for key in action["checks"]))
            if action.get("calls"):
                does += line(labels["calls"], ", ".join(inline(call) for call in action["calls"]))
            shown = "".join(f'<span class="msgline"><code>{esc(key)}</code> {inline((messages.get(key) or {}).get("text", ""))}</span>' for key in action.get("messages") or [])
            rows.append(f'<tr><td class="center"><span class="mk act">{marks["action:" + action["key"]]}</span></td>'
                        f'<td><b>{inline(action.get("label"))}</b><span class="sub"><code>{esc(action["key"])}</code></span>'
                        + (f'<span class="sub">{inline(action_areas[action["key"]])}</span>' if action_areas.get(action["key"]) else "")
                        + (f'<span class="sub">{reqs_html(action)}</span>' if reqs_of(action) else "")
                        + f'{asks_html(data, action, labels)}</td>'
                        f'<td>{does}</td><td>{"<br>".join(leads)}{shown}</td></tr>')
        out.append(sec(labels["actions"]) + table([labels["no"], labels["action"], labels["does"], labels["leads_to"]], rows, (40, 140, 240, 170)))

    # 5b. API calls
    calls = calls_of(screen)
    if calls:
        import os
        own_messages = {**{entry["key"]: entry for entry in data["project"].get("messages") or [] if isinstance(entry, dict) and entry.get("key")}, **messages}
        labels_of = {action["key"]: action.get("label") for action in actions}
        out.append(sec(labels["api_calls"]) + f'<p class="note">{html.escape(labels["api_calls_note"])}</p>')
        for place, key, call in calls:
            facts = api_facts(data, call.get("id")) or {}
            link = esc(ref(call.get("id")))
            if facts and data["api_root"]:
                target = os.path.relpath((data["api_root"] / "detail" / facts["id"] / (facts["id"] + ".html")).resolve(), (data["root"] / "screen" / ident).resolve())
                link = f'<a class="ref" href="{esc(Path(target).as_posix())}">{esc(ref(facts["id"]))}</a>'
            starts = f'{html.escape(labels["action"])} <b>{inline(labels_of.get(key, key))}</b>' if key else inline(call.get("when") or labels["on_open"])
            head = f'{starts} <span class="arrowtxt">→</span> {link}' + (f' <code>{esc(facts["method"])} {esc(facts["path"])}</code>' if facts.get("method") else "")
            block = f'<div class="apicall" id="{ident}-call-{esc(key) if key else "open"}"><h3 class="apicall-h">{head}</h3>'
            sends = [entry for entry in call.get("sends") or [] if isinstance(entry, dict)]
            if sends:
                rows = [f'<tr><td><code>{esc(entry.get("to"))}</code></td><td>{inline(entry.get("from") or "")}</td></tr>' for entry in sends]
                block += table([labels["api_sends_to"], labels["api_sends_from"]], rows, (150, 380))
            limit = wait_of(data, call)
            if call.get("waiting") or limit is not None:
                block += '<div class="table-wrap basics"><table><tbody>' + (f'<tr><th>{html.escape(labels["api_waiting"])}</th><td>{bullets(call["waiting"]) if isinstance(call["waiting"], list) else inline(call["waiting"])}</td></tr>' if call.get("waiting") else "") \
                    + (f'<tr><th>{html.escape(labels["api_wait_max"])}</th><td>{html.escape(str(labels["seconds"]).format(format(limit, "g")))}</td></tr>' if limit is not None else "") + "</tbody></table></div>"
            rows = []
            for result in [entry for entry in call.get("results") or [] if isinstance(entry, dict)]:
                on = str(result.get("on"))
                if on in facts.get("success", {}):
                    answer, meaning = f'<code>{esc(on)}</code>', labels["api_success"]
                elif on in facts.get("errors", {}):
                    answer, meaning = f'<code>{esc(facts["errors"][on].get("status"))} {esc(on)}</code>', str(facts["errors"][on].get("title") or "")
                else:
                    answer, meaning = f'<b>{html.escape(labels.get("api_on_" + on, on))}</b>', ""
                shown = result.get("message")
                kind, value = after_of(data, result)
                after = (f'<a class="ref" href="../{value}/{value}.html">{esc(ref(value))}</a>' if kind == "to" else
                         bullets(value) if isinstance(value, list) else inline(value) + (f' <span class="pill">{html.escape(labels["common_mark"])}</span>' if kind == "common" else ""))
                does = (bullets(result.get("does")) if isinstance(result.get("does"), list) else inline(result.get("does") or ""))
                rows.append(f'<tr><td>{answer}<span class="sub">{inline(meaning)}</span>' + (line(labels["condition"], inline(result["when"])) if result.get("when") else "") + f'</td><td>{does}'
                            + (f'<span class="msgline"><code>{esc(shown)}</code> {inline((own_messages.get(shown) or {}).get("text", ""))}</span>' if shown else "")
                            + f'</td><td>{after}</td></tr>')
            if rows:
                block += table([labels["api_answer"], labels["api_screen_does"], labels["api_after"]], rows, (180, 210, 200))
            out.append(block + asks_html(data, call, labels) + "</div>")

    # 6. Checks
    def check_rule(check: dict) -> str:
        same = check.get("same_as") if isinstance(check.get("same_as"), dict) else None
        if not same:
            return inline(check.get("rule"))
        rule = (api_facts(data, same.get("api")) or {}).get("rules", {}).get(str(same.get("field")), "")
        return (inline(rule or check.get("rule") or "") + f'<span class="sub">{html.escape(labels["same_as"])} {esc(ref(same.get("api")))} <code>{esc(same.get("field"))}</code></span>')

    if checks:
        rows = [f'<tr><td><b>{inline(", ".join(str(next((item.get("label") for item in items if item["key"] == name), name)) for name in check.get("items") or []))}</b>'
                f'<span class="sub"><code>{esc(key)}</code></span>' + (f'<span class="sub">{reqs_html(check)}</span>' if reqs_of(check) else "") + "</td>"
                f'<td>{check_rule(check)}</td><td>{inline(check.get("when") or "")}</td>'
                f'<td>{"<code>" + esc(check["message"]) + "</code> " + inline((messages.get(check["message"]) or {}).get("text", "")) if check.get("message") else ""}</td></tr>'
                for key, check in checks.items()]
        out.append(sec(labels["checks"]) + table([labels["items"], labels["rule"], labels["checked_when"], labels["message_shown"]], rows, (130, 190, 120, 180)))

    # 7. Messages
    if messages:
        on_field = {check.get("message") for check in checks.values()} | {name for state in screen.get("states") or [] for name in (state.get("errors") or {}).values()}
        rows = [f'<tr><td><code>{esc(message["key"])}</code></td>'
                f'<td>{html.escape(labels["where_" + (message.get("where") or ("field" if message["key"] in on_field else "top"))])}<span class="sub">{html.escape(labels["tone_" + message.get("tone", "info")])}</span></td>'
                f'<td>{inline(message["text"])}</td><td>{inline(message.get("when") or "")}</td></tr>' for message in messages.values()]
        out.append(sec(labels["messages"])
                   + table([labels["id"], labels["shown_how"], labels["text"], labels["shown_when"]], rows, (110, 90, 220, 190)))
    if data["project"].get("messages") or data["project"].get("rules"):
        out.append(f'<p class="note">{html.escape(labels["common_ref"])} <a class="ref" href="../../screens.html">{esc(data["project"]["title"])}</a></p>')

    # 8. Where it is reached from and where it leads
    came, goes = transitions(data, screen)
    if came or goes or screen.get("entry"):
        rows = [f'<tr><td class="center">{html.escape(labels["from"])}</td><td>{inline(screen["entry"])}</td><td></td><td></td></tr>'] if screen.get("entry") and not came else []
        rows += [f'<tr><td class="center">{html.escape(labels["from"])}</td><td><a class="ref" href="../{other}/{other}.html">{esc(ref(other))}</a></td>'
                 f'<td>{inline(label)}</td><td>{inline(condition)}</td></tr>' for other, label, condition in came]
        rows += [f'<tr><td class="center">{html.escape(labels["to"])}</td><td><a class="ref" href="../{other}/{other}.html">{esc(ref(other))}</a></td>'
                 f'<td>{inline(label)}</td><td>{inline(condition)}</td></tr>' for other, label, condition in goes]
        out.append(sec(labels["transitions"]) + table(
            [labels["direction"], labels["screen"], labels["action"], labels["condition"]], rows, (60, 220, 140, 180)))

    # 9. What still waits, and notes
    waits = all_waiting(data, screen)
    if waits:
        rows = [f'<tr><td class="code nowrap">{item["id"]}</td><td><b>{inline(item.get("title", ""))}</b><span class="sub">'
                f'{inline(item.get("question") or item.get("summary") or "")}</span></td><td><code>{esc(where)}</code></td>'
                f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for item, where in waits]
        out.append(sec(labels["open_title"], f' <span class="pill stage-draft">{len(rows)}</span>')
                   + table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]], rows, (80, 280, 100, 140)))
    if screen.get("notes"):
        out.append(sec(labels["notes"]) + bullets(screen["notes"]))
    out.append("</section>")
    nav = '<nav class="toc">' + "".join(f'<a href="#{ident}-sec-{number}"><b>{number}</b>{html.escape(title)}</a>' for number, title in toc) + "</nav>"
    return "".join(out).replace("\x00TOC", nav)


def render(data: dict, labels: dict, images: dict) -> str:
    OWN[:] = []
    project = data["project"]
    confirmed = sum(1 for screen in data["screens"] if screen.get("status") == "confirmed")
    waits: dict[str, tuple[dict, list[str]]] = {}
    for screen in data["screens"]:
        for item, where in all_waiting(data, screen):
            waits.setdefault(item["id"], (item, []))[1].append(screen["id"] + (f":{where}" if where else ""))
    rows = [f'<tr><td class="code nowrap"><a class="ref" href="screen/{screen["id"]}/{screen["id"]}.html">{screen["id"]}</a></td><td><b>{inline(screen["name"])}</b>'
            f'<span class="sub">{inline(screen["purpose"])}</span></td>'
            f'<td class="center"><span class="pill stage-{screen.get("status", "draft")}">{html.escape(labels["status_" + screen.get("status", "draft")])}</span>'
            + (f'<span class="sub">{html.escape(labels["frame"])}: {esc(screen.get("frame") or (screen.get("design") or {}).get("source"))}</span>'
               if screen.get("frame") or (screen.get("design") or {}).get("source") else "") + "</td>"
            f'<td>{reqs_html(screen)}</td><td class="center">{len(all_waiting(data, screen)) or ""}</td></tr>' for screen in data["screens"]]
    overview = (f'<p class="note">{html.escape(labels["overview_note"])}</p>' + table(
        [labels["id"], labels["screen"], labels["status"], labels["requirements"], labels["waiting"]], rows, (110, 220, 90, 200, 50)))
    common = [entry for entry in project.get("messages") or [] if isinstance(entry, dict)]
    if common:
        rows = [f'<tr><td><code>{esc(entry.get("key"))}</code><span class="sub">{html.escape(labels["tone_" + entry.get("tone", "info")])} · '
                f'{html.escape(labels["where_" + (entry.get("where") or "top")])}</span></td><td>{inline(entry.get("text"))}</td>'
                f'<td>{inline(entry.get("when") or "")}</td><td>{inline(entry.get("then") or "")}</td></tr>' for entry in common]
        overview += (f'<h2 class="sec-h">{html.escape(labels["common_messages"])}</h2><p class="note">{html.escape(labels["common_note"])}</p>'
                     + table([labels["id"], labels["text"], labels["shown_when"], labels["then"]], rows, (130, 230, 180, 180)))
    rules = [entry for entry in project.get("rules") or [] if isinstance(entry, dict)]
    if rules or isinstance(project.get("wait_seconds"), (int, float)):
        rows = [f'<tr><td><b>{inline(entry.get("title"))}</b></td><td>{inline(entry.get("rule"))}</td></tr>' for entry in rules]
        if isinstance(project.get("wait_seconds"), (int, float)):
            rows.append(f'<tr><td><b>{html.escape(labels["api_wait_max"])}</b></td><td>{html.escape(str(labels["seconds"]).format(format(project["wait_seconds"], "g")))}</td></tr>')
        overview += (f'<h2 class="sec-h">{html.escape(labels["common_rules"])}</h2><p class="note">{html.escape(labels["common_rules_note"])}</p>'
                     + table([labels["title"], labels["rule"]], rows, (200, 520)))
    flow_tab = f'<p class="note">{html.escape(labels["flow_note"])}</p><div class="diagram">{flow(data, labels)}</div>'
    trace = []
    if waits:
        rows = [f'<tr><td class="code nowrap">{ident}</td><td><b>{inline(item.get("title", ""))}</b><span class="sub">'
                f'{inline(item.get("question") or item.get("summary") or "")}</span></td><td>{esc(", ".join(places))}</td>'
                f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for ident, (item, places) in sorted(waits.items())]
        trace.append(f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} <span class="pill stage-draft">{len(rows)}</span></h2>'
                     f'<p class="note">{html.escape(labels["open_note"])}</p>'
                     + table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]], rows, (80, 280, 160, 140)) + "</div>")
    by_req: dict[str, list[str]] = {}
    for screen in data["screens"]:
        for req in screen.get("requirements") or []:
            by_req.setdefault(req, []).append(screen["id"])
    skipped = {entry.get("id"): entry.get("reason") for entry in project.get("no_screen") or [] if isinstance(entry, dict)}
    rows = []
    for ident in sorted(set(by_req) | {key for key, value in data["requirements"].items() if value.get("category") == "functional"}):
        requirement = data["requirements"].get(ident, {})
        if requirement.get("status") == "retired":
            continue
        answer = (" ".join(f'<a class="ref" href="screen/{screen}/{screen}.html">{screen}</a>' for screen in by_req.get(ident, []))
                  or (f'<span class="sub">{html.escape(labels["no_screen"])}: {inline(skipped[ident])}</span>' if ident in skipped
                      else f'<span class="pill status-waiting">{html.escape(labels["unserved"])}</span>'))
        rows.append(f'<tr><td class="code nowrap">{esc(ident)}</td><td>{inline(requirement.get("title", ""))}</td><td>{answer}</td></tr>')
    trace.append(f'<h2 class="sec-h">{html.escape(labels["trace_title"])}</h2>' + table([labels["requirement"], labels["title"], labels["screens"]], rows, (110, 240, 220)))
    count = len(waits)
    sections = [("overview", labels["overview"], overview), ("flow", labels["flow"], flow_tab),
                ("trace", labels["trace"], "".join(trace))]
    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{count}</span>' if key == "trace" and count else "") + "</button>"
                      for key, title, _ in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>'
        for key, title, body in sections)
    meta = (f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project["summary"])}</dd>'
            f'<dt>{html.escape(labels["screen"])}</dt><dd class="wide">{len(data["screens"])} ({html.escape(labels["status_confirmed"])} {confirmed})</dd>')
    return (f'<!doctype html>\n<html lang="{esc(project["lang"])}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(project["title"])}</title>\n'
            f'<style>{CSS}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{html.escape(labels["document"])}</p>\n<h1>{esc(project["title"])}</h1>\n<dl class="meta">{meta}</dl>\n{tabs}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def render_screen_page(data: dict, screen: dict, labels: dict, images: dict) -> str:
    """The design document of one screen: a page of its own."""
    project = data["project"]
    return (f'<!doctype html>\n<html lang="{esc(project["lang"])}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(screen["id"])} {esc(screen["name"])}</title>\n'
            f'<style>{CSS}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{esc(project["title"])} · {html.escape(labels["document_one"])}<a class="backbtn" href="../../screens.html">← {html.escape(labels["back"])}</a></p>\n'
            f'{render_screen(data, screen, labels, images)}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def render_screen_md(data: dict, screen: dict, labels: dict, images: dict) -> str:
    """The whole screen as Markdown: everything the HTML says, so that somebody can build from this file alone."""
    cell = lambda text: str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")
    join = lambda entries: "<br>".join(str(entry) for entry in entries or [])
    table_md = lambda heads, rows: ["| " + " | ".join(heads) + " |", "|" + " --- |" * len(heads)] + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows] + [""]
    OWN[:] = list(screen.get("requirements") or []) if len(screen.get("requirements") or []) == 1 else []
    history = [entry for entry in screen.get("history") or [] if isinstance(entry, dict)]
    status = screen.get("status", "draft")
    names = {other["id"]: other.get("name", "") for other in data["screens"]}
    out = [f"# {screen['id']} {screen['name']}", "", f"<!-- {labels['generated']} -->", "", str(screen["purpose"]), ""]
    if history:
        out += [f"## {labels['history']}", ""] + table_md([labels["date"], labels["hist_kind"], labels["change_text"], labels["by"]],
                [[entry.get("date"), labels["hist_" + entry["kind"]] if entry.get("kind") in ("new", "change") else "", join(changes_of(entry)), entry.get("by", "")] for entry in reversed(history)])
    out += [f"## {labels['basics']}", ""]
    facts = [(labels["status"], labels["status_" + status]),
             (labels["confirmed_by"], f"{screen.get('confirmed_by', '')} ({screen.get('confirmed_on', '')})" if status == "confirmed" else ""),
             (labels["written_by"], f"{history[0].get('by', '')} ({history[0].get('date')})" if history else ""),
             (labels["changed_by"], f"{history[-1].get('by', '')} ({history[-1].get('date')})" if len(history) > 1 else ""),
             (labels["actors"], ", ".join(map(str, screen.get("actors") or []))), (labels["path"], str(screen.get("path") or "")),
             (labels["requirements"], ", ".join(ref(req) for req in screen.get("requirements") or []))]
    built = screen.get("built") or {}
    if built:
        facts.append((labels["built"], ", ".join(f"`{name}`" for name in built.get("files") or []) + f" ({built.get('read_on', '')})"))
        facts.append((labels["built_differs"], "; ".join(list(map(str, built.get("differs") or [])) + [
            f"{part.get('what')}: {part.get('why')}" for part in built.get("parts") or [] if isinstance(part, dict) and str(part.get("at")) == "none"])))
    out += [f"- **{name}**: {value}" for name, value in facts if value] + [""]
    held: dict[str, tuple[dict, list[str]]] = {}
    for item, where in all_waiting(data, screen):
        held.setdefault(item["id"], (item, []))[1].append(where)
    if held:
        out += [f"## {labels['open_title']}", "", labels["open_note"], ""]
        out += table_md([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]],
                        [[f"`{ident}`", f"**{item.get('title', '')}**<br>{item.get('question') or item.get('summary') or ''}",
                          ", ".join(f"`{place}`" for place in places if place), ", ".join(map(str, item.get("waiting_on") or []))] for ident, (item, places) in sorted(held.items())])
    if screen.get("access"):
        out += [f"## {labels['access']}", ""] + table_md([labels["who"], labels["can"], labels["note"]], [[entry.get("who"), entry.get("can"), entry.get("note") or ""] for entry in screen["access"] if isinstance(entry, dict)])
    state_names = {str(state.get("key")): str(state.get("name") or state.get("key")) for state in screen.get("states") or [] if isinstance(state, dict)}
    shots = [f"![{screen['name']}: {state_names.get(key.replace('.marked', ''), labels['state_default'] if key.replace('.marked', '') == 'default' else key.replace('.marked', ''))}]({link})" for key, link in images.get(screen["id"], [])
             if key.endswith(".marked") or key + ".marked" not in dict(images.get(screen["id"], []))]
    if shots:
        out += [f"## {labels['layout']}", ""] + shots + [""]
    shows = screen.get("shows") if isinstance(screen.get("shows"), dict) else None
    if shows:
        cases = [entry for entry in shows.get("cases") or [] if isinstance(entry, dict)]
        by = shows.get("by") if isinstance(shows.get("by"), dict) else None
        out += [f"## {labels['shows']}", "", labels["shows_note"] + (f" {labels['shows_by']} {by.get('api')} `{by.get('field')}`" if by else ""), ""]
        out += table_md([labels["id"], labels["state"], labels["condition"]], [[f"`{case.get('key')}`", case.get("name"), " ".join(f"`{value}`" for value in case.get("values") or []) or case.get("when") or ""] for case in cases])
        rows = []
        for part in [entry for entry in shows.get("parts") or [] if isinstance(entry, dict)]:
            name = (f"{labels['item']} `{part['item']}`" if part.get("item") else f"{labels['action']} `{part['action']}`" if part.get("action") else f"{labels['shows_area']} {part.get('area')}")
            rows.append([name + (f"<br>{part['note']}" if part.get("note") else "")] + [labels.get("show_" + str((part.get("in") or {}).get(case.get("key"))), "") for case in cases])
        out += table_md([labels["shows_part"]] + [str(case.get("name")) for case in cases], rows)
        out += [f"- {entry}" for entry in shows.get("notes") or []] + ([""] if shows.get("notes") else [])
    if screen.get("opening"):
        out += [f"## {labels['opening']}", ""] + [f"{number}. {entry}" for number, entry in enumerate(screen["opening"], 1)] + [""]
    items = [item for item in screen.get("items") or [] if isinstance(item, dict)]
    if items:
        rows = []
        marks = numbers_of(screen)
        areas = dict(placed(screen, labels["modal_word"])[0])
        for item in sorted(items, key=lambda entry: int(marks.get("item:" + str(entry.get("key")), 9999))):
            number = marks.get("item:" + str(item.get("key")), "")
            io = item.get("io") or ("out" if item.get("kind") in ("display", "badge", "link") else "in")
            size = " ".join(str(part) for part in ("" if (item.get("type") == "text" and item.get("kind") in ("input", "textarea", "password")) or (item.get("type") in ("integer", "decimal") and item.get("kind") == "number") or (item.get("type") == item.get("kind")) else labels.get("type_" + str(item.get("type")), item.get("type") or ""), f"({item['length']})" if item.get("length") else "") if part)
            options = ", ".join(map(str, item.get("options") or [])) or str(item.get("options_from") or "")
            rules = list(map(str, item.get("rules") or [])) + ([f"{labels['options']}: {options}"] if options else []) + ([f"{labels['format']}: {item['format']}"] if item.get("format") else []) \
                + ([f"{labels['editable']}: {item['editable']}"] if item.get("editable") else []) + ([str(item["note"])] if item.get("note") else []) \
                + [f"`{entry.get('code')}` → {entry.get('label')}" for entry in item.get("values") or [] if isinstance(entry, dict)]
            source = "<br>".join(part for part in (str(item.get("source") or ""), f"{item['from'].get('api')} `{item['from'].get('field')}`" if isinstance(item.get("from"), dict) else "") if part)
            rows.append([number, areas.get(item["key"]) or labels["area_main"], f"{item.get('label')} (`{item['key']}`)", labels["io_" + io], " ".join(part for part in (kind_name(item, labels), size) if part), "●" if item.get("required") else "",
                         item.get("default") if item.get("default") is not None else "", join(rules), source, ", ".join(ref(req) for req in reqs_of(item))])
        out += [f"## {labels['items']}", ""] + table_md([labels["no"], labels["shows_area"], labels["item"], labels["io"], labels["kind"], labels["required"], labels["default"], labels["rules"], labels["data_source"], labels["requirements"]], rows)
    messages = {entry["key"]: entry for entry in screen.get("messages") or [] if isinstance(entry, dict) and entry.get("key")}
    actions = [action for action in screen.get("actions") or [] if isinstance(action, dict)]
    if actions:
        out += [f"## {labels['actions']}", ""]
        action_marks = numbers_of(screen)
        for action in sorted(actions, key=lambda entry: list(action_marks).index("action:" + str(entry["key"])) if "action:" + str(entry["key"]) in action_marks else 9999):
            out += [f"### {action_marks.get('action:' + str(action['key']), '')} {action.get('label')} (`{action['key']}`)".replace("###  ", "### "), "", str(action.get("does") or ""), ""]
            lines = [(labels["trigger"], str(action.get("trigger") or "")), (labels["condition"], str(action.get("condition") or "")),
                     (labels["checks"], " ".join(f"`{key}`" for key in action.get("checks") or [])), (labels["calls"], ", ".join(map(str, action.get("calls") or []))),
                     (labels["leads_to"], f"{action['to']} {names.get(action['to'], '')}".strip() if action.get("to") else ""),
                     (labels["messages"], " ".join(f"`{key}`" for key in action.get("messages") or [])), (labels["requirements"], ", ".join(ref(req) for req in reqs_of(action)))]
            out += [f"- **{name}**: {value}" for name, value in lines if value]
            out += [f"- {branch.get('when', '')}: {branch.get('to') or branch.get('stays', '')}" for branch in action.get("otherwise") or [] if isinstance(branch, dict)]
            if action.get("steps"):
                out += [""] + [f"{number}. {entry}" for number, entry in enumerate(action["steps"], 1)]
            out.append("")
    calls = calls_of(screen)
    if calls:
        every = {**{entry["key"]: entry for entry in data["project"].get("messages") or [] if isinstance(entry, dict) and entry.get("key")}, **messages}
        labels_of = {action["key"]: action.get("label") for action in actions}
        out += [f"## {labels['api_calls']}", ""]
        for place, key, call in calls:
            facts = api_facts(data, call.get("id")) or {}
            starts = f"{labels['action']} {labels_of.get(key, key)}" if key else str(call.get("when") or labels["on_open"])
            out += [f"### {starts} → {call.get('id')} {facts.get('title', '')}".rstrip(), ""]
            if facts.get("method"):
                out += [f"`{facts['method']} {facts['path']}`", ""]
            sends = [entry for entry in call.get("sends") or [] if isinstance(entry, dict)]
            if sends:
                out += table_md([labels["api_sends_to"], labels["api_sends_from"]], [[f"`{entry.get('to')}`", entry.get("from") or ""] for entry in sends])
            limit = wait_of(data, call)
            if call.get("waiting") or limit is not None:
                out += ([f"- **{labels['api_waiting']}**: {join(call['waiting']) if isinstance(call['waiting'], list) else call['waiting']}"] if call.get("waiting") else []) \
                    + ([f"- **{labels['api_wait_max']}**: {str(labels['seconds']).format(format(limit, 'g'))}"] if limit is not None else []) + [""]
            rows = []
            for result in [entry for entry in call.get("results") or [] if isinstance(entry, dict)]:
                on = str(result.get("on"))
                if on in facts.get("success", {}):
                    answer = f"`{on}` {labels['api_success']}"
                elif on in facts.get("errors", {}):
                    answer = f"`{facts['errors'][on].get('status')} {on}` {facts['errors'][on].get('title') or ''}"
                else:
                    answer = str(labels.get("api_on_" + on, on))
                shown = result.get("message")
                kind, value = after_of(data, result)
                after = f"{value} {names.get(value, '')}".strip() if kind == "to" else join(value) if isinstance(value, list) else value + (f" ({labels['common_mark']})" if kind == "common" else "")
                rows.append([answer, result.get("when") or "", join(result["does"]) if isinstance(result.get("does"), list) else result.get("does") or "", f"`{shown}` {(every.get(shown) or {}).get('text', '')}" if shown else "", after])
            if rows:
                out += table_md([labels["api_answer"], labels["condition"], labels["api_screen_does"], labels["message_shown"], labels["api_after"]], rows)
    checks = [check for check in screen.get("checks") or [] if isinstance(check, dict)]

    def rule_md(check: dict) -> str:
        same = check.get("same_as") if isinstance(check.get("same_as"), dict) else None
        if not same:
            return str(check.get("rule") or "")
        rule = (api_facts(data, same.get("api")) or {}).get("rules", {}).get(str(same.get("field")), "") or str(check.get("rule") or "")
        return f"{rule} ({labels['same_as']} {same.get('api')} `{same.get('field')}`)"

    if checks:
        out += [f"## {labels['checks']}", ""] + table_md([labels["id"], labels["items"], labels["rule"], labels["checked_when"], labels["message_shown"]],
                [[f"`{check.get('key')}`", ", ".join(map(str, check.get("items") or [])), rule_md(check), check.get("when") or "", f"`{check['message']}` {(messages.get(check['message']) or {}).get('text', '')}" if check.get("message") else ""] for check in checks])
    if messages:
        out += [f"## {labels['messages']}", ""] + table_md([labels["id"], labels["tone"], labels["shown_how"], labels["text"], labels["shown_when"]],
                [[f"`{message['key']}`", labels["tone_" + message.get("tone", "info")], labels["where_" + (message.get("where") or "top")], message.get("text"), message.get("when") or ""] for message in messages.values()])
        if data["project"].get("messages"):
            out += [labels["common_note"], ""]
    states = [state for state in screen.get("states") or [] if isinstance(state, dict)]
    if states:
        out += [f"## {labels['states']}", ""] + table_md([labels["id"], labels["state"], labels["messages"], labels["note"]],
                [[f"`{state.get('key')}`", state.get("name"), " ".join(f"`{key}`" for key in state.get("show") or []), state.get("note") or ""] for state in states])
    if screen.get("notes"):
        out += [f"## {labels['notes']}", ""] + [f"- {entry}" for entry in screen["notes"]] + [""]
    text = "\n".join(out).rstrip() + "\n"
    head, _, rest = text.partition("\n")
    return head + "\n" + "`".join(part if index % 2 else md_named(part) for index, part in enumerate(rest.split("`")))


def md_named(text: str) -> str:
    """In Markdown an id is often followed by its name ('SCR-ORD-010 Order list'): both forms become 'Order list (SCR-ORD-010)'."""
    text = IDENT.sub(lambda match: ref(match.group(1)), text)
    for ident, name in NAMES.items():
        if name and ident in text:
            text = re.sub(re.escape(ref(ident)) + " " + re.escape(name) + r"(?![A-Za-z0-9])", lambda _: ref(ident), text)
    return text


def render_md(data: dict, labels: dict, images: dict) -> str:
    OWN[:] = []
    project = data["project"]
    cell = lambda text: str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project["summary"]), "",
           f"| {labels['id']} | {labels['screen']} | {labels['status']} | {labels['requirements']} |", "| --- | --- | --- | --- |"]
    out += [f"| [`{screen['id']}`](screen/{screen['id']}/{screen['id']}.md) | {cell(screen['name'])} | {labels['status_' + screen.get('status', 'draft')]} | "
            f"{' '.join(f'`{req}`' for req in screen.get('requirements') or [])} |" for screen in data["screens"]]
    table_md = lambda heads, rows: ["| " + " | ".join(heads) + " |", "|" + " --- |" * len(heads)] + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows] + [""]
    common = [entry for entry in project.get("messages") or [] if isinstance(entry, dict)]
    if common:
        out += ["", f"## {labels['common_messages']}", "", labels["common_note"], ""]
        out += table_md([labels["id"], labels["tone"], labels["shown_how"], labels["text"], labels["shown_when"], labels["then"]],
                        [[f"`{entry.get('key')}`", labels["tone_" + entry.get("tone", "info")], labels["where_" + (entry.get("where") or "top")],
                          entry.get("text"), entry.get("when") or "", entry.get("then") or ""] for entry in common])
    rules = [[entry.get("title"), entry.get("rule")] for entry in project.get("rules") or [] if isinstance(entry, dict)]
    if isinstance(project.get("wait_seconds"), (int, float)):
        rules.append([labels["api_wait_max"], str(labels["seconds"]).format(format(project["wait_seconds"], "g"))])
    if rules:
        out += ["", f"## {labels['common_rules']}", "", labels["common_rules_note"], ""] + table_md([labels["title"], labels["rule"]], rules)
    moves = [[ref(source), label, ref(target)] for source, target, label in moves_of(data)]
    if moves:
        out += ["", f"## {labels['flow']}", ""] + table_md([labels["screen"], labels["action"], labels["leads_to"]], moves)
    waits: dict[str, tuple[dict, list[str]]] = {}
    for screen in data["screens"]:
        for item, where in all_waiting(data, screen):
            waits.setdefault(item["id"], (item, []))[1].append(screen["id"] + (f":{where}" if where else ""))
    if waits:
        out += ["", f"## {labels['open_title']}", "", labels["open_note"], ""]
        out += table_md([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]],
                        [[f"`{ident}`", f"**{item.get('title', '')}**<br>{item.get('question') or item.get('summary') or ''}", ", ".join(places),
                          ", ".join(map(str, item.get("waiting_on") or []))] for ident, (item, places) in sorted(waits.items())])
    by_req: dict[str, list[str]] = {}
    for screen in data["screens"]:
        for req in screen.get("requirements") or []:
            by_req.setdefault(req, []).append(screen["id"])
    skipped = {entry.get("id"): entry.get("reason") for entry in project.get("no_screen") or [] if isinstance(entry, dict)}
    rows = []
    for ident in sorted(set(by_req) | {key for key, value in data["requirements"].items() if value.get("category") == "functional"}):
        requirement = data["requirements"].get(ident, {})
        if requirement.get("status") == "retired":
            continue
        rows.append([f"`{ident}`", requirement.get("title", ""), ", ".join(by_req.get(ident, []))
                     or (f"{labels['no_screen']}: {skipped[ident]}" if ident in skipped else labels["unserved"])])
    if rows:
        out += ["", f"## {labels['trace_title']}", ""] + table_md([labels["requirement"], labels["title"], labels["screens"]], rows)
    return "\n".join(out).rstrip() + "\n"


def write_mocks(data: dict, labels: dict, take_images: bool) -> dict[str, list[tuple[str, str]]]:
    """Each screen in each state as a page of its own, and as a PNG when a Chromium-based browser is installed."""
    written: set[Path] = set()
    browser = next((found for found in (shutil.which(name) or (name if Path(name).is_file() else None) for name in BROWSERS) if found), None) \
        if take_images else None
    images: dict[str, list[tuple[str, str]]] = {}
    cut: dict[tuple, int] = {}      # screens on a surface that does not scroll whose content is taller than the surface
    data["cut"] = cut
    for screen in data["screens"]:
        if designed(screen):
            continue
        width, height = surface(data["frames"][screen["frame"]], screen)
        folder = data["root"] / "screen" / screen["id"] / "mock"
        folder.mkdir(parents=True, exist_ok=True)
        versions = [(state, numbered) for state in states_of(screen, labels) for numbered in (False, True)]
        for state, numbered in versions:
            name = screen["id"] + ("" if state["key"] == "default" else f"-{state['key']}") + (".marked" if numbered else "")
            page = folder / f"{name}.html"
            written.update((page, folder / f"{name}.png"))
            MARKS.clear()
            if numbered:
                MARKS.update(numbers_of(screen))
            page.write_text(f'<!doctype html>\n<html lang="{esc(data["project"]["lang"])}">\n<head>\n<meta charset="utf-8">\n'
                            f'<title>{esc(screen["name"])}</title>\n<style>html,body{{margin:0}} {MARK_CSS} {PLACE_CSS}</style>\n<style>{data["css"]}</style>\n</head>\n'
                            f'<body>\n{mock(data, screen, state)}\n<script>document.documentElement.setAttribute("data-height",'
                            f'document.documentElement.scrollHeight);var s=document.querySelector(".ui-surface");'
                            f'if(s&&s.firstElementChild)document.documentElement.setAttribute("data-inside",s.firstElementChild.scrollHeight)</script>\n'
                            f'</body>\n</html>\n', encoding="utf-8")
            MARKS.clear()
            if browser:
                target = folder / f"{name}.png"
                tall = height
                # The browser keeps its sandbox. Only where it cannot start with one (as root, in some containers)
                # is the sandbox given up, and that is remembered for the screens that follow.
                for unsandboxed in ([True] if NO_SANDBOX[0] else [False, True]):
                    with tempfile.TemporaryDirectory() as profile:
                        base = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}"]
                        base += ["--no-sandbox"] if unsandboxed else []
                        try:
                            # First find out how tall the page is, so that the picture shows all of it.
                            dom = subprocess.run(base + [f"--window-size={width},{height}", "--dump-dom", page.resolve().as_uri()],
                                                 capture_output=True, text=True, timeout=120, check=False)
                            found = re.search(r'data-height="(\d+)"', dom.stdout or "")
                            inside = re.search(r'data-inside="(\d+)"', dom.stdout or "")
                            if inside and int(inside.group(1)) > height and not numbered and (screen["id"], state["key"]) not in cut:
                                cut[(screen["id"], state["key"])] = int(inside.group(1))
                            tall = min(max(height, int(found.group(1)) if found else height), 6000)
                            subprocess.run(base + [f"--window-size={width},{tall}", f"--screenshot={target}", page.resolve().as_uri()],
                                           capture_output=True, text=True, timeout=120, check=False)
                        except (OSError, subprocess.SubprocessError):
                            pass
                    if target.is_file() and target.stat().st_size > 0:
                        NO_SANDBOX[0] = unsandboxed
                        break
                if target.is_file() and target.stat().st_size > 0:
                    images.setdefault(screen["id"], []).append((str(state["key"]) + (".marked" if numbered else ""), f"mock/{name}.png"))
    # What an earlier run left and this one did not write: states that were removed, and the layout
    # of earlier versions (one mock/ folder for all screens).
    for old in (data["root"] / "screen").glob("SCR-*/mock/*"):
        if old not in written and old.suffix in (".html", ".png"):
            old.unlink()
    legacy = data["root"] / "mock"
    if legacy.is_dir():
        for old in list(legacy.glob("SCR-*.html")) + list(legacy.glob("SCR-*.png")):
            old.unlink()
        if not any(legacy.iterdir()):
            legacy.rmdir()
    return images


LONG = 300
NOT_PROSE = ("sql", "ddl", "code", "command", "query", "html", "css", "svg", "markup", "template", "definition", "expression", "pattern")


def long_paragraphs(root) -> list[str]:
    """Paragraphs in the source that run on: a design is worked from, and nobody works from a wall of text."""
    found = []

    def walk(value, where, key):
        if isinstance(value, dict):
            for name, inner in value.items():
                walk(inner, f"{where}.{name}" if where else str(name), str(name))
        elif isinstance(value, list):
            for number, inner in enumerate(value, 1):
                walk(inner, f"{where}[{number}]", key)
        elif isinstance(value, str) and len(value) > LONG and key not in NOT_PROSE and "\n" not in value:
            found.append(f"{where}: {len(value)} characters in one paragraph. Say it in a sentence or two and give the particulars "
                         "one by one, as separate entries or list items")

    for path in sorted((Path(root) / "source").rglob("*.json")):
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        walk(content, path.relative_to(Path(root) / "source").as_posix(), "")
    return found


NOT_TEXT = ("id", "key", "kind", "type", "style", "tone", "where", "status", "frame", "io", "on", "to", "code", "field", "api", "source", "format",
            "date", "read_on", "over", "shown_as", "lang", "ref", "files", "requirements", "decisions", "processes", "checks", "messages", "items", "actions",
            "fields", "columns", "show", "values_from", "options_from", "in", "by", "confirmed_by", "confirmed_on", "family", "path", "method",
            "example", "examples", "sample", "samples", "value", "url", "image", "version", "physical", "table", "column", "event", "level", "error", "log", "step", "service", "product", "technology", "region", "sku")
NOT_PROSE_KEYS = ("sql", "ddl", "code", "command", "query", "html", "css", "svg", "markup", "template", "definition", "expression", "pattern")
SCRIPTS = {"ko": ("\uac00", "\ud7a3"), "kana": ("\u3040", "\u30ff"), "han": ("\u4e00", "\u9fff")}
STOP_WORDS = {"the", "and", "for", "with", "when", "not", "are", "was", "that", "this", "from", "has", "have", "can", "must", "which", "into", "than",
           "then", "each", "every", "its", "their", "only", "after", "before", "while", "does", "will", "been", "there", "what", "who", "how"}


def other_language(root, lang: str, shown: tuple = ()) -> list[str]:
    """Text that is probably not in the language of the document. A mixed document reads as unfinished, and the reader
    cannot tell which wording is meant. `shown` names the keys whose text people see as it is (labels, messages): there
    two words in another language are enough; elsewhere it takes a sentence, since product and technology names stay as they are."""
    has = lambda text, name: any(SCRIPTS[name][0] <= char <= SCRIPTS[name][1] for char in text)
    found = []
    try:
        kept = [str(phrase) for phrase in json.loads((Path(root) / "source" / "project.json").read_text(encoding="utf-8")).get("keep_as_written") or [] if phrase]
    except (OSError, ValueError, AttributeError):
        kept = []
    kept.sort(key=len, reverse=True)

    def judge(text: str, key: str) -> str:
        for phrase in kept:      # names the project keeps as they are written (a product, a brand, a term of the customer)
            text = text.replace(phrase, " ")
        plain = re.sub(r"`[^`]*`|https?://\S+|\b[A-Z0-9]+(?:[-_][A-Z0-9]+)+\b|\b\w+(?:[._]\w+)+\b", " ", text)
        words = [word.lower() for word in re.findall(r"[A-Za-z]{3,}", plain)]
        english = (len(words) >= 2 and key in shown) or (len(words) >= 3 and any(word in STOP_WORDS for word in words))
        if lang == "ko":
            return "Japanese" if has(plain, "kana") else "English" if english and not has(plain, "ko") else ""
        if lang == "ja":
            return "Korean" if has(plain, "ko") else "English" if english and not (has(plain, "kana") or has(plain, "han")) else ""
        if lang == "en":
            return "Korean" if has(plain, "ko") else "Japanese or Chinese" if has(plain, "kana") or has(plain, "han") else ""
        return ""

    def walk(value, where, key):
        if isinstance(value, dict):
            for name, inner in value.items():
                walk(inner, f"{where}.{name}" if where else str(name), str(name))
        elif isinstance(value, list):
            for number, inner in enumerate(value, 1):
                walk(inner, f"{where}[{number}]", key)
        elif isinstance(value, str) and key not in NOT_TEXT and key not in NOT_PROSE_KEYS and judge(value, key):
            found.append(f"{where}: looks like {judge(value, key)}, and the document is '{lang}': {value[:60]!r}")

    for path in sorted((Path(root) / "source").rglob("*.json")):
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        walk(content, path.relative_to(Path(root) / "source").as_posix(), "")
    return found[:20] + ([f"... and {len(found) - 20} more places in another language. A name that stays as it is written "
                          "(a product, a brand, a term of the customer) goes into 'keep_as_written' of project.json"] if len(found) > 20 else [])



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


def numbered(prefix: str, number: int, ids, least: int = 3) -> str:
    """The next id, as wide as the ids of this kind are. A number that no longer fits is not given out: every id of the
    kind is widened first (001 becomes 0001), so that the ids of one kind keep one width and sort as they count."""
    width = max([len(str(ident).rsplit("-", 1)[1]) for ident in ids] + [least])
    if len(str(number)) > width:
        kind = prefix.split("-")[0]
        sys.exit(f"{prefix}{number} needs {len(str(number))} digits and the {kind} ids have {width}. Tell the user, then widen every {kind} id first: "
                 f"python3 <find-dev-docs skill>/scripts/ids.py widen {kind}   (it lists what would change; --write does it). Then ask for the id again")
    return f"{prefix}{number:0{width}d}"


# Where a source document holds names the author chose, not fields. Under the keys of UNREAD_MAPS the names are
# chosen and what they hold is checked; under the keys of UNREAD_FREE everything is data of the author.
# UNREAD_NOTES are fields the references give that no script reads: a note for whoever writes the document.
UNREAD_MAPS = ("panels",)
UNREAD_FREE = ("labels", "errors", "in", "nodes", "ids", "with")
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
    parser.add_argument("root", help="the screen design folder, normally docs/design/screens")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--no-images", action="store_true", help="do not take PNG screenshots of the mock-ups")
    parser.add_argument("--next-id", metavar="AREA", help="print the next free screen id of an area")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    if args.next_id:
        numbers = [int(screen["id"].rsplit("-", 1)[1]) for screen in data["screens"]
                   if SCREEN_ID.match(str(screen.get("id") or "")) and screen["id"].split("-")[1] == args.next_id]
        print(numbered(f"SCR-{args.next_id}-", (max(numbers) // 10 + 1) * 10 if numbers else 10, [screen["id"] for screen in data["screens"] if SCREEN_ID.match(str(screen.get("id") or ""))]))
        return
    lang = str(data["project"].get("lang") or "en")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    missing = sorted(set(load_labels("en") or {}) - set(labels))
    if missing:
        fail([f"labels for language '{lang}' lack: {', '.join(missing)}. Give them in a 'labels' object in "
              "project.json, using labels/en.json as the list of keys"])
    data["ok"] = labels["ok"]
    errors, warnings = validate(data)
    warnings += unread_source(root)
    errors += decisions_out_of_force(args.root, data["project"])
    errors += long_paragraphs(data["root"])
    warnings += other_language(data["root"], str(lang), ("label", "text", "placeholder", "title", "help", "name"))
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    print(f"screens: {len(data['screens'])}, confirmed: {sum(1 for screen in data['screens'] if screen.get('status') == 'confirmed')}")
    if args.check:
        return
    images = write_mocks(data, labels, not args.no_images)
    for (ident, state), tall in sorted((data.get("cut") or {}).items()):
        frame = next((screen["frame"] for screen in data["screens"] if screen["id"] == ident), "")
        print(f"WARNING: {ident}" + ("" if state == "default" else f" in state '{state}'") + f": what the screen holds is {tall} px tall and the surface of "
              f"its frame '{frame}' is {data['frames'][frame]['height']} px and does not scroll, so the rest is not seen (the picture is cut "
              "there). Tell the user: take something off the screen, move it to another screen, or change the type and shape of the frame "
              "in the common UI design", file=sys.stderr)
    for name, text in (("screens.html", render(data, labels, images)), ("screens.md", render_md(data, labels, images))):
        (root / name).write_text(text, encoding="utf-8")
        print(f"wrote {root / name}")
    folder = root / "screen"
    folder.mkdir(exist_ok=True)
    wanted = {screen["id"] for screen in data["screens"]}
    for screen in data["screens"]:
        (folder / screen["id"]).mkdir(exist_ok=True)
        for suffix, text in ((".html", render_screen_page(data, screen, labels, images)), (".md", render_screen_md(data, screen, labels, images))):
            (folder / screen["id"] / f"{screen['id']}{suffix}").write_text(text, encoding="utf-8")
    for old in folder.glob("SCR-*"):
        if old.is_file():
            old.unlink()            # the layout of earlier versions: all documents in one folder
        elif old.name not in wanted:
            shutil.rmtree(old)      # a screen that no longer exists
    print(f"wrote {len(data['screens'])} screen documents, each in its folder under {folder}")
    shots = sum(len(found) for found in images.values())
    print("mock-ups: in the mock/ folder of each screen" + (f", {shots} PNG" if shots else "" if args.no_images else
                                          " (no PNG: no Chromium-based browser found; open the mock pages and capture them)"))


if __name__ == "__main__":
    main()
