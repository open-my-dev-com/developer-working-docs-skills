#!/usr/bin/env python3
"""Render the API design of a system from its source.

    render_spec.py docs/design/api              the list, the common rules and one document per written API
    render_spec.py docs/design/api --check      validate only
    render_spec.py docs/design/api --suggest    actions of the screen design no API is called from yet
    render_spec.py docs/design/api --todo       what each draft still lacks
    render_spec.py docs/design/api --openapi    also write openapi.json
    render_spec.py docs/design/api --next-id ORD

The source is docs/design/api/source: project.json, common.json, externals.json
and apis/API-ORD-012.json, one file per API. What each field means is in SKILL.md.

Python 3, standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SECRET_VALUE = re.compile(r"(AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:password|passwd|secret|token)\s*[=:]\s*[\"'][^\"'$<{ ]{8,}[\"'])", re.I)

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
.flow .elabel{font-size:11px; fill:#0b6b5d}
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
td .below{display:block; margin:4px 0 2px} td .below.ep, td .below.ep *{overflow-wrap:anywhere; white-space:normal}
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
    """Free text with every id it mentions written with its name: 'Order list (SCR-ORD-010)'."""
    def swap(match):
        name = NAMES.get(match.group(1))
        if not name or match.string[match.end():].lstrip().startswith(name):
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
    """Fill the codes of every request and response item that points to a code set, from the code definitions."""
    sets = data["codes"] = code_sets(data["root"], data["project"])
    for api in data["apis"].values() if isinstance(data["apis"], dict) else data["apis"]:
        if not isinstance(api, dict):
            continue
        request, responses = obj(api.get("request")), obj(api.get("responses"))
        groups = [(dicts(request.get("path")), False), (dicts(request.get("query")), False), (dicts(obj(request.get("body")).get("items")), False),
                  (dicts(obj(responses.get("body")).get("items")), True)]
        for items, given_back in groups:
            for item in items:
                where = f"{api.get('id')} {item.get('name')}"
                listed = [str(value) for value in item["enum"]] if isinstance(item.get("enum"), list) else None
                if item.get("code_set") is None:
                    if listed and len(listed) >= 2 and sets:
                        same = [key for key, found in sets.items() if set(listed) <= {str(value["code"]) for value in code_values(found, True)}]
                        if same:
                            data["problems"].append(f"{where}: 'enum' lists values of the code set '{same[0]}'. A closed list of values is written once, in the "
                                                    f"code definitions; give the item 'code_set': '{same[0]}' and no 'enum' (or an 'enum' with only the codes this API uses)")
                    continue
                found = code_set_of(sets, item["code_set"], where, data["problems"])
                if not found:
                    continue
                item["_set"] = found
                codes = [str(value["code"]) for value in code_values(found, given_back)]
                if listed is None:
                    item["enum"] = codes
                else:      # an API may take or give fewer codes than the set has, never others
                    known = [str(value["code"]) for value in code_values(found, True)]
                    other = [value for value in listed if value not in known]
                    if other:
                        data["problems"].append(f"{where}: 'enum' has {', '.join(other)}, which the code set '{found['key']}' does not have")


def find_root(root: Path, base: str) -> Path | None:
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3]), root.parent / Path(base).name):
        if (candidate / "source").is_dir():
            return candidate
    return None


EXTRA_CSS = """section.step{border:1px solid var(--line); border-radius:8px; padding:14px 16px; margin:0 0 12px; background:#fff} section.step header{display:flex; flex-wrap:wrap; align-items:baseline; gap:6px 14px; margin-bottom:4px} section.step header b{font-size:15px} .step-id{font-weight:700} .step-meta{font-size:12.5px; color:var(--muted, #5b6770)} .step-meta b{font-size:12.5px; font-weight:600; color:inherit} p.step-does{margin:2px 0 8px} pre.cmd{white-space:pre-wrap; overflow-wrap:anywhere; background:#f3f6f8; border:1px solid var(--line); border-radius:6px; padding:8px 10px; margin:6px 0; font-size:12.5px} p.step-check{margin:10px 0 0; padding-top:8px; border-top:1px dashed var(--line)} .step-label{display:inline-block; font-weight:600; margin-right:10px} section.step table.ops{width:100%; margin:8px 0} table.items{border-collapse:collapse; margin:8px 0 4px; width:100%} table.items th{width:190px; text-align:left; vertical-align:top; font-weight:600; padding:5px 12px 5px 0; background:none; border:0; border-top:1px solid var(--line, #e5e7eb)} table.items td{padding:5px 0; border:0; border-top:1px solid var(--line, #e5e7eb)} td.center .sub, td.center pre{white-space:normal} td.center pre.json{white-space:pre-wrap; text-align:left} pre.json{white-space:pre-wrap; overflow-wrap:anywhere} table.ops{table-layout:auto; max-width:100%} td code, p.note code{white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word} table.info th{background:var(--head); text-align:left; vertical-align:top} table.ops{margin-top:6px; font-size:12.5px} table.ops td{height:auto; padding:4px 8px; vertical-align:top} table.ops td:first-child{width:26px} table.ops td:last-child{width:38%; color:var(--muted)} details.res{margin:8px 0; border:1px solid var(--line); border-radius:6px; padding:0 12px} details.res[open]{padding-bottom:12px}
details.res > summary{padding:9px 0; cursor:pointer} details.rest{margin-top:8px; font-size:12.5px} details.rest summary{cursor:pointer; color:var(--muted)}
.sub-inline{color:var(--muted); font-size:12px; margin-left:6px} .pill.sec{background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f} .pill.req{background:var(--group)}
pre.json{margin:0; text-align:left; font:12px/1.5 ui-monospace,Menlo,Consolas,monospace; white-space:pre-wrap} table.rows th{background:var(--head); font-weight:600; padding:4px 8px}
table.rows td:last-child{width:auto; color:inherit} button.chip{padding:3px 10px; border:1px solid var(--line); border-radius:999px; background:var(--paper); cursor:pointer; font-size:12px}
.setref{padding:0 5px; border:1px solid var(--line); border-radius:4px; background:var(--group); white-space:nowrap} .list-h{margin:14px 0 4px; font-size:13px; font-weight:700} .sec-h .cc{margin-left:6px; padding:1px 8px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 12px/18px ui-monospace,Menlo,Consolas,monospace}
"""

EXTRA_CSS += """ table.steps td{vertical-align:top} table.steps tr.from td{background:var(--group); font-size:12.5px; padding:4px 8px} b.pass{font-weight:600} .warn{margin:8px 0; padding:10px 12px; border:1px solid #e6c27a; border-radius:8px; background:#fffbf0} .warn b{margin-right:8px} .sec-h .num{display:inline-block; width:22px; height:22px; margin-right:8px; border-radius:50%; background:var(--ink, #1f2933); color:#fff; font-size:12px; line-height:22px; text-align:center} p.back{margin:0 0 8px; font-size:13px} .stage-now{font-weight:700} .stage-other{color:var(--muted)} .arrow{color:var(--muted); margin:0 4px} p.step-line{margin:6px 0 0} a.go{white-space:nowrap; font-size:12.5px; text-decoration:none; border-bottom:1px dotted currentColor} ul.plain, ol.plain{margin:4px 0 8px; padding-left:20px} ul.plain li, ol.plain li{margin:2px 0} .fails{display:block; margin-top:4px; font-size:12.5px; color:#8a1f1f} .fails b{font-weight:600; margin-right:6px} .pill.sev{font-weight:600} .pill.sev-1{background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f} .pill.sev-2{background:#fff3d6; border-color:#e6c27a; color:#6b4b00} section.step table.ops td:first-child{width:26px} section.step:target{box-shadow:0 0 0 2px #7aa7d9} table.ops th{background:var(--head); font-weight:600; padding:4px 8px; text-align:left; font-size:12px}"""


EXTRA_CSS += """ .flow{display:block; max-width:none} .flow text{font:13px/1.2 system-ui,-apple-system,"Segoe UI","Apple SD Gothic Neo","Malgun Gothic",sans-serif; fill:#1f2933} .flow .ln{stroke:#1f2933; stroke-width:1.3; fill:none} .flow .k-step{fill:#fff; stroke:#7b8794} .flow .k-external{fill:#eef4fb; stroke:#5b8dc9} .flow .k-ask{fill:#fdf7e7; stroke:#c9a23f} .flow .k-end,.flow .x-ok{fill:#eef7f5; stroke:#6fa79c} .flow .x-err{fill:#fdeeee; stroke:#dd9999} .flow .x-text{fill:#f3f6f8; stroke:#9aa5b1} .flow .k-start{fill:#f3f6f8; stroke:#7b8794} .flow .num{fill:#1f2933} .flow .numt{fill:#fff; font-weight:700; font-size:12px} .flow .cond{font-size:12px; fill:#5b6770}
.legend span{display:inline-block; margin-right:14px; font-size:12.5px} .legend i{display:inline-block; width:14px; height:10px; border:1px solid; margin-right:5px; vertical-align:middle}
section.step h3{font-size:14.5px; margin:0 0 6px} section.step h3 .n{display:inline-block; min-width:22px; height:22px; line-height:22px; padding:0 4px; box-sizing:border-box; text-align:center; border-radius:11px; background:#1f2933; color:#fff; font-size:12px; margin-right:8px} pre.http{white-space:pre-wrap; overflow-wrap:anywhere; background:#f3f6f8; border:1px solid var(--line); border-radius:6px; padding:10px 12px; margin:6px 0 10px; font:12.5px/1.55 ui-monospace,Menlo,Consolas,monospace} .method{display:inline-block; padding:0 8px; border-radius:4px; font:700 12px/20px ui-monospace,Menlo,Consolas,monospace; color:#fff; background:#52606d; margin-right:6px} .m-GET{background:#2f7d5b} .m-POST{background:#2c6cb0} .m-PUT,.m-PATCH{background:#a8681a} .m-DELETE{background:#b03a3a} .pathtxt{font:13px ui-monospace,Menlo,Consolas,monospace} .common-tag{margin-left:6px; font-size:11px; color:var(--muted)} p.step-line{margin:6px 0} table.items code{white-space:pre-wrap} ul.bare{margin:0; padding-left:18px} ul.bare li{margin:2px 0} section.step table.items{margin-bottom:6px}
"""

EXTRA_CSS += """
.api h1{margin:0 0 16px}
.api .hero{margin:0 0 6px}
.api .endpoint{display:flex; flex-wrap:wrap; align-items:center; gap:8px 12px; padding:14px 18px; border:1px solid var(--line); border-radius:12px; background:#f3f6f8}
.api .endpoint .method{font-size:13px; line-height:24px; padding:0 10px; margin:0}
.api .endpoint .pathtxt{font-size:16px; overflow-wrap:anywhere}
.api .lead{margin:16px 0 14px; font-size:15px; line-height:1.75}
.api .chips{display:flex; flex-wrap:wrap; gap:10px 28px; margin:0; padding:0}
.api .chips .chip{display:flex; align-items:center; gap:8px; font-size:13px; padding:0; border:0; background:none; border-radius:0}
.api .chips .chip i{font-style:normal; font-size:12px; font-weight:600; color:var(--muted)}
.api .toc{position:sticky; top:0; z-index:5; display:flex; flex-wrap:wrap; gap:6px; margin:22px 0 0; padding:10px 0; background:var(--paper); border-bottom:1px solid var(--line)}
.api .toc a{padding:3px 12px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--ink); text-decoration:none; font-size:12.5px; line-height:20px; white-space:nowrap}
.api .toc a b{margin-right:5px; color:var(--muted)}
.api .back{margin:0 0 14px; font-size:13px}
.api .sec-h{margin:48px 0 16px; padding-bottom:10px; border-bottom:2px solid #1f2933; font-size:18px; scroll-margin-top:60px}
.api .tab > .sec-h:first-of-type{margin-top:28px}
.api .list-h{margin:24px 0 8px; font-size:14px}
.api .note{margin:0 0 10px; font-size:12.5px; line-height:1.6}
.api .history{margin:22px 0 0}
.api .history summary{font-size:15px}
.api .history + .sec-h{margin-top:30px}
.api .table-wrap.basics table.items{margin:0}
.api .table-wrap.basics table.items th{width:200px; padding:11px 16px; vertical-align:top; background:#f3f6f8; border-right:1px solid var(--line); border-bottom:1px solid var(--line); color:#3e4c59; font-size:13px}
.api .table-wrap.basics table.items td{padding:11px 16px; border-bottom:1px solid var(--line); line-height:1.7}
.api .table-wrap.basics table.items tr:last-child > th,.api .table-wrap.basics table.items tr:last-child > td{border-bottom:0}
.api .kv{display:grid; grid-template-columns:120px 1fr; gap:2px 12px; margin:1px 0}
.api .kv > span:first-child{color:var(--muted); font-size:12.5px}
.api .facts{display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:12px}
.api .fact{padding:14px 16px; border:1px solid var(--line); border-radius:12px; background:#fbfcfd; min-width:0}
.api .fact.wide{grid-column:1 / -1}
.api .fact .k{display:block; margin-bottom:6px; font-size:12px; font-weight:600; color:var(--muted)}
.api .fact .v{line-height:1.7; overflow-wrap:anywhere}
.api .fact .row{display:grid; grid-template-columns:minmax(52px,max-content) 1fr; align-items:baseline; gap:2px 12px; margin:3px 0}
.api .fact .row > span:first-child{font-size:12.5px; color:var(--muted)}
.api .fact .row > span:last-child{min-width:0; overflow-wrap:anywhere}
.api .fact code{white-space:normal; overflow-wrap:anywhere}
.api .table-wrap{margin:6px 0 6px; border:1px solid var(--line); border-radius:10px}
.api table{border:0; font-size:13px; line-height:1.6}
.api th,.api td{border:0; border-bottom:1px solid #e8ecef; padding:9px 12px; height:auto; vertical-align:top}
.api thead th{background:#f3f6f8; border-bottom:1px solid var(--line); text-align:left; font-size:12.5px; color:#52606d}
.api tbody tr:last-child > td,.api tbody tr:last-child > th{border-bottom:0}
.api td.center,.api th.center{text-align:center}
.api table.items{margin:0 0 4px}
.api table.items th{width:170px; padding:9px 14px 9px 0; background:none; font-size:12.5px; font-weight:600; color:#52606d; border-top:0; border-bottom:1px solid #e8ecef}
.api table.items td{padding:9px 0; border-top:0; border-bottom:1px solid #e8ecef}
.api section.step{margin:0 0 16px; padding:18px 20px 14px; border-radius:12px; border-left:4px solid #9aa5b1; scroll-margin-top:60px}
.api section.step.k-ask{border-left-color:#c9a23f} .api section.step.k-external{border-left-color:#5b8dc9} .api section.step.k-end{border-left-color:#6fa79c}
.api section.step h3{margin:0 0 10px; font-size:15.5px}
.api section.step .pill{margin-left:6px; vertical-align:2px}
.api pre.http{margin:6px 0 12px; padding:14px 16px; border:0; border-radius:10px; background:#1f2933; color:#e6edf3; font-size:12.5px; line-height:1.6}
.api ul.bare{padding-left:18px} .api ul.bare li{margin:3px 0}
.api .rows3{margin:0; padding:0; list-style:none} .api .rows3 li{display:flex; gap:8px; margin:2px 0} .api .rows3 li > b{flex:0 0 auto; min-width:58px; font-weight:600; color:#52606d; font-size:12.5px}
.api .legend{margin:0 0 10px}
.api .proposed{border-radius:12px; padding:16px 18px}
@media (max-width:720px){
  .api .table-wrap.basics table.items th{width:116px; padding:10px 12px}
  .api .table-wrap.basics table.items td{padding:10px 12px}
  .api table.items th{width:104px; padding-right:10px}
  .api .kv{grid-template-columns:84px 1fr}
  .api .sec-h{margin-top:36px; font-size:17px}
  .api section.step{padding:14px 14px 10px}
  .api .toc{gap:4px}
}
@media print{.api .toc{position:static}}
"""

LONG = 300
STATES = ("candidate", "draft", "confirmed")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")
TYPES = ("string", "integer", "number", "boolean", "date", "datetime", "object", "array", "file")
KINDS = ("step", "ask", "external", "end")
LEVELS = ("DEBUG", "INFO", "WARN", "ERROR")
DETAILS = ("checks", "does", "rule", "decide", "yes", "no", "sends", "timeout", "retry", "returns", "logs", "fails", "note")
OPS = ("select", "insert", "update", "delete")
API_ID = re.compile(r"^API(-[A-Z0-9]+)*-\d{2,}$")
PATH_VAR = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
LINKED = re.compile(r"(?<![A-Za-z0-9_])(API(?:-[A-Z0-9]+)*-\d{2,}|S-\d{2,})(?![A-Za-z0-9_])")     # ASCII boundaries: a Korean or Japanese particle may follow the id directly


def lines_of(value) -> list[str]:
    return [str(entry) for entry in value] if isinstance(value, list) else ([str(value)] if value not in (None, "") else [])


def dicts(value) -> list[dict]:
    return [entry for entry in value or [] if isinstance(entry, dict)] if isinstance(value, list) else []


def obj(value) -> dict:
    return value if isinstance(value, dict) else {}


def folder(source: Path, name: str, problems: list[str]) -> list[dict]:
    found = []
    for path in sorted((source / name).glob("*.json")) if (source / name).is_dir() else []:
        item = read_json(path)
        if isinstance(item, dict):
            item["_file"] = f"{name}/{path.name}"
            found.append(item)
        else:
            problems.append(f"{path}: must hold an object")
    return found


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json", {}) or {}
    problems: list[str] = []
    externals = read_json(source / "externals.json", {}) or {}
    data = {"root": root, "project": project, "problems": problems, "common": obj(read_json(source / "common.json", {})),
            "externals": {str(entry["key"]): entry for entry in dicts(obj(externals).get("externals")) if entry.get("key")},
            "apis": folder(source, "apis", problems), "requirements": {}, "register": {}, "has_requirements": False, "has_register": False,
            "screens": {}, "has_screens": False, "tables": {}, "rules": {}, "has_database": False, "envs": [], "scenarios": {}, "op_root": None}
    attach_codes(data)
    base = find_root(root, str(project.get("requirements_root") or "docs/requirements"))
    data["has_requirements"] = bool(base)
    for path in sorted((base / "source").rglob("REQ-*.json")) if base else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            data["requirements"][item["id"]] = item
    base = find_root(root, str(project.get("decisions_root") or "docs/decisions"))
    data["has_register"] = bool(base)
    for path in sorted((base / "source").rglob("DEC-*.json")) if base else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            data["register"][item["id"]] = item
    base = find_root(root, str(project.get("screens_root") or "docs/design/screens"))
    data["has_screens"] = bool(base)
    for path in sorted((base / "source").rglob("SCR-*.json")) if base else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            data["screens"][str(item["id"])] = item
    base = find_root(root, str(project.get("database_root") or "docs/design/database"))
    data["has_database"] = bool(base)
    for path in sorted((base / "source").rglob("*.json")) if base else []:
        item = read_json(path)
        physical = obj(item.get("physical")) if isinstance(item, dict) else {}
        if physical.get("table"):
            data["tables"][str(physical["table"])] = {str(column.get("name")) for column in dicts(physical.get("columns"))}
            ruled = {str(attribute.get("key")): str(attribute["rule"]) for attribute in dicts(item.get("attributes")) if attribute.get("rule")}
            data["rules"][str(physical["table"])] = {str(column.get("name")): ruled[str(column.get("attribute"))] for column in dicts(physical.get("columns")) if str(column.get("attribute")) in ruled}
    base = find_root(root, str(project.get("environment_root") or "docs/design/environment"))
    if base:
        data["envs"] = [env for env in read_json(base / "source" / "environments.json", []) or [] if isinstance(env, dict) and env.get("key")]
    base = find_root(root, str(project.get("operation_root") or "docs/design/operation"))
    if base:
        data["op_root"] = base
        for path in sorted((base / "source" / "scenarios").glob("S-*.json")) if (base / "source" / "scenarios").is_dir() else []:
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["scenarios"][str(item["id"])] = item
    NAMES.clear()
    NAMES.update({str(api.get("id")): str(api.get("title") or "") for api in data["apis"] if isinstance(api, dict)})
    for group in ("screens", "requirements", "register"):
        NAMES.update({str(key): str(value.get("name") or value.get("title") or "") for key, value in data[group].items() if isinstance(value, dict)})
    WIDE[0] = str(project.get("lang")) in ("ko", "ja")
    return data


def state_of(api: dict) -> str:
    return str(api.get("status") or "candidate")


def written(api: dict) -> bool:
    return state_of(api) in ("draft", "confirmed")


def transport(data: dict, api: dict) -> str:
    """How an API is reached. HTTP unless the API, or common.json for all of them, says otherwise: a message over a
    socket, a remote procedure, a function of a library, a command. What is called has the same parts either way
    (what goes in, what comes back, what can fail, what it does in which order); only its address and the way an
    outcome is named differ."""
    return str(api.get("transport") or obj(data.get("common")).get("transport") or "http").strip().lower()


def is_http(data: dict, api: dict) -> bool:
    return transport(data, api) == "http"


def outcome(value) -> bool:
    """A number over HTTP; elsewhere the name the transport gives an outcome (OK, NOT_FOUND, an exit code)."""
    return (isinstance(value, int) and not isinstance(value, bool)) or (isinstance(value, str) and bool(value.strip()))


def status_ok(data: dict, api: dict, value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) if is_http(data, api) else outcome(value)


def base_path(data: dict) -> str:
    return str(obj(data["common"].get("base")).get("path") or "").rstrip("/")


def full_path(data: dict, api: dict) -> str:
    return base_path(data) + str(api.get("path") or "")


def common_errors(data: dict) -> dict[str, dict]:
    return {str(entry["code"]): entry for entry in dicts(obj(data["common"].get("errors")).get("codes")) if entry.get("code")}


def errors_of(data: dict, api: dict) -> list[dict]:
    """The errors of an API; an entry that only names a code of the common rules takes the rest from there."""
    shared = common_errors(data)
    out = []
    for entry in dicts(obj(api.get("responses")).get("errors")):
        base = shared.get(str(entry.get("code"))) or {}
        merged = {**base, **entry}
        merged["_common"] = bool(base) and not any(entry.get(name) for name in ("status", "when", "message"))
        out.append(merged)
    listed = {str(entry.get("code")) for entry in out}
    for step in dicts(api.get("flow")):
        for way in dicts(step.get("exits")):
            code = str(way.get("error") or "")
            if code in shared and code not in listed:
                out.append({**shared[code], "_common": True})
                listed.add(code)
    return sorted(out, key=lambda entry: (entry.get("status") if isinstance(entry.get("status"), int) else 999))


def error_of(data: dict, api: dict, code) -> dict:
    """An error an exit names: one of the API's own, or one of the common rules."""
    own = next((entry for entry in errors_of(data, api) if str(entry.get("code")) == str(code)), None)
    return own or common_errors(data).get(str(code)) or {}


def flow_of(api: dict) -> list[dict]:
    return dicts(api.get("flow"))


def request_headers(data: dict, api: dict) -> list[dict]:
    request = obj(api.get("request"))
    shared = [] if request.get("no_common_headers") else [{**entry, "_common": True} for entry in dicts(obj(data["common"].get("headers")).get("request"))
                                                         if not (entry.get("auth_only") and obj(api.get("auth")).get("required") is False)]
    own = dicts(request.get("headers"))
    names = {str(entry.get("name")).lower() for entry in own}
    return [entry for entry in shared if str(entry.get("name")).lower() not in names] + own


def waiting(data: dict, holder: dict) -> list[dict]:
    return [data["register"][ident] for ident in holder.get("decisions") or []
            if (data["register"].get(ident) or {}).get("status") == "waiting"]


def inner_holders(api: dict):
    for name in ("auth", "request", "responses"):
        if isinstance(api.get(name), dict):
            yield api[name], name
    for number, entry in enumerate(dicts(obj(api.get("responses")).get("errors")), 1):
        yield entry, f"errors[{number}]"
    request, responses = obj(api.get("request")), obj(api.get("responses"))
    for place, items in (("request.path", request.get("path")), ("request.query", request.get("query")), ("request.body", obj(request.get("body")).get("items")),
                         ("response", obj(responses.get("body")).get("items"))):
        for item in dicts(items):
            yield item, f"{place} {item.get('name')}"
    for step in flow_of(api):
        yield step, f"step {step.get('id')}"
        for number, entry in enumerate(dicts(step.get("db")), 1):
            yield entry, f"step {step.get('id')} db[{number}]"
    for number, entry in enumerate(dicts(api.get("logs")), 1):
        yield entry, f"logs[{number}]"


def holders(data: dict):
    yield data["project"], ""
    yield data["common"], "common"
    for entry in dicts(data["common"].get("rules")):
        yield entry, "common rules"
    for external in data["externals"].values():
        yield external, f"external {external.get('key')}"
    for api in data["apis"]:
        yield api, str(api.get("id"))
        for holder, where in inner_holders(api):
            yield holder, f"{api.get('id')} {where}"


def all_waiting(data: dict) -> dict[str, tuple[dict, list[str]]]:
    found: dict[str, tuple[dict, list[str]]] = {}
    for holder, where in holders(data):
        for item in waiting(data, holder):
            found.setdefault(item["id"], (item, []))[1].append(where)
    return found


def waits_of(data: dict, api: dict) -> list[dict]:
    found = {item["id"]: item for item in waiting(data, api)}
    for holder, _ in inner_holders(api):
        for item in waiting(data, holder):
            found.setdefault(item["id"], item)
    for step in flow_of(api):
        external = data["externals"].get(str(step.get("external")))
        for item in waiting(data, external) if external else []:
            found.setdefault(item["id"], item)
    return list(found.values())


def too_long(data: dict) -> list[str]:
    found = []

    def walk(value, where):
        if isinstance(value, dict):
            for name, inner in value.items():
                if not str(name).startswith("_") and name not in ("example", "error_example", "log_examples"):
                    walk(inner, f"{where}.{name}" if where else str(name))
        elif isinstance(value, list):
            for number, inner in enumerate(value, 1):
                walk(inner, f"{where}[{number}]")
        elif isinstance(value, str) and len(value) > LONG and not (value.startswith("`") and value.endswith("`") and value.count("`") == 2):
            found.append(f"{where}: {len(value)} characters in one paragraph. Say it in a sentence or two and give the particulars one by one "
                         "(separate steps, separate entries, a list instead of one string)")

    walk(data["project"], "project.json")
    walk(data["common"], "common.json")
    for external in data["externals"].values():
        walk(external, f"externals.json {external.get('key')}")
    for item in data["apis"]:
        walk(item, item.get("_file", ""))
    return found


def callers(api: dict) -> list[dict]:
    return dicts(api.get("called_from"))


def suggestions(data: dict) -> list[dict]:
    """Actions of the screen design that do something and that no API says it is called from. Suggestions, not obligations."""
    covered = {(str(entry.get("screen")), str(entry.get("action"))) for api in data["apis"] for entry in callers(api)}
    skipped = {(str(entry.get("screen")), str(entry.get("action"))) for entry in dicts(data["project"].get("skipped"))}
    found = []
    for ident, screen in data["screens"].items():
        for action in dicts(screen.get("actions")):
            key = (ident, str(action.get("key")))
            works = action.get("steps") or action.get("calls") or action.get("checks") or action.get("messages") or action.get("otherwise")
            if works and key not in covered and key not in skipped:
                found.append({"screen": ident, "screen_name": str(screen.get("name") or ""), "action": str(action.get("key")),
                              "label": str(action.get("label") or action.get("key")), "does": str(action.get("does") or "")})
    return found


def item_names(items) -> list[str]:
    return [str(item.get("name")) for item in dicts(items) if item.get("name")]


def top_names(items) -> set[str]:
    return {re.split(r"[.\[]", name, maxsplit=1)[0] for name in item_names(items)}


def exit_codes(api: dict) -> set[str]:
    return {str(way["error"]) for step in flow_of(api) for way in dicts(step.get("exits")) if way.get("error")}


def exit_statuses(api: dict) -> set:
    found = {way["status"] for step in flow_of(api) for way in dicts(step.get("exits")) if outcome(way.get("status"))}
    return found | {step["status"] for step in flow_of(api) if step.get("kind") == "end" and outcome(step.get("status"))}


def db_of(step: dict) -> list[dict]:
    return dicts(step.get("db"))


def db_columns(entry: dict) -> list[str]:
    """The columns a database access touches: those it reads, or those it sets."""
    if entry.get("op") == "select":
        return lines_of(entry.get("columns"))
    return [str(pair.get("column")) for pair in dicts(entry.get("set")) if pair.get("column")]


def data_rows(api: dict) -> list[dict]:
    """Which table and columns the API reads and writes, and in which steps: gathered from the steps."""
    found: dict[tuple, dict] = {}
    for step in flow_of(api):
        for entry in db_of(step):
            access = "read" if entry.get("op") == "select" else "write"
            row = found.setdefault((str(entry.get("table")), access, str(entry.get("op"))), {"table": str(entry.get("table")), "access": access, "op": str(entry.get("op")), "columns": [], "steps": []})
            for column in db_columns(entry):
                if column not in row["columns"]:
                    row["columns"].append(column)
            if str(step.get("id")) not in row["steps"]:
                row["steps"].append(str(step.get("id")))
    return list(found.values())


def limits_of(step: dict) -> dict:
    return obj(step.get("limits"))


def worst_seconds(step: dict) -> float | None:
    """The longest an external call can take: every attempt runs into its time limits, plus the waits between attempts."""
    limits = limits_of(step)
    numbers = [limits.get("connect"), limits.get("read"), limits.get("attempts")]
    if not all(isinstance(value, (int, float)) for value in numbers):
        return None
    return limits["attempts"] * (limits["connect"] + limits["read"]) + sum(value for value in limits.get("waits") or [] if isinstance(value, (int, float)))


def worst_total(api: dict) -> float:
    return sum(worst_seconds(step) or 0 for step in flow_of(api) if step.get("kind") == "external")


def max_seconds(api: dict):
    return obj(api.get("response_time")).get("max_seconds")


def log_events(data: dict, api: dict) -> set[str]:
    return {str(entry.get("event")) for entry in dicts(api.get("logs"))} | {str(entry.get("event")) for entry in dicts(obj(data["common"].get("logs")).get("events"))}


def touched_rules(data: dict, api: dict) -> list[tuple[str, str, str]]:
    """Rules the database design puts on columns this API reads or writes: (table, column, rule)."""
    found = []
    if not any(row["access"] == "write" for row in data_rows(api)):
        return found
    for row in data_rows(api):
        for column in row["columns"]:
            rule = data["rules"].get(row["table"], {}).get(column)
            if rule and (row["table"], column, rule) not in found:
                found.append((row["table"], column, rule))
    return found


def rule_answers(api: dict) -> dict[tuple[str, str], dict]:
    return {(str(entry.get("table")), str(entry.get("column"))): entry for entry in dicts(api.get("db_rules"))}


def history_of(data: dict) -> list[dict]:
    """Every change, newest last: those of the common parts (project.json) and those of each API."""
    found = [{**entry, "target": entry.get("target") or ""} for entry in dicts(data["project"].get("history"))]
    for api in data["apis"]:
        found += [{**entry, "target": str(api.get("id"))} for entry in dicts(api.get("history"))]
    return sorted(found, key=lambda entry: str(entry.get("date") or ""))


def changes_of(entry: dict) -> list[str]:
    return lines_of(entry.get("changes")) or lines_of(entry.get("summary"))


def none_given(value) -> bool:
    return isinstance(value, dict) and bool(value.get("none"))


def gaps(data: dict, api: dict) -> list[tuple]:
    """What an API still lacks before it can be confirmed: (code, arguments), worded by the labels gap_<code>."""
    lacks: list[tuple] = []
    need = lambda ok, code, *args: None if ok else lacks.append((code, args))
    if is_http(data, api):
        need(api.get("method") in METHODS and str(api.get("path") or "").startswith("/"), "endpoint")
    else:
        need(str(api.get("call") or "").strip(), "call")
    need(api.get("does"), "does")
    need(callers(api) or api.get("called_by"), "called_from")
    auth = obj(api.get("auth"))
    need("required" in auth and (auth.get("required") is False or auth.get("roles") or auth.get("who")), "auth")
    if auth.get("required"):
        scheme = obj(data["common"].get("auth"))
        need(scheme.get("token") and lines_of(scheme.get("verify")) and dicts(scheme.get("claims")) and scheme.get("unavailable"), "common_auth")
    request, responses = obj(api.get("request")), obj(api.get("responses"))
    need(isinstance(api.get("request"), dict), "request")
    for place in ("path", "query"):
        for number, item in enumerate(dicts(request.get(place)), 1):
            need(item.get("name") and item.get("type") in TYPES and "required" in item, "item", f"request.{place}[{number}]")
    body = request.get("body")
    if not is_http(data, api) or api.get("method") in ("POST", "PUT", "PATCH"):
        need(none_given(body) or dicts(obj(body).get("items")), "request_body")
    for number, item in enumerate(dicts(obj(body).get("items")), 1):
        need(item.get("name") and item.get("type") in TYPES and "required" in item, "item", f"request.body.items[{number}]")
    if dicts(obj(body).get("items")):
        need(isinstance(obj(request.get("example")).get("body"), (dict, list)), "request_example")
    success = dicts(responses.get("success"))
    need(success and all(status_ok(data, api, entry.get("status")) and entry.get("when") for entry in success), "success")
    out = responses.get("body")
    need(none_given(out) or dicts(obj(out).get("items")), "response_body")
    for number, item in enumerate(dicts(obj(out).get("items")), 1):
        need(item.get("name") and item.get("type") in TYPES, "item", f"responses.body.items[{number}]")
        need(item.get("from"), "response_from", str(item.get("name") or number))
    if dicts(obj(out).get("items")):
        need(isinstance(obj(responses.get("example")).get("body"), (dict, list)), "response_example")
    errors = errors_of(data, api)
    need(errors, "errors")
    for entry in errors:
        need(status_ok(data, api, entry.get("status")) and entry.get("code") and entry.get("title") and entry.get("when") and (entry.get("message") or waiting(data, entry)), "error", str(entry.get("code") or "?"))
    if errors:
        need(isinstance(obj(responses.get("error_example")).get("body"), dict), "error_example")
    steps = flow_of(api)
    need(steps and steps[-1].get("kind") == "end", "flow")
    for step in steps:
        need(any(step.get(name) for name in DETAILS) or db_of(step) or step.get("kind") == "end", "step_detail", str(step.get("id")))
        if step.get("kind") == "ask":
            need(dicts(step.get("exits")) and step.get("next"), "ask", str(step.get("id")))
        if step.get("kind") == "external":
            call = obj(step.get("call"))
            need(step.get("external") and ((call.get("method") and call.get("path")) or call.get("name")), "external", str(step.get("id")))
            need(step.get("success"), "external_success", str(step.get("id")))
            need(dicts(step.get("outcomes")) and all((entry.get("when") or entry.get("else")) and entry.get("then") for entry in dicts(step.get("outcomes"))), "external_outcomes", str(step.get("id")))
            need(any(entry.get("else") for entry in dicts(step.get("outcomes"))), "external_else", str(step.get("id")))
            used = data["externals"].get(str(step.get("external"))) or {}
            need(dicts(used.get("settings")) and dicts(used.get("environments")), "external_config", str(used.get("name") or step.get("external")))
            limits = limits_of(step)
            need(worst_seconds(step) is not None and len(limits.get("waits") or []) == max(0, int(limits.get("attempts") or 1) - 1), "external_limits", str(step.get("id")))
        for way in dicts(step.get("exits")):
            need("log" in way, "exit_log", str(step.get("id")), str(way.get("when")))
    if any(step.get("kind") == "external" for step in steps):
        need(isinstance(max_seconds(api), (int, float)), "max_seconds")
    used = exit_codes(api)
    for entry in errors:
        need(str(entry.get("code")) in used, "error_unreached", str(entry.get("code")))
    reached = exit_statuses(api)
    for entry in success:
        need(entry.get("status") in reached, "success_unreached", str(entry.get("status")))
    need(none_given(api.get("data")) or data_rows(api), "data")
    for step in steps:
        for number, entry in enumerate(db_of(step), 1):
            place = f"{step.get('id')} db[{number}]"
            need(entry.get("table") and entry.get("op") in OPS, "db_op", place)
            if entry.get("op") in ("select", "update", "delete"):
                need(entry.get("where"), "db_where", place)
                rows = obj(entry.get("rows"))
                need(rows.get("zero") or rows.get("one") or rows.get("many") or rows.get("always_one"), "db_expect", place)
            if entry.get("op") == "select":
                need(lines_of(entry.get("columns")), "db_columns", place)
            if entry.get("op") in ("insert", "update"):
                need(dicts(entry.get("set")) and all(pair.get("column") and pair.get("value") not in (None, "") for pair in dicts(entry.get("set"))), "db_set", place)
            if data["has_database"] and entry.get("table"):
                known = data["tables"].get(str(entry["table"]))
                if known is None:
                    lacks.append(("table_unknown", (entry["table"],)))
                else:
                    for column in db_columns(entry):
                        need(column in known or column == "*", "column_unknown", entry["table"], column)
    answers = rule_answers(api)
    for table_name, column, rule in touched_rules(data, api):
        entry = answers.get((table_name, column)) or {}
        need(entry.get("how") or entry.get("na"), "db_rule", f"{table_name}.{column}", rule)
    need(none_given(api.get("logs")) or dicts(api.get("logs")), "logs")
    for entry in dicts(api.get("logs")):
        need(entry.get("event") and entry.get("level") and all(part.strip() in LEVELS for part in str(entry.get("level")).split("/")) and entry.get("when"), "log", str(entry.get("event") or "?"))
        for field in dicts(entry.get("fields")):
            need(field.get("name") and (field.get("from") or field.get("values")), "log_field", str(entry.get("event") or "?"), str(field.get("name") or "?"))
    for item in waits_of(data, api):
        lacks.append(("waits", (item["id"],)))
    need(api.get("confirmed_by") and DATE.match(str(api.get("confirmed_on") or "")), "confirmed_by")
    return lacks


def gap_text(labels: dict, gap: tuple) -> str:
    code, args = gap
    return str(labels["gap_" + code]).format(*args)


ENGLISH: dict = {}


def english() -> dict:
    if not ENGLISH:
        ENGLISH.update(load_labels("en") or {})
    return ENGLISH


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    status = project.get("status", "draft")
    if status not in STATUSES:
        errors.append(f"project.json: status must be one of {', '.join(STATUSES)}")
    today = date.today().isoformat()
    shared = common_errors(data)
    for code, entry in shared.items():
        if not (status_ok(data, {}, entry.get("status")) and entry.get("title") and entry.get("when") and entry.get("message")):
            errors.append(f"common.json errors.codes {code}: 'status', 'title', 'when' and 'message' are required")
    envs = {env["key"] for env in data["envs"]}
    for key, external in data["externals"].items():
        if not KEY.match(key):
            errors.append(f"externals.json: key '{key}' must be lower case letters, digits and underscores")
        if not (external.get("name") and external.get("what")):
            errors.append(f"externals.json {key}: 'name' and 'what' are required")
        for entry in dicts(external.get("environments")):
            if envs and str(entry.get("env")) not in envs:
                errors.append(f"externals.json {key}: environment '{entry.get('env')}' is not in the environment design")
    seen: set[str] = set()
    routes: dict[tuple, str] = {}
    for api in data["apis"]:
        ident, where = str(api.get("id") or ""), api.get("_file", "")
        if not API_ID.match(ident):
            errors.append(f"{where}: 'id' must look like API-ORD-012")
            continue
        if ident in seen:
            errors.append(f"{where}: id {ident} is used twice")
        seen.add(ident)
        if where != f"apis/{ident}.json":
            errors.append(f"{where}: the file of {ident} must be apis/{ident}.json")
        state = state_of(api)
        if state not in STATES:
            errors.append(f"{ident}: status must be one of {', '.join(STATES)}")
            continue
        if not api.get("title"):
            errors.append(f"{ident}: 'title' is required")
        if api.get("transport") is not None and not re.match(r"^[a-z][a-z0-9_-]{1,23}$", str(api["transport"])):
            errors.append(f"{ident}: 'transport' is one short lower-case word for how the API is reached (http, grpc, socket, function, command)")
        if not is_http(data, api):
            for name in ("method", "path"):
                if api.get(name) is not None:
                    errors.append(f"{ident}: '{name}' belongs to HTTP; an API reached by {transport(data, api)} is named by 'call'")
            name = str(api.get("call") or "").strip()
            if name:
                if (transport(data, api), name) in routes:
                    errors.append(f"{ident}: {name} is already {routes[(transport(data, api), name)]}")
                routes[(transport(data, api), name)] = ident
        elif api.get("call") is not None:
            errors.append(f"{ident}: 'call' names an API that is not reached over HTTP; set 'transport', or give 'method' and 'path'")
        if api.get("method") is not None and api["method"] not in METHODS:
            errors.append(f"{ident}: method must be one of {', '.join(METHODS)}")
        path = str(api.get("path") or "") if is_http(data, api) else ""
        if path:
            if not path.startswith("/"):
                errors.append(f"{ident}: path must start with '/'")
            route = (api.get("method"), PATH_VAR.sub("{}", path))
            if route in routes:
                errors.append(f"{ident}: {api.get('method')} {path} is already {routes[route]}")
            routes[route] = ident
            declared = set(item_names(obj(api.get("request")).get("path")))
            for name in sorted(set(PATH_VAR.findall(path)) - declared) if isinstance(api.get("request"), dict) else []:
                errors.append(f"{ident}: the path has {{{name}}} and request.path does not describe it")
            for name in sorted(declared - set(PATH_VAR.findall(path))):
                errors.append(f"{ident}: request.path describes '{name}' and the path has no {{{name}}}")
        for entry in callers(api):
            screen = data["screens"].get(str(entry.get("screen")))
            if data["has_screens"] and entry.get("screen") and screen is None:
                errors.append(f"{ident}: screen {entry.get('screen')} is not in the screen design")
            elif screen and entry.get("action") and str(entry["action"]) not in {str(action.get("key")) for action in dicts(screen.get("actions"))}:
                errors.append(f"{ident}: screen {entry.get('screen')} has no action '{entry['action']}'")
            elif screen and state_of(api) == "confirmed":
                # what the screen still asks may change what the API receives: a confirmed API over an open screen is told
                held = sorted({item["id"] for holder in [screen] + dicts(screen.get("items")) + dicts(screen.get("actions")) for item in waiting(data, holder)})
                if held:
                    warnings.append(f"{ident}: confirmed, but {entry.get('screen')} that calls it still waits on {', '.join(held)}. "
                                    "Check that none of them changes what this API receives or returns")
        request, responses = obj(api.get("request")), obj(api.get("responses"))
        for place, items in (("request.path", request.get("path")), ("request.query", request.get("query")), ("request.body", obj(request.get("body")).get("items")),
                             ("responses.body", obj(responses.get("body")).get("items"))):
            names = item_names(items)
            for name in sorted({name for name in names if names.count(name) > 1}):
                errors.append(f"{ident} {place}: item '{name}' is given twice")
            for item in dicts(items):
                if item.get("type") is not None and item["type"] not in TYPES:
                    errors.append(f"{ident} {place} '{item.get('name')}': type must be one of {', '.join(TYPES)}")
        for kind, items, example in (("request", obj(request.get("body")).get("items"), obj(request.get("example")).get("body")),
                                     ("response", obj(responses.get("body")).get("items"), obj(responses.get("example")).get("body"))):
            if isinstance(example, dict) and dicts(items):
                known = top_names(items)
                for name in sorted(set(example) - known):
                    errors.append(f"{ident}: the {kind} example has '{name}', which is not an item of the body")
                wanted = {str(item["name"]) for item in dicts(items) if not waiting(data, item) and (item.get("required") or item.get("always")) and "." not in str(item.get("name")) and "[" not in str(item.get("name"))}
                for name in sorted(wanted - set(example)):
                    errors.append(f"{ident}: the {kind} example lacks '{name}', which is always there")
        codes = [str(entry.get("code")) for entry in errors_of(data, api)]
        for code in sorted({code for code in codes if codes.count(code) > 1}):
            errors.append(f"{ident}: error code {code} is given twice")
        steps = flow_of(api)
        ids = [str(step.get("id")) for step in steps]
        for number, step in enumerate(steps, 1):
            if not (step.get("id") and step.get("title")):
                errors.append(f"{ident} flow[{number}]: 'id' and 'title' are required")
            if step.get("kind") is not None and step["kind"] not in KINDS:
                errors.append(f"{ident} step {step.get('id')}: kind must be one of {', '.join(KINDS)}")
            if step.get("kind") == "end" and number != len(steps):
                errors.append(f"{ident} step {step.get('id')}: the end is the last step; an earlier way out is an exit of its step")
            if step.get("external") and str(step["external"]) not in data["externals"]:
                errors.append(f"{ident} step {step.get('id')}: external '{step['external']}' is not in externals.json")
            for way in dicts(step.get("exits")):
                if not way.get("when"):
                    errors.append(f"{ident} step {step.get('id')}: an exit needs 'when'")
                if way.get("error") and str(way["error"]) not in codes and str(way["error"]) not in shared:
                    errors.append(f"{ident} step {step.get('id')}: exit error {way['error']} is neither an error of the API nor one of the common rules")
                if way.get("log") and str(way["log"]) not in log_events(data, api):
                    errors.append(f"{ident} step {step.get('id')}: exit log '{way['log']}' is not among the logs of the API or the common events")
                if not (way.get("error") or outcome(way.get("status")) or way.get("text")):
                    errors.append(f"{ident} step {step.get('id')}: an exit ends with 'error', 'status' or 'text'")
                if outcome(way.get("status")) and way["status"] not in {entry.get("status") for entry in dicts(responses.get("success"))}:
                    errors.append(f"{ident} step {step.get('id')}: exit status {way['status']} is not among the success responses")
        if isinstance(max_seconds(api), (int, float)) and worst_total(api) > max_seconds(api):
            errors.append(f"{ident}: the external calls can take {worst_total(api):g} seconds at worst (attempts x (connect + read) + waits), "
                          f"and response_time.max_seconds says {max_seconds(api):g}. Change the limits or the maximum")
        for ref in sorted({ref for ref in ids if ids.count(ref) > 1}):
            errors.append(f"{ident}: step id {ref} is used twice")
        for step in steps:
            for entry in db_of(step):
                if entry.get("op") is not None and entry["op"] not in OPS:
                    errors.append(f"{ident} step {step.get('id')}: db op must be one of {', '.join(OPS)}")
        for name in ("logs",):
            for number, entry in enumerate(dicts(api.get(name)), 1):
                for ref in lines_of(entry.get("steps")) + lines_of(entry.get("step")):
                    if ref not in ids:
                        errors.append(f"{ident} {name}[{number}]: step '{ref}' is not in the flow")
        for entry in dicts(api.get("logs")):
            if entry.get("level") is not None and str(entry["level"]) not in LEVELS and not all(part.strip() in LEVELS for part in str(entry["level"]).split("/")):
                errors.append(f"{ident} log {entry.get('event')}: level must be one of {', '.join(LEVELS)}")
        for holder, place in [(api, "")] + list(inner_holders(api)):
            for ref in holder.get("requirements") or []:
                if data["has_requirements"] and ref not in data["requirements"]:
                    errors.append(f"{ident} {place}: requirement {ref} does not exist".replace("  ", " "))
            for ref in holder.get("decisions") or []:
                if data["has_register"] and ref not in data["register"]:
                    errors.append(f"{ident} {place}: decision {ref} is not in the register".replace("  ", " "))
        if api.get("confirmed_on") and str(api["confirmed_on"]) > today:
            errors.append(f"{ident}: confirmed_on {api['confirmed_on']} is in the future")
        if state == "confirmed":
            for gap in gaps(data, api):
                errors.append(f"{ident} is confirmed but lacks: {gap_text(english(), gap)}")
        if state == "candidate" and not isinstance(api.get("raised"), dict):
            warnings.append(f"{ident}: a candidate reads better with 'raised' (by, on, why)")
    for entry in dicts(project.get("skipped")):
        if not (entry.get("reason") and entry.get("by") and DATE.match(str(entry.get("on") or ""))):
            errors.append("project.json skipped: each entry needs 'reason', 'by' and 'on'")
    if status == "confirmed":
        open_ones = [str(api.get("id")) for api in data["apis"] if state_of(api) != "confirmed"]
        if open_ones:
            errors.append(f"project.json: the design cannot be confirmed while {', '.join(open_ones)} are candidates or drafts")
        if not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on") or ""))):
            errors.append("project.json: a confirmed design needs 'confirmed_by' and 'confirmed_on'")

    def secrets(value, where):
        if isinstance(value, dict):
            for name, inner in value.items():
                secrets(inner, f"{where}.{name}")
        elif isinstance(value, list):
            for inner in value:
                secrets(inner, where)
        elif isinstance(value, str) and SECRET_VALUE.search(value):
            errors.append(f"{where}: looks like a secret written out. Use a shortened or invented value")

    secrets(project, "project.json")
    secrets(data["common"], "common.json")
    secrets(list(data["externals"].values()), "externals.json")
    for api in data["apis"]:
        secrets({key: value for key, value in api.items() if not key.startswith("_")}, str(api.get("id")))
    errors.extend(too_long(data))
    return errors, warnings


# ---------------------------------------------------------------- HTML

FIT = 540     # px the columns of a table may ask for together: what a pane about 675 px wide shows


def table(headers: list[str], rows: list[str], mins: tuple = (), css: str = "") -> str:
    total = sum(width for width in mins if width)
    if total > FIT:     # wider than a narrow window: keep the proportions, so the table is read without scrolling sideways
        mins = tuple(max(56, int(width * FIT / total)) if width else width for width in mins)
    head = "".join((f'<th style="min-width:{mins[index]}px">' if index < len(mins) and mins[index] else "<th>") + f"{html.escape(text)}</th>" for index, text in enumerate(headers))
    return f'<div class="table-wrap"><table{f" class={css!r}" if css else ""}><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def asks_html(data: dict, holder: dict, labels: dict) -> str:
    return "".join(f'<span class="ask-line"><b>?</b> <code>{item["id"]}</code> {inline(item.get("question") or item.get("summary") or "")} '
                   f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, item.get("waiting_on") or [])))}</span></span>'
                   for item in waiting(data, holder))


