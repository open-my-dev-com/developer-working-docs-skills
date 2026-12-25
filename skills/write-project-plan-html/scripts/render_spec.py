#!/usr/bin/env python3
"""Render a project plan (phases, first-cut WBS, milestones, Gantt chart) from its JSON source.

    python3 render_spec.py docs/plan            # HTML + Markdown
    python3 render_spec.py docs/plan --check    # validate only

Standard library only. The source is under <root>/source; everything else under <root> is
generated and must not be edited by hand. Effort is in person-months. One person-month is
taken as one calendar month of one person.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import re
import sys
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
KINDS = ("design", "build", "test", "environment", "management", "release", "other")
NEEDS_REQUIREMENT = ("design", "build")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
TASK_ID = re.compile(r"^W-\d+(-\d+){0,2}$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_DAYS = 30.44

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
button.zoom,button.fold-all{margin-left:6px; height:26px; padding:0 10px; border:1px solid var(--line); border-radius:6px; background:var(--paper); color:var(--ink); font:inherit; font-size:12px; cursor:pointer}
.gantt text{font-family:inherit}
.gantt .axis{stroke:#d5dde3; stroke-width:1}
.gantt .axis.year{stroke:#9fb0ba}
.gantt .mt{font-size:11px; fill:#5d6b78}
.gantt .ph{fill:#f3f6f7}
.gantt .pht{font-size:12px; font-weight:700; fill:#3b4a57}
.gantt .tn{font-size:12px; fill:#18222d}
.gantt .tn.parent{font-weight:700}
.gantt .te{font-size:11px; fill:#5d6b78}
.gantt .bar{fill:#0b6b5d}
.gantt .bar.k-management,.gantt .bar.k-environment,.gantt .bar.k-release{fill:#6b7b88}
.gantt .bar.k-test{fill:#3f6fa8}
.gantt .bar.parent{fill:none; stroke:#3b4a57; stroke-width:1.5}
.gantt .bar.provisional{fill-opacity:.55; stroke:#0b6b5d; stroke-dasharray:4 3}
.gantt .bar.waiting{fill:#f0a92b}
.gantt .buffer{fill:url(#hatch); stroke:#c58a00; stroke-width:1}
.gantt .ms{fill:#b42318}
.gantt .mst{font-size:11px; font-weight:700; fill:#b42318}
.gantt .msl{stroke:#b42318; stroke-width:1; stroke-dasharray:3 3}
.gantt .row:hover .hl{fill:#eef5f4}
.gantt .hl{fill:transparent}
.gantt .fold-btn{cursor:pointer; display:none; outline:none} .js .gantt .fold-btn{display:inline}
.gantt .fold-btn .caret{fill:#5d6b78; transform-box:fill-box; transform-origin:center; transition:transform .12s ease}
.gantt .fold-btn[aria-expanded="false"] .caret{transform:rotate(-90deg)}
.gantt .fold-btn:focus-visible rect{stroke:#0b6b5d}
.gantt .row.gone{display:none}
button.fold-all{display:none} .js button.fold-all{display:inline-block}
.legend{display:flex; flex-wrap:wrap; gap:14px; margin:8px 0 0; color:var(--muted); font-size:12px}
.legend i{display:inline-block; width:22px; height:10px; margin-right:5px; vertical-align:middle; border-radius:2px}
table.wbs td.num,table.wbs th.num,table.sum td.num,table.sum th.num{text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums}
table.sum td.num .sub,table.wbs td.num .sub{white-space:normal; min-width:150px; text-align:right}
table.sum td.name{min-width:220px}
table.sum,table.wbs{min-width:860px}
.table-wrap>table{min-width:720px}
td.name{min-width:150px}
.tabs{overflow-x:auto} .tabs button{white-space:nowrap; flex:none}
td.name .sub,td.task .sub{white-space:normal}
table.wbs tr.lv0 td{background:var(--group); font-weight:700}
table.wbs tr.lv2 td:nth-child(2){padding-left:26px}
table.wbs tr.lv3 td:nth-child(2){padding-left:46px}
table.wbs td.task{min-width:240px}
table.sum tr.total td{background:var(--head); font-weight:700}
.prov{display:inline-block; margin-left:6px; padding:0 6px; border:1px dashed #0b6b5d; border-radius:999px; color:#0b6b5d; font-size:11px; line-height:16px}
.late,.sub.late,table .sub.late{color:#b42318; font-weight:700}
.behind{margin:0 0 12px; padding:10px 14px; border:1px solid #f0c4bf; border-radius:6px; background:#fdf1f0; color:#b42318}
.ms-cards{display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:14px; align-items:start}
.ms-card{padding:14px 16px; border:1px solid var(--line); border-top:3px solid #b42318; border-radius:8px; background:var(--paper)}
.ms-card header{display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 10px; margin-bottom:8px}
.ms-card h3{margin:0; font-size:15px}
.ms-with{color:var(--muted); font-size:12px}
.ms-dates{display:flex; flex-wrap:wrap; gap:10px 22px; margin:0 0 10px; padding:10px 0; border-top:1px solid var(--line); border-bottom:1px solid var(--line)}
.ms-date b{display:block; font-size:16px; font-variant-numeric:tabular-nums}
.ms-date b.pending{font-size:13px; font-weight:600; color:var(--muted)}
.ms-date .sub{display:block; max-width:240px; color:var(--muted); font-size:12px; font-weight:400}
.ms-k{display:block; color:var(--muted); font-size:11px; font-weight:700; letter-spacing:.02em}
.ms-card ul{margin:4px 0 8px; padding-left:18px}
.ms-after{margin:0; color:var(--muted); font-size:12px}
.ms-late{margin:0 0 8px; padding:4px 8px; border-radius:6px; background:#fdf1f0; color:#b42318; font-size:12px; font-weight:700}
.ms-card.is-late{border-color:#f0c4bf; border-top-color:#b42318}
.premise{margin:0 0 12px; padding:10px 14px; border-left:3px solid var(--accent); background:#f4f9f8; border-radius:0 6px 6px 0}
.premise ul{margin:4px 0 0; padding-left:18px}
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
  [].forEach.call(document.querySelectorAll('svg.gantt'),function(svg){
    var top=+svg.dataset.top, rowH=+svg.dataset.row, rows=[].slice.call(svg.querySelectorAll('g.row'));
    var width=svg.viewBox.baseVal.width, closed={};
    var bar=svg.closest('.diagram').previousElementSibling, all=bar?bar.querySelector('button.fold-all'):null;
    var parents=rows.filter(function(r){return r.querySelector('.fold-btn');});
    function hidden(row){
      var id=row.dataset.parent;
      while(id){ if(closed[id]){return true;} var up=svg.querySelector('g.row[data-id="'+id+'"]'); id=up?up.dataset.parent:''; }
      return false;
    }
    function layout(){
      var n=0;
      rows.forEach(function(row){
        var gone=hidden(row); row.classList.toggle('gone',gone);
        if(!gone){row.setAttribute('transform','translate(0 '+(top+n*rowH)+')'); n++;}
        var btn=row.querySelector('.fold-btn'); if(btn){btn.setAttribute('aria-expanded',closed[row.dataset.id]?'false':'true');}
      });
      var bottom=top+n*rowH, height=bottom+44;
      [].forEach.call(svg.querySelectorAll('.vl'),function(line){line.setAttribute('y2',bottom+(+line.dataset.pad));});
      svg.querySelector('g.foot').setAttribute('transform','translate(0 '+bottom+')');
      svg.setAttribute('viewBox','0 0 '+width+' '+height); svg.setAttribute('height',height);
      if(all){
        var every=parents.length&&parents.every(function(r){return closed[r.dataset.id];});
        all.textContent=every?all.dataset.open:all.dataset.fold; all.dataset.state=every?'closed':'open';
      }
    }
    parents.forEach(function(row){
      var btn=row.querySelector('.fold-btn');
      function flip(){closed[row.dataset.id]=!closed[row.dataset.id]; layout();}
      btn.addEventListener('click',flip);
      btn.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault(); flip();}});
    });
    if(all){
      if(!parents.length){all.style.display='none';}
      all.addEventListener('click',function(){
        var shut=all.dataset.state!=='closed'; parents.forEach(function(r){closed[r.dataset.id]=shut;}); layout();
      });
    }
  });
  [].forEach.call(document.querySelectorAll('button.zoom'),function(button){
    button.addEventListener('click',function(){
      var box=button.closest('.diagram-bar').nextElementSibling, full=box.classList.toggle('full');
      button.textContent=full?button.dataset.fit:button.dataset.full;
    });
  });
  if(window.innerWidth<760){      // fitted to a narrow window the text of a diagram is too small to read: start at actual size
    [].forEach.call(document.querySelectorAll('button.zoom'),function(button){button.click();});
  }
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
table.wbs td.task{min-width:230px}
table.wbs .pill.kind{margin-left:6px; font-size:11px; font-weight:400; color:var(--muted)}
table.wbs td.num .sub, table.sum td.num .sub{min-width:0}
table.sum, table.wbs, .table-wrap>table{min-width:0}
table.wbs td.code.nowrap, table.wbs td.per{white-space:nowrap}
table.wbs td.per .sub{white-space:normal}
table.wbs td.num .sub{max-width:170px; margin-left:auto}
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


def read_json(path: Path):
    _SOURCE_READ.append(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except ValueError as error:
        fail([f"{path}: not valid JSON ({error})"])


def find_root(root: Path, base: str) -> Path | None:
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        if (candidate / "source").is_dir():
            return candidate
    return None


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "problems": []}
    for name in ("phases", "wbs", "milestones"):
        value = read_json(source / f"{name}.json")
        if value is None:
            value = []
        if not isinstance(value, list):
            data["problems"].append(f"{name}.json: must hold a list")
            value = []
        data[name] = [item for item in value if isinstance(item, dict)]
    data["requirements"], data["register"] = {}, {}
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
    return data


def walk(tasks: list[dict], depth: int = 1, parent: dict | None = None):
    for task in tasks:
        if isinstance(task, dict):
            yield task, depth, parent
            yield from walk(task.get("children") or [], depth + 1, task)


def after_names(data: dict, idents: list) -> str:
    """The tasks something comes after, by name with the id behind it: an id alone says nothing to a reader."""
    names = {task["id"]: task.get("name", "") for task, _, _ in walk(data["wbs"]) if task.get("id")}
    return ", ".join(f"{names[ident]} ({ident})" if names.get(ident) else str(ident) for ident in idents or [])


def is_leaf(task: dict) -> bool:
    return not task.get("children")


def effort_of(task: dict) -> tuple[float, float] | None:
    """The estimate of a task without children, as (low, high) person-months."""
    estimate = task.get("estimate")
    if not isinstance(estimate, dict):
        return None
    number = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    if number(estimate.get("months")):
        return float(estimate["months"]), float(estimate["months"])
    if number(estimate.get("min")) and number(estimate.get("max")) and estimate["min"] <= estimate["max"]:
        return float(estimate["min"]), float(estimate["max"])
    return None


def total_of(task: dict) -> tuple[float, float]:
    if is_leaf(task):
        return effort_of(task) or (0.0, 0.0)
    low = high = 0.0
    for child in task["children"]:
        a, b = total_of(child)
        low, high = low + a, high + b
    return low, high


def people_of(phase: dict) -> float:
    """How many people work on a phase: the sum of its team."""
    total = 0.0
    for member in phase.get("team") or []:
        count = member.get("people") if isinstance(member, dict) else None
        if isinstance(count, (int, float)) and not isinstance(count, bool) and count > 0:
            total += float(count)
    return total


def unit(labels: dict, key: str, name: str = "unit") -> str:
    return f"{labels[key]} ({labels[name]})"


def waiting(data: dict, item: dict) -> list[dict]:
    return [data["register"][ident] for ident in item.get("decisions") or []
            if (data["register"].get(ident) or {}).get("status") == "waiting"]


def common_basis(data: dict) -> str:
    """The basis the estimates share, said once above the table: the plan's own 'estimate_basis', or a text three or more tasks repeat."""
    if data["project"].get("estimate_basis"):
        return str(data["project"]["estimate_basis"])
    bases: dict[str, int] = {}
    for task, _, _ in walk(data["wbs"]):
        text = str((task.get("estimate") or {}).get("basis") or "") if is_leaf(task) else ""
        if text:
            bases[text] = bases.get(text, 0) + 1
    return max(bases, key=bases.get) if bases and max(bases.values()) >= 3 else ""


