#!/usr/bin/env python3
"""Render business processes from their source folder to HTML and Markdown.

    render_spec.py <root> [--no-md] [--check] [--next-id AREA]

<root> is the process folder, normally docs/processes. Its source/ folder is the only place
that is edited; processes.html, processes.md and md/ are generated from it.
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import icons  # noqa: E402
import swimlane  # noqa: E402

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
KINDS = ("start", "task", "decision", "end")
CHANGES = swimlane.CHANGES
MEANS = {"manual": "hand", "phone": "phone", "email": "mail", "paper": "file-text", "spreadsheet": "sheet",
         "existing_system": "server", "new_system": "monitor", "external_system": "globe"}
LANE_KINDS = {"person": "user", "team": "users", "organization": "building-2", "customer": "user",
              "system": "monitor", "external": "globe"}
SOURCE_KINDS = ("requirement", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal")
PROCESS_ID = re.compile(r"^BP-([A-Z0-9]{2,4})-(\d{3,})$")
AREA_FOLDER = re.compile(r"^(.+)\(([A-Z0-9]{2,4})\)$")
STEP_KEY = re.compile(r"^[a-z][a-z0-9_]*$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DESIGNED = ("functional", "business")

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
.swim .lane{fill:#fff; stroke:#d5dde1}
.swim .lane.alt{fill:#f8fafa}
.swim .lane-head{fill:#eef2f3; stroke:#d5dde1}
.swim .lane-name{font-size:13px; font-weight:700; fill:#18222d}
.swim .ic{fill:none; stroke:#44525e; stroke-width:2; stroke-linecap:round; stroke-linejoin:round}
.swim .bx{fill:#fff; stroke:#9fb0b9; stroke-width:1.3}
.swim .bx.c-changed{fill:#fff6df; stroke:#d9a93a}
.swim .bx.c-new{fill:#e6f4ef; stroke:#3f9c86}
.swim .bx.c-removed{fill:#faf1f1; stroke:#c98b8b; stroke-dasharray:5 4}
.swim .bx.proposed{stroke-dasharray:2 3; stroke-width:2}
.swim .ring{fill:none; stroke:#9fb0b9}
.swim .nm{font-size:12px; fill:#18222d}
.swim .nm.c-removed{fill:#9a6b6b; text-decoration:line-through}
.swim .ic.c-new{stroke:#1f7a66}
.swim .ic.c-changed{stroke:#9a6b00}
.swim .ic.c-removed{stroke:#b07a7a}
.swim .no{fill:#18222d}
.swim .no-t{font-size:10px; font-weight:700; fill:#fff}
.swim .ln{fill:none; stroke:#5d6b78; stroke-width:1.4}
.swim .back .ln{stroke-dasharray:5 4}
.swim .gone .ln{stroke:#c9a3a3; stroke-dasharray:3 4}
.swim .gone .ah{fill:#c9a3a3}
.swim .ah{fill:#5d6b78}
.swim .lb{font-size:11px; fill:#44525e; paint-order:stroke; stroke:#fff; stroke-width:4px}
.swim .bx.link{fill:#eef1f6; stroke:#5b6f8a}
.swim .ic.link{stroke:#3d5271}
.swim .nm.link{fill:#2b3d57; font-weight:600}
.swim .ask{fill:#f0a92b; stroke:#fff; stroke-width:1.5}
.swim .ask-t{font-size:12px; font-weight:800; fill:#fff}
.swim a{cursor:pointer}
.swim.focus .flow,.swim.focus .step{opacity:.25}
.swim.focus .flow.hit,.swim.focus .step.hit{opacity:1}
.swim .flow.hit .ln{stroke:var(--accent); stroke-width:2}
.legend-row{display:flex; flex-wrap:wrap; gap:6px 14px; align-items:center; margin:10px 0 0; font-size:12px; color:var(--muted)}
.sw{display:inline-block; width:22px; height:12px; margin-right:5px; border-radius:3px; border:1.3px solid #9fb0b9; background:#fff; vertical-align:-2px}
.sw.c-changed{background:#fff6df; border-color:#d9a93a}
.sw.c-new{background:#e6f4ef; border-color:#3f9c86}
.sw.c-removed{background:#faf1f1; border-color:#c98b8b; border-style:dashed}
.chg{display:inline-block; padding:0 8px; border-radius:999px; border:1px solid var(--line); background:var(--group); font-size:12px; line-height:18px; white-space:nowrap}
.chg.c-changed{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.chg.c-new{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.chg.c-removed{color:#9a4b4b; border-color:#e6c5c5; background:#fbf1f1}
.ask-line b{display:inline-block; margin-right:4px; padding:0 6px; border-radius:999px; background:#f0a92b; color:#fff; font-size:11px; line-height:16px}
.ask-line{color:#6b4b00 !important}
.who-waits{color:var(--muted)}
.chg.ask-n{color:#fff; background:#f0a92b; border-color:#f0a92b}
.asking h4.party{margin:12px 0 4px; font-size:13px}
.asking h4.party .count{margin-left:6px; color:var(--muted); font-weight:400}
.who{display:flex; align-items:center; gap:6px; white-space:nowrap}
.who svg,.means svg{width:16px; height:16px; fill:none; stroke:#44525e; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; flex:none}
.means{display:flex; align-items:center; gap:6px; white-space:nowrap}
tr.removed td.name{text-decoration:line-through; color:#9a6b6b}
tr:target td{background:#eef5f4}
.sheet{max-width:1560px}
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
  window.addEventListener('hashchange',route); route();
  [].forEach.call(document.querySelectorAll('svg.swim'),function(svg){
    [].forEach.call(svg.querySelectorAll('.step'),function(ent){
      ent.addEventListener('mouseenter',function(){
        var key=ent.dataset.key, hit={}; hit[key]=1; svg.classList.add('focus');
        [].forEach.call(svg.querySelectorAll('.flow'),function(e){
          var on=e.dataset.a===key||e.dataset.b===key; e.classList.toggle('hit',on);
          if(on){hit[e.dataset.a]=1; hit[e.dataset.b]=1;}
        });
        [].forEach.call(svg.querySelectorAll('.step'),function(n){n.classList.toggle('hit',!!hit[n.dataset.key]);});
      });
      ent.addEventListener('mouseleave',function(){svg.classList.remove('focus');});
    });
  });
  [].forEach.call(document.querySelectorAll('button.zoom'),function(button){
    button.addEventListener('click',function(){
      var box=button.parentNode.nextElementSibling, full=box.classList.toggle('full');
      button.textContent=full?button.dataset.fit:button.dataset.full;
    });
  });
  if(window.innerWidth<760){      // fitted to a narrow window the text of a diagram is too small to read: start at actual size
    [].forEach.call(document.querySelectorAll('button.zoom'),function(button){button.click();});
  }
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


def load_labels(lang: str) -> dict | None:
    for name in (lang, lang.split("-")[0]):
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


CSS += """
table.steps th:nth-child(3), table.steps td:nth-child(3), table.steps th:nth-child(6), table.steps td:nth-child(6){min-width:0}
table.steps td.name{min-width:230px}
table.steps td:nth-child(3){min-width:150px}
table.steps td:nth-child(4){min-width:110px}
table.steps .stepmeta{display:flex; flex-wrap:wrap; gap:4px 14px; align-items:center; margin:4px 0 2px}
table.steps .sub b{font-weight:600; margin-right:4px}
"""


def fail(errors: list[str]) -> None:
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    sys.exit(1)


NAMES: dict[str, str] = {}      # id of a requirement, a register item, a screen, an API or a process -> its name
WIDE = [False]                  # Korean and Japanese put no space before the bracket
IDENT = re.compile(r"(?<![A-Za-z0-9_/(#\"'-])((?:SCR|REQ|BP)-[A-Z0-9]{2,4}-\d{3,}|API(?:-[A-Z0-9]+)*-\d{2,}|DEC-\d{3,})(?![A-Za-z0-9_/\"'-]|\.[A-Za-z0-9])")


def ref(ident) -> str:
    """An id of another document as people read it: its name with the id in brackets. A reader should not have to look an id up."""
    name = NAMES.get(str(ident))
    return f'{name}{"" if WIDE[0] else " "}({ident})' if name else str(ident)


def with_names(text: str) -> str:
    """Free text with every id it mentions written with its name: 'Cancel an order (REQ-ORD-002)'."""
    def swap(match):
        name = NAMES.get(match.group(1))
        if not name or match.string[match.end():].lstrip().startswith(name):
            return match.group(0)
        return ref(match.group(1))
    return IDENT.sub(swap, text)


def name_ids(data: dict, *groups) -> None:
    """Fill NAMES from the documents read: each group is a dict of id -> item with 'title' or 'name'."""
    NAMES.clear()
    for group in groups:
        NAMES.update({str(key): str(value.get("title") or value.get("name") or "") for key, value in (group or {}).items() if isinstance(value, dict)})
    WIDE[0] = str(data["project"].get("lang")) in ("ko", "ja")


def inline(text) -> str:
    out = []
    for index, part in enumerate(str(text if text is not None else "").split("`")):
        out.append(f"<code>{html.escape(part)}</code>" if index % 2 else html.escape(with_names(part)))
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


def md_cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")


def read_json(path: Path):
    _SOURCE_READ.append(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except ValueError as error:
        fail([f"{path}: not valid JSON ({error})"])


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "processes": [], "problems": []}
    for path in sorted(source.rglob("BP-*.json")):
        relative = path.relative_to(source)
        folder = AREA_FOLDER.match(relative.parts[0]) if len(relative.parts) == 2 else None
        process = read_json(path)
        if not folder or not isinstance(process, dict):
            data["problems"].append(f"{relative.as_posix()}: a process file sits directly in a folder named "
                                    "<name>(<CODE>) and holds one process")
            continue
        process["_path"], process["_folder"], process["_code"] = relative.as_posix(), relative.parts[0], folder.group(2)
        data["processes"].append(process)
    attach_register(data)
    return data


def attach_register(data: dict) -> None:
    """Mark the steps and processes that point at a waiting item of the decision register.

    Proposals and questions live in the register (the track-decisions skill); a step or a
    process only lists their ids under 'decisions'. The rest of this script reads the marks
    set here.
    """
    root, register = data["root"], {}
    base = str(data["project"].get("decisions_root") or "docs/decisions")
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        if (candidate / "source").is_dir():
            for path in sorted((candidate / "source").rglob("DEC-*.json"), key=lambda path: path.name):
                item = read_json(path)
                if isinstance(item, dict) and item.get("id"):
                    register[item["id"]] = item
            break
    data["register"] = register
    for process in data["processes"]:
        for label, holder in [(process.get("id"), process)] + [
                (f"{process.get('id')} {step.get('key')}", step) for step in process.get("steps") or [] if isinstance(step, dict)]:
            for field in ("proposed", "basis", "open"):
                if field in holder:
                    data["problems"].append(
                        f"{label}: '{field}' is not kept here. Register the proposal or the question with the "
                        "track-decisions skill and list its id under 'decisions'")
                    holder.pop(field)
            listed = holder.get("decisions") or []
            for ident in listed:
                entry = register.get(ident)
                if entry is None:
                    data["problems"].append(f"{label}: {ident} is not in the decision register")
                elif entry.get("status") in ("rejected", "withdrawn"):
                    data["problems"].append(f"{label}: {ident} was {entry['status']}; remove what it stood for, or cite "
                                            "what replaced it")
            waiting = [register[ident] for ident in listed
                       if ident in register and register[ident].get("status") == "waiting"]
            proposals = [entry for entry in waiting if entry.get("kind") == "proposal"]
            questions = [entry for entry in waiting if entry.get("kind") == "question"]
            if proposals and holder is not process:
                holder["proposed"] = True
                holder["basis"] = "; ".join(f'`{entry["id"]}` {entry.get("reason") or entry.get("summary") or entry.get("title", "")}' for entry in proposals)
            asked = questions + (proposals if holder is process else [])
            if asked:
                holder["open"] = [{"question": f'`{entry["id"]}` ' + str(entry.get("question") or entry.get("summary") or ""),
                                   "waiting_on": entry.get("waiting_on") or []} for entry in asked]


def steps_of(process: dict) -> list[dict]:
    return [step for step in process.get("steps") or [] if isinstance(step, dict)]


def flows_of(process: dict) -> list[tuple[str, str, str]]:
    """Lines of a process: an explicit 'next' wins, otherwise a step leads to the one after it."""
    steps = steps_of(process)
    lines = []
    for index, step in enumerate(steps):
        if step.get("after"):
            lines.append((step["after"], step.get("key"), ""))
        if step.get("next") is not None:
            lines += [(step.get("key"), target.get("to"), str(target.get("when") or ""))
                      for target in step["next"] if isinstance(target, dict) and target.get("to")]
        elif step.get("kind") != "end" and step.get("change") != "removed":
            following = next((other for other in steps[index + 1:] if other.get("change") != "removed"), None)
            if following:
                lines.append((step.get("key"), following.get("key"), ""))
    return lines


def links_of(process: dict) -> list[tuple[str, str, str]]:
    """Where a process hands over to another one: (step key, target process id, condition)."""
    return [(step.get("key"), str(target.get("process")), str(target.get("when") or ""))
            for step in steps_of(process) for target in step.get("next") or []
            if isinstance(target, dict) and target.get("process")]


def arrivals(data: dict, ident: str) -> list[tuple[str, str]]:
    """Processes that hand over to this one: (source process id, condition)."""
    return [(process["id"], when) for process in data["processes"]
            for _, target, when in links_of(process) if target == ident]


def lane_map(data: dict) -> dict[str, dict]:
    return {lane.get("key"): lane for lane in data["project"].get("lanes") or [] if isinstance(lane, dict)}


def lane_icon(lane: dict) -> str:
    return lane.get("icon") or LANE_KINDS.get(lane.get("kind"), "user")


def step_icon(step: dict) -> str:
    return step.get("icon") or MEANS.get(step.get("means"), "")


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    if not project.get("title"):
        errors.append("project.json: 'title' is required")
    areas = {area.get("code"): area for area in project.get("areas") or [] if isinstance(area, dict)}
    for number, area in enumerate(project.get("areas") or [], 1):
        if not isinstance(area, dict) or not area.get("code") or not area.get("name") or not area.get("folder"):
            errors.append(f"project.json areas[{number}]: needs 'code', 'name' and 'folder'")
    lanes = lane_map(data)
    for key, lane in lanes.items():
        if not key or not STEP_KEY.match(str(key)) or not lane.get("name"):
            errors.append("project.json: every lane needs a lowercase 'key' and a 'name'")
        if lane.get("kind") not in LANE_KINDS:
            errors.append(f"project.json: lane {key}: 'kind' must be one of {', '.join(LANE_KINDS)}")
        if lane.get("icon") and lane["icon"] not in swimlane.ICONS:
            errors.append(f"project.json: lane {key}: unknown icon '{lane['icon']}'. Find one with --icons WORD")
    seen = set()
    known_ids = {str(process.get("id")) for process in data["processes"]}
    for process in data["processes"]:
        where = process["_path"]
        ident = str(process.get("id") or "")
        match = PROCESS_ID.match(ident)
        if not match:
            errors.append(f"{where}: 'id' must look like BP-ORD-001")
            continue
        if ident in seen:
            errors.append(f"{ident}: used by two files")
        seen.add(ident)
        if Path(where).stem != ident:
            errors.append(f"{where}: the file name must be the id, {ident}.json")
        if match.group(1) != process["_code"]:
            errors.append(f"{ident}: sits in folder {process['_folder']}, whose area is {process['_code']}")
        if process["_code"] not in areas:
            errors.append(f"{ident}: area {process['_code']} is not listed in project.json 'areas'")
        elif process["_folder"] != f"{areas[process['_code']].get('folder')}({process['_code']})":
            errors.append(f"{ident}: the folder does not match the area's 'folder' in project.json")
        for name in ("title", "purpose", "trigger", "outcome"):
            if not process.get(name):
                errors.append(f"{ident}: '{name}' is required")
        if process.get("status") not in STATUSES:
            errors.append(f"{ident}: 'status' must be one of {', '.join(STATUSES)}")
        if process.get("status") == "confirmed" and not process.get("confirmed_by"):
            errors.append(f"{ident}: confirmed but has no 'confirmed_by'")
        steps = steps_of(process)
        keys = [step.get("key") for step in steps]
        if not steps:
            errors.append(f"{ident}: 'steps' is required")
            continue
        if len(set(keys)) != len(keys):
            errors.append(f"{ident}: two steps share the same 'key'")
        for step in steps:
            label = f"{ident} {step.get('key')}"
            if not isinstance(step.get("key"), str) or not STEP_KEY.match(step["key"]):
                errors.append(f"{ident}: step 'key' must be lowercase letters, digits and underscores")
                continue
            if step.get("lane") not in lanes:
                errors.append(f"{label}: 'lane' is not a lane in project.json")
            if not step.get("name"):
                errors.append(f"{label}: 'name' is required")
            if step.get("kind", "task") not in KINDS:
                errors.append(f"{label}: 'kind' must be one of {', '.join(KINDS)}")
            if step.get("change") not in CHANGES:
                errors.append(f"{label}: 'change' must be one of {', '.join(CHANGES)}")
            if step.get("means") not in MEANS:
                errors.append(f"{label}: 'means' must be one of {', '.join(MEANS)}")
            if step.get("icon") and step["icon"] not in swimlane.ICONS:
                errors.append(f"{label}: unknown icon '{step['icon']}'. Find one with --icons WORD")
            if step.get("change") in ("changed", "removed") and not step.get("now"):
                errors.append(f"{label}: a {step['change']} step needs 'now': how it is done today")
            if step.get("change") == "new" and step.get("now"):
                errors.append(f"{label}: a new step is not done today, so it has no 'now'")
            for req in step.get("requirements") or []:
                if not REQ_ID.match(str(req)):
                    errors.append(f"{label}: '{req}' is not a requirement id")
            if step.get("proposed"):
                if not step.get("basis"):
                    errors.append(f"{label}: a proposed step needs a waiting proposal of the register under 'decisions'")
            elif step.get("change") in ("new", "changed", "removed") and not step.get("requirements"):
                errors.append(f"{label}: a {step['change']} step must cite the requirement that asks for the change. "
                              "Get the requirement first; or register a proposal with the track-decisions skill and "
                              "list its id under 'decisions' until it is settled")
            targets = step.get("next")
            if targets is not None:
                if not isinstance(targets, list) or not all(
                        isinstance(t, dict) and (t.get("to") in keys) != bool(t.get("process")) for t in targets):
                    errors.append(f"{label}: 'next' is a list of entries that each name either a step of this "
                                  "process ('to') or another process ('process'), with an optional 'when'")
                else:
                    if step.get("kind") == "end" and any(t.get("to") for t in targets):
                        errors.append(f"{label}: an end step leads to no further step; it may only hand over to "
                                      "another process")
                    for target in targets:
                        other = target.get("process")
                        if other and other == ident:
                            errors.append(f"{label}: hands over to its own process; go back to a step instead")
                        elif other and other not in known_ids:
                            errors.append(f"{label}: hands over to {other}, which is not a process")
                    if len(targets) > 1 and not all(t.get("when") for t in targets):
                        errors.append(f"{label}: with more than one 'next', every entry needs 'when'")
            if step.get("after") is not None and step["after"] not in keys:
                errors.append(f"{label}: 'after' does not name a step of this process")
            if step.get("change") == "removed" and not step.get("after"):
                errors.append(f"{label}: a removed step needs 'after', the step it used to follow, so that the "
                              "diagram can show where it was")
            if step.get("kind") == "decision":
                branches = [t for t in targets or [] if isinstance(t, dict)]
                if len(branches) < 2 or not all(branch.get("when") for branch in branches):
                    errors.append(f"{label}: a decision needs two or more 'next' entries, each with 'when'")
        if not any(step.get("kind") == "start" for step in steps):
            errors.append(f"{ident}: no step of kind 'start'")
        if not any(step.get("kind") == "end" for step in steps):
            errors.append(f"{ident}: no step of kind 'end'")
        lines = flows_of(process)
        reach = {step.get("key") for step in steps if step.get("kind") == "start"}
        grown = True
        while grown:
            grown = False
            for source, target, _ in lines:
                if source in reach and target not in reach:
                    reach.add(target)
                    grown = True
        for key in keys:
            if key not in reach:
                warnings.append(f"{ident} {key}: cannot be reached from a start step")
        asked = list(process.get("open") or []) + [question for step in steps for question in step.get("open") or []]
        for question in asked:
            if not isinstance(question, dict) or not question.get("question") or not waiting_on(question):
                errors.append(f"{ident}: every 'open' entry needs 'question' and 'waiting_on', a list of who has "
                              "to confirm it")
        if process.get("status") == "confirmed":
            waiting = [step["key"] for step in steps if step.get("proposed")]
            if waiting:
                errors.append(f"{ident}: confirmed but these steps are still only proposed: {', '.join(waiting)}")
            if asked:
                errors.append(f"{ident}: confirmed but {len(asked)} question(s) still wait for confirmation. A "
                              "process is confirmed when nothing in it is waiting for an answer")
    for entry in project.get("history") or []:
        if not (entry.get("date") and entry.get("summary") and isinstance(entry.get("source"), dict)):
            errors.append("project.json: every history entry needs 'date', 'summary' and 'source'")
        elif entry["source"].get("kind") not in SOURCE_KINDS:
            errors.append(f"project.json: history source.kind must be one of {', '.join(SOURCE_KINDS)}")
    return errors, warnings


def requirement_items(data: dict) -> dict[str, dict]:
    base = data["project"].get("requirements_root")
    if not base:
        return {}
    root = data["root"]
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        folder = candidate / "source"
        if folder.is_dir():
            found = {}
            for path in folder.rglob("REQ-*.json"):
                item = read_json(path)
                if isinstance(item, dict) and item.get("id"):
                    found[item["id"]] = item
            return found
    return {}


def numbers(process: dict) -> dict[str, int]:
    return {step["key"]: index for index, step in enumerate(steps_of(process), 1)}


def trace(data: dict) -> tuple[dict[str, list[tuple[str, int, str]]], list[str], list[str]]:
    """Requirement id -> (process, step number, step name); agreed requirements about what
    users do that appear in no process; and the same for requirements not agreed yet."""
    used: dict[str, list[tuple[str, int, str]]] = {}
    for process in data["processes"]:
        for number, step in enumerate(steps_of(process), 1):
            for ident in step.get("requirements") or []:
                used.setdefault(ident, []).append((process["id"], number, str(step.get("name"))))
    known = requirement_items(data)
    excused = {entry.get("id") for entry in data["project"].get("no_process") or []}
    loose = [ident for ident in sorted(known) if ident not in used and ident not in excused
             and known[ident].get("category") in DESIGNED]
    uncovered = [ident for ident in loose if known[ident].get("status") == "agreed"]
    pending = [ident for ident in loose if known[ident].get("status") in ("unreviewed", "reviewing", "on_hold")]
    return used, uncovered, pending


def open_items(data: dict) -> list[tuple[str, int, str, dict]]:
    """Everything that waits for someone's confirmation: (process, step number or 0, step name, question)."""
    found = []
    for process in data["processes"]:
        found += [(process["id"], 0, "", question) for question in process.get("open") or [] if isinstance(question, dict)]
        for number, step in enumerate(steps_of(process), 1):
            found += [(process["id"], number, str(step.get("name")), question)
                      for question in step.get("open") or [] if isinstance(question, dict)]
    return found