def basis_html(data: dict, holder: dict, labels: dict) -> str:
    parts = [inline(holder["basis"])] if holder.get("basis") else []
    if holder.get("requirements"):
        parts.append("<br>".join(esc(ref(req)) for req in holder["requirements"]))
    settled = [key for key in holder.get("decisions") or [] if (data["register"].get(key) or {}).get("status") != "waiting"]
    if settled:
        parts.append("<br>".join(esc(ref(key)) for key in settled))
    return "<br>".join(parts)


def relative(here: Path, target: Path) -> str:
    import os
    return Path(os.path.relpath(target.resolve(), here.resolve())).as_posix()


def rich(data: dict, text, here: Path) -> str:
    """Text with `code`, and API-ORD-012 or S-06 linked. `here` is the folder of the page."""
    root = data["root"]
    pages = {str(api.get("id")) for api in data["apis"] if written(api)}
    out, last, text = [], 0, str(text if text is not None else "")
    for match in LINKED.finditer(text):
        ident = match.group(1)
        if text.count("`", 0, match.start()) % 2:
            continue
        if ident in pages:
            piece = f'<a class="go" href="{relative(here, root / "detail" / ident / (ident + ".html"))}">{esc(ref(ident))}</a>'
        elif ident in data["scenarios"] and data["op_root"] and str(data["scenarios"][ident].get("status")) in ("draft", "confirmed"):
            piece = f'<a class="go" href="{relative(here, data["op_root"] / "scenario" / ident / (ident + ".html"))}">{ident}</a>'
        else:
            continue
        out.append(inline(text[last:match.start()]) + piece)
        last = match.end()
    return "".join(out) + inline(text[last:])