def late_text(milestone: dict, labels: dict) -> str:
    """How far behind the fixed date, and how much of that is the buffer of the phase it closes."""
    text = labels["late_by"].format(days=milestone["_late"])
    return text + (". " + labels["late_buffer"].format(days=milestone["_slack"]) if milestone.get("_slack") else "")


def buffer_rule(phase: dict) -> str:
    buffer = phase.get("buffer") if isinstance(phase.get("buffer"), dict) else {}
    percent = buffer.get("percent")
    return f"{percent:g}%" if isinstance(percent, (int, float)) and not isinstance(percent, bool) and not isinstance(buffer.get("months"), (int, float)) else ""


def buffer_of(phase: dict, effort_high: float) -> float:
    """Person-months of slack the phase holds, shown as its own line and never hidden in tasks."""
    buffer = phase.get("buffer") if isinstance(phase.get("buffer"), dict) else {}
    if isinstance(buffer.get("months"), (int, float)) and not isinstance(buffer.get("months"), bool):
        return float(buffer["months"])
    if isinstance(buffer.get("percent"), (int, float)) and not isinstance(buffer.get("percent"), bool):
        return effort_high * float(buffer["percent"]) / 100
    return 0.0


def schedule(data: dict) -> None:
    """Place every task on a time line in months from the start of the project.

    A task lasts its effort (the high end, when a range is given) divided by the people on
    it. It starts when the tasks it comes after are done and when the phase has people free.
    A task with "span": "phase" is done alongside the others: it runs as long as the phase's
    work does and takes nobody away from it.
    Phases follow one another unless a phase says when it starts.
    """
    tasks = {task["id"]: task for task, _, _ in walk(data["wbs"]) if task.get("id")}
    cursor: float | None = 0.0
    for phase in data["phases"]:
        start = phase.get("start_month")
        fixed = isinstance(start, (int, float)) and not isinstance(start, bool)
        if not people_of(phase) or (cursor is None and not fixed):
            # Nobody can say yet who works on it (or on a phase before it): the effort stands,
            # the dates wait. No number is made up to draw them.
            mine = [task for task, _, _ in walk(data["wbs"]) if is_leaf(task) and task.get("phase") == phase.get("key")]
            phase["_buffer"] = buffer_of(phase, sum(effort_of(task)[1] for task in mine if effort_of(task)))
            phase["_undated"] = True
            cursor = None
            continue
        phase["_start"] = float(start) if fixed else cursor
        capacity = people_of(phase)
        placed: list[dict] = []
        leaves = [task for task, _, _ in walk(data["wbs"]) if is_leaf(task) and task.get("phase") == phase.get("key")]
        along = [task for task in leaves if task.get("span") == "phase"]
        pending = [task for task in leaves if task.get("span") != "phase"]
        guard = 0
        while pending and guard < 10000:
            guard += 1
            progressed = False
            for task in list(pending):
                before = [tasks[ident] for ident in task.get("after") or [] if ident in tasks]
                if any("_end" not in other for other in before):
                    continue
                people = float(task.get("people") or 1)
                effort = effort_of(task)
                duration = (effort[1] / people) if effort else 0.0
                earliest = max([phase["_start"]] + [other["_end"] for other in before])
                candidates = sorted({earliest} | {other["_end"] for other in placed if other["_end"] > earliest})
                begin = candidates[-1]
                for moment in candidates:
                    points = [moment] + [other["_start"] for other in placed if moment < other["_start"] < moment + duration]
                    if all(sum(float(other.get("people") or 1) for other in placed
                               if other["_start"] <= point < other["_end"]) + people <= capacity + 1e-9
                           for point in points):
                        begin = moment
                        break
                task["_start"], task["_end"] = begin, begin + duration
                placed.append(task)
                pending.remove(task)
                progressed = True
            if not progressed:
                for task in pending:
                    task["_start"] = task["_end"] = phase["_start"]
                break
        work_end = max([task["_end"] for task in placed] + [phase["_start"]])
        for task in along:
            effort = effort_of(task)
            alone = (effort[1] / float(task.get("people") or 1)) if effort else 0.0
            task["_start"], task["_end"] = phase["_start"], (work_end if placed else phase["_start"] + alone)
        work_end = max([work_end] + [task["_end"] for task in along])
        high = sum(effort_of(task)[1] for task in leaves if effort_of(task))
        phase["_work_end"] = work_end
        phase["_buffer"] = buffer_of(phase, high)
        phase["_end"] = work_end + phase["_buffer"] / capacity
        cursor = phase["_end"] if cursor is None else max(cursor, phase["_end"])
    for task, _, _ in reversed(list(walk(data["wbs"]))):
        if not is_leaf(task):
            children = [child for child in task["children"] if "_start" in child]
            if children:
                task["_start"] = min(child["_start"] for child in children)
                task["_end"] = max(child["_end"] for child in children)
    phases = {phase.get("key"): phase for phase in data["phases"]}
    for milestone in data["milestones"]:
        ends = [tasks[ident]["_end"] for ident in milestone.get("after") or [] if "_end" in tasks.get(ident, {})]
        if milestone.get("end_of") in phases:
            ends.append(phases[milestone["end_of"]].get("_end"))
        if milestone.get("after") and any("_end" not in tasks.get(ident, {}) for ident in milestone["after"]):
            ends.append(None)
        milestone["_at"] = max(ends) if ends and None not in ends else None
    data["_undated"] = any(phase.get("_undated") for phase in data["phases"])
    data["_length"] = max([phase["_end"] for phase in data["phases"] if "_end" in phase] + [0.0])