def waiting_on(question: dict) -> list[str]:
    value = question.get("waiting_on")
    return [str(name) for name in value] if isinstance(value, list) else []


def proposals(data: dict) -> list[tuple[str, int, str, str]]:
    return [(process["id"], number, str(step.get("name")), str(step.get("basis") or ""))
            for process in data["processes"] for number, step in enumerate(steps_of(process), 1) if step.get("proposed")]


def diagram(data: dict, process: dict) -> tuple[list, list, list]:
    lanes = [swimlane.Lane(lane["key"], lane["name"], lane_icon(lane)) for lane in data["project"].get("lanes") or []]
    steps = [swimlane.Step(step["key"], step["lane"], step["name"], step.get("kind", "task"), step_icon(step),
                           step["change"], str(number), f'#{process["id"]}-{step["key"]}', bool(step.get("proposed")),
                           len(step.get("open") or []))
             for number, step in enumerate(steps_of(process), 1)]
    gone = {step["key"] for step in steps_of(process) if step["change"] == "removed"}
    flows = [swimlane.Flow(source, target, label, gone=source in gone or target in gone)
             for source, target, label in flows_of(process)]
    titles = {other["id"]: other["title"] for other in data["processes"]}
    lane_of = {step["key"]: step["lane"] for step in steps_of(process)}
    starts = [step["key"] for step in steps_of(process) if step.get("kind") == "start"]
    for index, (source, when) in enumerate(arrivals(data, process["id"])):
        key = f"from{index}"
        steps.insert(index, swimlane.Step(key, lane_of[starts[0]], f"{source}\n{titles.get(source, '')}", "link",
                                          "circle-arrow-left", href=f"#{source}"))
        flows.append(swimlane.Flow(key, starts[0], when))
    for index, (source, target, when) in enumerate(links_of(process)):
        key = f"to{index}"
        steps.append(swimlane.Step(key, lane_of[source], f"{target}\n{titles.get(target, '')}", "link",
                                   "circle-arrow-right", href=f"#{target}"))
        flows.append(swimlane.Flow(source, key, when))
    return lanes, steps, flows