def page(title: str, kind: str, lang: str, meta: str, body: str, labels: dict, script: str = "", hero: str = "") -> str:
    top = hero if hero else f'<dl class="meta">{meta}</dl>'
    return (f'<!doctype html>\n<html lang="{esc(lang)}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(title)}</title>\n'
            f'<style>{CSS}\n{EXTRA_CSS}</style>\n</head>\n<body>\n<main class="sheet api">\n'
            f'<p class="kind">{kind}</p>\n<h1>{esc(title)}</h1>\n{top}\n{body}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n{script}</body>\n</html>\n')


def state_pill(api: dict, labels: dict) -> str:
    state = state_of(api)
    css = {"confirmed": "stage-confirmed", "draft": "stage-draft", "candidate": ""}[state]
    return f'<span class="pill {css}">{html.escape(labels["state_" + state])}</span>'


def endpoint_html(data: dict, api: dict) -> str:
    if not is_http(data, api):
        return (f'<span class="method">{esc(transport(data, api))}</span><span class="pathtxt">{esc(api.get("call"))}</span>'
                if api.get("call") else "")
    if not api.get("method"):
        return ""
    return f'<span class="method m-{esc(api["method"])}">{esc(api["method"])}</span><span class="pathtxt">{esc(full_path(data, api))}</span>'