def start_date(data: dict) -> datetime.date | None:
    value = str(data["project"].get("start") or "")
    return datetime.date.fromisoformat(value) if DATE.match(value) else None


def when(data: dict, month: float | None, labels: dict) -> str:
    """A point on the time line as a date when the project has a start date, otherwise as a month count."""
    if month is None:
        return ""
    begin = start_date(data)
    if begin:
        return (begin + datetime.timedelta(days=round(month * MONTH_DAYS))).isoformat()
    return labels["month_n"].format(n=f"{month:.1f}".rstrip("0").rstrip("."))


def span_text(data: dict, item: dict, labels: dict, joiner: str = " ~ ") -> str:
    """From when to when, or that it waits for the team to be known."""
    if "_start" not in item:
        return labels["people_pending"]
    return when(data, item["_start"], labels) + joiner + when(data, item["_end"], labels)


def num(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".") if value else "0"


def effort_text(low: float, high: float) -> str:
    return num(low) if abs(low - high) < 1e-9 else f"{num(low)}~{num(high)}"


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    confirmed = project.get("status") == "confirmed"
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    if project.get("status") not in STATUSES:
        errors.append(f"project.json: 'status' must be one of {', '.join(STATUSES)}")
    if confirmed and not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on", "")))):
        errors.append("project.json: a confirmed plan needs 'confirmed_by' and 'confirmed_on'")
    if project.get("start") and not DATE.match(str(project["start"])):
        errors.append("project.json: 'start' is a date, YYYY-MM-DD; leave it out while the start is not known")
    if not project.get("premises"):
        errors.append("project.json: 'premises' is required: what the plan assumes (who works on it, how, what is "
                      "not included), each a sentence")
    phases = {}
    for phase in data["phases"]:
        key = phase.get("key")
        if not KEY.match(str(key or "")) or key in phases:
            errors.append(f"phases.json: {key}: 'key' must be lowercase, start with a letter, and be used once")
            continue
        phases[key] = phase
        if not phase.get("name") or not phase.get("goal"):
            errors.append(f"phases.json: {key}: 'name' and 'goal' (what exists at its end) are required")
        team = phase.get("team")
        basis = phase.get("team_basis")
        if not team:
            if not waiting(data, phase):
                errors.append(f"phases.json: {key}: 'team' is required. When it is not decided, either agree a team "
                              "for now with the user (with \"provisional\": true and 'revisit' in 'team_basis'), or "
                              "register the question and list its id under 'decisions'; the dates then wait for it")
        else:
            if not isinstance(team, list) or any(
                    not isinstance(member, dict) or not member.get("role") or isinstance(member.get("people"), bool)
                    or not isinstance(member.get("people"), (int, float)) or member["people"] <= 0 for member in team):
                errors.append(f"phases.json: {key}: 'team' lists who works on the phase: each entry a 'role' and how "
                              "many 'people' (0.5 for half of someone's time), with 'name' when it is known")
            if not isinstance(basis, dict) or not basis.get("by") or not DATE.match(str(basis.get("on", ""))):
                errors.append(f"phases.json: {key}: 'team_basis' says who confirmed the team and when: "
                              "{\"by\": a person, \"on\": a date}. A file is not a basis; ask the user")
            elif basis.get("provisional") and not basis.get("revisit"):
                errors.append(f"phases.json: {key}: a provisional team says in 'revisit' when it is looked at again")
            elif confirmed and basis.get("provisional"):
                errors.append(f"phases.json: {key}: the team is still provisional; a confirmed plan needs it settled")
        buffer = phase.get("buffer")
        if buffer is not None:
            if not isinstance(buffer, dict) or not (("months" in buffer) ^ ("percent" in buffer)) or not buffer.get("reason"):
                errors.append(f"phases.json: {key}: 'buffer' gives 'months' or 'percent' (one of them) and a 'reason'; "
                              "the amount is the user's to set")
        elif confirmed:
            errors.append(f"phases.json: {key}: a confirmed plan says how much slack the phase holds: 'buffer' with "
                          "'months' or 'percent' (0 is allowed) and a 'reason'")
    if not phases:
        errors.append("phases.json: at least one phase is required")

    ids: dict[str, dict] = {}
    for task, depth, parent in walk(data["wbs"]):
        ident = task.get("id")
        if not TASK_ID.match(str(ident or "")) or ident in ids:
            errors.append(f"wbs.json: {ident}: an id looks like W-1, W-1-2 or W-1-2-3 and is used once")
            continue
        ids[ident] = task
        if parent and not str(ident).startswith(str(parent.get("id")) + "-"):
            errors.append(f"wbs.json: {ident}: the id of a task under {parent.get('id')} starts with {parent.get('id')}-")
        if depth > 3:
            errors.append(f"wbs.json: {ident}: tasks nest three levels at most")
        if not task.get("name"):
            errors.append(f"wbs.json: {ident}: 'name' is required")
        if parent is None or task.get("phase"):
            if task.get("phase") not in phases:
                errors.append(f"wbs.json: {ident}: 'phase' must be one of {', '.join(phases)}")
        if parent is not None and not task.get("phase"):
            task["phase"] = parent.get("phase")
        if parent is not None and not task.get("kind"):
            task["kind"] = parent.get("kind")
        if task.get("kind") not in KINDS:
            errors.append(f"wbs.json: {ident}: 'kind' must be one of {', '.join(KINDS)}")
        cited = task.get("requirements") or (parent.get("requirements") if parent and not task.get("requirements") else []) or []
        for req in task.get("requirements") or []:
            if not REQ_ID.match(str(req)):
                errors.append(f"wbs.json: {ident}: '{req}' is not a requirement id")
            elif data["requirements"] and req not in data["requirements"]:
                errors.append(f"wbs.json: {ident}: requirement {req} does not exist")
        if task.get("kind") in NEEDS_REQUIREMENT and not cited and not waiting(data, task):
            errors.append(f"wbs.json: {ident}: a {task.get('kind')} task says which requirements it delivers; work that "
                          "no requirement asks for is a proposal for the decision register")
        if task.get("kind") not in NEEDS_REQUIREMENT and not cited and not task.get("reason") and is_leaf(task) \
                and not (parent and parent.get("reason")):
            errors.append(f"wbs.json: {ident}: a task with no requirement says in 'reason' why it is needed")
        for ref in task.get("decisions") or []:
            entry = data["register"].get(ref)
            if entry is None:
                errors.append(f"wbs.json: {ident}: {ref} is not in the decision register")
            elif entry.get("status") in ("rejected", "withdrawn"):
                errors.append(f"wbs.json: {ident}: {ref} was {entry['status']}; remove the task or what it waited for")
        if is_leaf(task):
            estimate = task.get("estimate")
            if effort_of(task) is None:
                if not waiting(data, task):
                    errors.append(f"wbs.json: {ident}: 'estimate' gives 'months' (person-months), or 'min' and 'max' "
                                  "when it is not sure, with 'basis'. When nobody can say, register a question")
            else:
                if not estimate.get("basis") and not data["project"].get("estimate_basis"):
                    errors.append(f"wbs.json: {ident}: the estimate needs 'basis': who said it, what it was compared "
                                  "with, or how it was worked out in the conversation. When all estimates were made in one "
                                  "sitting, say that once in 'estimate_basis' of project.json")
                if estimate.get("provisional") and not estimate.get("revisit"):
                    errors.append(f"wbs.json: {ident}: a provisional estimate says in 'revisit' when it is looked at "
                                  "again (after which design, at which milestone)")
            if task.get("span") not in (None, "phase"):
                errors.append(f"wbs.json: {ident}: 'span' can only be 'phase' (done alongside the whole phase)")
            if task.get("span") and task.get("after"):
                errors.append(f"wbs.json: {ident}: a task that spans the phase comes after nothing; remove 'after'")
            people = task.get("people")
            if people is not None and (not isinstance(people, (int, float)) or isinstance(people, bool) or people <= 0):
                errors.append(f"wbs.json: {ident}: 'people' is a number above 0")
            elif people and task.get("phase") in phases and 0 < people_of(phases[task["phase"]]) < people:
                errors.append(f"wbs.json: {ident}: needs {people} people but the phase has "
                              f"{num(people_of(phases[task['phase']]))}")
        elif task.get("estimate"):
            errors.append(f"wbs.json: {ident}: has tasks under it, so its effort is their sum; remove 'estimate'")
    for ident, task in ids.items():
        for other in task.get("after") or []:
            if other not in ids:
                errors.append(f"wbs.json: {ident}: comes after {other}, which does not exist")
            elif not is_leaf(ids[other]) or not is_leaf(task):
                errors.append(f"wbs.json: {ident}: 'after' joins tasks that have no tasks under them")
    if not ids:
        errors.append("wbs.json: at least one task is required")

    keys = set()
    for milestone in data["milestones"]:
        key = milestone.get("key")
        if not KEY.match(str(key or "")) or key in keys:
            errors.append(f"milestones.json: {key}: 'key' must be lowercase, start with a letter, and be used once")
            continue
        keys.add(key)
        if not milestone.get("name") or not milestone.get("deliverables"):
            errors.append(f"milestones.json: {key}: 'name' and 'deliverables' (what is there on that day) are required")
        if not milestone.get("after") and milestone.get("end_of") not in phases:
            errors.append(f"milestones.json: {key}: say what it follows: 'after' (task ids) or 'end_of' (a phase)")
        for other in milestone.get("after") or []:
            if other not in ids:
                errors.append(f"milestones.json: {key}: follows {other}, which does not exist")
        if milestone.get("date") and not DATE.match(str(milestone["date"])):
            errors.append(f"milestones.json: {key}: 'date' is a fixed date, YYYY-MM-DD")
        if milestone.get("date") and not milestone.get("date_basis"):
            errors.append(f"milestones.json: {key}: a fixed date needs 'date_basis': who set it")
    if errors:
        return errors, warnings

    schedule(data)
    for task in ids.values():
        if is_leaf(task) and "_start" in task and task["_end"] == task["_start"] and effort_of(task):
            errors.append(f"wbs.json: {task['id']}: could not be placed; check 'after' for a loop")
    begin = start_date(data)
    for milestone in data["milestones"]:
        if milestone.get("date") and milestone.get("_at") is not None:
            if not begin:
                warnings.append(f"milestones.json: {milestone['key']}: has a fixed date but the plan has no 'start'; "
                                "it cannot be checked")
            else:
                planned = begin + datetime.timedelta(days=round(milestone["_at"] * MONTH_DAYS))
                fixed = datetime.date.fromisoformat(milestone["date"])
                milestone["_late"] = (planned - fixed).days
                phase = next((item for item in data["phases"] if item.get("key") == milestone.get("end_of")), None)
                if phase and not milestone.get("after") and phase.get("_work_end") is not None and phase.get("_end") is not None:
                    milestone["_slack"] = round((phase["_end"] - phase["_work_end"]) * MONTH_DAYS)     # the phase ends after its buffer
                if milestone["_late"] > 0:
                    warnings.append(f"milestones.json: {milestone['key']}: the plan reaches it on {planned}, "
                                    f"{milestone['_late']} days after the fixed date {fixed}")
    known = data["requirements"]
    covered = set()
    for task in ids.values():
        covered.update(task.get("requirements") or [])
        for req in task.get("requirements") or []:
            phase = (known.get(req) or {}).get("phase")
            if phase and phase != task.get("phase"):
                warnings.append(f"wbs.json: {task['id']} is in phase {task.get('phase')} but {req} is set for phase {phase}")
    for ident, requirement in sorted(known.items()):
        if requirement.get("status") == "retired" or requirement.get("priority") == "wont":
            continue
        if requirement.get("phase") and requirement["phase"] not in phases:
            warnings.append(f"{ident}: is set for phase '{requirement['phase']}', which the plan does not have")
        if ident not in covered and requirement.get("category") in ("functional", "interface", "nonfunctional") \
                and ident not in {entry.get("id") for entry in project.get("not_planned") or []}:
            warnings.append(f"{ident} ({requirement.get('status')}) is delivered by no task; plan it, or list it under "
                            "'not_planned' in project.json with the reason")
    if confirmed:
        waits = waiting_items(data)
        if waits:
            errors.append(f"project.json: confirmed but {len(waits)} item(s) of the decision register still wait: "
                          + ", ".join(entry["id"] for entry in waits))
    return errors, warnings