def process_map(data: dict, labels: dict) -> str:
    """Every process and the hand-overs between them, one lane per area."""
    if not any(links_of(process) for process in data["processes"]):
        return ""
    lanes = [swimlane.Lane(area["code"], f'{area["name"]} {area["code"]}', "workflow")
             for area in data["project"].get("areas") or []]
    steps = [swimlane.Step(process["id"], process["_code"], f'{process["id"]}\n{process["title"]}',
                           "start" if not arrivals(data, process["id"]) else "task", "workflow", "same",
                           href=f'#{process["id"]}') for process in data["processes"]]
    flows = [swimlane.Flow(process["id"], target, when)
             for process in data["processes"] for _, target, when in links_of(process)]
    return (f'<details class="fold" open><summary>{html.escape(labels["map"])}</summary>'
            f'<div class="diagram">{swimlane.render(lanes, steps, flows, labels["map"])}</div>'
            f'<p class="note">{html.escape(labels["map_note"])}</p></details>')


def svg_icon(name: str) -> str:
    body = swimlane.ICONS.get(name)
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{body}</svg>' if body else ""


def table(headers: list[str], rows: list[str], cls: str = "") -> str:
    head = "".join(f"<th>{html.escape(text)}</th>" for text in headers)
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def refs(idents) -> str:
    return "<br>".join(html.escape(ref(ident)) for ident in idents or [])