def items_table(pairs: list[tuple[str, str]]) -> str:
    rows = "".join(f"<tr><th>{html.escape(label)}</th><td>{value}</td></tr>" for label, value in pairs if value)
    return f'<table class="items">{rows}</table>' if rows else ""


def example_text(value) -> str:
    if value is None or value == "":
        return ""
    return json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list, bool)) or not isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def caller_text(data: dict, entry: dict) -> str:
    screen = data["screens"].get(str(entry.get("screen"))) or {}
    action = next((item for item in dicts(screen.get("actions")) if str(item.get("key")) == str(entry.get("action"))), {})
    name = ref(entry.get("screen")) if entry.get("screen") else ""
    twice = sum(1 for item in dicts(screen.get("actions")) if item.get("label") == action.get("label")) > 1      # two buttons with one label: the key tells them apart
    what = " ".join(part for part in (f"'{action.get('label') or entry.get('action')}'" + (f" ({entry.get('action')})" if twice else "") if entry.get("action") else "", str(entry.get("note") or "")) if part)
    return f"{name}: {what}" if name and what else name or what


def reason(status) -> str:
    from http import HTTPStatus
    try:
        return HTTPStatus(int(status)).phrase
    except (ValueError, TypeError):
        return ""


def header_lines(entries: list[dict]) -> list[str]:
    return [f"{entry.get('name')}: {entry.get('example')}" for entry in entries if entry.get("example") not in (None, "")]


def request_example(data: dict, api: dict) -> str:
    request = obj(api.get("request"))
    example = obj(request.get("example"))
    if not is_http(data, api):     # no request line and no headers: the call by its name, and what is passed
        body = [json.dumps(example["body"], ensure_ascii=False, indent=2)] if isinstance(example.get("body"), (dict, list)) else []
        return "\n".join([str(api.get("call") or "")] + body) if example else ""
    if not example and not api.get("method"):
        return ""
    path = str(example.get("path") or full_path(data, api))
    lines = [f"{api.get('method')} {path} HTTP/1.1"] + header_lines(request_headers(data, api))
    if isinstance(example.get("body"), (dict, list)):
        lines += [f"Content-Type: {mimes(data)[0]}", "", json.dumps(example["body"], ensure_ascii=False, indent=2)]
    return "\n".join(lines) if example else ""


def response_example(data: dict, example: dict, mime: str, plain: bool = False) -> str:
    if not example:
        return ""
    if plain:     # not HTTP: the outcome by its name, and what comes back
        return "\n".join([str(example.get("status") if example.get("status") is not None else "")]
                         + ([json.dumps(example["body"], ensure_ascii=False, indent=2)] if isinstance(example.get("body"), (dict, list)) else []))
    lines = [f"HTTP/1.1 {example.get('status')} {reason(example.get('status'))}".rstrip()]
    if isinstance(example.get("body"), (dict, list)):
        lines.append(f"Content-Type: {mime}")
    lines += header_lines(dicts(obj(data["common"].get("headers")).get("response")))
    for name, value in obj(example.get("headers")).items():
        lines.append(f"{name}: {value}")
    if isinstance(example.get("body"), (dict, list)):
        lines += ["", json.dumps(example["body"], ensure_ascii=False, indent=2)]
    return "\n".join(lines)


def mimes(data: dict) -> tuple[str, str, str]:
    base = obj(data["common"].get("base"))
    return str(base.get("request_type") or "application/json"), str(base.get("response_type") or "application/json"), str(base.get("error_type") or "application/problem+json")


def units(text: str) -> int:
    return sum(2 if ord(char) > 0x2E7F else 1 for char in text)


def clip(text: str, room: int) -> str:
    if units(text) <= room:
        return text
    out, used = [], 0
    for char in text:
        used += 2 if ord(char) > 0x2E7F else 1
        if used > room - 1:
            break
        out.append(char)
    return "".join(out).rstrip() + "…"


def exit_result(data: dict, api: dict, way: dict) -> tuple[str, str]:
    """The text of where an exit ends, and its class: ok, err or text."""
    if way.get("error"):
        return f"{error_of(data, api, way['error']).get('status') or ''} {way['error']}".strip(), "err"
    if outcome(way.get("status")):
        return f"{way['status']} {way.get('text') or ''}".strip(), "ok"
    return str(way.get("text") or ""), "text"


