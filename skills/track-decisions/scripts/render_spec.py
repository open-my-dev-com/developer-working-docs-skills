#!/usr/bin/env python3
"""Render the register of things that need a decision.

    python3 render_spec.py docs/decisions            # HTML + Markdown
    python3 render_spec.py docs/decisions --check    # validate only
    python3 render_spec.py docs/decisions --next-id  # next free id
    python3 render_spec.py docs/decisions --waiting  # what waits, by who has to answer
    python3 render_spec.py docs/decisions --tidy     # move each item to the folder of its status

Standard library only. The source is under <root>/source, one file per item; everything else
under <root> is generated and must not be edited by hand.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
KINDS = {"proposal": ("waiting", "approved", "rejected", "withdrawn"),
         "question": ("waiting", "answered", "withdrawn")}
SETTLED = ("approved", "answered", "rejected")
DOCS = ("requirements", "process", "architecture", "database", "plan", "ui", "screen", "environment", "operation", "api", "codes", "rules", "discussion", "test", "other")
SOURCE_KINDS = ("meeting", "document", "issue", "email", "chat", "web", "interview", "verbal")
DEC_ID = re.compile(r"^DEC-(\d{3,})$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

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
.sortbar{justify-content:flex-end; margin:0 0 4px}
@media print{.sortbar,select.order{display:none}}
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
ul.points{margin:0; padding-left:18px}
ul.points li{margin:0 0 3px; line-height:1.55}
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
form.answer{margin:14px 0 6px; padding:12px 14px; border:1px solid var(--accent); border-radius:8px; background:#f4faf8}
form.answer h4{margin:0 0 8px}
form.answer .picks label{display:block; padding:3px 0; cursor:pointer}
form.answer textarea{width:100%; margin-top:8px; padding:8px; font:inherit; border:1px solid var(--line); border-radius:6px; resize:vertical}
form.answer button{font:inherit; padding:5px 12px; border:1px solid var(--accent); border-radius:6px; background:var(--accent); color:#fff; cursor:pointer}
form.answer button.drop{background:#fff; color:var(--muted); border-color:var(--line)}
form.answer .said{color:var(--accent); font-weight:600; margin-left:6px}
form.answer .said.bad{color:#a23b2a}
body.answering .answer-off{display:none}
.answer-count{font-weight:600; color:var(--accent)}
.pill.status-given{color:#fff; border-color:var(--accent); background:var(--accent)}
tr.given td,a.pick.given{background:#eef7f5}
@media print{form.answer,.answer-off{display:none !important}}
.status-waiting{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.status-approved,.status-answered{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-rejected,.status-withdrawn{color:var(--muted)}
.status-void{color:var(--muted); border-style:dashed}
.voided{color:var(--muted); font-weight:600}
.ask.voidnote{border-left-color:var(--muted); background:var(--group); color:var(--muted); font-size:13px}
.party{margin:26px 0 6px; font-size:15px; font-weight:700}
.party .count{margin-left:8px; padding:0 8px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--muted); font-size:12px; font-weight:600}
.outcome{margin:0 0 12px; padding:10px 14px; border-left:3px solid var(--accent); background:#f4f9f8; border-radius:0 6px 6px 0}
.outcome .opt{font-weight:700} td .below{display:block; margin-top:3px}
.outcome b{display:block; font-size:11px; color:var(--accent); letter-spacing:.04em}
.ask{margin:0 0 12px; padding:10px 14px; border-left:3px solid #f0a92b; background:#fffbf0; border-radius:0 6px 6px 0; font-size:15px}
.ask b{display:block; font-size:11px; color:#8a5a00; letter-spacing:.04em}
.tab table.wait{width:100%} table.wait td.q{min-width:360px}
table.wait .follow{display:block; margin-top:2px; color:#8a5a00; font-size:12px; line-height:18px}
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
  [].forEach.call(document.querySelectorAll('select.order'),function(select){
    var scope=select.closest('.tab')||document;
    function key(node,name){return node.dataset[name]||'';}
    function by(how){
      return function(a,b){
        var on=key(a,'on').localeCompare(key(b,'on')), id=key(a,'id').localeCompare(key(b,'id'),undefined,{numeric:true});
        if(how==='oldest'){return on||id;}
        if(how==='needed'){var need=(key(a,'need')||'9999').localeCompare(key(b,'need')||'9999'); if(need){return need;}}
        return -(on||id);
      };
    }
    select.addEventListener('change',function(){
      [].forEach.call(scope.querySelectorAll('table.wait tbody, ul.picks'),function(holder){
        var rows=[].filter.call(holder.children,function(node){return node.dataset&&node.dataset.id;});
        rows.sort(by(select.value)).forEach(function(node){holder.appendChild(node);});
        var last=holder.querySelector('.nothing'); if(last){holder.appendChild(last);}
      });
    });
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

(function () {
  var meta = document.querySelector('meta[name="devdocs-answers"]');
  var key = meta && meta.getAttribute('content');
  var forms = Array.prototype.slice.call(document.querySelectorAll('form.answer'));
  if (!key || !forms.length) { return; }
  document.body.classList.add('answering');
  function call(body) {
    return fetch('/__answers', {method: body ? 'POST' : 'GET', headers: {'X-Devdocs-Key': key, 'Content-Type': 'application/json'},
                                body: body ? JSON.stringify(body) : undefined})
      .then(function (reply) { return reply.json().then(function (data) { if (!reply.ok) { throw new Error(data.error || reply.status); } return data; }); });
  }
  function fill(answers) {
    forms.forEach(function (form) {
      var mine = answers[form.dataset.id], said = form.querySelector('.said');
      form.hidden = false;
      Array.prototype.forEach.call(form.querySelectorAll('input[type=radio]'), function (radio) { radio.checked = !!mine && radio.value === mine.choice; });
      form.querySelector('textarea').value = mine ? mine.text : '';
      said.className = 'said';
      said.textContent = mine ? said.dataset.saved : '';
    });
    mark(answers);
  }
  function mark(answers) {
    // Everywhere an item is shown as waiting, an answer given here shows, so nobody has to open the item to find out.
    var count = document.querySelector('.answer-count'), word = count ? count.dataset.pill : '', done = 0;
    forms.forEach(function (form) {
      var id = form.dataset.id, given = !!answers[id];
      done += given ? 1 : 0;
      var spots = Array.prototype.slice.call(document.querySelectorAll('#' + id + ' h3 .pill, a.pick[href="#' + id + '"] .pill'));
      spots.forEach(function (pill) {
        if (!pill.dataset.was && !pill.classList.contains('status-waiting')) { return; }
        pill.dataset.was = pill.dataset.was || pill.textContent;
        pill.textContent = given ? word : pill.dataset.was;
        pill.classList.toggle('status-given', given);
        pill.classList.toggle('status-waiting', !given);
      });
      Array.prototype.forEach.call(document.querySelectorAll('table.wait a.ref[href="#' + id + '"]'), function (link) {
        var row = link.closest('tr'), cell = link.parentNode, tag = cell.querySelector('.pill.status-given');
        row.classList.toggle('given', given);
        if (given && !tag) { tag = document.createElement('span'); tag.className = 'pill status-given'; tag.style.display = 'block'; tag.style.marginTop = '4px'; tag.style.fontFamily = 'system-ui, sans-serif'; tag.textContent = word; cell.appendChild(tag); }
        if (!given && tag) { cell.removeChild(tag); }
      });
      var pick = document.querySelector('a.pick[href="#' + id + '"]');
      if (pick) { pick.classList.toggle('given', given); }
    });
    if (count) {
      count.hidden = false;
      count.textContent = count.dataset.text.replace('{done}', done).replace('{all}', forms.length);
    }
  }
  function fail(form, error) {
    var said = form.querySelector('.said');
    said.className = 'said bad';
    said.textContent = String(error.message || error);
  }
  forms.forEach(function (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      var picked = form.querySelector('input[type=radio]:checked');
      call({id: form.dataset.id, choice: picked ? picked.value : '', text: form.querySelector('textarea').value})
        .then(function (data) { fill(data.answers); }).catch(function (error) { fail(form, error); });
    });
    form.querySelector('.drop').addEventListener('click', function () {
      call({id: form.dataset.id, choice: '', text: ''}).then(function (data) { fill(data.answers); }).catch(function (error) { fail(form, error); });
    });
  });
  call().then(function (data) { fill(data.answers); }).catch(function () { document.body.classList.remove('answering'); });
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


def fail(errors: list[str]) -> None:
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    sys.exit(1)


def inline(text) -> str:
    out = []
    for index, part in enumerate(str(text if text is not None else "").split("`")):
        out.append(f"<code>{html.escape(part)}</code>" if index % 2 else html.escape(part))
    return "".join(out)


def points(value) -> list[str]:
    """The situation of an item as points. It is a list of short statements, or a text whose lines are the statements."""
    parts = value if isinstance(value, list) else str(value if value is not None else "").split("\n")
    return [str(part).strip() for part in parts if str(part).strip()]


def weight(text: str) -> int:
    """How long a text reads: a CJK character counts as two."""
    return sum(2 if ord(char) >= 0x2E80 else 1 for char in text)


def points_html(value) -> str:
    parts = points(value)
    if len(parts) <= 1:
        return inline(parts[0] if parts else "")
    return '<ul class="points">' + "".join(f"<li>{inline(part)}</li>" for part in parts) + "</ul>"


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
    data = {"root": root, "project": project, "items": [], "void": [], "problems": []}
    seen: dict[str, str] = {}
    for path in sorted(source.rglob("DEC-*.json"), key=lambda path: path.name):
        item = read_json(path)
        relative = path.relative_to(source).as_posix()
        if not isinstance(item, dict) or item.get("id") != path.stem:
            data["problems"].append(f"{relative}: holds one item whose 'id' is the file name")
            continue
        if path.stem in seen:
            data["problems"].append(f"{relative}: {path.stem} also exists as {seen[path.stem]}")
            continue
        seen[path.stem] = relative
        item["_path"] = relative
        # A void number is not an item of the register: it keeps its number and says why, and nothing of what was asked.
        data["void" if item.get("status") == "void" else "items"].append(item)
    return data


VOID_KEYS = ("on", "by", "about", "wrong", "right")


def check_void(data: dict) -> list[str]:
    errors = []
    for item in data["void"]:
        ident, void = item["id"], item.get("void")
        if not DEC_ID.match(ident):
            errors.append(f"{ident}: an id looks like DEC-001")
        extra = sorted(key for key in item if key not in ("id", "status", "void", "_path"))
        if extra:
            errors.append(f"{ident}: a void number keeps nothing of what was asked, and still has: {', '.join(extra)}. Void it with --void, which "
                          "takes these out, or remove them")
        if not isinstance(void, dict) or not DATE.match(str(void.get("on", ""))) or not all(str(void.get(key) or "").strip() for key in VOID_KEYS):
            errors.append(f"{ident}: 'void' needs 'on' (YYYY-MM-DD), 'by', 'about' (one line on what it was about, written anew), 'wrong' (why it "
                          "should not have been an item) and 'right' (what is done instead)")
            continue
        for other in void.get("instead") or []:
            if not any(entry["id"] == other for entry in data["items"]):
                errors.append(f"{ident}: 'instead' names {other}, which is not an item of the register")
        if item.get("_path") != f"void/{ident}.json":
            errors.append(f"{ident}: is at source/{item.get('_path')} but belongs in source/void/. Run --tidy")
    return errors


def make_void(root: Path, data: dict, args) -> None:
    """Turn an item into a void number: the file keeps the id and why, and loses everything that was asked."""
    ident = args.void
    item = next((entry for entry in data["items"] + data["void"] if entry["id"] == ident), None)
    if item is None:
        fail([f"{ident}: no such item"])
    missing = [name for name in ("about", "wrong", "right", "by") if not str(getattr(args, name) or "").strip()]
    if missing:
        fail([f"--void needs {', '.join('--' + name for name in missing)}: a void number always says what it was about (one line, written anew, "
              "no names of people and nothing personal), why it should not have been an item, and what is done instead"])
    used = [entry["id"] for entry in data["items"] if ident in (entry.get("supersedes") or [])]
    if used:
        fail([f"{ident}: {', '.join(used)} supersedes it. A decision that was replaced stays in the register; it is not void"])
    from datetime import date
    source = root / "source"
    old = source / item["_path"]
    new = source / "void" / f"{ident}.json"
    void = {"on": date.today().isoformat(), "by": args.by.strip(), "about": args.about.strip(), "wrong": args.wrong.strip(), "right": args.right.strip()}
    if args.instead:
        void["instead"] = list(args.instead)
    new.parent.mkdir(parents=True, exist_ok=True)
    new.write_text(json.dumps({"id": ident, "status": "void", "void": void}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if old != new and old.is_file():
        old.unlink()
    print(f"{ident} is void: source/void/{ident}.json keeps the number and the reason. What was asked is taken out of the source, and the pages lose "
          "it with this render")
    try:
        import subprocess
        seen = subprocess.run(["git", "log", "--oneline", "-1", "--", str(old)], capture_output=True, text=True, check=False, cwd=root).stdout.strip()
    except OSError:
        seen = ""
    if seen:
        print(f"NOTE: {item['_path']} was committed before. Its earlier text is still in the history of the repository, and on every copy that was "
              "pushed. Tell the user: taking it out of the history is a separate step, and theirs to decide")


def reflected(data: dict) -> list[str]:
    """Whether the requirements a settled item names really carry it.

    'reflected_in' is a claim: this decision was written into that requirement. It holds when the requirement exists
    and names the item (in its history or anywhere else in its file). Otherwise the register says something the requirements do not.
    """
    here = data["root"].resolve()
    base = str(data["project"].get("requirements_root") or "docs/requirements")
    source = next((place / "source" for place in (Path(base), here / base, *(up / base for up in list(here.parents)[:4])) if (place / "source").is_dir()), None)
    if source is None:
        return []
    files = {path.stem: path for path in source.rglob("REQ-*.json")}
    problems = []
    for item in data["items"]:
        ident = str(item.get("id"))
        for name in item.get("reflected_in") or []:
            path = files.get(str(name))
            if path is None:
                problems.append(f"{ident}: 'reflected_in' names {name}, which is not in the requirements specification")
                continue
            text = path.read_text(encoding="utf-8", errors="replace")      # a requirement retired later still carries what was decided then
            if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(ident)}(?![A-Za-z0-9_])", text):
                problems.append(f"{ident}: 'reflected_in' names {name}, and {name} does not name {ident} anywhere. Either the requirement was not changed, "
                                f"or the entry of its history that made the change does not say that it came from {ident}. Have it corrected with the requirements skill")
    return problems


def folder_of(item: dict) -> str | None:
    """Where an item belongs: waiting/, or settled/<year-month> of the day it was closed."""
    status = item.get("status")
    if status == "waiting":
        return "waiting"
    outcome = item.get("outcome") if isinstance(item.get("outcome"), dict) else {}
    closed = str(item.get("withdrawn_on") if status == "withdrawn" else outcome.get("on") or "")
    return f"settled/{closed[:7]}" if DATE.match(closed) else None


def tidy(data: dict) -> list[str]:
    source = data["root"] / "source"
    moved = []
    for item in data["items"] + data["void"]:
        folder = "void" if item.get("status") == "void" else folder_of(item)
        target = f"{folder}/{item['id']}.json" if folder else None
        if target and target != item["_path"]:
            (source / target).parent.mkdir(parents=True, exist_ok=True)
            (source / item["_path"]).rename(source / target)
            moved.append(f"{item['_path']} -> {target}")
    for folder in sorted((path for path in source.rglob("*") if path.is_dir()), reverse=True):
        if not any(folder.iterdir()):
            folder.rmdir()
    return moved


def waiting_on(item: dict) -> list[str]:
    value = item.get("waiting_on")
    return [str(name) for name in value] if isinstance(value, list) else []


def source_text(source) -> str:
    if not isinstance(source, dict):
        return ""
    return " ".join(str(part) for part in (source.get("label"), source.get("ref")) if part)


def check_source(label: str, source, errors: list[str]) -> None:
    if not isinstance(source, dict) or source.get("kind") not in SOURCE_KINDS or not source.get("label"):
        errors.append(f"{label}: 'source' needs 'kind' ({', '.join(SOURCE_KINDS)}) and 'label'; add 'ref' when there "
                      "is a file or a link")


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for name in ("title", "lang"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    ids = {item["id"] for item in data["items"]}
    for item in data["items"]:
        ident = item["id"]
        if not DEC_ID.match(ident):
            errors.append(f"{ident}: an id looks like DEC-001")
        kind = item.get("kind")
        if kind not in KINDS:
            errors.append(f"{ident}: 'kind' is proposal (a recommendation that waits for approval) or question "
                          "(something only someone else can answer)")
            continue
        status = item.get("status")
        if status not in KINDS[kind]:
            errors.append(f"{ident}: the 'status' of a {kind} is one of {', '.join(KINDS[kind])}")
        if not item.get("title"):
            errors.append(f"{ident}: 'title' is required: a few words that name the matter")
        raised = item.get("raised")
        if not isinstance(raised, dict) or not DATE.match(str(raised.get("on", ""))) or not raised.get("by") \
                or raised.get("doc") not in DOCS:
            errors.append(f"{ident}: 'raised' needs 'on' (YYYY-MM-DD), 'by', and 'doc', the document it came up in "
                          f"({', '.join(DOCS)}); add 'where' for the place in it")
        needed = item.get("needed_by")
        if needed is not None and (not isinstance(needed, dict) or not DATE.match(str(needed.get("on", "")))
                                   or not needed.get("because")):
            errors.append(f"{ident}: 'needed_by' says when the answer is needed: 'on' (YYYY-MM-DD) and 'because' "
                          "(what cannot go on without it)")
        if item.get("status") == "waiting":
            long = [part for part in points(item.get("context")) if weight(part) > 240]
            if long:
                warnings.append(f"{ident}: the situation has {len(long)} statement(s) too long to take in at a glance (the longest "
                                f"starts \"{long[0][:40]}...\"). Write 'context' as a list: one fact per entry, one sentence each")
        if kind == "question":
            if not item.get("question"):
                errors.append(f"{ident}: 'question' is required: a question that can be answered as it stands")
            if item.get("status") == "waiting" and not item.get("context"):
                warnings.append(f"{ident}: the question has no 'context'. Whoever answers it was not in the conversation: say why it is a "
                                "question, what is known and from where, how it works today, and what waits for the answer; "
                                "when the answer is a choice, give the 'options' and what follows from each")
        else:
            if not item.get("summary"):
                errors.append(f"{ident}: 'summary' is required: what is proposed, in plain words")
            if not item.get("reason"):
                errors.append(f"{ident}: 'reason' is required: why you recommend it, for this situation")
        options = [option for option in item.get("options") or [] if isinstance(option, dict)]
        names = [option.get("name") for option in options]
        for option in options:
            if not option.get("name") or not option.get("pros") or not option.get("cons"):
                errors.append(f"{ident}: every option needs 'name', 'pros' and 'cons'; an option with no drawback has "
                              "not been looked at")
        if options and len(options) < 2:
            errors.append(f"{ident}: one option is not a choice; give at least two, or none")
        if item.get("recommended") and options and item["recommended"] not in names:
            errors.append(f"{ident}: 'recommended' must name one of the options")
        for entry in item.get("checked") or []:
            if not entry.get("what") or not entry.get("ref") or not DATE.match(str(entry.get("on", ""))):
                errors.append(f"{ident}: every 'checked' entry needs 'what', 'ref' and 'on' (YYYY-MM-DD)")
        for other in item.get("related") or []:
            if other not in ids:
                errors.append(f"{ident}: related item {other} does not exist")
        if "supersedes" in item and not (isinstance(item["supersedes"], list) and item["supersedes"]):
            errors.append(f"{ident}: 'supersedes' is a list of the ids this item replaces")
        for other in item.get("supersedes") or [] if isinstance(item.get("supersedes"), list) else []:
            old = next((entry for entry in data["items"] if entry.get("id") == other), None)
            if old is None and any(entry["id"] == other for entry in data["void"]):
                errors.append(f"{ident}: supersedes {other}, which is void. A void number was never a question, so there is nothing to replace")
            elif old is None or other == ident:
                errors.append(f"{ident}: supersedes {other}, which is not another item of the register")
            elif old.get("status") == "waiting":
                errors.append(f"{ident}: supersedes {other}, which is still waiting. Nothing was decided there yet: withdraw {other} instead, with the reason")
            elif old.get("status") == "withdrawn":
                errors.append(f"{ident}: supersedes {other}, which was withdrawn. There is no decision to replace")
            elif status in ("approved", "answered"):
                if old.get("_replaced_by") and old["_replaced_by"] != ident:
                    errors.append(f"{ident}: supersedes {other}, which {old['_replaced_by']} already replaced. Supersede {old['_replaced_by']}, the one that holds now")
                old["_replaced_by"] = ident
        outcome = item.get("outcome")
        if status == "waiting":
            if not waiting_on(item):
                errors.append(f"{ident}: a waiting item needs 'waiting_on', a list of who has to decide or answer")
            if outcome:
                errors.append(f"{ident}: it has an 'outcome' but is still waiting; set the status")
        elif status in SETTLED:
            if not isinstance(outcome, dict) or not outcome.get("decided") or not outcome.get("by") \
                    or not DATE.match(str(outcome.get("on", ""))):
                errors.append(f"{ident}: 'outcome' needs 'decided' (what was decided or answered, in their words as far "
                              "as possible), 'by' and 'on' (YYYY-MM-DD). Only the person asked can give it")
            else:
                check_source(f"{ident} outcome", outcome.get("source"), errors)
            reflected = item.get("reflected_in") or []
            for ref in reflected:
                if not REQ_ID.match(str(ref)):
                    errors.append(f"{ident}: 'reflected_in' lists requirement ids; '{ref}' is not one")
            if status in ("approved", "answered") and not reflected and not item.get("no_requirement"):
                warnings.append(f"{ident}: settled, but no requirement carries it yet. Have it reflected with the "
                                "requirements skill and list the ids in 'reflected_in', or say in 'no_requirement' "
                                "why none is needed")
        elif status == "withdrawn" and not (item.get("withdrawn_reason") and DATE.match(str(item.get("withdrawn_on", "")))):
            errors.append(f"{ident}: a withdrawn item says why in 'withdrawn_reason' and when in 'withdrawn_on'")
        folder = folder_of(item)
        if folder and item.get("_path") != f"{folder}/{ident}.json":
            errors.append(f"{ident}: is at source/{item.get('_path')} but belongs in source/{folder}/. Run --tidy")
        for step in item.get("progress") or []:
            if not DATE.match(str(step.get("date", ""))) or not step.get("note"):
                errors.append(f"{ident}: every 'progress' entry needs 'date' and 'note'")
    return errors, warnings


def table(headers: list[str], rows: list[str], cls: str = "") -> str:
    head = "".join(f"<th>{html.escape(text)}</th>" for text in headers)
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def ref(ident: str) -> str:
    return f'<a class="ref" href="#{html.escape(ident)}">{html.escape(ident)}</a>'


def asks(item: dict) -> str:
    """What is put to the person: the question, or the proposal in plain words."""
    return str(item.get("question") if item.get("kind") == "question" else item.get("summary") or "")


def where(item: dict, labels: dict) -> str:
    raised = item.get("raised") if isinstance(item.get("raised"), dict) else {}
    doc = labels.get("doc_" + str(raised.get("doc")), str(raised.get("doc", "")))
    return f'{doc}: {raised["where"]}' if raised.get("where") else doc


def needed_by(item: dict) -> tuple[str, str, bool]:
    """When the answer is needed, why, and whether that day has passed."""
    needed = item.get("needed_by") if isinstance(item.get("needed_by"), dict) else {}
    on = str(needed.get("on") or "")
    return on, str(needed.get("because") or ""), bool(on) and on < datetime.date.today().isoformat()


def needed_html(item: dict, labels: dict) -> str:
    on, because, late = needed_by(item)
    if not on:
        return ""
    late_style = ' style="color:#b42318; font-weight:700"' if late else ""
    return (f'<span class="sub"{late_style}>'
            f'{html.escape(labels["needed_by"])}: {html.escape(on)}'
            + (f' ({html.escape(labels["overdue"])})' if late else "") + f'. {inline(because)}</span>')


def newest(items) -> list[dict]:
    """The items as they are listed: the one raised last comes first, so what was just asked is at the top."""
    def number(item: dict) -> int:
        found = DEC_ID.match(str(item.get("id")))
        return int(found.group(1)) if found else 0
    return sorted(items, key=lambda item: (str((item.get("raised") or {}).get("on", "")), number(item)), reverse=True)


def order_select(labels: dict, needed: bool) -> str:
    """The control that changes the order on the page. The page is written newest first, which is also what a reader without scripts gets."""
    names = ["newest", "oldest"] + (["needed"] if needed else [])
    return (f'<select class="order" aria-label="{html.escape(labels["sort"], quote=True)}">'
            + "".join(f'<option value="{name}">{html.escape(labels["sort"])}: {html.escape(labels["sort_" + name])}</option>' for name in names) + "</select>")


def order_data(item: dict) -> str:
    return (f'data-on="{html.escape(str((item.get("raised") or {}).get("on", "")), quote=True)}" data-id="{html.escape(item["id"], quote=True)}" '
            f'data-need="{html.escape(needed_by(item)[0] or "", quote=True)}"')


def render_waiting(data: dict, labels: dict) -> str:
    waiting = newest(item for item in data["items"] if item.get("status") == "waiting")
    if not waiting:
        return f'<p class="note">{html.escape(labels["nothing_waiting"])}</p>'
    parties: list[str] = []
    for item in waiting:
        parties += [name for name in waiting_on(item) if name not in parties]
    out = [f'<p class="note">{html.escape(labels["waiting_note"])}</p>',
           f'<p class="note answer-off">{html.escape(labels["answer_off"])}</p>',
           f'<p class="note answer-count" data-text="{html.escape(labels["answered_count"], quote=True)}" '
           f'data-pill="{html.escape(labels["answered_pill"], quote=True)}" hidden></p>',
           f'<div class="tools sortbar">{order_select(labels, any(needed_by(item)[0] for item in waiting))}</div>']
    for party in parties:
        mine = [item for item in waiting if party in waiting_on(item)]
        rows = []
        for item in mine:
            recommended = (f'<span class="sub">{html.escape(labels["recommended"])}: <b>{inline(item["recommended"])}</b></span>'
                           if item.get("recommended") else "")
            last = (item.get("progress") or [{}])[-1]
            note = (f'<span class="follow">{html.escape(str(last.get("date", "")))} {inline(last.get("note", ""))}</span>'
                    if last else "")
            rows.append(f'<tr {order_data(item)}><td class="code nowrap">{ref(item["id"])}</td>'
                        f'<td class="center"><span class="kindpill kind-{item["kind"]}">'
                        f'{html.escape(labels["kind_" + item["kind"]])}</span></td>'
                        f'<td class="q"><b>{inline(item.get("title", ""))}</b><span class="sub">{inline(asks(item))}</span>'
                        f'{recommended}{needed_html(item, labels)}{note}</td><td>{inline(where(item, labels))}</td>'
                        f'<td class="center nowrap">{html.escape(str((item.get("raised") or {}).get("on", "")))}</td></tr>')
        out.append(f'<h3 class="party">{inline(party)}<span class="count">{len(mine)}</span></h3>'
                   + table([labels["id"], labels["kind"], labels["matter"], labels["came_from"], labels["raised_on"]],
                           rows, "wait"))
    return "".join(out)


def shown(item: dict) -> str:
    """The state a reader is shown: a decision a later one replaced says so, whatever it was when it was made."""
    return "superseded" if item.get("_replaced_by") else item.get("status", "waiting")


def render_item(data: dict, item: dict, labels: dict) -> str:
    status, kind = shown(item), item["kind"]
    raised = item.get("raised") if isinstance(item.get("raised"), dict) else {}
    out = [f'<section class="card" id="{item["id"]}"><h3><span>{inline(item.get("title", ""))}</span>'
           f'<span class="cc">{item["id"]}</span><span class="right">'
           f'<span class="kindpill kind-{kind}">{html.escape(labels["kind_" + kind])}</span>'
           f'<span class="pill status-{status}">{html.escape(labels["status_" + status])}</span></span></h3>']
    outcome = item.get("outcome") if isinstance(item.get("outcome"), dict) else None
    if outcome:
        out.append(f'<div class="outcome"><b>{html.escape(labels["outcome_" + status] if "outcome_" + status in labels else labels["outcome"])}</b>'
                   + (f'<span class="opt">{inline(outcome["option"])}</span>. ' if outcome.get("option") else "")
                   + f'{inline(outcome.get("decided", ""))}<span class="sub" style="display:block; color:var(--muted); font-size:12px">'
                   f'{inline(outcome.get("by", ""))}, {html.escape(str(outcome.get("on", "")))}. '
                   f'{inline(source_text(outcome.get("source")))}</span></div>')
    label = labels["question"] if kind == "question" else labels["in_plain_words"]
    out.append(f'<div class="{"ask" if kind == "question" else "plain"}"><b>{html.escape(label)}</b>{inline(asks(item))}</div>')
    out.append('<table class="detail"><tbody>')

    def row(name: str, body: str) -> None:
        if body:
            out.append(f'<tr><th class="k">{html.escape(name)}</th><td>{body}</td></tr>')

    row(labels["situation"], points_html(item.get("context", "")))
    if item.get("recommended") or item.get("reason"):
        row(labels["recommended"], f'<b>{inline(item.get("recommended", ""))}</b>'
            f'<span class="sub">{inline(item.get("reason", ""))}</span>')
    row(labels["waiting_on"], inline(", ".join(waiting_on(item))) if status == "waiting" else "")
    row(labels["needed_by"], needed_html(item, labels) if status == "waiting" else "")
    row(labels["came_from"], f'{inline(where(item, labels))}<span class="sub">{html.escape(str(raised.get("on", "")))} '
        f'{inline(raised.get("by", ""))}. {inline(source_text(raised.get("source")))}</span>')
    reflected = " ".join(f"<code>{html.escape(str(ident))}</code>" for ident in item.get("reflected_in") or [])
    row(labels["reflected_in"], reflected or inline(item.get("no_requirement", "")))
    row(labels["withdrawn_reason"], inline(item.get("withdrawn_reason", ""))
        + (f'<span class="sub">{html.escape(str(item.get("withdrawn_on", "")))}</span>' if item.get("withdrawn_on") else ""))
    row(labels["replaced_by"], ref(item["_replaced_by"]) if item.get("_replaced_by") else "")
    row(labels["supersedes"], " ".join(ref(other) for other in item.get("supersedes") or []))
    row(labels["related"], " ".join(ref(other) for other in item.get("related") or []))
    out.append("</tbody></table>")
    options = [option for option in item.get("options") or [] if isinstance(option, dict)]
    if options:
        chosen = (outcome or {}).get("option") or item.get("recommended")
        word = labels["chosen"] if outcome and outcome.get("option") else labels["recommended"]
        rows = []
        extra = [key for key in ("cost", "operations") if any(option.get(key) for option in options)]   # shown when one has it
        for option in options:
            picked = option.get("name") == chosen
            cls = ' class="pick-yes"' if picked else ""
            mark = f' <span class="pill status-approved">{html.escape(word)}</span>' if picked else ""
            rows.append(f'<tr><td{cls}><b>{inline(option["name"])}</b>{mark}<span class="sub">{inline(option.get("description", ""))}</span></td>'
                        f'<td{cls}><ul>{"".join(f"<li>{inline(text)}</li>" for text in option.get("pros") or [])}</ul></td>'
                        f'<td{cls}><ul>{"".join(f"<li>{inline(text)}</li>" for text in option.get("cons") or [])}</ul></td>'
                        + "".join(f'<td{cls}>{inline(option.get(key, ""))}</td>' for key in extra) + "</tr>")
        out.append(f'<h4>{html.escape(labels["options"])}</h4>'
                   + table([labels["option"], labels["pros"], labels["cons"]]
                           + [labels["cost" if key == "cost" else "operations_load"] for key in extra], rows, "opts"))
    if status == "waiting":                           # shown only when the page is opened through the answer server
        picks = "".join(f'<label><input type="radio" name="pick-{html.escape(item["id"])}" value="{html.escape(str(option["name"]), quote=True)}"> '
                        f'{inline(option["name"])}</label>' for option in options)
        if options:                                   # an answer of the user's own, written below, instead of an option
            picks += (f'<label><input type="radio" name="pick-{html.escape(item["id"])}" value=""> '
                      f'{html.escape(labels["answer_own"])}</label>')
        out.append(f'<form class="answer" data-id="{html.escape(item["id"])}" hidden><h4>{html.escape(labels["answer_here"])}</h4>'
                   f'<div class="picks">{picks}</div>'
                   f'<textarea rows="3" maxlength="4000" placeholder="{html.escape(labels["answer_other"], quote=True)}" '
                   f'aria-label="{html.escape(labels["answer_other"], quote=True)}"></textarea>'
                   f'<p><button type="submit">{html.escape(labels["answer_save"])}</button> '
                   f'<button type="button" class="drop">{html.escape(labels["answer_remove"])}</button> '
                   f'<span class="said" data-saved="{html.escape(labels["answer_saved"], quote=True)}"></span></p></form>')
    looked = [f'<tr><td>{inline(entry.get("what", ""))}</td><td>{inline(entry.get("ref", ""))}</td>'
              f'<td class="center nowrap">{html.escape(str(entry.get("on", "")))}</td></tr>' for entry in item.get("checked") or []]
    if looked:
        out.append(f'<h4>{html.escape(labels["looked_up"])}</h4>' + table([labels["what"], labels["source"], labels["checked"]], looked))
    steps = [f'<tr><td class="center nowrap">{html.escape(str(step.get("date", "")))}</td><td>{inline(step.get("note", ""))}</td></tr>'
             for step in item.get("progress") or []]
    if steps:
        out.append(f'<h4>{html.escape(labels["progress"])}</h4>' + table([labels["date"], labels["what"]], steps))
    out.append("</section>")
    return "".join(out)


def render_all(data: dict, labels: dict) -> str:
    items, cards = [], []
    for item in newest(data["items"]):
        status, kind = item.get("status", "waiting"), item["kind"]
        parts = "|".join(str(option.get("name")) for option in item.get("options") or [] if isinstance(option, dict))
        own = f'{item["id"]} {item.get("title", "")}'.lower()
        everything = " ".join([own, asks(item), parts, " ".join(waiting_on(item)), where(item, labels),
                               str((item.get("outcome") or {}).get("decided", "")),
                               " ".join(item.get("reflected_in") or [])]).lower()
        items.append(
            f'<li {order_data(item)}><a class="pick" href="#{item["id"]}" data-area="{status}" data-own="{html.escape(own)}" '
            f'data-search="{html.escape(everything)}" data-parts="{html.escape(parts)}"><b>{inline(item.get("title", ""))}</b>'
            f'<span class="pmeta"><span class="mono">{item["id"]}</span><span class="kindpill kind-{kind}">'
            f'{html.escape(labels["kind_" + kind])}</span><span class="pill status-{shown(item)}">'
            f'{html.escape(labels["status_" + shown(item)])}</span></span><span class="hitline"></span></a></li>')
        cards.append(render_item(data, item, labels))
    for item in sorted(data["void"], key=lambda item: item["id"], reverse=True):
        void = item["void"]
        own = f'{item["id"]} {labels["status_void"]}'.lower()
        everything = " ".join([own, str(void["about"]), str(void["wrong"]), str(void["right"])]).lower()
        items.append(
            f'<li data-on="{html.escape(str(void["on"]), quote=True)}" data-id="{html.escape(item["id"], quote=True)}" data-need="">'
            f'<a class="pick" href="#{item["id"]}" data-area="void" data-own="{html.escape(own)}" data-search="{html.escape(everything)}" data-parts="">'
            f'<b class="voided">{html.escape(labels["status_void"])}</b><span class="pmeta"><span class="mono">{item["id"]}</span>'
            f'<span class="pill status-void">{html.escape(labels["status_void"])}</span></span><span class="hitline"></span></a></li>')
        instead = "".join(f' {ref(other)}' for other in void.get("instead") or [])
        rows = [f'<tr><th>{html.escape(labels["void_about"])}</th><td>{inline(void["about"])}</td></tr>',
                f'<tr><th>{html.escape(labels["void_wrong"])}</th><td>{inline(void["wrong"])}</td></tr>',
                f'<tr><th>{html.escape(labels["void_right"])}</th><td>{inline(void["right"])}'
                + (f'<span class="sub">{html.escape(labels["void_instead"])}:{instead}</span>' if instead else "") + "</td></tr>",
                f'<tr><th>{html.escape(labels["status_void"])}</th><td>{html.escape(str(void["on"]))} {inline(void["by"])}</td></tr>']
        cards.append(f'<section class="card" id="{item["id"]}"><h3><span class="voided">{html.escape(labels["status_void"])}</span>'
                     f'<span class="cc">{item["id"]}</span><span class="right"><span class="pill status-void">{html.escape(labels["status_void"])}</span></span></h3>'
                     f'<div class="ask voidnote">{html.escape(labels["void_note"])}</div>'
                     f'<div class="table-wrap"><table class="item"><tbody>{"".join(rows)}</tbody></table></div></section>')
    states = [status for status in ("waiting", "approved", "answered", "rejected", "withdrawn")
              if any(item.get("status") == status for item in data["items"])] + (["void"] if data["void"] else [])
    options = "".join(f'<option value="{status}">{html.escape(labels["status_" + status])}</option>' for status in states)
    total = len(cards)
    picker = (f'<aside class="picker"><div class="tools"><input class="filter" type="search" '
              f'placeholder="{html.escape(labels["filter"])}">'
              + (f'<select class="area"><option value="">{html.escape(labels["status"])}: {html.escape(labels["all"])}'
                 f'</option>{options}</select>' if len(states) > 1 else "")
              + (order_select(labels, False) if total > 1 else "")
              + f'</div><div class="shown"><b>{total}</b> / {total}</div>'
              f'<ul class="picks">{"".join(items)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>')
    return f'<div class="browse">{picker}<div class="detail">{"".join(cards)}</div></div>'


def closed_items(data: dict) -> list[dict]:
    """Everything that no longer waits, newest first: decided, answered, rejected, and withdrawn with its reason."""
    found = []
    for item in data["items"]:
        outcome = item.get("outcome") if isinstance(item.get("outcome"), dict) else None
        if item.get("status") in SETTLED and outcome:
            found.append({"item": item, "on": str(outcome.get("on", "")), "option": str(outcome.get("option") or ""),
                          "decided": str(outcome.get("decided", "")), "by": str(outcome.get("by", "")), "source": outcome.get("source")})
        elif item.get("status") == "withdrawn":
            found.append({"item": item, "on": str(item.get("withdrawn_on", "")), "option": "", "decided": str(item.get("withdrawn_reason", "")),
                          "by": "", "source": None})
    return sorted(found, key=lambda entry: (entry["on"], entry["item"]["id"]), reverse=True)


def render_settled(data: dict, labels: dict) -> str:
    done = closed_items(data)
    if not done:
        return f'<p class="note">{html.escape(labels["nothing_settled"])}</p>'
    rows = [f'<tr><td class="center nowrap">{html.escape(entry["on"])}</td>'
            f'<td class="code nowrap">{ref(item["id"])}</td>'
            f'<td class="center"><span class="pill status-{shown(item)}">{html.escape(labels["status_" + shown(item)])}</span></td>'
            f'<td><b>{inline(item.get("title", ""))}</b>'
            + (f'<span class="below"><b>{inline(entry["option"])}</b></span>' if entry["option"] else "")
            + f'<span class="sub">{inline(entry["decided"])}</span></td>'
            f'<td>{inline(entry["by"])}<span class="sub">{inline(source_text(entry["source"]))}</span></td>'
            f'<td>{" ".join(f"<code>{html.escape(str(ident))}</code>" for ident in item.get("reflected_in") or []) or inline(item.get("no_requirement", ""))}</td></tr>'
            for entry in done for item in [entry["item"]]]
    return (f'<p class="note">{html.escape(labels["settled_note"])}</p>'
            + table([labels["date"], labels["id"], labels["status"], labels["decided"], labels["decided_by"],
                     labels["reflected_in"]], rows, "wide"))


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    states = Counter(item.get("status") for item in data["items"])
    kinds = Counter(item.get("kind") for item in data["items"] if item.get("status") == "waiting")
    parties = Counter(name for item in data["items"] if item.get("status") == "waiting" for name in waiting_on(item))
    meta = [f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary") or labels["default_summary"])}</dd>',
            f'<dt>{html.escape(labels["waiting"])}</dt><dd class="wide"><b>{states["waiting"]}</b> '
            f'({html.escape(labels["kind_proposal"])} {kinds["proposal"]}, {html.escape(labels["kind_question"])} {kinds["question"]})'
            + ("" if not parties else " · " + ", ".join(f"{inline(name)} <b>{count}</b>" for name, count in parties.most_common()))
            + "</dd>",
            f'<dt>{html.escape(labels["settled"])}</dt><dd class="wide">'
            + " ".join(f'<span class="pill status-{name}">{html.escape(labels["status_" + name])} <b>{states[name]}</b></span>'
                       for name in ("approved", "answered", "rejected", "withdrawn") if states[name])
            + (f' <span class="pill status-void">{html.escape(labels["status_void"])} <b>{len(data["void"])}</b></span>' if data["void"] else "") + "</dd>"]
    sections = [("waiting", labels["waiting"], render_waiting(data, labels), states["waiting"]),
                ("all", labels["all_items"], render_all(data, labels), 0),
                ("settled", labels["settled"], render_settled(data, labels), 0)]
    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{count}</span>' if count else "") + "</button>"
                      for key, title, _, count in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>'
        for key, title, body, _ in sections)
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n'
            f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<meta name="devdocs-answers" content="">\n'
            f'<title>{html.escape(project["title"])}</title>\n<style>{CSS}</style>\n</head>\n<body>\n'
            f'<main class="sheet">\n<p class="kind">{html.escape(labels["document"])}</p>\n'
            f'<h1>{html.escape(project["title"])}</h1>\n<dl class="meta">{"".join(meta)}</dl>\n{tabs}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n'
            f'<script>{JS}</script>\n</body>\n</html>\n')


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->"]
    waiting = newest(item for item in data["items"] if item.get("status") == "waiting")
    out += ["", f"## {labels['waiting']} ({len(waiting)})"]
    parties: list[str] = []
    for item in waiting:
        parties += [name for name in waiting_on(item) if name not in parties]
    for party in parties:
        out += ["", f"### {party}", ""]
        out += [f"- `{item['id']}` [{labels['kind_' + item['kind']]}] **{item.get('title', '')}**: {asks(item)}"
                + (f" ({labels['recommended']}: {item['recommended']})" if item.get("recommended") else "")
                for item in waiting if party in waiting_on(item)]
    done = closed_items(data)
    if done:
        out += ["", f"## {labels['settled']} ({len(done)})", "",
                "| " + " | ".join([labels["date"], labels["id"], labels["status"], labels["matter"], labels["decided"],
                                   labels["decided_by"], labels["reflected_in"]]) + " |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for entry in done:
            item = entry["item"]
            out.append("| " + " | ".join(md_cell(cell) for cell in (
                entry["on"], f"`{item['id']}`", labels["status_" + shown(item)] + (f" ({item['_replaced_by']})" if item.get("_replaced_by") else ""), item.get("title", ""),
                " ".join(part for part in (f"**{entry['option']}**." if entry["option"] else "", entry["decided"]) if part),
                " ".join(part for part in (entry["by"], source_text(entry["source"])) if part),
                " ".join(f"`{ident}`" for ident in item.get("reflected_in") or []) or item.get("no_requirement", ""))) + " |")
    if data["void"]:
        out += ["", f"## {labels['status_void']} ({len(data['void'])})", "", labels["void_note"], "",
                "| " + " | ".join([labels["id"], labels["date"], labels["void_about"], labels["void_wrong"], labels["void_right"]]) + " |", "| --- | --- | --- | --- | --- |"]
        for item in sorted(data["void"], key=lambda item: item["id"], reverse=True):
            void = item["void"]
            right = str(void["right"]) + (f" ({labels['void_instead']}: {', '.join(void['instead'])})" if void.get("instead") else "")
            out.append("| " + " | ".join(md_cell(cell) for cell in (f"`{item['id']}`", void["on"], void["about"], void["wrong"], right)) + " |")
    # What was compared, what was looked up and what happened since: the part of an item a table row does not hold
    for item in newest(data["items"]):
        outcome = item.get("outcome") if isinstance(item.get("outcome"), dict) else {}
        options = [option for option in item.get("options") or [] if isinstance(option, dict)]
        looked = [entry for entry in item.get("checked") or [] if isinstance(entry, dict)]
        steps = [step for step in item.get("progress") or [] if isinstance(step, dict)]
        if not (options or looked or steps or item.get("context")):
            continue
        out += ["", f"## {item['id']} {item.get('title', '')}", ""]
        if item.get("context"):
            parts = points(item["context"])
            out += [f"- {labels['situation']}: {parts[0]}"] if len(parts) == 1 else [f"- {labels['situation']}:"] + [f"  - {part}" for part in parts]
        if options:
            chosen, word = outcome.get("option") or item.get("recommended"), labels["chosen"] if outcome.get("option") else labels["recommended"]
            out += ["", f"**{labels['options']}**", "",
                    "| " + " | ".join([labels["option"], labels["pros"], labels["cons"], labels["cost"], labels["operations_load"]]) + " |", "| --- | --- | --- | --- | --- |"]
            out += ["| " + " | ".join(md_cell(cell) for cell in (
                f"**{option.get('name', '')}**" + (f" ({word})" if option.get("name") == chosen else "") + (f": {option['description']}" if option.get("description") else ""),
                "<br>".join(map(str, option.get("pros") or [])), "<br>".join(map(str, option.get("cons") or [])),
                option.get("cost", ""), option.get("operations", ""))) + " |" for option in options]
        if looked:
            out += ["", f"**{labels['looked_up']}**", ""] + [f"- {entry.get('what', '')}: {entry.get('ref', '')} ({labels['checked']} {entry.get('on', '')})" for entry in looked]
        if steps:
            out += ["", f"**{labels['progress']}**", ""] + [f"- {step.get('date', '')}: {step.get('note', '')}" for step in steps]
    return "\n".join(out) + "\n"


def numbered(prefix: str, number: int, ids, least: int = 3) -> str:
    """The next id, as wide as the ids of this kind are. A number that no longer fits is not given out: every id of the
    kind is widened first (001 becomes 0001), so that the ids of one kind keep one width and sort as they count."""
    width = max([len(str(ident).rsplit("-", 1)[1]) for ident in ids] + [least])
    if len(str(number)) > width:
        kind = prefix.split("-")[0]
        sys.exit(f"{prefix}{number} needs {len(str(number))} digits and the {kind} ids have {width}. Tell the user, then widen every {kind} id first: "
                 f"python3 <find-dev-docs skill>/scripts/ids.py widen {kind}   (it lists what would change; --write does it). Then ask for the id again")
    return f"{prefix}{number:0{width}d}"


def next_id(data: dict) -> str:
    every = data["items"] + data["void"]          # a void number is taken for good
    numbers = [int(match.group(1)) for item in every if (match := DEC_ID.match(str(item.get("id"))))]
    return numbered("DEC-", max(numbers, default=0) + 1, [item["id"] for item in every if DEC_ID.match(str(item.get("id")))])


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
    parser.add_argument("root", help="the register folder, normally docs/decisions")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--next-id", action="store_true", help="print the next free id")
    parser.add_argument("--waiting", action="store_true", help="print what waits, by who has to answer")
    parser.add_argument("--tidy", action="store_true", help="move each item to the folder of its status, then render")
    parser.add_argument("--void", metavar="DEC-001", help="make an item a void number: it keeps its number and the reason, and loses what was asked. Then render")
    parser.add_argument("--about", help="with --void: one line on what it was about, written anew; no names of people, nothing personal")
    parser.add_argument("--wrong", help="with --void: why it should not have been an item")
    parser.add_argument("--right", help="with --void: what is done instead")
    parser.add_argument("--instead", nargs="*", metavar="DEC-002", help="with --void: the items that ask it the right way, when there are any")
    parser.add_argument("--by", help="with --void: who said so")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    if args.next_id:
        print(next_id(data))
        return
    if args.void:
        make_void(root, data, args)
        data = load(root)
    if args.tidy:
        for line in tidy(data):
            print(f"moved {line}")
        data = load(root)
    if args.waiting:
        for item in newest(data["items"]):
            if item.get("status") == "waiting":
                on, _, late = needed_by(item)
                due = f"needed by {on}{' OVERDUE' if late else ''}" if on else ""
                print(f"{item['id']}\t{item.get('kind')}\t{', '.join(waiting_on(item))}\t{item.get('title', '')}\t{due}")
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
    errors += check_void(data)
    errors += reflected(data)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    states = Counter(item.get("status") for item in data["items"])
    people = Counter(name for item in data["items"] if item.get("status") == "waiting" for name in waiting_on(item))
    print(f"items: {len(data['items'])}" + (f", void: {len(data['void'])}" if data["void"] else "") + f", waiting: {states['waiting']}"
          + (" (" + ", ".join(f"{name} {count}" for name, count in people.most_common()) + ")" if people else ""))
    if args.check:
        return
    path = root / "decisions.html"
    path.write_text(render(data, labels), encoding="utf-8")
    print(f"wrote {path}")
    markdown = root / "decisions.md"
    if args.no_md:
        if markdown.exists():
            markdown.unlink()
    else:
        markdown.write_text(render_md(data, labels), encoding="utf-8")
        print(f"wrote {markdown}")


if __name__ == "__main__":
    main()