def source_text(source: dict) -> str:
    return " ".join(part for part in (source.get("label"), source.get("ref")) if part)


def legend(labels: dict) -> str:
    return ('<p class="legend-row">' + "".join(
        f'<span><span class="sw c-{change}"></span>{html.escape(labels["change_" + change])}</span>' for change in CHANGES)
        + f'<span>{html.escape(labels["legend_note"])}</span></p>')


def ask_line(question: dict, labels: dict) -> str:
    return (f'<span class="sub ask-line"><b>{html.escape(labels["open"])}</b> {inline(question["question"])} '
            f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(waiting_on(question)))}</span></span>')


def open_html(data: dict, labels: dict) -> str:
    """What waits for confirmation, one table per party, so each can be asked in one go."""
    items = open_items(data)
    if not items:
        return ""
    parties: list[str] = []
    for _, _, _, question in items:
        parties += [name for name in waiting_on(question) if name not in parties]
    blocks = []
    for party in parties:
        rows = [f'<tr><td class="code nowrap"><a class="ref" href="#{ident}">{ident}</a>'
                + (f" {number}" if number else "") + f'</td><td>{inline(name)}</td>'
                f'<td>{inline(question["question"])}</td></tr>'
                for ident, number, name, question in items if party in waiting_on(question)]
        blocks.append(f'<h4 class="party">{inline(party)}<span class="count">{len(rows)}</span></h4>'
                      + table([labels["where"], labels["step"], labels["question"]], rows))
    return (f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} '
            f'<span class="pill stage-draft">{len(items)}</span></h2>'
            f'<p class="note">{html.escape(labels["open_note"])}</p>{"".join(blocks)}</div>')