def two_lines(text: str, limit: int) -> list[str]:
    """A title on at most two lines of the box: broken at a space, or anywhere when the text has none (Korean, Japanese)."""
    wide = sum(2 if ord(char) > 0x2E7F else 1 for char in text)
    if wide <= limit:
        return [text]
    cut, used = len(text), 0
    for index, char in enumerate(text):
        used += 2 if ord(char) > 0x2E7F else 1
        if used > limit:
            cut = index
            break
    space = text.rfind(" ", 0, cut + 1)
    cut = space if space > cut // 2 else cut
    return [text[:cut].strip(), clip(text[cut:].strip(), limit if all(ord(char) <= 0x2E7F for char in text[cut:]) else limit // 2)]


def flow_svg(data: dict, api: dict, labels: dict) -> str:
    steps = flow_of(api)
    if not steps:
        return ""
    left, width, unit, gap, out_x, out_w = 16, 232, 46, 30, 284, 300      # narrow enough for a 675 px window: the condition stands above its result
    pitch = 54
    y, parts = 66, []
    middle = left + width / 2
    parts.append(f'<rect class="k-start" x="{middle - 80}" y="12" width="160" height="34" rx="17"/><text x="{middle}" y="34" text-anchor="middle">{esc(labels["flow_start"])}</text>')
    parts.append(f'<line class="ln" x1="{middle}" y1="46" x2="{middle}" y2="{y - (8 if steps[0].get("kind") == "ask" else 2)}" marker-end="url(#fa)"/>')
    for index, step in enumerate(steps):
        kind = str(step.get("kind") or "step")
        ways = dicts(step.get("exits"))
        height = max(unit, len(ways) * pitch + 2)
        centre = y + height / 2
        if kind == "ask":
            parts.append(f'<polygon class="k-ask" points="{middle},{y - 6} {left + width + 12},{centre} {middle},{y + height + 6} {left - 12},{centre}"/>')
        else:
            parts.append(f'<rect class="k-{kind}" x="{left}" y="{y}" width="{width}" height="{height}" rx="{23 if kind == "end" else 6}"/>')
        ident = str(step.get("id"))
        badge = max(22, 10 + 8 * len(ident))
        parts.append(f'<rect class="num" x="{left + 16}" y="{centre - 11}" width="{badge}" height="22" rx="11"/><text class="numt" x="{left + 16 + badge / 2}" y="{centre + 4}" text-anchor="middle">{esc(ident)}</text>')
        rows = two_lines(str(step.get("title") or ""), 24)
        parts += [f'<text x="{middle + 14}" y="{centre + 4 + (row - (len(rows) - 1) / 2) * 17}" text-anchor="middle">{esc(text)}</text>' for row, text in enumerate(rows)]
        for number, way in enumerate(ways):
            line_y = y + height / 2 + (number - (len(ways) - 1) / 2) * pitch + 8
            start = left + width + 12 - abs(line_y - centre) * (width / 2 + 12) / (height / 2 + 6) if kind == "ask" else left + width
            text, css = exit_result(data, api, way)
            parts.append(f'<line class="ln" x1="{start}" y1="{line_y}" x2="{out_x - 2}" y2="{line_y}" marker-end="url(#fa)"/>')
            parts.append(f'<text class="cond" x="{out_x + 4}" y="{line_y - 22}">{esc(clip(str(way.get("when") or ""), 46))}</text>')
            parts.append(f'<rect class="x-{css}" x="{out_x}" y="{line_y - 16}" width="{out_w}" height="32" rx="16"/><text x="{out_x + out_w / 2}" y="{line_y + 4}" text-anchor="middle">{esc(clip(text, 42))}</text>')
        if index < len(steps) - 1:
            following = y + height + gap
            parts.append(f'<line class="ln" x1="{middle}" y1="{y + height + (6 if kind == "ask" else 0)}" x2="{middle}" y2="{following - (8 if steps[index + 1].get("kind") == "ask" else 2)}" marker-end="url(#fa)"/>')
            if step.get("next"):
                parts.append(f'<text class="cond" x="{middle + 10}" y="{y + height + 22}">{esc(clip(str(step["next"]), 20))}</text>')
            y = following
        else:
            y += height
    total_w, total_h = out_x + out_w + 16, y + 18
    return (f'<div class="table-wrap"><svg class="flow" xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}" role="img" aria-label="{esc(labels["flow"])}">'
            '<defs><marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#1f2933"/></marker></defs>'
            + "".join(parts) + "</svg></div>")


def mermaid(data: dict, api: dict, labels: dict) -> list[str]:
    clean = lambda text: re.sub(r'["\n\r]', " ", str(text)).replace("`", "").strip()
    node = lambda ident: "s" + re.sub(r"[^A-Za-z0-9]", "_", str(ident))
    steps = flow_of(api)
    lines = ["```mermaid", "flowchart TD", f'    start(["{clean(labels["flow_start"])}"]) --> {node(steps[0].get("id"))}']
    for index, step in enumerate(steps):
        kind, name, text = str(step.get("kind") or "step"), node(step.get("id")), f"{step.get('id')}. {clean(step.get('title'))}"
        shape = {"ask": f'{{"{text}"}}', "external": f'[["{text}"]]', "end": f'(["{text}"])'}.get(kind, f'["{text}"]')
        lines.append(f"    {name}{shape}")
        for number, way in enumerate(dicts(step.get("exits")), 1):
            result, _ = exit_result(data, api, way)
            lines.append(f'    {name} -->|"{clean(way.get("when"))}"| {name}x{number}(["{clean(result)}"])')
        if index < len(steps) - 1:
            arrow = f'-->|"{clean(step["next"])}"|' if step.get("next") else "-->"
            lines.append(f"    {name} {arrow} {node(steps[index + 1].get('id'))}")
    return lines + ["```"]


def param_rows(items, labels: dict, text, required_key: str = "required", asks=None) -> list[str]:
    return [f'<tr><td><code>{esc(item.get("name"))}</code></td><td>{html.escape(labels["type_" + item["type"]]) if item.get("type") in TYPES else ""}</td>'
            f'<td class="center">{"●" if item.get(required_key) or item.get("required") else ""}</td><td>{text(item.get("rule") or item.get("note") or "")}'
            + (f'<span class="sub">{(esc(set_name(item["_set"])) + ": ") if item.get("_set") else ""}{" · ".join(f"<code>{esc(value)}</code>" for value in item["enum"])}</span>' if item.get("enum") else "")
            + (asks(item) if asks else "") + f'</td><td>{f"<code>{esc(example_text(item.get(chr(101) + chr(120) + chr(97) + chr(109) + chr(112) + chr(108) + chr(101))))}</code>" if item.get("example") not in (None, "") else ""}</td></tr>' for item in dicts(items)]


def time_text(api: dict, labels: dict) -> str:
    value = api.get("response_time")
    if not isinstance(value, dict):
        return str(value or "")
    parts = [str(value.get("usual") or "")]
    if isinstance(value.get("max_seconds"), (int, float)):
        parts.append(str(labels["max_time"]).format(f"{value['max_seconds']:g}"))
        if worst_total(api):
            parts.append(str(labels["worst_case"]).format(f"{worst_total(api):g}"))
    return " ".join(part for part in parts if part)


def limits_text(step: dict, labels: dict) -> str:
    limits = limits_of(step)
    if worst_seconds(step) is None:
        return ""
    waits = ", ".join(f"{value:g}" for value in limits.get("waits") or [])
    return (str(labels["limits_text"]).format(f"{limits['connect']:g}", f"{limits['read']:g}", limits["attempts"])
            + (" " + str(labels["limits_waits"]).format(waits) if waits else "") + " " + str(labels["limits_worst"]).format(f"{worst_seconds(step):g}"))


def exit_log_text(way: dict, labels: dict) -> str:
    if "log" not in way:
        return ""
    return f"{labels['log_word']} `{way['log']}`" if way.get("log") else str(labels["log_none"])


def rows_of(entry: dict, labels: dict) -> list[tuple[str, str]]:
    rows = obj(entry.get("rows"))
    found = [(str(labels["rows_" + name]), str(rows[name])) for name in ("always_one", "zero", "one", "many") if rows.get(name)]
    return found or ([("", str(entry["expect"]))] if entry.get("expect") else [])


def rows_html(entry: dict, labels: dict, text) -> str:
    found = rows_of(entry, labels)
    if not found:
        return ""
    return '<ul class="rows3">' + "".join(f"<li><b>{html.escape(label)}</b><span>{text(value)}</span></li>" for label, value in found) + "</ul>"


def detail_value(text, value) -> str:
    entries = lines_of(value)
    return text(entries[0]) if len(entries) == 1 else '<ul class="bare">' + "".join(f"<li>{text(entry)}</li>" for entry in entries) + "</ul>"


def render_api(data: dict, api: dict, labels: dict) -> str:
    ident = api["id"]
    here = data["root"] / "detail" / ident
    text = lambda value: rich(data, value, here)
    count = [0]
    request_type, response_type, error_type = mimes(data)

    toc: list[tuple[int, str]] = []

    def sec(title):
        count[0] += 1
        toc.append((count[0], title))
        return f'<h2 class="sec-h" id="sec-{count[0]}"><span class="num">{count[0]}</span>{html.escape(title)}</h2>'

    sub = lambda title: f'<p class="list-h">{html.escape(title)}</p>'
    body = ""
    todo = gaps(data, api) if state_of(api) == "draft" else []
    if todo:
        asks = "".join(f'<span class="ask-line"><b>?</b> <code>{item["id"]}</code> {inline(item.get("question") or item.get("summary") or "")} '
                       f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, item.get("waiting_on") or [])))}</span></span>' for item in waits_of(data, api))
        body += (f'<div class="proposed asking"><h2>{html.escape(labels["todo"])} <span class="pill stage-draft">{len(todo)}</span></h2><p class="note">{html.escape(labels["todo_note"])}</p>'
                 + '<ul class="bare">' + "".join(f"<li>{inline(gap_text(labels, entry))}</li>" for entry in todo) + "</ul>" + asks + "</div>")

    # 1 basics
    auth = obj(api.get("auth"))
    who = (html.escape(labels["auth_none"]) if auth.get("required") is False else
           (html.escape(labels["auth_needed"]) if auth.get("required") else "") + (f' <span class="sub-inline">{text(auth.get("who"))}</span>' if auth.get("who") else ""))
    roles = " ".join(f"<code>{esc(role)}</code>" for role in lines_of(auth.get("roles"))) + (f'<div>{text(auth.get("scope"))}</div>' if auth.get("scope") else "")
    called = "<br>".join(esc(caller_text(data, entry)) for entry in callers(api)) or text(api.get("called_by") or "")
    has_body = bool(dicts(obj(obj(api.get("request")).get("body")).get("items")))
    line = lambda label, value: f'<div class="kv"><span>{html.escape(label)}</span><span>{value}</span></div>'
    formats = (line(labels["request"], f"<code>{esc(request_type)}</code>") if has_body else "") + line(labels["success"], f"<code>{esc(response_type)}</code>") + line(labels["error"], f"<code>{esc(error_type)}</code>")
    timing = api.get("response_time")
    if isinstance(timing, dict):
        times = ((line(labels["time_usual"], text(timing.get("usual"))) if timing.get("usual") else "")
                 + (line(labels["time_max"], html.escape(str(labels["seconds"]).format(f"{timing['max_seconds']:g}"))) if isinstance(timing.get("max_seconds"), (int, float)) else "")
                 + (line(labels["time_worst"], html.escape(str(labels["seconds"]).format(f"{worst_total(api):g}"))) if worst_total(api) else ""))
    else:
        times = text(timing or "")
    log = [entry for entry in dicts(api.get("history")) if entry.get("date")]
    person = lambda entry: f'{inline(entry.get("by") or "")} <span class="sub-inline">{esc(entry.get("date"))}</span>'
    if log:
        rows = [f'<tr><td class="nowrap">{esc(entry.get("date"))}</td><td class="nowrap">{html.escape(labels["kind_" + entry["kind"]]) if entry.get("kind") in ("new", "change") else ""}</td>'
                f'<td><ul class="bare">{"".join(f"<li>{text(change)}</li>" for change in changes_of(entry))}</ul></td><td class="nowrap">{inline(entry.get("by", ""))}</td></tr>' for entry in reversed(log)]
        body += (f'<details class="history"><summary>{html.escape(labels["history"])}<span class="count">{len(log)}</span></summary>'
                 + table([labels["date"], labels["change_kind"], labels["change_text"], labels["by"]], rows, (100, 70, 560, 90)) + "</details>")
    body += sec(labels["basics"]) + '<div class="table-wrap basics">' + items_table([
        (labels["status"], state_pill(api, labels)),
        (labels["confirmed_by"], f'{inline(api.get("confirmed_by") or "")} <span class="sub-inline">{esc(api.get("confirmed_on") or "")}</span>' if state_of(api) == "confirmed" else ""),
        (labels["written_by"], person(log[0]) if log else ""), (labels["changed_by"], person(log[-1]) if len(log) > 1 else ""),
        (labels["group"], esc(api.get("group") or "")), (labels["called_from"], called),
        (labels["auth"], who + asks_html(data, auth, labels)), (labels["permission"], roles),
        (labels["formats"], formats), (labels["repeat"], text(api.get("repeat") or "")), (labels["response_time"], times),
        (labels["basis"], basis_html(data, {key: value for key, value in api.items() if key != "decisions"}, labels))]) + "</div>"

    # 2 request
    if isinstance(api.get("request"), dict):
        request = api["request"]
        body += sec(labels["request"])
        rows = [f'<tr><td><code>{esc(entry.get("name"))}</code>' + (f'<span class="common-tag">{html.escape(labels["common"])}</span>' if entry.get("_common") else "")
                + f'</td><td class="center">{"●" if entry.get("required") else ""}</td><td>{text(entry.get("value") or "")}</td><td>{text(entry.get("note") or "")}</td></tr>' for entry in request_headers(data, api)]
        body += sub(labels["headers"]) + (table([labels["header"], labels["required"], labels["value"], labels["note"]], rows, (200, 50, 260, 360)) if rows else f'<p class="note">{html.escape(labels["none"])}</p>')
        for place in ("path", "query"):
            rows = param_rows(request.get(place), labels, text, asks=lambda item: asks_html(data, item, labels))
            body += sub(labels["params_" + place]) + (table([labels["name"], labels["type"], labels["required"], labels["rule"], labels["example"]], rows, (170, 90, 50, 380, 190)) if rows else f'<p class="note">{html.escape(labels["none"])}</p>')
        payload = request.get("body")
        rows = param_rows(obj(payload).get("items"), labels, text, asks=lambda item: asks_html(data, item, labels))
        body += sub(labels["body"]) + (table([labels["name"], labels["type"], labels["required"], labels["rule"], labels["example"]], rows, (170, 90, 50, 380, 190)) if rows
                                       else f'<p class="note">{html.escape(labels["none"])}' + (f': {text(payload["none"])}' if none_given(payload) else "") + "</p>")
        body += asks_html(data, request, labels)
        example = request_example(data, api)
        if example:
            body += sub(labels["request_example"]) + f'<pre class="http">{esc(example)}</pre>'

    # 3 response
    responses = obj(api.get("responses"))
    if responses:
        body += sec(labels["response"])
        rows = [f'<tr><td class="nowrap"><code>{esc(entry.get("status"))} {esc(reason(entry.get("status")))}</code></td><td>{text(entry.get("when"))}</td></tr>' for entry in dicts(responses.get("success"))]
        if rows:
            body += sub(labels["success"]) + table([labels["status_code"], labels["when"]], rows, (200, 620))
        out = responses.get("body")
        rows = [f'<tr><td><code>{esc(item.get("name"))}</code></td><td>{html.escape(labels["type_" + item["type"]]) if item.get("type") in TYPES else ""}</td><td class="center">{"●" if item.get("always") else ""}</td>'
                f'<td>{text(item.get("note") or "")}' + (f'<span class="sub">{(esc(set_name(item["_set"])) + ": ") if item.get("_set") else ""}{" · ".join(f"<code>{esc(value)}</code>" for value in item["enum"])}</span>' if item.get("enum") else "") + asks_html(data, item, labels)
                + f'</td><td>{detail_value(text, item.get("from")) if item.get("from") else ""}</td><td>{"<code>" + esc(example_text(item.get("example"))) + "</code>" if item.get("example") not in (None, "") else ""}</td></tr>' for item in dicts(obj(out).get("items"))]
        if rows:
            body += table([labels["name"], labels["type"], labels["always"], labels["meaning"], labels["value_from"], labels["example"]], rows, (150, 80, 60, 260, 300, 170))
        elif none_given(out):
            body += f'<p class="note">{html.escape(labels["no_body"])}: {text(out["none"])}</p>'
        body += asks_html(data, responses, labels)
        example = response_example(data, obj(responses.get("example")), response_type, not is_http(data, api))
        if example:
            body += sub(labels["response_example"]) + f'<pre class="http">{esc(example)}</pre>'
        errors = errors_of(data, api)
        if errors:
            where: dict[str, list[str]] = {}
            for step in flow_of(api):
                for way in dicts(step.get("exits")):
                    if way.get("error") and str(step.get("id")) not in where.setdefault(str(way["error"]), []):
                        where[str(way["error"])].append(str(step.get("id")))
            rows = [f'<tr><td class="nowrap"><code>{esc(entry.get("status"))}</code></td><td><code>{esc(entry.get("code"))}</code>' + (f'<span class="common-tag">{html.escape(labels["common"])}</span>' if entry.get("_common") else "")
                    + f'</td><td>{text(entry.get("title") or "")}</td><td>{text(entry.get("when") or "")}</td><td>{text(entry.get("message") or "")}{asks_html(data, entry, labels)}</td><td>{text(entry.get("retry") or "")}</td>'
                    f'<td class="center">{" ".join(f"<a class=go href=#step-{esc(ref)}>{esc(ref)}</a>" for ref in where.get(str(entry.get("code")), []))}</td></tr>' for entry in errors]
            body += (sub(labels["errors"]) + f'<p class="note">{html.escape(labels["errors_note"])}</p>'
                     + table([labels["status_code"], labels["code"], labels["error_title"], labels["when"], labels["message"], labels["retry_ok"], labels["step"]], rows, (70, 200, 190, 230, 230, 120, 50)))
            example = response_example(data, obj(responses.get("error_example")), error_type, not is_http(data, api))
            if example:
                body += sub(labels["error_example"]) + f'<pre class="http">{esc(example)}</pre>'

    # 4 processing
    steps = flow_of(api)
    if steps:
        legend = "".join(f'<span><i style="background:{fill};border-color:{line}"></i>{html.escape(labels[name])}</span>' for name, fill, line in (
            ("legend_step", "#fff", "#7b8794"), ("legend_ask", "#fdf7e7", "#c9a23f"), ("legend_external", "#eef4fb", "#5b8dc9"), ("legend_ok", "#eef7f5", "#6fa79c"), ("legend_err", "#fdeeee", "#dd9999")))
        body += (sec(labels["processing"]) + sub(labels["flow"]) + f'<p class="note">{html.escape(labels["flow_note"])}</p><p class="legend">{legend}</p>' + flow_svg(data, api, labels)
                 + sub(labels["step_details"]))
        for step in steps:
            pills = (f'<span class="pill">{html.escape(labels["tx"])} {esc(step["tx"])}</span>' if step.get("tx") else "")
            external = data["externals"].get(str(step.get("external")))
            if external:
                pills += f' <span class="pill">{html.escape(labels["external"])}: {esc(external.get("name"))}</span>'
            pairs = [(labels["d_" + name], detail_value(text, step.get(name))) for name in DETAILS if step.get(name)]
            access = ""
            ways = dicts(step.get("exits"))
            ends = items_table([(labels["ends_here"], '<ul class="bare">' + "".join(
                f'<li>{text(way.get("when"))} <span class="arrow">⇒</span> <b>{esc(exit_result(data, api, way)[0])}</b>'
                + (f' <span class="sub-inline">{text(exit_log_text(way, labels))}</span>' if exit_log_text(way, labels) else "") + "</li>" for way in ways) + "</ul>")]) if ways else ""
            if step.get("kind") == "external":
                call = obj(step.get("call"))
                if call.get("name") and not call.get("method"):
                    call = dict(call, method=str(call.get("via") or ""), path=call["name"])
                if call.get("path"):
                    sent = [(labels["call_header"], entry) for entry in dicts(call.get("headers"))] + [(labels["call_body"], entry) for entry in dicts(call.get("body"))]
                    rows = [f'<tr><td class="nowrap">{html.escape(place)}</td><td><code>{esc(entry.get("name"))}</code></td><td>{text(entry.get("value") or "")}</td></tr>' for place, entry in sent]
                    access += (f'<p class="list-h">{html.escape(labels["call_request"])}</p><p class="step-line"><span class="method m-{esc(call.get("method"))}">{esc(call.get("method"))}</span>'
                               f'<span class="pathtxt">{esc(call.get("path"))}</span> <span class="sub-inline">{text(call.get("note") or "")}</span></p>'
                               + (table([labels["call_place"], labels["name"], labels["value"]], rows, (90, 220, 560)) if rows else ""))
                access += items_table([(labels["d_timeout"], text(limits_text(step, labels))), (labels["call_success"], detail_value(text, step.get("success")) if step.get("success") else "")])
                rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td>{text(entry.get("use") or "")}</td></tr>' for entry in dicts(step.get("reads"))]
                if rows:
                    access += f'<p class="list-h">{html.escape(labels["call_reads"])}</p>' + table([labels["name"], labels["call_use"]], rows, (240, 620))
                rows = [f'<tr><td>{text(entry.get("when")) if entry.get("when") else "<b>" + html.escape(labels["outcome_else"]) + "</b>"}</td><td class="center">{text(entry.get("retry") or "")}</td><td>{detail_value(text, entry.get("then"))}</td></tr>' for entry in dicts(step.get("outcomes"))]
                if rows:
                    access += f'<p class="list-h">{html.escape(labels["call_outcomes"])}</p>' + table([labels["outcome_when"], labels["outcome_retry"], labels["outcome_then"]], rows, (300, 110, 460))
            if db_of(step):
                rows = []
                for entry in db_of(step):
                    if entry.get("op") == "select":
                        what = " ".join(f"<code>{esc(column)}</code>" for column in lines_of(entry.get("columns")))
                    else:
                        what = "<br>".join(f'<code>{esc(pair.get("column"))}</code> = {text(pair.get("value"))}' for pair in dicts(entry.get("set")))
                    extra = "".join(f'<span class="sub">{html.escape(labels[name])}: {text(entry[key])}</span>' for key, name in (("order", "db_order"), ("limit", "db_limit"), ("lock", "db_lock"), ("note", "note")) if entry.get(key))
                    rows.append(f'<tr><td class="nowrap"><b>{html.escape(labels["op_" + entry["op"]]) if entry.get("op") in OPS else ""}</b><br><code>{esc(entry.get("table"))}</code></td>'
                                f'<td>{detail_value(text, entry.get("where")) if entry.get("where") else ""}{extra}</td><td>{what}</td><td>{rows_html(entry, labels, text)}{asks_html(data, entry, labels)}</td></tr>')
                access += f'<p class="list-h">{html.escape(labels["db_access"])}</p>' + table([labels["db_what"], labels["db_where"], labels["db_cols"], labels["db_expect"]], rows, (150, 280, 260, 230))
            body += (f'<section class="step k-{esc(step.get("kind") or "step")}" id="step-{esc(step.get("id"))}"><h3><span class="n">{esc(step.get("id"))}</span>{inline(step.get("title"))} {pills}</h3>'
                     + items_table(pairs) + access + ends + asks_html(data, step, labels) + "</section>")

    # 5 data
    if data_rows(api) or none_given(api.get("data")):
        body += sec(labels["data"])
        if not data_rows(api):
            body += f'<p class="note">{html.escape(labels["none"])}: {text(api["data"]["none"])}</p>'
        else:
            rows = [f'<tr><td><code>{esc(entry["table"])}</code></td><td class="center">{html.escape(labels["op_" + entry["op"]]) if entry["op"] in OPS else ""}</td>'
                    f'<td>{" ".join(f"<code>{esc(column)}</code>" for column in entry["columns"])}</td>'
                    f'<td class="center">{" ".join(f"<a class=go href=#step-{esc(ref)}>{esc(ref)}</a>" for ref in entry["steps"])}</td></tr>' for entry in data_rows(api)]
            body += f'<p class="note">{html.escape(labels["data_note"])}</p>' + table([labels["table"], labels["db_what"], labels["columns"], labels["step"]], rows, (190, 90, 480, 90))
            if api.get("data_note"):
                body += '<ul class="bare">' + "".join(f"<li>{text(entry)}</li>" for entry in lines_of(api["data_note"])) + "</ul>"
            ruled, answers = touched_rules(data, api), rule_answers(api)
            if ruled:
                rows = []
                for table_name, column, rule in ruled:
                    entry = answers.get((table_name, column)) or {}
                    how = text(entry["how"]) if entry.get("how") else (f'{html.escape(labels["na"])}: {text(entry["na"])}' if entry.get("na") else f'<span class="pill sec">{html.escape(labels["undecided"])}</span>')
                    rows.append(f'<tr><td><code>{esc(table_name)}.{esc(column)}</code></td><td>{text(rule)}</td><td>{how}</td></tr>')
                body += f'<p class="list-h">{html.escape(labels["db_rules"])}</p><p class="note">{html.escape(labels["db_rules_note"])}</p>' + table([labels["columns"], labels["db_rule_text"], labels["db_rule_how"]], rows, (220, 320, 340))

    # 6 logs
    if dicts(api.get("logs")) or none_given(api.get("logs")):
        body += sec(labels["logs"])
        used = sorted({str(way["log"]) for step in steps for way in dicts(step.get("exits")) if way.get("log")} - {str(entry.get("event")) for entry in dicts(api.get("logs"))})
        if used:
            body += f'<p class="note">{html.escape(labels["common_logs_used"])} ' + " ".join(f"<code>{esc(event)}</code>" for event in used) + "</p>"
        if none_given(api.get("logs")):
            body += f'<p class="note">{html.escape(labels["own_logs_none"])}: {text(api["logs"]["none"])}</p>'
        else:
            fields = lambda entry: ('<ul class="bare">' + "".join(f'<li><code>{esc(field.get("name"))}</code> {text(field.get("from") or field.get("note") or "")}'
                                    + (" " + " · ".join(f"<code>{esc(value)}</code>" for value in field["values"]) if field.get("values") else "") + "</li>" for field in dicts(entry.get("fields"))) + "</ul>")
            rows = [f'<tr><td><code>{esc(entry.get("event"))}</code></td><td class="center">{" ".join(f"<a class=go href=#step-{esc(ref)}>{esc(ref)}</a>" for ref in lines_of(entry.get("step")))}</td>'
                    f'<td class="center nowrap">{esc(entry.get("level"))}</td><td>{text(entry.get("when") or "")}</td><td>{fields(entry)}</td></tr>' for entry in dicts(api.get("logs"))]
            body += (f'<p class="note">{html.escape(labels["logs_note"])}</p>'
                     + table([labels["event"], labels["step"], labels["level"], labels["when"], labels["fields"]], rows, (190, 50, 90, 280, 330)))
            for example in api.get("log_examples") or []:
                body += f'<pre class="http">{esc(json.dumps(example, ensure_ascii=False) if isinstance(example, dict) else example)}</pre>'
            rows = [f'<tr><td>{text(entry.get("want"))}</td><td>{text(entry.get("condition"))}</td></tr>' for entry in dicts(api.get("searches"))]
            if rows:
                body += sub(labels["searches"]) + table([labels["want"], labels["condition"]], rows, (320, 560))

    # 7 notes
    if lines_of(api.get("notes")):
        body += sec(labels["notes"]) + '<ul class="bare">' + "".join(f"<li>{text(entry)}</li>" for entry in lines_of(api["notes"])) + "</ul>"

    hero = (f'<div class="hero"><div class="endpoint">{endpoint_html(data, api)}</div>'
            + (f'<p class="lead">{text(api.get("does"))}</p>' if api.get("does") else "") + "</div>"
            + '<nav class="toc">' + "".join(f'<a href="#sec-{number}"><b>{number}</b>{html.escape(title)}</a>' for number, title in toc) + "</nav>")
    kind = f'{html.escape(labels["document_one"]) if labels.get("document_one") else ""}<a class="backbtn" href="../../api.html">← {html.escape(labels["back"])}</a>'
    return page(f'{ident} {api.get("title")}', kind, data["project"]["lang"], "", body, labels, hero=hero)