def waiting_items(data: dict) -> list[dict]:
    found: dict[str, dict] = {}
    holders = [task for task, _, _ in walk(data["wbs"])] + data["phases"] + data["milestones"]
    for holder in holders:
        for entry in waiting(data, holder):
            found[entry["id"]] = entry
    return list(found.values())


def table(headers: list[str], rows: list[str], cls: str = "", numeric: tuple = ()) -> str:
    num_class = ' class="num"'
    head = "".join(f'<th{num_class if index in numeric else ""}>{html.escape(text)}</th>'
                   for index, text in enumerate(headers))
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def gantt(data: dict, labels: dict) -> str:
    """The schedule as SVG. Every row is a group moved to its place, so that the script in the
    page can fold the tasks under a task away and move the rows below up."""
    rows: list[tuple] = []
    for phase in data["phases"]:
        rows.append(("phase", phase, 0, ""))
        for task, depth, parent in walk(data["wbs"]):
            if task.get("phase") == phase.get("key"):
                rows.append(("task", task, depth, parent["id"] if parent else ""))
        if phase.get("_buffer") and not phase.get("_undated"):
            rows.append(("buffer", phase, 1, ""))
    left, row_h, top = 300, 26, 46
    length = max(data["_length"], 1.0)
    months = int(length) + (1 if length % 1 else 0) + 1
    scale = max(46.0, min(120.0, 900.0 / months))
    width = left + months * scale + 30
    bottom = top + len(rows) * row_h
    height = bottom + 44
    begin = start_date(data)
    out = [f'<svg class="gantt" viewBox="0 0 {width:.0f} {height:.0f}" width="{width:.0f}" height="{height:.0f}" '
           f'data-top="{top}" data-row="{row_h}" xmlns="http://www.w3.org/2000/svg" role="img"><defs>'
           f'<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           f'<rect width="6" height="6" fill="#fdf7e7"/><line x1="0" y1="0" x2="0" y2="6" stroke="#e3b341" stroke-width="2"/>'
           f'</pattern></defs>']
    for index in range(months + 1):
        x = left + index * scale
        out.append(f'<line class="axis vl" data-pad="4" x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{bottom + 4}"/>')
        if index < months:
            if begin:
                moment = begin + datetime.timedelta(days=round(index * MONTH_DAYS))
                text = moment.strftime("%Y-%m-%d") if index == 0 else moment.strftime("%m-%d")
            else:
                text = labels["month_n"].format(n=index + 1)
            out.append(f'<text class="mt" x="{x + 4:.1f}" y="{top - 14}">{html.escape(text)}</text>')
    position = lambda month: left + month * scale
    for index, (kind, item, depth, parent) in enumerate(rows):
        ident = item.get("id", "") if kind == "task" else ""
        out.append(f'<g class="row" data-id="{html.escape(str(ident))}" data-parent="{html.escape(str(parent))}" '
                   f'transform="translate(0 {top + index * row_h})"><rect class="hl" x="0" y="0" width="{width:.0f}" height="{row_h}"/>')
        if kind == "phase":
            out.append(f'<rect class="ph" x="0" y="0" width="{width:.0f}" height="{row_h}"/>'
                       f'<text class="pht" x="8" y="17">{html.escape(str(item.get("name")))}</text>'
                       + (f'<text class="te" x="{left + 8}" y="17">{html.escape(labels["people_pending"])}</text>'
                          if item.get("_undated") else
                          f'<rect x="{position(item["_start"]):.1f}" y="10" '
                          f'width="{max(2.0, (item["_end"] - item["_start"]) * scale):.1f}" height="6" rx="3" fill="#3b4a57"/>'))
        elif kind == "buffer":
            capacity = people_of(item) or 1.0
            out.append(f'<text class="te" x="36" y="17">{html.escape(labels["buffer"])} '
                       f'{num(item["_buffer"])} {html.escape(labels["unit_short"])}</text>'
                       f'<rect class="buffer" x="{position(item["_work_end"]):.1f}" y="6" '
                       f'width="{max(2.0, item["_buffer"] / capacity * scale):.1f}" height="{row_h - 12}" rx="3"/>')
        else:
            leaf = is_leaf(item)
            low, high = total_of(item)
            classes = "bar" + ("" if leaf else " parent") + f' k-{item.get("kind")}'
            if leaf and (item.get("estimate") or {}).get("provisional"):
                classes += " provisional"
            if leaf and waiting(data, item):
                classes += " waiting"
            name = str(item.get("name"))
            room = left - 84 - depth * 14
            while name and sum(12 if ord(char) > 0x2E7F else 6.6 for char in name) > room:
                name = name[:-2] + "…" if len(name) > 2 else ""
            dated = "_start" in item
            x1, x2 = (position(item["_start"]), position(item["_end"])) if dated else (left, left)
            indent = 22 + (depth - 1) * 14
            if not leaf:
                out.append(f'<g class="fold-btn" tabindex="0" role="button" aria-expanded="true">'
                           f'<rect x="{indent - 16}" y="4" width="16" height="18" fill="transparent"/>'
                           f'<path class="caret" d="M{indent - 12} 10 l8 0 l-4 6z"/></g>')
            out.append(f'<text class="tn{"" if leaf else " parent"}" x="{indent}" y="17">'
                       f'<tspan class="te">{html.escape(str(item["id"]))}</tspan> {html.escape(name)}</text>'
                       + ("" if dated else f'<text class="te" x="{left + 8}" y="17">{effort_text(low, high)} '
                                           f'{html.escape(labels["unit_short"])}</text>'))
            if dated:
                out.append(f'<rect class="{classes}" x="{x1:.1f}" y="{7 if leaf else 9}" width="{max(2.0, x2 - x1):.1f}" '
                           f'height="{row_h - (14 if leaf else 18)}" rx="3"><title>{html.escape(str(item.get("name")))}: '
                           f'{effort_text(low, high)} {html.escape(labels["unit"])}</title></rect>'
                           f'<text class="te" x="{x2 + 5:.1f}" y="17">{effort_text(low, high)} {html.escape(labels["unit_short"])}</text>')
        out.append("</g>")
    for milestone in data["milestones"]:
        if milestone.get("_at") is not None:
            x = position(milestone["_at"])
            out.append(f'<line class="msl vl" data-pad="10" x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{bottom + 10}"/>')
    out.append(f'<g class="foot" transform="translate(0 {bottom})">')
    for milestone in data["milestones"]:
        if milestone.get("_at") is not None:
            x = position(milestone["_at"])
            out.append(f'<path class="ms" d="M{x:.1f} 8 l6 6 l-6 6 l-6 -6z"/>'
                       f'<text class="mst" x="{x:.1f}" y="36" text-anchor="middle">{html.escape(str(milestone.get("name")))}</text>')
    out.append("</g></svg>")
    return "".join(out)