def proposals_html(data: dict, labels: dict) -> str:
    rows = [f'<tr><td class="code"><a class="ref" href="#{ident}">{ident}</a> {number}</td>'
            f'<td class="name">{inline(name)}</td><td>{inline(reason)}</td></tr>'
            for ident, number, name, reason in proposals(data)]
    if not rows:
        return ""
    return (f'<div class="proposed"><h2>{html.escape(labels["proposed_title"])} '
            f'<span class="pill stage-draft">{len(rows)}</span></h2>'
            f'<p class="note">{html.escape(labels["proposed_note"])}</p>'
            + table([labels["where"], labels["step"], labels["basis"]], rows) + "</div>")


def render_process(data: dict, process: dict, labels: dict) -> str:
    lanes = lane_map(data)
    cited = [tuple(step.get("requirements") or []) for step in steps_of(process)]
    shared = list(cited[0]) if len(cited) > 1 and cited[0] and all(entry == cited[0] for entry in cited) else []   # every step rests on the same: said once
    number_of = numbers(process)
    lines = flows_of(process)
    gone = {step["key"] for step in steps_of(process) if step["change"] == "removed"}
    rows = []
    for number, step in enumerate(steps_of(process), 1):
        lane = lanes[step["lane"]]
        after = [(target, when) for source, target, when in lines
                 if source == step["key"] and (target not in gone or step["key"] in gone)]
        nexts = ", ".join((f"{html.escape(when)}: " if when else "") + f'<a class="ref" href="#{process["id"]}-{target}">'
                          f"{number_of[target]}</a>" for target, when in after)
        handed = "<br>".join((f"{html.escape(when)}: " if when else "") + f'&rarr; <a class="ref" href="#{target}">{target}</a>'
                             for source, target, when in links_of(process) if source == step["key"])
        nexts = "<br>".join(part for part in (nexts, handed) if part)
        detail = inline(step.get("detail", ""))
        io = " &rarr; ".join(part for part in (inline(step.get("input", "")), inline(step.get("output", ""))) if part)
        if io:
            detail += f'<span class="sub">{io}</span>'
        if step.get("proposed"):
            detail += f'<span class="sub warn">{html.escape(labels["proposed"])}: {inline(step.get("basis", ""))}</span>'
        detail += "".join(ask_line(question, labels) for question in step.get("open") or [])
        part = html.escape(f'{step["name"]} {lane["name"]} {step.get("detail", "")}'.lower())
        rows.append(
            f'<tr id="{process["id"]}-{step["key"]}" data-part="{part}" class="{"removed" if step["change"] == "removed" else ""}">'
            f'<td class="n">{number}</td>'
            f'<td class="name">{inline(step["name"])}'
            + (f' <span class="pill stage-draft">{html.escape(labels["proposed"])}</span>' if step.get("proposed") else "")
            + f'<span class="sub stepmeta"><span class="who">{svg_icon(lane_icon(lane))}{inline(lane["name"])}</span>'
              f'<span class="means">{svg_icon(MEANS[step["means"]])}{html.escape(labels["means_" + step["means"]])}</span></span>'
            + (f'<span class="sub">{detail}</span>' if detail else "")
            + (f'<span class="sub">{refs(step.get("requirements"))}</span>' if step.get("requirements") and not shared else "") + "</td>"
            f'<td><span class="chg c-{step["change"]}">{html.escape(labels["change_" + step["change"]])}</span>'
            + (f'<span class="sub"><b>{html.escape(labels["now"])}</b> {inline(step["now"])}</span>' if step.get("now") else "") + "</td>"
            f'<td>{nexts}</td></tr>')
    status = process["status"]
    who = (f' <span class="note">{inline(process.get("confirmed_by"))} {html.escape(str(process.get("confirmed_on") or ""))}</span>'
           if status == "confirmed" else "")
    lanes_d, steps_d, flows_d = diagram(data, process)
    titles = {other["id"]: other["title"] for other in data["processes"]}

    def others(pairs: list[tuple[str, str]]) -> str:
        return ", ".join(f'<a class="ref" href="#{ident}">{ident}</a> {inline(titles.get(ident, ""))}'
                         + (f' <span class="note">({html.escape(when)})</span>' if when else "") for ident, when in pairs)

    before = arrivals(data, process["id"])
    onward = [(target, when) for _, target, when in links_of(process)]
    around = ((f'<dt>{html.escape(labels["comes_from"])}</dt><dd>{others(before)}</dd>' if before else "")
              + (f'<dt>{html.escape(labels["continues_in"])}</dt><dd>{others(onward)}</dd>' if onward else ""))
    return (
        f'<section class="card" id="{process["id"]}">'
        f'<h3>{inline(process["title"])}<span class="cc">{process["id"]}</span>'
        f'<span class="right"><span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>{who}</span></h3>'
        f'<dl class="facts"><dt>{html.escape(labels["purpose"])}</dt><dd>{inline(process["purpose"])}</dd>'
        f'<dt>{html.escape(labels["trigger"])}</dt><dd>{inline(process["trigger"])}</dd>'
        f'<dt>{html.escape(labels["outcome"])}</dt><dd>{inline(process["outcome"])}</dd>{around}'
        + (f'<dt>{html.escape(labels["requirements"])}</dt><dd>{refs(shared)}</dd>' if shared else "") + "</dl>"
        f'<div class="diagram-bar"><button class="copy zoom" data-full="{html.escape(labels["zoom_full"])}" '
        f'data-fit="{html.escape(labels["zoom_fit"])}">{html.escape(labels["zoom_full"])}</button></div>'
        f'<div class="diagram">{swimlane.render(lanes_d, steps_d, flows_d, process["title"])}</div>'
        + legend(labels)
        + (f'<p class="note">{"".join(ask_line(question, labels) for question in process.get("open") or [])}</p>'
           if process.get("open") else "")
        + f'<h4>{html.escape(labels["steps"])}</h4>'
        + table(["#", labels["step"], labels["change"], labels["next"]], rows, "steps")
        + "</section>")