def render(data: dict, labels: dict) -> str:
    project, common, here = data["project"], data["common"], data["root"]
    status, waits = project.get("status", "draft"), all_waiting(data)
    text = lambda value: rich(data, value, here)
    sub = lambda title: f'<h2 class="sec-h">{html.escape(title)}</h2>'
    link = lambda api: (f'<a class="go" href="detail/{esc(api["id"])}/{esc(api["id"])}.html">{esc(api["id"])}</a>' if written(api) else f'<span class="code">{esc(api["id"])}</span>')
    counts = {state: sum(1 for api in data["apis"] if state_of(api) == state) for state in STATES}
    listing = (f'<p class="note">{html.escape(labels["list_note"])}</p><p class="note">'
               + " · ".join(f'{html.escape(labels["state_" + state])} <b>{counts[state]}</b>' for state in STATES) + "</p>")
    groups: dict[str, list[dict]] = {}
    for api in data["apis"]:
        groups.setdefault(str(api.get("group") or labels["ungrouped"]), []).append(api)
    for group, found in groups.items():
        rows = []
        for api in found:
            state, note = state_of(api), ""
            if state == "draft":
                todo = len(gaps(data, api))
                note = f'<span class="sub">{html.escape(labels["todo"])} <b>{todo}</b></span>' if todo else ""
            elif state == "candidate" and isinstance(api.get("raised"), dict):
                raised = api["raised"]
                note = f'<span class="sub">{text(raised.get("why") or "")} <span class="sub-inline">{inline(raised.get("by") or "")} {esc(raised.get("on") or "")}</span></span>'
            elif state == "confirmed":
                note = f'<span class="sub">{inline(api.get("confirmed_by") or "")} · {esc(api.get("confirmed_on") or "")}</span>'
            auth = obj(api.get("auth"))
            who = html.escape(labels["auth_none"]) if auth.get("required") is False else " ".join(f"<code>{esc(role)}</code>" for role in lines_of(auth.get("roles")))
            rows.append(f'<tr><td class="nowrap">{link(api)}</td><td><b>{inline(api.get("title"))}</b><span class="below ep">{endpoint_html(data, api)}</span><span class="sub">{text(api.get("does") or "")}</span></td>'
                        f'<td>{"<br>".join(esc(caller_text(data, entry)) for entry in callers(api)) or text(api.get("called_by") or "")}'
                        + (f'<span class="sub">{html.escape(labels["permission"])}: {who}</span>' if who else "") + f'</td><td>{state_pill(api, labels)}{note}</td></tr>')
        listing += (f'<h2 class="sec-h">{html.escape(group)} <span class="cc">{len(found)}</span></h2>'
                    + table([labels["id"], labels["api"], labels["called_from"], labels["status"]], rows, (100, 300, 200, 190)))
    sections = [("list", labels["apis"], listing)]

    if common:
        base, body = obj(common.get("base")), ""
        request_type, response_type, error_type = mimes(data)
        body += sub(labels["base"]) + items_table([(labels["base_path"], f'<span class="pathtxt">{esc(base.get("path") or "")}</span>'),
                                                   (labels["request_type"], f"<code>{esc(request_type)}</code>"), (labels["response_type"], f"<code>{esc(response_type)}</code>"),
                                                   (labels["error_type"], f"<code>{esc(error_type)}</code>"), (labels["note"], text(base.get("note") or ""))])
        for entry in dicts(common.get("rules")):
            body += f'<section class="step"><h3>{inline(entry.get("title"))}</h3><ul class="bare">' + "".join(f"<li>{text(line)}</li>" for line in lines_of(entry.get("text"))) + f"</ul>{basis_html(data, entry, labels)}{asks_html(data, entry, labels)}</section>"
        scheme = obj(common.get("auth"))
        if scheme:
            body += sub(labels["auth"]) + items_table([(labels["auth_token"], text(scheme.get("token") or "")), (labels["auth_verify"], detail_value(text, scheme.get("verify")) if scheme.get("verify") else ""),
                                                       (labels["auth_unavailable"], detail_value(text, scheme.get("unavailable")) if scheme.get("unavailable") else ""),
                                                       (labels["note"], text(scheme.get("note") or "") + asks_html(data, scheme, labels))])
            rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td>{text(entry.get("means") or "")}</td></tr>' for entry in dicts(scheme.get("claims"))]
            if rows:
                body += table([labels["auth_claim"], labels["meaning"]], rows, (220, 640))
            rows = [f'<tr><td>{text(entry.get("when"))}</td><td><code>{esc(entry.get("code"))}</code></td></tr>' for entry in dicts(scheme.get("failures"))]
            if rows:
                body += table([labels["when"], labels["code"]], rows, (520, 240))
        headers = obj(common.get("headers"))
        for name in ("request", "response"):
            rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td class="center">{"●" if entry.get("required") else ""}</td><td>{text(entry.get("value") or "")}</td><td>{text(entry.get("note") or "")}</td></tr>' for entry in dicts(headers.get(name))]
            if rows:
                body += sub(labels["common_headers_" + name]) + table([labels["header"], labels["required"], labels["value"], labels["note"]], rows, (200, 50, 280, 360))
        errors = obj(common.get("errors"))
        if errors:
            body += sub(labels["error_format"]) + '<ul class="bare">' + "".join(f"<li>{text(line)}</li>" for line in lines_of(errors.get("format"))) + "</ul>"
            rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td>{html.escape(labels["type_" + entry["type"]]) if entry.get("type") in TYPES else ""}</td><td class="center">{"●" if entry.get("always") else ""}</td><td>{text(entry.get("note") or "")}</td></tr>' for entry in dicts(errors.get("items"))]
            if rows:
                body += table([labels["name"], labels["type"], labels["always"], labels["meaning"]], rows, (170, 90, 60, 560))
            rows = [f'<tr><td><code>{esc(entry.get("status"))}</code></td><td><code>{esc(entry.get("code"))}</code></td><td>{text(entry.get("title") or "")}</td><td>{text(entry.get("when") or "")}</td><td>{text(entry.get("message") or "")}</td><td>{text(entry.get("retry") or "")}</td></tr>' for entry in dicts(errors.get("codes"))]
            if rows:
                body += sub(labels["common_errors"]) + table([labels["status_code"], labels["code"], labels["error_title"], labels["when"], labels["message"], labels["retry_ok"]], rows, (70, 200, 190, 240, 240, 120))
        logs = obj(common.get("logs"))
        if logs:
            body += sub(labels["log_rules"]) + '<ul class="bare">' + "".join(f"<li>{text(line)}</li>" for line in lines_of(logs.get("format"))) + "</ul>"
            rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td>{html.escape(labels["type_" + entry["type"]]) if entry.get("type") in TYPES else ""}</td><td>{text(entry.get("from") or "")}</td><td>{text(entry.get("note") or "")}</td></tr>' for entry in dicts(logs.get("fields"))]
            if rows:
                body += table([labels["name"], labels["type"], labels["log_from"], labels["value"]], rows, (170, 90, 160, 460))
            rows = [f'<tr><td class="nowrap"><code>{esc(entry.get("level"))}</code></td><td>{text(entry.get("when") or "")}</td></tr>' for entry in dicts(logs.get("levels"))]
            if rows:
                body += table([labels["level"], labels["when"]], rows, (120, 700))
            rows = [f'<tr><td><code>{esc(entry.get("event"))}</code></td><td class="center nowrap">{esc(entry.get("level"))}</td><td>{text(entry.get("when") or "")}</td>'
                    f'<td>{"<br>".join("<code>" + esc(field.get("name")) + "</code> " + text(field.get("from") or field.get("note") or "") for field in dicts(entry.get("fields")))}</td></tr>' for entry in dicts(logs.get("events"))]
            if rows:
                body += f'<p class="list-h">{html.escape(labels["common_events"])}</p>' + table([labels["event"], labels["level"], labels["when"], labels["fields"]], rows, (190, 90, 300, 300))
            if logs.get("never"):
                body += f'<div class="warn"><b>{html.escape(labels["log_never"])}</b> {text(logs["never"])}</div>'
        sections.append(("common", labels["common_rules"], body))

    if data["externals"]:
        env_name = {env["key"]: str(env.get("name") or env["key"]) for env in data["envs"]}
        body = f'<p class="note">{html.escape(labels["externals_note"])}</p>'
        for key, external in data["externals"].items():
            used = [api for api in data["apis"] if any(str(step.get("external")) == key for step in flow_of(api))]
            spec = obj(external.get("spec"))
            body += (f'<section class="step" id="ext-{esc(key)}"><h3>{inline(external.get("name"))} <span class="step-meta"><code>{esc(key)}</code></span></h3>'
                     + items_table([(labels["ext_what"], text(external.get("what") or "")), (labels["ext_spec"], text(spec.get("where") or "") + (f' <span class="sub-inline">{text(spec.get("version"))}</span>' if spec.get("version") else "")),
                                    (labels["ext_auth"], text(external.get("auth") or "")), (labels["ext_kept"], text(external.get("kept") or "")),
                                    (labels["d_timeout"], text(external.get("timeout") or "")), (labels["d_retry"], text(external.get("retry") or "")),
                                    (labels["ext_duplicate"], text(external.get("duplicate") or "")), (labels["ext_limit"], text(external.get("limit") or "")),
                                    (labels["ext_contact"], text(external.get("contact") or "")), (labels["used_by"], "<br>".join(link(api).replace(">" + esc(api["id"]) + "<", ">" + esc(ref(api["id"])) + "<") for api in used)),
                                    (labels["note"], text(external.get("note") or "") + asks_html(data, external, labels))]))
            rows = [f'<tr><td><code>{esc(entry.get("name"))}</code></td><td>{text(entry.get("holds") or "")}</td></tr>' for entry in dicts(external.get("settings"))]
            if rows:
                body += f'<p class="list-h">{html.escape(labels["ext_settings"])}</p>' + table([labels["name"], labels["ext_holds"]], rows, (260, 560))
            rows = [f'<tr><td>{(f"<b>{esc(env_name[str(entry.get(chr(101) + chr(110) + chr(118)))])}</b> " if env_name.get(str(entry.get("env"))) not in (None, str(entry.get("env"))) else "")}<code>{esc(entry.get("env"))}</code></td>'
                    f'<td>{text(entry.get("where")) if entry.get("where") else html.escape(labels["none"]) + ": " + text(entry.get("none") or "")}</td></tr>' for entry in dicts(external.get("environments"))]
            if rows:
                body += f'<p class="list-h">{html.escape(labels["environments_h"])}</p>' + table([labels["environment"], labels["reached"]], rows, (180, 640))
            body += "</section>"
        sections.append(("externals", labels["externals"], body))

    trace = []
    if waits:
        rows = [f'<tr><td class="code nowrap">{ident}</td><td><b>{inline(item.get("title", ""))}</b><span class="sub">'
                f'{inline(item.get("question") or item.get("summary") or "")}</span></td><td>{esc(", ".join(place for place in places if place))}</td>'
                f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for ident, (item, places) in sorted(waits.items())]
        trace.append(f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} <span class="pill stage-draft">{len(rows)}</span></h2>'
                     f'<p class="note">{html.escape(labels["open_note"])}</p>'
                     + table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]], rows, (80, 300, 220, 150)) + "</div>")
    ideas = suggestions(data)
    trace.append(f'<h2 class="sec-h">{html.escape(labels["suggestions"])} <span class="cc">{len(ideas)}</span></h2><p class="note">{html.escape(labels["suggestions_note"])}</p>')
    if ideas:
        rows = [f'<tr><td>{esc(ref(entry["screen"]))}</td><td><b>{esc(entry["label"])}</b> <code>{esc(entry["action"])}</code></td><td>{inline(entry["does"])}</td></tr>' for entry in ideas]
        trace.append(table([labels["screen"], labels["action"], labels["does"]], rows, (260, 220, 400)))
    skipped = dicts(project.get("skipped"))
    if skipped:
        rows = [f'<tr><td><code>{esc(entry.get("screen"))}</code> <code>{esc(entry.get("action"))}</code></td><td>{text(entry.get("reason"))}</td><td class="nowrap">{inline(entry.get("by") or "")} {esc(entry.get("on") or "")}</td></tr>' for entry in skipped]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["skipped"])}</h2>' + table([labels["action"], labels["reason"], labels["decided_by"]], rows, (260, 460, 150)))
    history = history_of(data)
    if history:
        kind = lambda entry: html.escape(labels["kind_" + entry["kind"]]) if entry.get("kind") in ("new", "change") else ""
        rows = [f'<tr><td>{esc(entry.get("date"))}<span class="sub">{inline(entry.get("by", ""))}</span></td><td>{text(entry["target"]) if entry["target"] else html.escape(labels["common_rules"])}<span class="sub">{kind(entry)}</span></td>'
                f'<td><ul class="bare">{"".join(f"<li>{text(change)}</li>" for change in changes_of(entry))}</ul></td></tr>' for entry in history]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["history"])}</h2>' + table([labels["date"], labels["target"], labels["change_text"]], rows, (100, 150, 460)))
    sections.append(("trace", labels["trace"], "".join(trace)))

    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{len(waits)}</span>' if key == "trace" and waits else "") + "</button>" for key, title, _ in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>' for key, title, body in sections)
    state = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    meta = (f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project["summary"])}</dd>'
            f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>')
    if status == "confirmed":
        meta += (f'<dt>{html.escape(labels["confirmed_by"])}</dt><dd>{inline(project.get("confirmed_by", ""))}</dd>'
                 f'<dt>{html.escape(labels["confirmed_on"])}</dt><dd>{esc(project.get("confirmed_on", ""))}</dd>')
    return page(project["title"], html.escape(labels["document"]), project["lang"], meta, tabs, labels, f"<script>{JS}\n</script>\n")