def figure(svg: str, labels: dict) -> str:
    return (f'<div class="diagram-bar"><button class="fold-all" type="button" data-fold="{html.escape(labels["fold_all"])}" '
            f'data-open="{html.escape(labels["open_all"])}">{html.escape(labels["fold_all"])}</button>'
            f'<button class="zoom" type="button" data-full="{html.escape(labels["zoom_full"])}" '
            f'data-fit="{html.escape(labels["zoom_fit"])}">{html.escape(labels["zoom_full"])}</button></div>'
            f'<div class="diagram">{svg}</div>')


def phase_numbers(data: dict, phase: dict) -> tuple[float, float, float]:
    low = high = 0.0
    for task in data["wbs"]:
        if task.get("phase") == phase.get("key"):
            a, b = total_of(task)
            low, high = low + a, high + b
    return low, high, phase.get("_buffer", 0.0)


def team_text(phase: dict, labels: dict) -> str:
    lines = []
    for member in phase.get("team") or []:
        name = f' ({member["name"]})' if member.get("name") else ""
        lines.append(f'<span class="sub">{inline(member.get("role", ""))}{inline(name)} {num(float(member.get("people") or 0))}</span>')
    basis = phase.get("team_basis") if isinstance(phase.get("team_basis"), dict) else {}
    if not lines:
        return f'<span class="sub warn">{html.escape(labels["team_undecided"])}</span>'
    if basis.get("provisional"):
        lines.append(f'<span class="sub"><span class="prov" title="{html.escape(str(basis.get("revisit", "")))}">'
                     f'{html.escape(labels["provisional"])}</span></span>')
    if basis.get("by"):
        lines.append(f'<span class="sub">{html.escape(labels["confirmed_by_on"].format(by=basis["by"], on=basis.get("on", "")))}</span>')
    return "".join(lines)