def browse_html(data: dict, labels: dict) -> str:
    items, cards = [], []
    areas = [area for area in data["project"].get("areas") or []
             if any(process["_code"] == area["code"] for process in data["processes"])]
    for area in areas:
        items.append(f'<li class="group">{inline(area["name"])} {html.escape(area["code"])}</li>')
        for process in data["processes"]:
            if process["_code"] != area["code"]:
                continue
            steps = steps_of(process)
            count = Counter(step["change"] for step in steps)
            marks = "".join(f'<span class="chg c-{change}">{count[change]}</span>' for change in CHANGES if count[change])
            asked = len(process.get("open") or []) + sum(len(step.get("open") or []) for step in steps)
            if asked:
                marks += f'<span class="chg ask-n">? {asked}</span>'
            parts = "|".join(str(step["name"]) for step in steps)
            own = f'{process["id"]} {process["title"]}'.lower()
            items.append(
                f'<li><a class="pick" href="#{process["id"]}" data-area="{html.escape(area["code"])}" '
                f'data-own="{html.escape(own)}" data-search="{html.escape((own + " " + parts).lower())}" '
                f'data-parts="{html.escape(parts)}"><b>{inline(process["title"])}</b>'
                f'<span class="pmeta"><span class="mono">{process["id"]}</span><span>{len(steps)} '
                f'{html.escape(labels["steps_short"])}</span>{marks}</span><span class="hitline"></span></a></li>')
            cards.append(render_process(data, process, labels))
    options = "".join(f'<option value="{html.escape(area["code"])}">{inline(area["name"])}</option>' for area in areas)
    total = len(cards)
    picker = (f'<aside class="picker"><div class="tools"><input class="filter" type="search" '
              f'placeholder="{html.escape(labels["filter"])}">'
              + (f'<select class="area"><option value="">{html.escape(labels["area"])}: {html.escape(labels["all"])}'
                 f'</option>{options}</select>' if len(areas) > 1 else "")
              + f'</div><div class="shown"><b>{total}</b> / {total}</div>'
              f'<ul class="picks">{"".join(items)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>')
    return f'<div class="browse">{picker}<div class="detail">{"".join(cards)}</div></div>'


def render_trace(data: dict, labels: dict) -> str:
    used, uncovered, pending = trace(data)
    known = requirement_items(data)

    def state(ident: str) -> str:
        status = known.get(ident, {}).get("status")
        return f' <span class="pill stage-draft">{html.escape(labels.get("req_" + str(status), str(status)))}</span>' if status and status != "agreed" else ""

    rows = []
    for ident, places in sorted(used.items()):
        where = "<br>".join(f'<a class="ref" href="#{process}">{process}</a> {number}. {inline(name)}'
                            for process, number, name in places)
        rows.append(f'<tr><td class="code">{html.escape(ident)}{state(ident)}</td>'
                    f'<td>{inline(known.get(ident, {}).get("title", ""))}</td><td>{where}</td></tr>')
    parts = [f'<div class="bar"><h2>{html.escape(labels["trace_used"])}</h2></div>',
             table([labels["requirement"], labels["title"], labels["used_in"]], rows) if rows
             else f'<p class="none">{html.escape(labels["none"])}</p>']
    if known:
        parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_uncovered"])}</h2></div>')
        if uncovered:
            rows = [f'<tr><td class="code">{html.escape(ident)}</td><td>{inline(known[ident].get("title", ""))}</td></tr>'
                    for ident in uncovered]
            parts.append(f'<p class="note warn">{html.escape(labels["uncovered_note"])}</p>'
                         + table([labels["requirement"], labels["title"]], rows))
        else:
            parts.append(f'<p class="none">{html.escape(labels["none"])}</p>')
        if pending:
            rows = [f'<tr><td class="code">{html.escape(ident)}{state(ident)}</td>'
                    f'<td>{inline(known[ident].get("title", ""))}</td></tr>' for ident in pending]
            parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_pending"])}</h2></div>'
                         f'<p class="note">{html.escape(labels["pending_note"])}</p>'
                         + table([labels["requirement"], labels["title"]], rows))
    excused = data["project"].get("no_process") or []
    if excused:
        rows = [f'<tr><td class="code">{html.escape(str(entry.get("id")))}</td><td>{inline(entry.get("reason"))}</td></tr>'
                for entry in excused]
        parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_no_process"])}</h2></div>'
                     + table([labels["requirement"], labels["reason"]], rows))
    return open_html(data, labels) + proposals_html(data, labels) + "".join(parts)


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    lanes = lane_map(data)
    count = Counter(step["change"] for process in data["processes"] for step in steps_of(process))
    chips = "".join(f'<span class="chg c-{change}">{html.escape(labels["change_" + change])} <b>{count[change]}</b></span> '
                    for change in CHANGES)
    states = Counter(process["status"] for process in data["processes"])
    who = " ".join(f'<span class="who" style="display:inline-flex; margin-right:14px">{svg_icon(lane_icon(lane))}'
                   f'{inline(lane["name"])}</span>' for lane in lanes.values())
    meta = [f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>',
            f'<dt>{html.escape(labels["processes"])}</dt><dd class="wide">{len(data["processes"])} '
            f'({html.escape(labels["status_confirmed"])} {states["confirmed"]}, {html.escape(labels["status_draft"])} '
            f'{states["draft"]})</dd>',
            f'<dt>{html.escape(labels["steps"])}</dt><dd class="wide">{chips}</dd>',
            f'<dt>{html.escape(labels["lanes"])}</dt><dd class="wide">{who}</dd>']
    history = ""
    if project.get("history"):
        rows = [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                f'<td>{inline(source_text(entry["source"]))}</td><td class="center">{inline(entry.get("by", ""))}</td></tr>'
                for entry in project["history"]]
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}'
                   f'<span class="count">{len(rows)}</span></summary>'
                   + table([labels["date"], labels["change_text"], labels["based_on"], labels["by"]], rows) + "</details>")
    waiting = len(proposals(data)) + len(open_items(data))
    tabs = (f'<nav class="tabs"><button data-tab="flows">{html.escape(labels["processes"])}</button>'
            f'<button data-tab="trace">{html.escape(labels["trace"])}'
            + (f'<span class="pill stage-draft">{waiting}</span>' if waiting else "") + "</button></nav>"
            f'<section class="tab" id="tab-flows">{process_map(data, labels)}{browse_html(data, labels)}</section>'
            f'<section class="tab" id="tab-trace"><h2 class="stage-title no-js-only">{html.escape(labels["trace"])}</h2>'
            f'{render_trace(data, labels)}</section>')
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n'
            f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{html.escape(project["title"])}</title>\n<style>{CSS}</style>\n</head>\n<body>\n'
            f'<main class="sheet">\n<p class="kind">{html.escape(labels["document"])}</p>\n'
            f'<h1>{html.escape(project["title"])}</h1>\n<dl class="meta">{"".join(meta)}</dl>\n{history}\n{tabs}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n'
            f'<script>{JS}</script>\n</body>\n</html>\n')