# ---------------------------------------------------------------- Markdown

def cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def md_table(headers: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)] + ["| " + " | ".join(cell(value) for value in row) + " |" for row in rows] + [""]


def md_items(pairs: list[tuple[str, str]]) -> list[str]:
    lines = [f"- **{label}**: {value}" for label, value in pairs if value]
    return lines + [""] if lines else []


def waits_md(data: dict, holder: dict) -> str:
    return "".join(f" (? {item['id']}: {item.get('question') or item.get('title') or ''})" for item in waiting(data, holder))


def md_params(items, labels: dict, required_key: str = "required") -> list[list]:
    return [[f"`{item.get('name')}`", labels["type_" + item["type"]] if item.get("type") in TYPES else "", "●" if item.get(required_key) or item.get("required") else "",
             " ".join(filter(None, [str(item.get("rule") or item.get("note") or ""), (set_name(item["_set"]) + ":") if item.get("_set") else "", " · ".join(f"`{value}`" for value in item.get("enum") or [])])),
             f"`{example_text(item.get('example'))}`" if item.get("example") not in (None, "") else ""] for item in dicts(items)]


def md_names(text: str) -> str:
    """The Markdown with the name beside every id in running text. The title line, code and fenced blocks stay as they are."""
    head, _, rest = text.partition("\n")
    blocks = rest.split("```")
    for number in range(0, len(blocks), 2):
        blocks[number] = "`".join(part if index % 2 else named(part) for index, part in enumerate(blocks[number].split("`")))
    return head + "\n" + "```".join(blocks)


def render_api_md(data: dict, api: dict, labels: dict) -> str:
    request_type, response_type, error_type = mimes(data)
    auth = obj(api.get("auth"))
    lines = [f"# {api['id']} {api.get('title')}", "", f"<!-- {labels['generated']} -->", ""]
    todo = gaps(data, api) if state_of(api) == "draft" else []
    if todo:
        lines += [f"## {labels['todo']}", ""] + [f"- {gap_text(labels, entry)}" for entry in todo] + [""]
    number = [0]

    def sec(title):
        number[0] += 1
        return [f"## {number[0]}. {title}", ""]

    if dicts(api.get("history")):
        lines += [f"## {labels['history']}", ""] + md_table([labels["date"], labels["change_kind"], labels["change_text"], labels["by"]],
                 [[entry.get("date"), labels["kind_" + entry["kind"]] if entry.get("kind") in ("new", "change") else "", "<br>".join(changes_of(entry)), entry.get("by", "")] for entry in reversed(dicts(api["history"]))])

    has_body = bool(dicts(obj(obj(api.get("request")).get("body")).get("items")))
    lines += sec(labels["basics"]) + md_table([labels["item_col"], labels["value"]], [row for row in [
        [labels["status"], labels["state_" + state_of(api)]], [labels["confirmed_by"], f"{api.get('confirmed_by') or ''} ({api.get('confirmed_on') or ''})" if state_of(api) == "confirmed" else ""],
        *([[labels["method"], f"`{api.get('method')}`" if api.get("method") else ""], [labels["path"], f"`{full_path(data, api)}`" if api.get("path") else ""]]
          if is_http(data, api) else [[labels["transport"], f"`{transport(data, api)}`"], [labels["call"], f"`{api.get('call')}`" if api.get("call") else ""]]),
        [labels["does"], api.get("does") or ""], [labels["called_from"], ", ".join(caller_text(data, entry) for entry in callers(api)) or str(api.get("called_by") or "")],
        [labels["auth"], labels["auth_none"] if auth.get("required") is False else " ".join(filter(None, [labels["auth_needed"] if auth.get("required") else "", str(auth.get("who") or "")])) + waits_md(data, auth)],
        [labels["permission"], "<br>".join(filter(None, [" ".join(f"`{role}`" for role in lines_of(auth.get("roles"))), str(auth.get("scope") or "")]))],
        [labels["request_type"], f"`{request_type}`" if has_body else ""], [labels["response_type"], f"{labels['success']} `{response_type}`, {labels['error']} `{error_type}`"],
        [labels["repeat"], api.get("repeat") or ""], [labels["response_time"], time_text(api, labels)],
        [labels["basis"], "<br>".join(filter(None, [str(api.get("basis") or "")] + [ref(key) for key in api.get("requirements") or []] + [ref(key) for key in api.get("decisions") or []]))]] if row[1]])
    if isinstance(api.get("request"), dict):
        request = api["request"]
        lines += sec(labels["request"])
        heads = request_headers(data, api)
        lines += [f"### {labels['headers']}", ""] + (md_table([labels["header"], labels["required"], labels["value"], labels["note"]],
                  [[f"`{entry.get('name')}`", "●" if entry.get("required") else "", entry.get("value") or "", " ".join(filter(None, [str(entry.get("note") or ""), f"({labels['common']})" if entry.get("_common") else ""]))] for entry in heads]) if heads else [labels["none"], ""])
        for place, items in (("params_path", request.get("path")), ("params_query", request.get("query")), ("body", obj(request.get("body")).get("items"))):
            rows = md_params(items, labels)
            lines += [f"### {labels[place]}", ""] + (md_table([labels["name"], labels["type"], labels["required"], labels["rule"], labels["example"]], rows) if rows else [labels["none"], ""])
        example = request_example(data, api)
        if example:
            lines += [f"### {labels['request_example']}", "", "```http" if is_http(data, api) else "```text", example, "```", ""]
    responses = obj(api.get("responses"))
    if responses:
        lines += sec(labels["response"])
        if dicts(responses.get("success")):
            lines += [f"### {labels['success']}", ""] + md_table([labels["status_code"], labels["when"]], [[f"`{entry.get('status')} {reason(entry.get('status'))}`", entry.get("when")] for entry in dicts(responses.get("success"))])
        rows = [row[:4] + ["<br>".join(lines_of(item.get("from")))] + row[4:] for row, item in zip(md_params(obj(responses.get("body")).get("items"), labels, "always"), dicts(obj(responses.get("body")).get("items")))]
        if rows:
            lines += md_table([labels["name"], labels["type"], labels["always"], labels["meaning"], labels["value_from"], labels["example"]], rows)
        elif none_given(responses.get("body")):
            lines += [f"{labels['no_body']}: {responses['body']['none']}", ""]
        example = response_example(data, obj(responses.get("example")), response_type, not is_http(data, api))
        if example:
            lines += [f"### {labels['response_example']}", "", "```http" if is_http(data, api) else "```text", example, "```", ""]
        errors = errors_of(data, api)
        if errors:
            where = {}
            for step in flow_of(api):
                for way in dicts(step.get("exits")):
                    if way.get("error") and str(step.get("id")) not in where.setdefault(str(way["error"]), []):
                        where[str(way["error"])].append(str(step.get("id")))
            lines += [f"### {labels['errors']}", ""] + md_table([labels["status_code"], labels["code"], labels["error_title"], labels["when"], labels["message"], labels["retry_ok"], labels["step"]],
                      [[f"`{entry.get('status')}`", f"`{entry.get('code')}`", entry.get("title") or "", entry.get("when") or "", entry.get("message") or "", entry.get("retry") or "", ", ".join(where.get(str(entry.get("code")), []))] for entry in errors])
            example = response_example(data, obj(responses.get("error_example")), error_type, not is_http(data, api))
            if example:
                lines += [f"### {labels['error_example']}", "", "```http" if is_http(data, api) else "```text", example, "```", ""]
    steps = flow_of(api)
    if steps:
        lines += sec(labels["processing"]) + [f"### {labels['flow']}", ""] + mermaid(data, api, labels) + ["", labels["flow_table_note"], ""]
        lines += md_table([labels["step"], labels["does"], labels["ends_here"], labels["returns_col"]],
                          [[step.get("id"), step.get("title"), "<br>".join(str(way.get("when")) for way in dicts(step.get("exits"))),
                            "<br>".join(f"`{exit_result(data, api, way)[0]}`" for way in dicts(step.get("exits"))) or (f"`{step.get('status')}`" if step.get("kind") == "end" and step.get("status") else "")] for step in steps])
        lines += [f"### {labels['step_details']}", ""]
        for step in steps:
            extra = " ".join(filter(None, [f"({labels['tx']} {step['tx']})" if step.get("tx") else "", f"({labels['external']}: {data['externals'][str(step['external'])].get('name')})" if str(step.get("external")) in data["externals"] else ""]))
            lines += [f"#### {step.get('id')}. {step.get('title')} {extra}".rstrip(), ""]
            for name in DETAILS:
                entries = lines_of(step.get(name))
                if len(entries) == 1:
                    lines.append(f"- **{labels['d_' + name]}**: {entries[0]}")
                elif entries:
                    lines += [f"- **{labels['d_' + name]}**:"] + [f"  - {entry}" for entry in entries]
            if step.get("kind") == "external":
                call = obj(step.get("call"))
                if call.get("name") and not call.get("method"):
                    call = dict(call, method=str(call.get("via") or ""), path=call["name"])
                if call.get("path"):
                    lines.append(f"- **{labels['call_request']}**: `{(str(call.get('method') or '') + ' ' + str(call.get('path'))).strip()}` {call.get('note') or ''}".rstrip())
                    lines += [f"  - {labels['call_header']} `{entry.get('name')}`: {entry.get('value') or ''}" for entry in dicts(call.get("headers"))]
                    lines += [f"  - {labels['call_body']} `{entry.get('name')}`: {entry.get('value') or ''}" for entry in dicts(call.get("body"))]
                if limits_text(step, labels):
                    lines.append(f"- **{labels['d_timeout']}**: {limits_text(step, labels)}")
                if step.get("success"):
                    lines += [f"- **{labels['call_success']}**:"] + [f"  - {entry}" for entry in lines_of(step.get("success"))]
                if dicts(step.get("reads")):
                    lines += [f"- **{labels['call_reads']}**:"] + [f"  - `{entry.get('name')}`: {entry.get('use') or ''}" for entry in dicts(step["reads"])]
                if dicts(step.get("outcomes")):
                    lines += ["", f"**{labels['call_outcomes']}**", ""] + md_table([labels["outcome_when"], labels["outcome_retry"], labels["outcome_then"]],
                                                                                 [[entry.get("when") or labels["outcome_else"], entry.get("retry") or "", "<br>".join(lines_of(entry.get("then")))] for entry in dicts(step["outcomes"])])
            if db_of(step):
                rows = []
                for entry in db_of(step):
                    what = ", ".join(f"`{column}`" for column in lines_of(entry.get("columns"))) if entry.get("op") == "select" else "<br>".join(f"`{pair.get('column')}` = {pair.get('value')}" for pair in dicts(entry.get("set")))
                    extra = "".join(f"<br>{labels[name]}: {entry[key]}" for key, name in (("order", "db_order"), ("limit", "db_limit"), ("lock", "db_lock"), ("note", "note")) if entry.get(key))
                    rows.append([f"{labels['op_' + entry['op']] if entry.get('op') in OPS else ''} `{entry.get('table')}`", "<br>".join(lines_of(entry.get("where"))) + extra, what, "<br>".join(f"{label}: {value}".lstrip(": ") for label, value in rows_of(entry, labels)) + waits_md(data, entry)])
                lines += ["", f"**{labels['db_access']}**", ""] + md_table([labels["db_what"], labels["db_where"], labels["db_cols"], labels["db_expect"]], rows)
            for way in dicts(step.get("exits")):
                lines.append(f"- **{labels['ends_here']}**: {way.get('when')} ⇒ `{exit_result(data, api, way)[0]}`" + (f" ({exit_log_text(way, labels)})" if exit_log_text(way, labels) else ""))
            lines.append(waits_md(data, step).strip())
            lines.append("")
    if data_rows(api) or none_given(api.get("data")):
        lines += sec(labels["data"])
        if not data_rows(api):
            lines += [f"{labels['none']}: {api['data']['none']}", ""]
        else:
            lines += md_table([labels["table"], labels["db_what"], labels["columns"], labels["step"]],
                              [[f"`{entry['table']}`", labels["op_" + entry["op"]] if entry["op"] in OPS else "", ", ".join(f"`{column}`" for column in entry["columns"]), ", ".join(entry["steps"])] for entry in data_rows(api)])
            lines += [f"- {entry}" for entry in lines_of(api.get("data_note"))] + ([""] if api.get("data_note") else [])
            if touched_rules(data, api):
                answers = rule_answers(api)
                lines += [f"### {labels['db_rules']}", ""] + md_table([labels["columns"], labels["db_rule_text"], labels["db_rule_how"]],
                          [[f"`{t}.{c}`", rule, (answers.get((t, c)) or {}).get("how") or (f"{labels['na']}: {(answers.get((t, c)) or {}).get('na')}" if (answers.get((t, c)) or {}).get("na") else labels["undecided"])] for t, c, rule in touched_rules(data, api)])
    if dicts(api.get("logs")) or none_given(api.get("logs")):
        lines += sec(labels["logs"])
        used = sorted({str(way["log"]) for step in steps for way in dicts(step.get("exits")) if way.get("log")} - {str(entry.get("event")) for entry in dicts(api.get("logs"))})
        if used:
            lines += [f"{labels['common_logs_used']} " + ", ".join(f"`{event}`" for event in used), ""]
        if none_given(api.get("logs")):
            lines += [f"{labels['own_logs_none']}: {api['logs']['none']}", ""]
        else:
            lines += md_table([labels["event"], labels["step"], labels["level"], labels["when"], labels["fields"]],
                              [[f"`{entry.get('event')}`", ", ".join(lines_of(entry.get("step"))), entry.get("level"), entry.get("when") or "",
                                "<br>".join(" ".join(filter(None, [f"`{field.get('name')}`", str(field.get("from") or field.get("note") or ""), " · ".join(f"`{value}`" for value in field.get("values") or [])])) for field in dicts(entry.get("fields")))] for entry in dicts(api.get("logs"))])
            for example in api.get("log_examples") or []:
                lines += ["```json", json.dumps(example, ensure_ascii=False) if isinstance(example, dict) else str(example), "```", ""]
            if dicts(api.get("searches")):
                lines += [f"### {labels['searches']}", ""] + md_table([labels["want"], labels["condition"]], [[entry.get("want"), entry.get("condition")] for entry in dicts(api["searches"])])
    if lines_of(api.get("notes")):
        lines += sec(labels["notes"]) + [f"- {entry}" for entry in lines_of(api["notes"])] + [""]
    return md_names(re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).rstrip() + "\n")