def render_overview(data: dict, labels: dict) -> str:
    project = data["project"]
    premises = "".join(f"<li>{inline(text)}</li>" for text in project.get("premises") or [])
    rows, all_low, all_high, all_buffer = [], 0.0, 0.0, 0.0
    for phase in data["phases"]:
        low, high, buffer = phase_numbers(data, phase)
        all_low, all_high, all_buffer = all_low + low, all_high + high, all_buffer + buffer
        reason = (phase.get("buffer") or {}).get("reason", "")
        rows.append(f'<tr><td class="name">{inline(phase["name"])}<span class="sub">{inline(phase.get("goal", ""))}</span></td>'
                    f'<td class="nowrap">{html.escape(span_text(data, phase, labels, "|")).replace("|", "<br>")}</td>'
                    f'<td class="num">{num(people_of(phase)) if people_of(phase) else ""}{team_text(phase, labels)}</td>'
                    f'<td class="num">{effort_text(low, high)}</td>'
                    f'<td class="num">{num(buffer)}' + (f' <span class="sub-inline">({buffer_rule(phase)})</span>' if buffer_rule(phase) else "") + f'<span class="sub">{inline(reason)}</span></td>'
                    f'<td class="num"><b>{effort_text(low + buffer, high + buffer)}</b></td></tr>')
    rows.append(f'<tr class="total"><td>{html.escape(labels["total"])}</td><td class="nowrap">'
                f'{html.escape(labels["people_pending"] if data["_undated"] else when(data, 0.0, labels) + " ~ " + when(data, data["_length"], labels))}</td><td></td>'
                f'<td class="num">{effort_text(all_low, all_high)}</td><td class="num">{num(all_buffer)}</td>'
                f'<td class="num">{effort_text(all_low + all_buffer, all_high + all_buffer)}</td></tr>')
    late = [milestone for milestone in data["milestones"] if (milestone.get("_late") or 0) > 0]
    behind = "".join(f'<div class="behind"><b>{inline(milestone["name"])}</b>: {html.escape(labels["planned"])} '
                     f'{html.escape(when(data, milestone["_at"], labels))}, {html.escape(labels["fixed_date"])} '
                     f'{html.escape(str(milestone["date"]))}. {html.escape(late_text(milestone, labels))}</div>'
                     for milestone in late)
    return (behind + f'<div class="premise"><b>{html.escape(labels["premises"])}</b><ul>{premises}</ul></div>'
            f'<p class="note">{html.escape(labels["overview_note"])}</p>'
            + table([labels["phase"], labels["period"], labels["people"], labels["effort"],
                     labels["buffer"], labels["effort_total"]], rows, "sum", (2, 3, 4, 5)))


def render_schedule(data: dict, labels: dict) -> str:
    legend = "".join(f'<span><i style="{style}"></i>{html.escape(labels[key])}</span>' for key, style in (
        ("legend_work", "background:#0b6b5d"), ("legend_other", "background:#6b7b88"), ("legend_test", "background:#3f6fa8"),
        ("legend_provisional", "background:#0b6b5d8c; border:1px dashed #0b6b5d"),
        ("legend_waiting", "background:#f0a92b"), ("buffer", "background:#fdf7e7; border:1px solid #c58a00"),
        ("milestone", "background:#b42318; width:10px; transform:rotate(45deg)")))
    if labels["unit_short"] != labels["unit"]:          # the bars use the short form; say once what it stands for
        legend += f'<span>{html.escape(labels["unit_short"])}: {html.escape(labels["unit"])}</span>'
    return (f'<p class="note">{html.escape(labels["schedule_note"])}</p>' + figure(gantt(data, labels), labels)
            + f'<div class="legend">{legend}</div>')


def render_wbs(data: dict, labels: dict) -> str:
    rows = []
    common = common_basis(data)
    for phase in data["phases"]:
        low, high, buffer = phase_numbers(data, phase)
        rows.append(f'<tr class="lv0"><td colspan="2">{inline(phase["name"])}</td><td class="num">{effort_text(low, high)}</td>'
                    f'<td></td><td class="per">{html.escape(span_text(data, phase, labels)).replace(" ~ ", " ~<br>")}</td></tr>')
        for task, depth, parent in walk(data["wbs"]):
            if task.get("phase") != phase.get("key"):
                continue
            low, high = total_of(task)
            estimate = task.get("estimate") or {}
            marks = ""
            if estimate.get("provisional"):
                marks += f'<span class="prov" title="{html.escape(str(estimate.get("revisit", "")))}">{html.escape(labels["provisional"])}</span>'
            asks = "".join(f'<span class="ask-line"><b>{html.escape(labels["open"])}</b> <code>{entry["id"]}</code> '
                           f'{inline(entry.get("question") or entry.get("summary") or "")} <span class="who-waits">'
                           f'{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, entry.get("waiting_on") or [])))}'
                           f'</span></span>' for entry in waiting(data, task))
            basis = "<br>".join(html.escape(ref(req)) for req in task.get("requirements") or [])
            if task.get("reason"):
                basis += f'<span class="sub">{inline(task["reason"])}</span>'
            after = after_names(data, task.get("after"))
            rows.append(
                f'<tr class="lv{depth}" id="{task["id"]}"><td class="code nowrap">{task["id"]}</td>'
                f'<td class="task">{inline(task["name"])}{marks}'
                + f' <span class="pill kind">{html.escape(labels["kind_" + str(task.get("kind"))])}</span>'
                + (f'<span class="sub">{inline(task["description"])}</span>' if task.get("description") else "") + asks
                + (f'<span class="sub">{basis}</span>' if basis else "") + "</td>"
                f'<td class="num">{effort_text(low, high) if (low or high) else ""}'
                + (f'<span class="sub">{inline(estimate.get("basis", ""))}</span>' if is_leaf(task) and estimate.get("basis") and estimate.get("basis") != common else "") + "</td>"
                f'<td class="num">{num(task.get("people") or 1) if is_leaf(task) else ""}</td>'
                f'<td class="per">{html.escape(span_text(data, task, labels) if "_start" in task else "").replace(" ~ ", " ~<br>")}'
                + (f'<span class="sub">{html.escape(labels["after"])} {html.escape(after)}</span>' if after else "")
                + "</td></tr>")
        if buffer:
            rows.append(f'<tr class="lv1"><td></td><td class="task">{html.escape(labels["buffer"])}{" " + buffer_rule(phase) if buffer_rule(phase) else ""}<span class="sub">'
                        f'{inline((phase.get("buffer") or {}).get("reason", ""))}</span></td>'
                        f'<td class="num">{num(buffer)}</td><td></td><td>'
                        + (html.escape(when(data, phase["_work_end"], labels) + " ~ " + when(data, phase["_end"], labels))
                           if "_end" in phase else "") + "</td></tr>")
    return (f'<p class="note">{html.escape(labels["wbs_note"])}</p>'
            + (f'<p class="note"><b>{html.escape(labels["estimate_basis_common"])}</b> {inline(common)}</p>' if common else "")
            + table([labels["id"], labels["task"], labels["effort"], labels["people"], labels["period"]], rows, "wbs", (2, 3)))


def render_milestones(data: dict, labels: dict) -> str:
    if not data["milestones"]:
        return f'<p class="note">{html.escape(labels["nothing_yet"])}</p>'
    names = {phase["key"]: phase["name"] for phase in data["phases"]}
    cards = []
    for milestone in sorted(data["milestones"], key=lambda item: item["_at"] if item.get("_at") is not None else 1e9):
        late = milestone.get("_late") or 0
        planned = when(data, milestone.get("_at"), labels)
        follows = after_names(data, milestone.get("after")) or str(names.get(milestone.get("end_of"), ""))
        dates = (f'<div class="ms-date"><span class="ms-k">{html.escape(labels["planned"])}</span>'
                 f'<b class="{"" if planned else "pending"}">{html.escape(planned or labels["people_pending"])}</b></div>')
        if milestone.get("date"):
            dates += (f'<div class="ms-date"><span class="ms-k">{html.escape(labels["fixed_date"])}</span>'
                      f'<b>{html.escape(str(milestone["date"]))}</b>'
                      f'<span class="sub">{inline(milestone.get("date_basis", ""))}</span></div>')
        cards.append(
            f'<article class="ms-card{" is-late" if late > 0 else ""}"><header><h3>{inline(milestone["name"])}</h3>'
            + (f'<span class="ms-with">{inline(milestone["with"])}</span>' if milestone.get("with") else "") + "</header>"
            + (f'<p class="ms-late">{html.escape(late_text(milestone, labels))}</p>' if late > 0 else "")
            + f'<div class="ms-dates">{dates}</div>'
            f'<div class="ms-k">{html.escape(labels["deliverables"])}</div><ul>'
            + "".join(f"<li>{inline(text)}</li>" for text in milestone.get("deliverables") or []) + "</ul>"
            f'<p class="ms-after">{html.escape(labels["after"])}: {html.escape(follows)}</p></article>')
    return (f'<p class="note">{html.escape(labels["milestones_note"])}</p>'
            f'<div class="ms-cards">{"".join(cards)}</div>')