def md_process(data: dict, process: dict, labels: dict) -> str:
    lanes = lane_map(data)
    number_of = numbers(process)
    lines = flows_of(process)
    lanes_d, steps_d, flows_d = diagram(data, process)
    gone = {step["key"] for step in steps_of(process) if step["change"] == "removed"}
    # The chart shows the flow as it will be: a removed step is in the table below, struck from the chart
    steps_d = [step for step in steps_d if step.key not in gone]
    flows_d = [flow for flow in flows_d if flow.src not in gone and flow.dst not in gone]
    used = [lane for lane in data["project"].get("lanes") or [] if any(step["lane"] == lane["key"] for step in steps_of(process))]
    out = [f"# {process['id']} {process['title']}", "",
           f"[{labels['document']}](../../processes.md) · {labels['status_' + process['status']]}"
           + (f" ({process['confirmed_by']} {process.get('confirmed_on') or ''})".replace(" )", ")") if process.get("confirmed_by") else ""), "",
           f"- {labels['purpose']}: {process['purpose']}", f"- {labels['trigger']}: {process['trigger']}",
           f"- {labels['outcome']}: {process['outcome']}",
           f"- {labels['lanes']}: " + ", ".join(str(lane["name"]) for lane in used),
           "", "```mermaid", swimlane.mermaid(lanes_d, steps_d, flows_d),
           "```", "", f"## {labels['steps']}", "",
           f"| # | {labels['who']} | {labels['step']} | {labels['means']} | {labels['change']} | {labels['now']} | "
           f"{labels['next']} | {labels['requirements']} |", "|---|---|---|---|---|---|---|---|"]
    for number, step in enumerate(steps_of(process), 1):
        after = ", ".join([(f"{when}: " if when else "") + str(number_of[target])
                           for source, target, when in lines
                           if source == step["key"] and (target not in gone or step["key"] in gone)]
                          + [(f"{when}: " if when else "") + f"→ {target}"
                             for source, target, when in links_of(process) if source == step["key"]])
        name = step["name"] + (f" ({labels['proposed']})" if step.get("proposed") else "")
        detail = f"**{md_cell(name)}**" + (f"<br>{md_cell(step['detail'])}" if step.get("detail") else "")
        out.append(f"| {number} | {md_cell(lanes[step['lane']]['name'])} | {detail} | {labels['means_' + step['means']]} | "
                   f"{labels['change_' + step['change']]} | {md_cell(step.get('now', ''))} | {md_cell(after)} | "
                   f"{' '.join(f'`{r}`' for r in step.get('requirements') or [])} |")
    asked = [(0, "", question) for question in process.get("open") or []] + [
        (number, step["name"], question) for number, step in enumerate(steps_of(process), 1)
        for question in step.get("open") or []]
    if asked:
        out += ["", f"## {labels['open_title']}", ""]
        out += ["- " + (f"{number}. {name}: " if number else "") + f"{question['question']} "
                f"({labels['waiting_on']}: {', '.join(waiting_on(question))})" for number, name, question in asked]
    return "\n".join(out) + "\n"


def md_index(data: dict, labels: dict) -> str:
    project = data["project"]
    out = [f"# {project['title']}", "", f"{labels['document']} · [HTML](processes.html)", "", project.get("summary", ""),
           "", f"## {labels['processes']}", "",
           f"| ID | {labels['process']} | {labels['status']} | {labels['steps']} | "
           + " | ".join(labels["change_" + change] for change in CHANGES) + " |", "|---|---|---|---|---|---|---|---|"]
    for process in data["processes"]:
        count = Counter(step["change"] for step in steps_of(process))
        out.append(f"| [{process['id']}](md/{process['_folder']}/{process['id']}.md) | {md_cell(process['title'])} | "
                   f"{labels['status_' + process['status']]} | {len(steps_of(process))} | "
                   + " | ".join(str(count[change]) for change in CHANGES) + " |")
    hand = [(process["id"], target, when) for process in data["processes"] for _, target, when in links_of(process)]
    if hand:
        out += ["", f"## {labels['map']}", ""]
        out += [f"- {source} → {target}" + (f" ({when})" if when else "") for source, target, when in hand]
    used, uncovered, pending = trace(data)
    known = requirement_items(data)
    state = lambda ident: (f" ({labels.get('req_' + str(known[ident].get('status')), known[ident].get('status'))})"
                           if known.get(ident, {}).get("status") not in (None, "agreed") else "")
    if used:
        out += ["", f"## {labels['trace_used']}", "", f"| {labels['requirement']} | {labels['title']} | {labels['used_in']} |", "|---|---|---|"]
        out += [f"| `{ident}`{state(ident)} | {md_cell(known.get(ident, {}).get('title', ''))} | "
                + "<br>".join(f"{process} {number}. {md_cell(name)}" for process, number, name in places) + " |" for ident, places in sorted(used.items())]
    if uncovered:
        out += ["", f"## {labels['trace_uncovered']}", "", labels["uncovered_note"], ""] + [f"- `{i}` {known.get(i, {}).get('title', '')}" for i in uncovered]
    if pending:
        out += ["", f"## {labels['trace_pending']}", ""] + [f"- `{i}`{state(i)} {known.get(i, {}).get('title', '')}" for i in pending]
    asked = open_items(data)
    if asked:
        out += ["", f"## {labels['open_title']}", ""]
        out += [f"- {ident}" + (f" {number}. {name}" if number else "") + f": {question['question']} "
                f"({labels['waiting_on']}: {', '.join(waiting_on(question))})" for ident, number, name, question in asked]
    waiting = proposals(data)
    if waiting:
        out += ["", f"## {labels['proposed_title']}", ""]
        out += [f"- {ident} {number}. {name}: {reason}" for ident, number, name, reason in waiting]
    if project.get("history"):
        out += ["", f"## {labels['history']}", ""]
        out += [f"- {entry['date']} {entry['summary']} ({source_text(entry['source'])})" for entry in project["history"]]
    out += ["", f"_{labels['generated']}_"]
    return "\n".join(out) + "\n"