def render_md(data: dict, labels: dict) -> str:
    project, common = data["project"], data["common"]
    lines = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project["summary"]), ""]
    groups: dict[str, list[dict]] = {}
    for api in data["apis"]:
        groups.setdefault(str(api.get("group") or labels["ungrouped"]), []).append(api)
    lines += [f"## {labels['apis']}", ""]
    for group, found in groups.items():
        rows = [[f"[{api['id']}](detail/{api['id']}/{api['id']}.md)" if written(api) else api["id"], (f"`{transport(data, api)} {api.get('call')}`" if api.get("call") else "") if not is_http(data, api) else f"`{api.get('method')} {full_path(data, api)}`" if api.get("method") else "", api.get("title"),
                 ", ".join(caller_text(data, entry) for entry in callers(api)) or str(api.get("called_by") or ""), labels["state_" + state_of(api)]] for api in found]
        lines += [f"### {group}", ""] + md_table([labels["id"], labels["endpoint"], labels["api"], labels["called_from"], labels["status"]], rows)
    if common:
        base = obj(common.get("base"))
        request_type, response_type, error_type = mimes(data)
        lines += [f"## {labels['common_rules']}", ""] + md_items([(labels["base_path"], f"`{base.get('path') or ''}`"), (labels["request_type"], f"`{request_type}`"), (labels["response_type"], f"`{response_type}`"), (labels["error_type"], f"`{error_type}`")])
        for entry in dicts(common.get("rules")):
            lines += [f"### {entry.get('title')}", ""] + [f"- {line}" for line in lines_of(entry.get("text"))] + [""]
        scheme = obj(common.get("auth"))
        if scheme:
            lines += [f"### {labels['auth']}", ""] + md_items([(labels["auth_token"], str(scheme.get("token") or ""))]) + [f"- {entry}" for entry in lines_of(scheme.get("verify"))] + [f"- {labels['auth_unavailable']}: {entry}" for entry in lines_of(scheme.get("unavailable"))] + [""]
            if dicts(scheme.get("claims")):
                lines += md_table([labels["auth_claim"], labels["meaning"]], [[f"`{entry.get('name')}`", entry.get("means") or ""] for entry in dicts(scheme["claims"])])
            if dicts(scheme.get("failures")):
                lines += md_table([labels["when"], labels["code"]], [[entry.get("when"), f"`{entry.get('code')}`"] for entry in dicts(scheme["failures"])])
        for name in ("request", "response"):
            found = dicts(obj(common.get("headers")).get(name))
            if found:
                lines += [f"### {labels['common_headers_' + name]}", ""] + md_table([labels["header"], labels["required"], labels["value"], labels["note"]], [[f"`{entry.get('name')}`", "●" if entry.get("required") else "", entry.get("value") or "", entry.get("note") or ""] for entry in found])
        errors = obj(common.get("errors"))
        if errors:
            lines += [f"### {labels['error_format']}", ""] + [f"- {line}" for line in lines_of(errors.get("format"))] + [""]
            if dicts(errors.get("items")):
                lines += md_table([labels["name"], labels["type"], labels["always"], labels["meaning"]], [[f"`{entry.get('name')}`", labels["type_" + entry["type"]] if entry.get("type") in TYPES else "", "●" if entry.get("always") else "", entry.get("note") or ""] for entry in dicts(errors["items"])])
            if dicts(errors.get("codes")):
                lines += [f"### {labels['common_errors']}", ""] + md_table([labels["status_code"], labels["code"], labels["when"], labels["message"], labels["retry_ok"]], [[f"`{entry.get('status')}`", f"`{entry.get('code')}`", entry.get("when") or "", entry.get("message") or "", entry.get("retry") or ""] for entry in dicts(errors["codes"])])
        logs = obj(common.get("logs"))
        if logs:
            lines += [f"### {labels['log_rules']}", ""] + [f"- {line}" for line in lines_of(logs.get("format"))] + [""]
            if dicts(logs.get("fields")):
                lines += md_table([labels["name"], labels["type"], labels["log_from"], labels["value"]], [[f"`{entry.get('name')}`", labels["type_" + entry["type"]] if entry.get("type") in TYPES else "", entry.get("from") or "", entry.get("note") or ""] for entry in dicts(logs["fields"])])
            if dicts(logs.get("levels")):
                lines += md_table([labels["level"], labels["when"]], [[f"`{entry.get('level')}`", entry.get("when") or ""] for entry in dicts(logs["levels"])])
            if dicts(logs.get("events")):
                lines += [f"**{labels['common_events']}**", ""] + md_table([labels["event"], labels["level"], labels["when"], labels["fields"]],
                          [[f"`{entry.get('event')}`", entry.get("level"), entry.get("when") or "", "<br>".join(f"`{field.get('name')}` {field.get('from') or field.get('note') or ''}" for field in dicts(entry.get("fields")))] for entry in dicts(logs["events"])])
            if logs.get("never"):
                lines += [f"**{labels['log_never']}** {logs['never']}", ""]
    if data["externals"]:
        lines += [f"## {labels['externals']}", ""]
        for key, external in data["externals"].items():
            spec = obj(external.get("spec"))
            lines += [f"### {external.get('name')} (`{key}`)", ""] + md_items([(labels["ext_what"], str(external.get("what") or "")), (labels["ext_spec"], " ".join(filter(None, [str(spec.get("where") or ""), str(spec.get("version") or "")]))),
                      (labels["ext_auth"], str(external.get("auth") or "")), (labels["ext_kept"], str(external.get("kept") or "")), (labels["d_timeout"], str(external.get("timeout") or "")), (labels["d_retry"], str(external.get("retry") or "")),
                      (labels["ext_duplicate"], str(external.get("duplicate") or "")), (labels["ext_limit"], str(external.get("limit") or "")), (labels["ext_contact"], str(external.get("contact") or "")), (labels["note"], str(external.get("note") or "") + waits_md(data, external))])
            if dicts(external.get("settings")):
                lines += md_table([labels["name"], labels["ext_holds"]], [[f"`{entry.get('name')}`", entry.get("holds") or ""] for entry in dicts(external["settings"])])
            if dicts(external.get("environments")):
                lines += md_table([labels["environment"], labels["reached"]], [[entry.get("env"), entry.get("where") if entry.get("where") else f"{labels['none']}: {entry.get('none') or ''}"] for entry in dicts(external["environments"])])
    waits = all_waiting(data)
    if waits:
        lines += [f"## {labels['open_title']}", ""] + md_table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]],
                                                              [[ident, item.get("question") or item.get("title") or "", ", ".join(place for place in places if place), ", ".join(map(str, item.get("waiting_on") or []))] for ident, (item, places) in sorted(waits.items())])
    ideas = suggestions(data)
    if ideas:
        lines += [f"## {labels['suggestions']}", "", labels["suggestions_note"], ""] + md_table([labels["screen"], labels["action"], labels["does"]], [[ref(entry["screen"]), f"{entry['label']} (`{entry['action']}`)", entry["does"]] for entry in ideas])
    history = history_of(data)
    if history:
        lines += [f"## {labels['history']}", ""] + md_table([labels["date"], labels["target"], labels["change_kind"], labels["change_text"], labels["by"]],
                  [[entry.get("date"), entry["target"] or labels["common_rules"], labels["kind_" + entry["kind"]] if entry.get("kind") in ("new", "change") else "", "<br>".join(changes_of(entry)), entry.get("by", "")] for entry in history])
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- OpenAPI

def schema_of(item: dict) -> dict:
    kind = item.get("type")
    schema = {"string": {"type": "string"}, "integer": {"type": "integer"}, "number": {"type": "number"}, "boolean": {"type": "boolean"},
              "date": {"type": "string", "format": "date"}, "datetime": {"type": "string", "format": "date-time"},
              "object": {"type": "object"}, "array": {"type": "array"}, "file": {"type": "string", "contentEncoding": "base64"}}.get(kind, {})
    schema = dict(schema)
    text = str(item.get("rule") or item.get("note") or "").replace("`", "")
    if text:
        schema["description"] = text
    if item.get("enum"):
        schema["enum"] = list(item["enum"])
    for name, target in (("max_length", "maxLength"), ("min_length", "minLength"), ("minimum", "minimum"), ("maximum", "maximum"), ("pattern", "pattern")):
        if item.get(name) is not None:
            schema[target] = item[name]
    if item.get("example") not in (None, ""):
        schema["examples"] = [item["example"]]
    return schema


def object_schema(items, required_key: str) -> dict:
    """An object schema from items whose names may be dotted paths: a.b, list[].c."""
    root: dict = {"type": "object", "properties": {}}
    for item in dicts(items):
        parts = [part for part in re.split(r"\.", str(item.get("name") or "")) if part]
        node = root
        for index, part in enumerate(parts):
            many = part.endswith("[]")
            name = part[:-2] if many else part
            last = index == len(parts) - 1
            properties = node.setdefault("properties", {})
            if last:
                leaf = schema_of(item)
                properties[name] = {"type": "array", "items": leaf} if many else {**properties.get(name, {}), **leaf}
                if item.get(required_key) or item.get("required"):
                    node.setdefault("required", []).append(name)
            else:
                child = properties.setdefault(name, {"type": "array", "items": {"type": "object"}} if many else {"type": "object"})
                if (item.get(required_key) or item.get("required")) and name not in node.setdefault("required", []):
                    node["required"].append(name)
                node = child["items"] if child.get("type") == "array" else child
                node.setdefault("type", "object")
    return root


def openapi(data: dict) -> dict:
    project, common = data["project"], data["common"]
    request_type, response_type, error_type = mimes(data)
    problem = object_schema(obj(common.get("errors")).get("items"), "always") if dicts(obj(common.get("errors")).get("items")) else {"type": "object"}
    document = {"openapi": str(project.get("openapi") or "3.1.0"), "info": {"title": str(project.get("title")), "version": str(project.get("version") or "0.1.0"), "description": str(project.get("summary") or "")},
                "paths": {}, "components": {"schemas": {"Problem": problem}}}
    for api in data["apis"]:
        if not written(api) or api.get("method") not in METHODS or not api.get("path"):
            continue
        request, responses = obj(api.get("request")), obj(api.get("responses"))
        operation = {"operationId": str(api.get("operation") or api["id"]), "summary": str(api.get("title") or ""), "description": str(api.get("does") or "").replace("`", ""), "tags": [str(api.get("group") or "api")],
                     "x-design-id": api["id"], "x-design-status": state_of(api)}
        parameters = []
        for place, items in (("path", request.get("path")), ("query", request.get("query"))):
            for item in dicts(items):
                parameters.append({"name": str(item.get("name")), "in": place, "required": True if place == "path" else bool(item.get("required")), "schema": {key: value for key, value in schema_of(item).items() if key != "description"},
                                   **({"description": str(item["rule"]).replace("`", "")} if item.get("rule") else {})})
        for entry in request_headers(data, api):
            if str(entry.get("name")).lower() not in ("authorization", "content-type", "accept"):
                parameters.append({"name": str(entry.get("name")), "in": "header", "required": bool(entry.get("required")), "schema": {"type": "string"}})
        if parameters:
            operation["parameters"] = parameters
        items = obj(request.get("body")).get("items")
        if dicts(items):
            content = {"schema": object_schema(items, "required")}
            if isinstance(obj(request.get("example")).get("body"), (dict, list)):
                content["example"] = request["example"]["body"]
            operation["requestBody"] = {"required": True, "content": {request_type: content}}
        answers: dict = {}
        sent_back = {str(entry.get("name")): {"schema": {"type": "string"}, **({"required": True} if entry.get("required") else {})} for entry in dicts(obj(common.get("headers")).get("response")) if entry.get("name")}
        for entry in dicts(responses.get("success")):
            answer = {"description": str(entry.get("when") or ""), **({"headers": sent_back} if sent_back else {})}
            if dicts(obj(responses.get("body")).get("items")):
                content = {"schema": object_schema(responses["body"]["items"], "always")}
                if obj(responses.get("example")).get("status") == entry.get("status") and isinstance(responses["example"].get("body"), (dict, list)):
                    content["example"] = responses["example"]["body"]
                answer["content"] = {response_type: content}
            answers[str(entry.get("status"))] = answer
        by_status: dict[str, list[dict]] = {}
        for entry in errors_of(data, api):
            by_status.setdefault(str(entry.get("status")), []).append(entry)
        for status, found in by_status.items():
            answers[status] = {**({"headers": sent_back} if sent_back else {}), "description": "; ".join(f"{entry.get('code')}: {str(entry.get('when') or '').replace('`', '')}" for entry in found),
                               "content": {error_type: {"schema": {"$ref": "#/components/schemas/Problem"}}}}
        operation["responses"] = answers or {"default": {"description": ""}}
        if obj(api.get("auth")).get("required") is False:
            operation["security"] = []
        document["paths"].setdefault(full_path(data, api), {})[str(api["method"]).lower()] = operation
    scheme = obj(common.get("security_scheme"))
    if scheme:
        document["components"]["securitySchemes"] = {"default": scheme}
        document["security"] = [{"default": []}]
    return document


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
UNREAD_MAPS = ()
UNREAD_FREE = ("labels", "example", "error_example", "log_examples", "security_scheme")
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
    parser.add_argument("root", help="the folder of the API design, normally docs/design/api")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--next-id", metavar="GROUP", nargs="?", const="", help="print the next free id, for a group code such as ORD")
    parser.add_argument("--suggest", action="store_true", help="list the actions of the screen design no API is called from yet")
    parser.add_argument("--todo", action="store_true", help="list what each draft still lacks before it can be confirmed")
    parser.add_argument("--openapi", action="store_true", help="also write openapi.json from the drafts and the confirmed APIs")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    if args.next_id is not None:
        prefix = f"API-{args.next_id}-" if args.next_id else "API-"
        numbers = [int(str(item["id"]).rsplit("-", 1)[1]) for item in data["apis"] if API_ID.match(str(item.get("id") or "")) and str(item["id"]).rsplit("-", 1)[0] + "-" == prefix]
        print(numbered(prefix, max(numbers, default=0) + 1, [item["id"] for item in data["apis"] if API_ID.match(str(item.get("id") or ""))]))
        return
    if args.suggest:
        for entry in suggestions(data):
            print(f"{entry['screen']}\t{entry['action']}\t{entry['label']}\t{entry['does']}")
        return
    if args.todo:
        for api in data["apis"]:
            if state_of(api) == "draft":
                for gap in gaps(data, api):
                    print(f"{api.get('id')}\t{gap_text({**english(), **(load_labels(str(data['project'].get('lang') or 'en')) or {})}, gap)}")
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
    warnings += other_language(data["root"], str(lang))
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    print("apis: " + ", ".join(f"{sum(1 for api in data['apis'] if state_of(api) == state)} {state}" for state in STATES))
    if args.check:
        return
    for name, text in (("api.html", render(data, labels)), ("api.md", render_md(data, labels))):
        (root / name).write_text(text, encoding="utf-8")
        print(f"wrote {root / name}")
    ready = [api for api in data["apis"] if written(api)]
    for api in ready:
        target = root / "detail" / api["id"]
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{api['id']}.html").write_text(render_api(data, api, labels), encoding="utf-8")
        (target / f"{api['id']}.md").write_text(render_api_md(data, api, labels), encoding="utf-8")
    kept = {api["id"] for api in ready}
    for old in sorted((root / "detail").iterdir()) if (root / "detail").is_dir() else []:
        if old.is_dir() and API_ID.match(old.name) and old.name not in kept:
            print(f"NOTE: {old} belongs to no API that is written any more; remove it if it is not needed", file=sys.stderr)
    print(f"wrote {len(ready)} API documents under {root / 'detail'}")
    if args.openapi:
        (root / "openapi.json").write_text(json.dumps(openapi(data), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {root / 'openapi.json'}")


if __name__ == "__main__":
    main()