def render_trace(data: dict, labels: dict) -> str:
    out = []
    waits = waiting_items(data)
    if waits:
        rows = [f'<tr><td class="code nowrap">{entry["id"]}</td><td>{inline(entry.get("title", ""))}'
                f'<span class="sub">{inline(entry.get("question") or entry.get("summary") or "")}</span></td>'
                f'<td>{inline(", ".join(map(str, entry.get("waiting_on") or [])))}</td></tr>' for entry in waits]
        out.append(f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} '
                   f'<span class="pill stage-draft">{len(waits)}</span></h2><p class="note">{html.escape(labels["open_note"])}</p>'
                   + table([labels["id"], labels["matter"], labels["waiting_on"]], rows) + "</div>")
    provisional = [task for task, _, _ in walk(data["wbs"]) if (task.get("estimate") or {}).get("provisional")]
    if provisional:
        rows = [f'<tr><td class="code nowrap"><a class="ref" href="#{task["id"]}">{task["id"]}</a></td><td>{inline(task["name"])}</td>'
                f'<td class="center nowrap">{effort_text(*total_of(task))}</td><td>{inline(task["estimate"].get("basis", ""))}</td>'
                f'<td>{inline(task["estimate"].get("revisit", ""))}</td></tr>' for task in provisional]
        out.append(f'<h2 class="sec-h">{html.escape(labels["provisional_title"])} <span class="pill">{len(rows)}</span></h2>'
                   f'<p class="note">{html.escape(labels["provisional_note"])}</p>'
                   + table([labels["id"], labels["task"], unit(labels, "effort"), labels["estimate_basis"], labels["revisit"]], rows))
    teams = [phase for phase in data["phases"] if (phase.get("team_basis") or {}).get("provisional")]
    if teams:
        rows = [f'<tr><td>{inline(phase["name"])}</td><td>{num(people_of(phase))} {html.escape(labels["people_unit"])}'
                f'{team_text({"team": phase["team"]}, labels)}</td><td>{inline(phase["team_basis"].get("revisit", ""))}</td></tr>'
                for phase in teams]
        out.append(f'<h2 class="sec-h">{html.escape(labels["provisional_team_title"])} <span class="pill">{len(rows)}</span></h2>'
                   + table([labels["phase"], labels["people"], labels["revisit"]], rows))
    known = data["requirements"]
    by_req: dict[str, list[str]] = {}
    for task, _, _ in walk(data["wbs"]):
        for req in task.get("requirements") or []:
            by_req.setdefault(req, []).append(task["id"])
    skipped = {entry.get("id"): entry.get("reason") for entry in data["project"].get("not_planned") or []}
    names = {phase["key"]: phase["name"] for phase in data["phases"]}
    rows = []
    for ident in sorted(set(by_req) | set(known)):
        requirement = known.get(ident, {})
        if requirement.get("status") == "retired":
            continue
        tasks = by_req.get(ident) or []
        if tasks:
            answer = " ".join(f'<a class="ref" href="#{task}">{task}</a>' for task in tasks)
        elif ident in skipped:
            answer = f'<span class="sub">{html.escape(labels["not_planned"])}: {inline(skipped[ident])}</span>'
        elif requirement.get("priority") == "wont":
            answer = f'<span class="sub">{html.escape(labels["out_of_release"])}</span>'
        else:
            answer = f'<span class="pill status-waiting">{html.escape(labels["unplanned"])}</span>'
        rows.append(f'<tr><td class="code nowrap">{html.escape(ident)}</td><td>{inline(requirement.get("title", ""))}</td>'
                    f'<td class="center">{inline(names.get(requirement.get("phase"), requirement.get("phase") or ""))}</td>'
                    f'<td>{answer}</td></tr>')
    out.append(f'<h2 class="sec-h">{html.escape(labels["trace_title"])}</h2><p class="note">{html.escape(labels["trace_note"])}</p>'
               + (table([labels["requirement"], labels["title"], labels["phase"], labels["tasks"]], rows)
                  if rows else f'<p class="note">{html.escape(labels["nothing_yet"])}</p>'))
    return "".join(out)


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    status = project.get("status", "draft")
    low = sum(phase_numbers(data, phase)[0] for phase in data["phases"])
    high = sum(phase_numbers(data, phase)[1] for phase in data["phases"])
    buffer = sum(phase.get("_buffer", 0.0) for phase in data["phases"])
    state = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    if status == "confirmed":
        state += f' {inline(project.get("confirmed_by", ""))} {html.escape(str(project.get("confirmed_on", "")))}'
    period = (f'{html.escape(when(data, 0.0, labels))} ~ {html.escape(when(data, data["_length"], labels))} '
              f'({html.escape(labels["months"].format(n=num(round(data["_length"], 1))))})')
    if data["_undated"]:
        period = f'{html.escape(when(data, 0.0, labels))} ~ <span class="warn">{html.escape(labels["people_pending"])}</span>'
    if not start_date(data):
        period += f' <span class="warn">{html.escape(labels["no_start"])}</span>'
    meta = [f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>',
            f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>',
            f'<dt>{html.escape(labels["period"])}</dt><dd class="wide">{period}</dd>',
            f'<dt>{html.escape(labels["effort_total"])}</dt><dd class="wide"><b>{effort_text(low + buffer, high + buffer)}</b> '
            f'{html.escape(labels["unit"])} ({html.escape(labels["effort"])} {effort_text(low, high)} {html.escape(labels["unit"])} + '
            f'{html.escape(labels["buffer"])} {num(buffer)} {html.escape(labels["unit"])})</dd>']
    history = ""
    if project.get("history"):
        rows = [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                f'<td class="center">{inline(entry.get("by", ""))}</td></tr>' for entry in project["history"]]
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}<span class="count">{len(rows)}</span>'
                   f'</summary>' + table([labels["date"], labels["change_text"], labels["by"]], rows) + "</details>")
    count = len(waiting_items(data))
    sections = [("overview", labels["overview"], render_overview(data, labels)),
                ("schedule", labels["schedule"], render_schedule(data, labels)),
                ("wbs", labels["wbs"], render_wbs(data, labels)),
                ("milestones", labels["milestones"], render_milestones(data, labels)),
                ("trace", labels["trace"], render_trace(data, labels))]
    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{count}</span>' if key == "trace" and count else "") + "</button>"
                      for key, title, _ in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>'
        for key, title, body in sections)
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n'
            f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{html.escape(project["title"])}</title>\n<style>{CSS}</style>\n</head>\n<body>\n'
            f'<main class="sheet">\n<p class="kind">{html.escape(labels["document"])}</p>\n'
            f'<h1>{html.escape(project["title"])}</h1>\n<dl class="meta">{"".join(meta)}</dl>\n{history}\n{tabs}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n'
            f'<script>{JS}</script>\n</body>\n</html>\n')


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    cell = lambda text: str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")
    all_low = all_high = all_buffer = 0.0
    for phase in data["phases"]:
        low, high, buffer = phase_numbers(data, phase)
        all_low, all_high, all_buffer = all_low + low, all_high + high, all_buffer + buffer
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project.get("summary", "")), "",
           f"- {labels['status']}: {labels['status_' + project.get('status', 'draft')]}",
           f"- {labels['period']}: {when(data, 0.0, labels)} ~ {labels['people_pending'] if data['_undated'] else when(data, data['_length'], labels)}",
           f"- {labels['effort_total']}: {effort_text(all_low + all_buffer, all_high + all_buffer)} {labels['unit']} "
           f"({labels['effort']} {effort_text(all_low, all_high)} + {labels['buffer']} {num(all_buffer)})"]
    out += [f"- **{milestone['name']}**: {labels['planned']} {when(data, milestone['_at'], labels)}, {labels['fixed_date']} {milestone['date']}. "
            f"{late_text(milestone, labels)}" for milestone in data["milestones"] if (milestone.get("_late") or 0) > 0]
    out += ["", f"## {labels['premises']}", ""] + [f"- {text}" for text in project.get("premises") or []]
    out += ["", f"## {labels['overview']}", "",
            f"| {labels['phase']} | {labels['period']} | {labels['people']} | {unit(labels, 'effort')} | {unit(labels, 'buffer')} | {unit(labels, 'effort_total')} |",
            "| --- | --- | --- | --- | --- | --- |"]
    for phase in data["phases"]:
        low, high, buffer = phase_numbers(data, phase)
        basis = phase.get("team_basis") if isinstance(phase.get("team_basis"), dict) else {}
        team = "<br>".join(f"{member.get('role', '')}" + (f" ({member['name']})" if member.get("name") else "") + f" {num(float(member.get('people') or 0))}"
                           for member in phase.get("team") or []) or labels["team_undecided"]
        team += f"<br>{labels['provisional']}" if basis.get("provisional") else ""
        team += "<br>" + labels["confirmed_by_on"].format(by=basis["by"], on=basis.get("on", "")) if basis.get("by") else ""
        out.append(f"| {cell(phase['name'])}" + (f"<br>{cell(phase['goal'])}" if phase.get("goal") else "") + f" | {span_text(data, phase, labels)} | "
                   f"{num(people_of(phase)) if people_of(phase) else ''}<br>{cell(team)} | {effort_text(low, high)} | "
                   f"{num(buffer)}" + (f" ({buffer_rule(phase)})" if buffer_rule(phase) else "")
                   + (f"<br>{cell((phase.get('buffer') or {}).get('reason', ''))}" if (phase.get("buffer") or {}).get("reason") else "")
                   + f" | {effort_text(low + buffer, high + buffer)} |")
    out.append(f"| **{labels['total']}** | | | {effort_text(all_low, all_high)} | {num(all_buffer)} | **{effort_text(all_low + all_buffer, all_high + all_buffer)}** |")
    out += ["", f"## {labels['wbs']}", ""] + ([f"{labels['estimate_basis_common']} {common_basis(data)}", ""] if common_basis(data) else []) + [
            f"| {labels['id']} | {labels['task']} | {labels['kind']} | {unit(labels, 'effort')} | {labels['estimate_basis']} | {labels['people']} | {labels['period']} | {labels['after']} | {labels['based_on']} |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    names = {phase["key"]: phase["name"] for phase in data["phases"]}
    group = None
    for task, depth, _ in walk(data["wbs"]):
        if depth == 1 and task.get("phase") != group:      # the phase once, as a row of its own, not on every task
            group = task.get("phase")
            out.append(f"| | **{cell(names.get(group, ''))}** | | | | | | | |")
        low, high = total_of(task)
        estimate = task.get("estimate") or {}
        mark = f" ({labels['provisional']})" if estimate.get("provisional") else ""
        asks = "".join(f"<br>{labels['open']} `{entry['id']}` {entry.get('question') or entry.get('summary') or ''} "
                       f"({labels['waiting_on']}: {', '.join(map(str, entry.get('waiting_on') or []))})" for entry in waiting(data, task))
        out.append(f"| `{task['id']}` | {'&nbsp;&nbsp;' * (depth - 1)}{cell(task['name'])}{mark}"
                   + (f"<br>{cell(task['description'])}" if task.get("description") else "") + cell(asks)
                   + f" | {labels['kind_' + str(task.get('kind'))] if task.get('kind') else ''} | "
                   f"{effort_text(low, high) if (low or high) else ''} | {cell(estimate.get('basis', '')) if is_leaf(task) and estimate.get('basis') != common_basis(data) else ''} | "
                   f"{num(task.get('people') or 1) if is_leaf(task) else ''} | {span_text(data, task, labels) if '_start' in task else ''} | "
                   f"{cell(after_names(data, task.get('after')))} | "
                   f"{', '.join(ref(req) for req in task.get('requirements') or [])} {cell(task.get('reason', ''))} |")
    if data["milestones"]:
        out += ["", f"## {labels['milestones']}", "",
                f"| {labels['milestone']} | {labels['planned']} | {labels['fixed_date']} | {labels['after']} | {labels['deliverables']} |",
                "| --- | --- | --- | --- | --- |"]
        for milestone in sorted(data["milestones"], key=lambda item: item["_at"] if item.get("_at") is not None else 1e9):
            follows = after_names(data, milestone.get("after")) or str(names.get(milestone.get("end_of"), ""))
            out.append(f"| {cell(milestone['name'])}" + (f"<br>{cell(milestone['with'])}" if milestone.get("with") else "")
                       + f" | {when(data, milestone.get('_at'), labels) or labels['people_pending']} | {milestone.get('date', '')}"
                       + (f"<br>{cell(milestone['date_basis'])}" if milestone.get("date_basis") else "")
                       + (f"<br>{cell(late_text(milestone, labels))}" if (milestone.get("_late") or 0) > 0 else "")
                       + f" | {cell(follows)} | {cell('<br>'.join(milestone.get('deliverables') or []))} |")
    waits = waiting_items(data)
    if waits:
        out += ["", f"## {labels['open_title']}", ""]
        out += [f"- `{entry['id']}` {entry.get('title', '')}: {entry.get('question') or entry.get('summary') or ''} "
                f"({labels['waiting_on']}: {', '.join(map(str, entry.get('waiting_on') or []))})" for entry in waits]
    if project.get("history"):
        out += ["", f"## {labels['history']}", "", f"| {labels['date']} | {labels['change_text']} | {labels['by']} |", "| --- | --- | --- |"]
        out += [f"| {entry['date']} | {cell(entry['summary'])} | {cell(entry.get('by', ''))} |" for entry in project["history"]]
    return "\n".join(out) + "\n"



NOT_TEXT = ("id", "key", "kind", "type", "style", "tone", "where", "status", "frame", "io", "on", "to", "code", "field", "api", "source", "format",
            "date", "over", "shown_as", "lang", "ref", "files", "requirements", "decisions", "processes", "checks", "messages", "items", "actions",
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
    parser.add_argument("root", help="the plan folder, normally docs/plan")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    name_ids(data, data.get("requirements"), data.get("register"))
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
    warnings += other_language(root, lang)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    low = sum(phase_numbers(data, phase)[0] for phase in data["phases"])
    high = sum(phase_numbers(data, phase)[1] for phase in data["phases"])
    buffer = sum(phase.get("_buffer", 0.0) for phase in data["phases"])
    print(f"phases: {len(data['phases'])}, tasks: {sum(1 for _ in walk(data['wbs']))}, "
          f"effort: {effort_text(low, high)} + buffer {num(buffer)} person-months, length: {data['_length']:.1f} months")
    if args.check:
        return
    path = root / "plan.html"
    path.write_text(render(data, labels), encoding="utf-8")
    print(f"wrote {path}")
    markdown = root / "plan.md"
    if args.no_md:
        if markdown.exists():
            markdown.unlink()
    else:
        markdown.write_text(render_md(data, labels), encoding="utf-8")
        print(f"wrote {markdown}")


if __name__ == "__main__":
    main()