def write_outputs(root: Path, data: dict, labels: dict, with_md: bool) -> list[Path]:
    written = [root / "processes.html"]
    written[0].write_text(render(data, labels), encoding="utf-8")
    folder = root / "md"
    if folder.exists():
        shutil.rmtree(folder)
    index = root / "processes.md"
    if with_md:
        index.write_text(md_index(data, labels), encoding="utf-8")
        written.append(index)
        for process in data["processes"]:
            path = folder / process["_folder"] / f"{process['id']}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(md_process(data, process, labels), encoding="utf-8")
            written.append(path)
    elif index.exists():
        index.unlink()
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
    taken = [int(PROCESS_ID.match(process["id"]).group(2)) for process in data["processes"]
             if PROCESS_ID.match(str(process.get("id") or "")) and process["id"].split("-")[1] == code]
    return numbered(f"BP-{code}-", max(taken, default=0) + 1, [process["id"] for process in data["processes"] if PROCESS_ID.match(str(process.get("id") or ""))])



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


def brief(root: Path, idents: list[str]) -> int:
    """What is written already, so that a change to one process does not start with reading every file. Without an id:
    every process in a line, with its steps by name. With ids: those processes exactly as their files hold them."""
    source = root / "source"
    found = {}
    for path in sorted(source.rglob("BP-*.json")):
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            found[str(item["id"])] = (path.relative_to(root).as_posix(), item)
    if idents:
        unknown = [ident for ident in idents if ident not in found]
        if unknown:
            print(f"no process with this id: {', '.join(unknown)}. Ids: {', '.join(sorted(found))}", file=sys.stderr)
            return 1
        print(json.dumps([{"file": found[ident][0], **found[ident][1]} for ident in idents], ensure_ascii=False, indent=1))
        return 0
    print(f"{len(found)} processes. A process in full: --brief ID ...")
    for ident, (where, process) in found.items():
        steps = [step for step in process.get("steps") or [] if isinstance(step, dict)]
        cites = sorted({str(cited) for step in steps for cited in (step.get("requirements") or []) + (step.get("decisions") or [])}
                       | {str(cited) for cited in (process.get("requirements") or []) + (process.get("decisions") or [])})
        print(f"\n{ident}  [{process.get('status', '')}]  {process.get('title')}  {where}")
        for name in ("purpose", "trigger", "outcome"):
            if process.get(name):
                print(f"  {name}: {' '.join(str(process[name]).split())}")
        print("  steps: " + " > ".join(f"{step.get('lane')}: {step.get('name')}" for step in steps))
        if cites:
            print("  cites: " + ", ".join(cites))
    return 0


def _index_again() -> None:
    """A document was written: write the index of all documents again, so that a new document is listed at once and not
    only when the next session starts. The index is the work of the find-dev-docs skill, which stands beside this one."""
    import os
    import subprocess
    if {"--check", "--brief", "--kit", "-h", "--help"} & set(sys.argv[1:]) or os.environ.get("DEVDOCS_NO_INDEX"):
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
    parser.add_argument("root", nargs="?", help="the process folder, normally docs/processes")
    parser.add_argument("--icons", nargs="+", metavar="WORD",
                        help="list the icons whose name or tags hold every word, and stop")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--next-id", metavar="AREA", help="print the next free process id of an area")
    parser.add_argument("--brief", nargs="*", metavar="ID", default=None,
                        help="print what is written and write nothing: every process in a line with its steps by name; "
                             "with ids, those processes in full")
    args = parser.parse_args()
    set_up_or_stop(args)
    if args.brief is not None and args.root:
        sys.exit(brief(Path(args.root), args.brief))
    if args.icons:
        found = icons.search(args.icons)
        for name, tags in found:
            print(f"{name}\t{tags}")
        if not found:
            print("no icon matches every word; try one word, or a more general one", file=sys.stderr)
        return
    if not args.root:
        parser.error("the process folder is required")
    root = Path(args.root)
    data = load(root)
    name_ids(data, requirement_items(data), data.get("register"))
    if args.next_id:
        print(next_id(data, args.next_id))
        return
    lang = str(data["project"].get("lang") or "en")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    missing = sorted(set(load_labels("en") or {}) - set(labels))
    if missing:
        fail([f"labels for language '{lang}' lack: {', '.join(missing)}. Give them in a 'labels' object in "
              "project.json, using labels/en.json as the list of keys"])
    errors, warnings = validate(data)
    warnings += unread_source(root)
    errors += decisions_out_of_force(args.root, data["project"])
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    used, uncovered, pending = trace(data)
    known = requirement_items(data)
    for ident in uncovered:
        print(f"WARNING: {ident} is agreed but appears in no process and is not listed in project.json "
              "'no_process'", file=sys.stderr)
    for ident, places in sorted(used.items()):
        status = known.get(ident, {}).get("status")
        where = ", ".join(f"{process} step {number}" for process, number, _ in places)
        if known and ident not in known:
            print(f"WARNING: {ident} ({where}) is not in the requirements specification", file=sys.stderr)
        elif status and status != "agreed":
            print(f"WARNING: {ident} is {status}, not agreed; {where} rests on it", file=sys.stderr)
    asked = open_items(data)
    if asked:
        people = Counter(name for _, _, _, question in asked for name in waiting_on(question))
        print(f"WARNING: {len(asked)} question(s) wait for confirmation: "
              + ", ".join(f"{name} {count}" for name, count in people.most_common()), file=sys.stderr)
    waiting = proposals(data)
    if waiting:
        print(f"WARNING: {len(waiting)} proposed step(s) wait for the user's decision: "
              + ", ".join(f"{ident} step {number}" for ident, number, _, _ in waiting), file=sys.stderr)
    if args.check:
        print(f"ok: {len(data['processes'])} processes")
        return
    written = write_outputs(root, data, labels, not args.no_md)
    print(f"processes: {len(data['processes'])}, steps: {sum(len(steps_of(p)) for p in data['processes'])}")
    for path in written[:2]:
        print(f"wrote {path}")
    if len(written) > 2:
        print(f"wrote {len(written) - 2} files under {root / 'md'}")


if __name__ == "__main__":
    main()
