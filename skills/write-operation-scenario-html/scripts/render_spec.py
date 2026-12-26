#!/usr/bin/env python3
"""Render the operation scenarios of a system from their source.

    python3 render_spec.py docs/design/operation             # operation.html, operation.md and one document per written scenario
    python3 render_spec.py docs/design/operation --check     # validate only
    python3 render_spec.py docs/design/operation --suggest   # what the environment design suggests talking about
    python3 render_spec.py docs/design/operation --todo      # what each draft still lacks before it can be confirmed
    python3 render_spec.py docs/design/operation --next-id

A scenario is a situation of running the system that the user decided is worth writing down: something
that fails, a security incident, or work that is done regularly. Which scenarios exist is settled in
conversation; the environment design only suggests. A scenario starts as a candidate, is written as a draft
with the user, and is confirmed by the user. A confirmed failure says how its cause is confirmed before
anything is repaired, and every step is done when a named value passes a stated test.

Standard library only.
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
"""


CSS += """
table.steps td code, table.steps td pre{white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word}
table.steps td{overflow-wrap:anywhere}
td .below{display:block; margin-top:5px}
@media (max-width:760px){ td .setref, td span.setref{white-space:normal} }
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


EXTRA_CSS = """section.step{border:1px solid var(--line); border-radius:8px; padding:14px 16px; margin:0 0 12px; background:#fff} section.step header{display:flex; flex-wrap:wrap; align-items:baseline; gap:6px 14px; margin-bottom:4px} section.step header b{font-size:15px} .step-id{font-weight:700} .step-meta{font-size:12.5px; color:var(--muted, #5b6770)} .step-meta b{font-size:12.5px; font-weight:600; color:inherit} p.step-does{margin:2px 0 8px} pre.cmd{white-space:pre-wrap; overflow-wrap:anywhere; background:#f3f6f8; border:1px solid var(--line); border-radius:6px; padding:8px 10px; margin:6px 0; font-size:12.5px} p.step-check{margin:10px 0 0; padding-top:8px; border-top:1px dashed var(--line)} .step-label{display:inline-block; font-weight:600; margin-right:10px} section.step table.ops{width:100%; margin:8px 0} table.items{border-collapse:collapse; margin:8px 0 4px; width:100%} table.items th{width:190px; text-align:left; vertical-align:top; font-weight:600; padding:5px 12px 5px 0; background:none; border:0; border-top:1px solid var(--line, #e5e7eb)} table.items td{padding:5px 0; border:0; border-top:1px solid var(--line, #e5e7eb)} td.center .sub, td.center pre{white-space:normal} td.center pre.json{white-space:pre-wrap; text-align:left} pre.json{white-space:pre-wrap; overflow-wrap:anywhere} table.ops{table-layout:auto; max-width:100%} td code, p.note code{white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word} table.info th{background:var(--head); text-align:left; vertical-align:top} table.ops{margin-top:6px; font-size:12.5px} table.ops td{height:auto; padding:4px 8px; vertical-align:top} table.ops td:first-child{width:26px} table.ops td:last-child{width:38%; color:var(--muted)} details.res{margin:8px 0; border:1px solid var(--line); border-radius:6px; padding:0 12px} details.res[open]{padding-bottom:12px}
details.res > summary{padding:9px 0; cursor:pointer} details.rest{margin-top:8px; font-size:12.5px} details.rest summary{cursor:pointer; color:var(--muted)}
.sub-inline{color:var(--muted); font-size:12px; margin-left:6px} .pill.sec{background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f} .pill.req{background:var(--group)}
pre.json{margin:0; text-align:left; font:12px/1.5 ui-monospace,Menlo,Consolas,monospace; white-space:pre-wrap} table.rows th{background:var(--head); font-weight:600; padding:4px 8px}
table.rows td:last-child{width:auto; color:inherit} button.chip{padding:3px 10px; border:1px solid var(--line); border-radius:999px; background:var(--paper); cursor:pointer; font-size:12px}
.setref{padding:0 5px; border:1px solid var(--line); border-radius:4px; background:var(--group); white-space:nowrap} .list-h{margin:14px 0 4px; font-size:13px; font-weight:700} .sec-h .cc{margin-left:6px; padding:1px 8px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 12px/18px ui-monospace,Menlo,Consolas,monospace}
"""

EXTRA_CSS += """ table.steps td{vertical-align:top} table.steps tr.from td{background:var(--group); font-size:12.5px; padding:4px 8px} b.pass{font-weight:600} .warn{margin:8px 0; padding:10px 12px; border:1px solid #e6c27a; border-radius:8px; background:#fffbf0} .warn b{margin-right:8px} .sec-h .num{display:inline-block; width:22px; height:22px; margin-right:8px; border-radius:50%; background:var(--ink, #1f2933); color:#fff; font-size:12px; line-height:22px; text-align:center} p.back{margin:0 0 8px; font-size:13px} .stage-now{font-weight:700} .stage-other{color:var(--muted)} .arrow{color:var(--muted); margin:0 4px} p.step-line{margin:6px 0 0} a.go{white-space:nowrap; font-size:12.5px; text-decoration:none; border-bottom:1px dotted currentColor} ul.plain, ol.plain{margin:4px 0 8px; padding-left:20px} ul.plain li, ol.plain li{margin:2px 0} .fails{display:block; margin-top:4px; font-size:12.5px; color:#8a1f1f} .fails b{font-weight:600; margin-right:6px} .pill.sev{font-weight:600} .pill.sev-1{background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f} .pill.sev-2{background:#fff3d6; border-color:#e6c27a; color:#6b4b00} section.step table.ops td:first-child{width:26px} section.step:target{box-shadow:0 0 0 2px #7aa7d9} table.ops th{background:var(--head); font-weight:600; padding:4px 8px; text-align:left; font-size:12px}"""

UNUSED_JS = r"""
document.addEventListener('click', function (event) {
  var link = event.target.closest('a[href^="#x-"], a[href^="#sig-"], a[href^="#sec-"]');
  if (!link) return;
  var target = document.getElementById(link.getAttribute('href').slice(1));
  if (!target) return;
  var tab = target.closest('section.tab');
  if (tab) { var button = document.querySelector('button[data-tab="' + tab.id.replace('tab-', '') + '"]'); if (button) button.click(); }
  setTimeout(function () { target.scrollIntoView({block: 'start'}); }, 30);
});
"""


LONG = 300
KINDS = ("failure", "security", "routine")
STATES = ("candidate", "draft", "confirmed", "accepted")
ALARM = re.compile(r"alarm|alert", re.I)
BACKUP = re.compile(r"backup_retention|point_in_time", re.I)
SCENARIO_ID = re.compile(r"^S-\d{2,}$")
REF = re.compile(r"\{([a-z][a-z0-9_]*)\}")


def lines_of(value) -> list[str]:
    return [str(entry) for entry in value] if isinstance(value, list) else ([str(value)] if value not in (None, "") else [])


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
    data = {"root": root, "project": project, "problems": problems, "requirements": {}, "register": {},
            "org": read_json(source / "organisation.json", {}) or {}, "security": read_json(source / "security.json", {}) or {},
            "scenarios": folder(source, "scenarios", problems), "blocks": {},
            "env": None, "env_root": None, "resources": {}, "deploy": {}, "envs": []}
    for item in folder(source, "blocks", problems):
        data["blocks"][str(item.get("key"))] = item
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
    base = find_root(root, str(project.get("environment_root") or "docs/design/environment"))
    data["env_root"] = base
    if base:
        env_source = base / "source"
        data["env"] = read_json(env_source / "project.json", {}) or {}
        data["envs"] = [env for env in read_json(env_source / "environments.json", []) or [] if isinstance(env, dict) and env.get("key")]
        data["deploy"] = read_json(env_source / "deploy.json", {}) or {}
        built = build_list(read_json(env_source / "build.json", []))
        data["build_steps"] = {str(step["id"]): str(step.get("title") or "") for step in built}
        data["build_code"] = {str(step["id"]): str(step["code"]) for step in built if step.get("code")}
        for path in sorted((env_source / "resources").rglob("*.json")) if (env_source / "resources").is_dir() else []:
            item = read_json(path)
            if isinstance(item, dict) and item.get("key"):
                data["resources"][item["key"]] = item
    return data


def build_list(found) -> list:
    """The build steps of the environment design, whether the file is a list or holds it under 'steps'."""
    found = found.get("steps") if isinstance(found, dict) else found
    return [step for step in found or [] if isinstance(step, dict) and step.get("id")]


def state_of(scenario: dict) -> str:
    return str(scenario.get("status") or "candidate")


def kind_of(scenario: dict) -> str:
    return str(scenario.get("kind") or "failure")


def written(scenario: dict) -> bool:
    """A scenario that has a document: its response is being written or is confirmed."""
    return state_of(scenario) in ("draft", "confirmed")


def production(data: dict) -> str:
    return str(data["project"].get("production") or "prod")


def operated(data: dict) -> dict[str, dict]:
    return {key: resource for key, resource in data["resources"].items()
            if not isinstance(resource.get("environments"), list) or production(data) in resource["environments"]}


def value_of(data: dict, answer) -> object:
    if not isinstance(answer, dict):
        return None
    if isinstance(answer.get("values"), dict):
        return answer["values"].get(production(data))
    return answer.get("value")


def alarms(data: dict) -> list[str]:
    return [key for key, resource in operated(data).items() if ALARM.search(str(resource.get("type") or ""))]


def backups(data: dict) -> list[tuple[str, str]]:
    found = []
    for key, resource in operated(data).items():
        for name, answer in (resource.get("args") or {}).items() if isinstance(resource.get("args"), dict) else []:
            if BACKUP.search(name) and value_of(data, answer) not in (None, 0, False, "", []):
                found.append((key, name))
    return found


def ways(scenario: dict) -> list[dict]:
    """How a scenario is noticed: each {"alarm": key} or {"how": text}."""
    return [entry for entry in scenario.get("noticed") or [] if isinstance(entry, dict) and (entry.get("alarm") or entry.get("how"))]


def expand(data: dict, steps, seen=()) -> list[dict]:
    """The steps of a scenario or a task with shared blocks and the rollback of a release written out."""
    out = []
    for entry in steps or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("block") is not None:
            block = data["blocks"].get(str(entry["block"]))
            if block and entry["block"] not in seen:
                for inner in expand(data, block.get("steps"), (*seen, entry["block"])):
                    out.append({**inner, "_from": str(block.get("title") or entry["block"])})
            else:
                out.append({"_missing": f"block '{entry['block']}'"})
        elif entry.get("release") is not None:
            target = release_of(data, entry["release"])
            texts = lines_of((target or {}).get("rollback"))
            named = [ident for ident in dict.fromkeys(re.findall(r"(?<![A-Za-z0-9_])B-\d{2,}(?![A-Za-z0-9_])", " ".join(texts))) if (data.get("build_code") or {}).get(ident)]
            # the command of a build step the rollback names: the page is used during an incident, without the other document
            texts += [f"{ident}: `{data['build_code'][ident]}`" for ident in named if "`" not in data["build_code"][ident]]
            if texts:
                out.append({"where": entry.get("where") or "", "do": texts, "look": entry.get("look"), "pass": entry.get("pass"), "else": entry.get("else"),
                            "_from": str((target or {}).get("name") or entry["release"]), "_release": True})
            else:
                out.append({"_missing": f"rollback of release '{entry['release']}'"})
        else:
            out.append(entry)
    return out


def release_of(data: dict, key) -> dict | None:
    for target in (data["deploy"].get("targets") or []) if isinstance(data["deploy"], dict) else []:
        if isinstance(target, dict) and target.get("key") == key:
            return target
    return None


def waiting(data: dict, holder: dict) -> list[dict]:
    return [data["register"][ident] for ident in holder.get("decisions") or []
            if (data["register"].get(ident) or {}).get("status") == "waiting"]


def holders(data: dict):
    org, security = data["org"], data["security"]
    yield data["project"], ""
    if isinstance(org, dict):
        yield org, "organisation"
        for name in ("roles", "severities", "escalation", "comms"):
            for entry in org.get(name) or []:
                if isinstance(entry, dict):
                    yield entry, f"organisation {name}"
        if isinstance(org.get("unknown"), dict):
            yield org["unknown"], "organisation unknown"
    for scenario in data["scenarios"]:
        yield scenario, str(scenario.get("id"))
        for name in ("accepted", "objective"):
            if isinstance(scenario.get(name), dict):
                yield scenario[name], f"{scenario.get('id')} {name}"
    for entry in data["project"].get("skipped") or []:
        if isinstance(entry, dict):
            yield entry, "skipped"
    for name in ("evidence", "reports"):
        for entry in security.get(name) or [] if isinstance(security, dict) else []:
            if isinstance(entry, dict):
                yield entry, f"security {name}"


def place_name(data: dict, where: str, labels: dict) -> str:
    """Where something waits, by the heading the reader finds it under, not by the key of the source."""
    first, _, rest = where.partition(" ")
    if first in ("organisation", "security"):
        return str(labels.get(rest, labels.get(first, where))) if rest else str(labels.get(first, where))
    if first == "skipped":
        return str(labels["skipped"])
    scenario = next((item for item in data["scenarios"] if str(item.get("id")) == first), None)
    if scenario:
        return f"{first} {scenario.get('title') or ''}".strip() + (f": {labels.get(rest, rest)}" if rest else "")
    return where


def all_waiting(data: dict) -> dict[str, tuple[dict, list[str]]]:
    found: dict[str, tuple[dict, list[str]]] = {}
    for holder, where in holders(data):
        for item in waiting(data, holder):
            found.setdefault(item["id"], (item, []))[1].append(where)
    return found


def based(holder: dict) -> bool:
    return bool(holder.get("basis") or holder.get("requirements") or holder.get("decisions"))


def too_long(data: dict) -> list[str]:
    found = []

    def walk(value, where):
        if isinstance(value, dict):
            for name, inner in value.items():
                if not str(name).startswith("_"):
                    walk(inner, f"{where}.{name}" if where else str(name))
        elif isinstance(value, list):
            for number, inner in enumerate(value, 1):
                walk(inner, f"{where}[{number}]")
        elif isinstance(value, str) and len(value) > LONG and not (value.startswith("`") and value.endswith("`") and value.count("`") == 2):
            found.append(f"{where}: {len(value)} characters in one paragraph. Say it in a sentence or two and give the particulars one by one "
                         "(separate steps, a list instead of one string for 'do', separate entries)")

    walk(data["project"], "project.json")
    walk(data["org"], "organisation.json")
    walk(data["security"], "security.json")
    for item in data["scenarios"] + list(data["blocks"].values()):
        walk(item, item.get("_file", ""))
    return found


def suggestions(data: dict) -> list[dict]:
    """What the environment design suggests talking about and no scenario covers yet. Suggestions, not obligations."""
    covered: set[str] = set()
    noticed: set[str] = set()
    restored: set[str] = set()
    for scenario in data["scenarios"]:
        covered.update(scenario.get("resources") or [])
        noticed.update(way["alarm"] for way in ways(scenario) if way.get("alarm"))
        if isinstance(scenario.get("restores"), dict):
            restored.add(str(scenario["restores"].get("resource")))
    for entry in data["project"].get("skipped") or []:
        if isinstance(entry, dict):
            covered.update(entry.get("resources") or [])
            noticed.update(entry.get("resources") or [])
            restored.update(entry.get("resources") or [])
    found = []
    for key in alarms(data):
        if key not in noticed:
            found.append({"what": "alarm", "resources": [key]})
    for key in sorted({key for key, _ in backups(data)}):
        if key not in restored:
            found.append({"what": "backup", "resources": [key]})
    by_area: dict[str, list[str]] = {}
    for key, resource in operated(data).items():
        if key not in covered and key not in noticed and key not in restored:
            by_area.setdefault(str(resource.get("area") or ""), []).append(key)
    for area, keys in by_area.items():
        found.append({"what": "resources", "area": area, "resources": keys})
    return found


def gaps(data: dict, scenario: dict, roles: dict, severities: dict) -> list[str]:
    """What a scenario still lacks before it can be confirmed."""
    out = []
    kind = kind_of(scenario)

    def need(name, why):
        if not scenario.get(name):
            out.append(f"'{name}' is missing: {why}")

    if kind == "routine":
        need("without_it", "what happens when this is not done; the reason the work exists")
        need("when", "how often, or on which occasion")
    else:
        need("cause", "what has gone wrong, one cause per scenario")
        need("impact", "what users and the business lose while it lasts")
        if str(scenario.get("severity") or "") not in severities:
            out.append(f"severity '{scenario.get('severity')}' is not one of the grades of organisation.json ({', '.join(severities) or 'none yet'})")
        if not ways(scenario):
            out.append("'noticed' is missing: how anybody learns that this happened, each {\"alarm\": <alarm of the environment design>} or {\"how\": \"...\"}. "
                       "A failure nobody would notice is a finding for the environment design: tell the user")
        confirm = [entry for entry in scenario.get("confirm") or [] if isinstance(entry, dict)]
        if not confirm:
            out.append("'confirm' is missing: the checks that show that this, and not something else, is the cause. Each has 'look' (what is looked at; it changes "
                       "nothing) and 'pass' (the value that confirms this cause). Nothing is repaired before the cause is confirmed")
        for number, entry in enumerate(confirm, 1):
            for name in ("look", "pass"):
                if not entry.get(name):
                    out.append(f"confirm {number}: '{name}' is missing")
        need("escalate", "the role that is called when the steps do not work")
        if not lines_of(scenario.get("after")):
            out.append("'after' is missing: what is done once it is over (who is told, what has to be brought back in line)")
    need("by", "the role that does the steps")
    need("risk", "what doing this can make worse, and when it must not be done. Say \"none\" with the reason if there is none")
    if not based(scenario):
        out.append("no basis: the requirement, the setting of the environment design, the customer's rule or the agreement this rests on")
    steps = expand(data, scenario.get("steps"))
    if not steps:
        out.append("'steps' is missing")
    for number, entry in enumerate(steps, 1):
        if entry.get("_missing"):
            continue
        for name, why in (("where", "the screen, shell or tool"), ("do", "the exact action or command"), ("look", "the value that is looked at afterwards"),
                          ("pass", "what that value must be: a number, a text, a comparison")):
            if not entry.get(name):
                out.append(f"step {number}: '{name}' is missing ({why})")
    if scenario.get("restores") is not None:
        objective = scenario.get("objective")
        if not (isinstance(objective, dict) and objective.get("decisions")) and not (isinstance(objective, dict) and objective.get("rto") and objective.get("rpo") and based(objective)):
            out.append("'objective' is missing: 'rto' (how long the restore may take) and 'rpo' (how much data may be lost), with their basis. Never from memory")
    if kind == "security" and not next(iter(steps), {}).get("evidence"):
        out.append("a security scenario keeps the evidence before anything is repaired: its first step has \"evidence\": true")
    for name in ("by", "escalate"):
        if scenario.get(name) and scenario[name] not in roles:
            out.append(f"{name} '{scenario[name]}' is not a role of organisation.json")
    waits = [item["id"] for holder in (scenario, scenario.get("objective") if isinstance(scenario.get("objective"), dict) else {}) for item in waiting(data, holder)]
    if waits:
        out.append(f"waits on {', '.join(sorted(set(waits)))}")
    return out


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project, org, security = data["project"], data["org"], data["security"]
    today = date.today().isoformat()
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is missing")
    status = project.get("status", "draft")
    if status not in STATUSES:
        errors.append(f"project.json: status '{status}' is not one of {', '.join(STATUSES)}")
    if not data["env_root"]:
        errors.append("the environment design was not found (docs/design/environment, or 'environment_root' in project.json). The scenarios are written for "
                      "what the environment design builds")
        return errors, warnings
    resources = data["resources"]
    if production(data) not in [env["key"] for env in data["envs"]]:
        errors.append(f"project.json: 'production' is '{production(data)}', which is not an environment of the environment design "
                      f"({', '.join(env['key'] for env in data['envs'])})")
    for holder, where in holders(data):
        for ident in holder.get("decisions") or []:
            if ident not in data["register"]:
                errors.append(f"{where or 'project.json'}: decision {ident} is not in the decision register")
        for ident in holder.get("requirements") or []:
            if data["requirements"] and ident not in data["requirements"]:
                errors.append(f"{where or 'project.json'}: requirement {ident} does not exist")
    roles = {role["key"]: role for role in (org.get("roles") or [] if isinstance(org, dict) else []) if isinstance(role, dict) and KEY.match(str(role.get("key") or ""))}
    severities = {str(entry["key"]): entry for entry in (org.get("severities") or [] if isinstance(org, dict) else []) if isinstance(entry, dict) and entry.get("key")}

    def accepted_ok(place, entry):
        if not isinstance(entry, dict) or not entry.get("reason"):
            errors.append(f"{place}: needs 'reason'")
        elif not entry.get("decisions") and not (entry.get("by") and DATE.match(str(entry.get("on") or ""))):
            errors.append(f"{place}: who decided this, and when? Give 'by' and 'on' (YYYY-MM-DD), or 'decisions' while it is still asked. "
                          "Not preparing for something is a decision of the user, not of the writer")

    for number, entry in enumerate(project.get("skipped") or [], 1):
        accepted_ok(f"project.json skipped[{number}]", entry)
        for key in (entry.get("resources") or []) if isinstance(entry, dict) else []:
            if key not in resources:
                errors.append(f"project.json skipped[{number}]: '{key}' is not a resource of the environment design")

    def refs_ok(place, texts):
        for text in texts:
            for match in REF.finditer(text):
                if match.group(1) not in resources:
                    errors.append(f"{place}: {{{match.group(1)}}} is not a resource of the environment design")
            found = SECRET_VALUE.search(text)
            if found:
                errors.append(f"{place}: looks like a secret value is written out ('{found.group(0)[:24]}'). Say where it is kept instead")

    def steps_refs(place, steps):
        for number, entry in enumerate(expand(data, steps), 1):
            if entry.get("_missing"):
                errors.append(f"{place} step {number}: {entry['_missing']} does not exist")
                continue
            refs_ok(f"{place} step {number}", [text for name in ("where", "do", "look", "pass", "else") for text in lines_of(entry.get(name))])

    for key, block in data["blocks"].items():
        if not KEY.match(key) or not block.get("title"):
            errors.append(f"{block.get('_file')}: a block needs a 'key' in lower case and a 'title'")
        steps_refs(f"block {key}", block.get("steps"))
        for number, entry in enumerate(expand(data, block.get("steps")), 1):
            for name in ("where", "do", "look", "pass"):
                if not entry.get(name):
                    errors.append(f"block {key} step {number}: '{name}' is missing")

    ids: dict[str, str] = {}
    for scenario in data["scenarios"]:
        ident = str(scenario.get("id") or "")
        if not SCENARIO_ID.match(ident):
            errors.append(f"{scenario.get('_file')}: id '{ident}' does not look like S-01")
        elif ident in ids:
            errors.append(f"{scenario.get('_file')}: id {ident} is also used by {ids[ident]}")
        ids[ident] = str(scenario.get("_file"))
    for scenario in data["scenarios"]:
        ident, state, kind = str(scenario.get("id")), state_of(scenario), kind_of(scenario)
        if not scenario.get("title"):
            errors.append(f"{ident}: 'title' is missing")
        if kind not in KINDS:
            errors.append(f"{ident}: kind '{kind}' is not one of {', '.join(KINDS)}")
        if state not in STATES:
            errors.append(f"{ident}: status '{state}' is not one of {', '.join(STATES)} (candidate: only raised; draft: being written with the user; "
                          "confirmed: the user confirmed it; accepted: decided not to prepare for it)")
            continue
        for key in scenario.get("resources") or []:
            if key not in resources:
                errors.append(f"{ident}: '{key}' is not a resource of the environment design")
        for way in ways(scenario):
            if way.get("alarm") and way["alarm"] not in resources:
                errors.append(f"{ident}: noticed by alarm '{way['alarm']}', which is not a resource of the environment design")
        for target in scenario.get("for") or []:
            if target not in ids:
                errors.append(f"{ident}: for '{target}', which is not a scenario")
        restores = scenario.get("restores")
        if restores is not None and (not isinstance(restores, dict) or restores.get("resource") not in resources):
            errors.append(f"{ident}: \"restores\": {{\"resource\": <key of the environment design>, \"from\": <which backup>}}")
        refs_ok(ident, [text for name in ("cause", "impact", "risk", "platform", "without_it") for text in lines_of(scenario.get(name))]
                + [text for entry in scenario.get("confirm") or [] if isinstance(entry, dict) for name in ("look", "pass") for text in lines_of(entry.get(name))])
        steps_refs(ident, scenario.get("steps"))
        tested = scenario.get("tested")
        if tested is not None:
            if not isinstance(tested, dict) or not DATE.match(str(tested.get("on") or "")) or not tested.get("by") or not tested.get("result"):
                errors.append(f"{ident}: 'tested' needs 'on' (YYYY-MM-DD), 'by' and 'result'")
            elif tested["on"] > today:
                errors.append(f"{ident}: tested on {tested['on']} is in the future. A test is recorded after it happened")
        if state == "accepted":
            accepted_ok(f"{ident} accepted", scenario.get("accepted"))
        elif state == "confirmed":
            for problem in gaps(data, scenario, roles, severities):
                errors.append(f"{ident} is 'confirmed' but {problem}")
            if not scenario.get("confirmed_by") or not DATE.match(str(scenario.get("confirmed_on") or "")):
                errors.append(f"{ident}: a confirmed scenario says who confirmed it and when: 'confirmed_by', 'confirmed_on' (YYYY-MM-DD). Only the user confirms")

    # The organisation is needed as soon as one failure or security scenario is confirmed
    if any(state_of(scenario) == "confirmed" and kind_of(scenario) != "routine" for scenario in data["scenarios"]):
        for key, entry in severities.items():
            for name in ("name", "criteria", "response"):
                if not entry.get(name):
                    errors.append(f"organisation.json severity {key}: '{name}' is missing")
        for key, role in roles.items():
            for name in ("name", "who", "duty"):
                if not role.get(name):
                    errors.append(f"organisation.json role {key}: '{name}' is missing")
        if roles and not any(role.get("leads") for role in roles.values()):
            errors.append("organisation.json roles: no role has \"leads\": true. One role leads an incident: without it nobody decides")
        escalation = [entry for entry in (org.get("escalation") or [] if isinstance(org, dict) else []) if isinstance(entry, dict)]
        if not escalation:
            errors.append("organisation.json: 'escalation' is missing: who is called first, who next and after how long, and how")
        for number, entry in enumerate(escalation, 1):
            for name in ("to", "when", "how"):
                if not entry.get(name):
                    errors.append(f"organisation.json escalation[{number}]: '{name}' is missing")
            if entry.get("to") and entry["to"] not in roles:
                errors.append(f"organisation.json escalation[{number}]: '{entry['to']}' is not a role")
        unknown = org.get("unknown") if isinstance(org, dict) else None
        if not isinstance(unknown, dict) or not unknown.get("within") or not unknown.get("then") or unknown.get("to") not in roles:
            errors.append("organisation.json: 'unknown' is missing: what happens when no scenario is confirmed as the cause. 'within' (after how long), 'to' (the role "
                          "that is called) and 'then' (what is and is not done meanwhile). Nothing is changed on a guess")
    if any(state_of(scenario) == "confirmed" and kind_of(scenario) == "security" for scenario in data["scenarios"]):
        if not [entry for entry in (security.get("evidence") or [] if isinstance(security, dict) else []) if isinstance(entry, dict) and entry.get("what") and entry.get("where") and entry.get("keep")]:
            errors.append("security.json: 'evidence' is missing: what is kept as evidence ('what'), where it is ('where') and how it is kept from being changed ('keep')")
        reports = [entry for entry in (security.get("reports") or [] if isinstance(security, dict) else []) if isinstance(entry, dict)]
        if not reports:
            errors.append("security.json: 'reports' is missing: who must be told, within what time, by whom and how")
        for number, entry in enumerate(reports, 1):
            for name in ("to", "by", "how"):
                if not entry.get(name):
                    errors.append(f"security.json report {number}: '{name}' is missing")
            if not entry.get("decisions") and not (entry.get("within") and based(entry)):
                errors.append(f"security.json report {number}: 'within' (the time limit) needs its basis: the law, the contract or the customer's rule it comes from. "
                              "Never write a legal time limit from memory")
    if status == "confirmed":
        open_ones = [str(scenario.get("id")) for scenario in data["scenarios"] if state_of(scenario) in ("candidate", "draft")]
        if open_ones:
            errors.append(f"project status is 'confirmed' while scenario(s) are still candidates or drafts: {', '.join(open_ones)}")
        for name in ("confirmed_by", "confirmed_on"):
            if not project.get(name):
                errors.append(f"project.json: '{name}' is missing for a confirmed document")
    never = [scenario.get("id") for scenario in data["scenarios"] if state_of(scenario) == "confirmed" and scenario.get("restores") and not scenario.get("tested")]
    if never:
        warnings.append(f"restore never tried: {', '.join(map(str, never))}. The document says so")
    errors += too_long(data)
    return errors, warnings


FIT = 560     # px the columns of a table may ask for together: what a pane about 675 px wide shows


def table(headers: list[str], rows: list[str], mins: tuple = ()) -> str:
    total = sum(width for width in mins if width)
    if total > FIT:     # wider than a narrow window: keep the proportions, so the table is read without scrolling sideways
        mins = tuple(max(56, int(width * FIT / total)) if width else width for width in mins)
    head = "".join((f'<th style="min-width:{mins[index]}px">' if index < len(mins) and mins[index] else "<th>") + f"{html.escape(text)}</th>" for index, text in enumerate(headers))
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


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
    return "<br>".join(parts) + asks_html(data, holder, labels)


def res_name(data: dict, key: str) -> str:
    return str((data["resources"].get(key) or {}).get("title") or key)


def res_html(data: dict, key: str) -> str:
    return f'<span class="setref" title="{esc(key)}">{esc(res_name(data, key))}</span>'


LINKED = re.compile(r"\{([a-z][a-z0-9_]*)\}|(?<![A-Za-z0-9_])(S-\d{2,})(?![A-Za-z0-9_])|(?<![A-Za-z0-9_])(B-\d{2,})(?![A-Za-z0-9_])")     # ASCII boundaries: a Korean or Japanese particle may follow the id directly


def rich(data: dict, text, base: str) -> str:
    """Text with `code`, {resource} shown by its name and S-01 linked to its page. `base` is the path from this page to the folder of the scenario pages."""
    known = {str(scenario.get("id")) for scenario in data["scenarios"] if written(scenario)}
    out, last, text = [], 0, str(text if text is not None else "")
    for match in LINKED.finditer(text):
        if match.group(1) and match.group(1) in data["resources"]:
            piece = res_html(data, match.group(1))
        elif match.group(2) and match.group(2) in known and text.count("`", 0, match.start()) % 2 == 0:
            piece = f'<a class="go" href="{base}{match.group(2)}/{match.group(2)}.html">{match.group(2)}</a>'
        elif match.group(3) and (data.get("build_steps") or {}).get(match.group(3)) and text.count("`", 0, match.start()) % 2 == 0:
            piece = inline(step_name(data, match.group(3)))      # a step of the environment design, by its name: nobody looks up an id during an incident
        else:
            continue
        out.append(inline(text[last:match.start()]) + piece)
        last = match.end()
    return "".join(out) + inline(text[last:])


def scenario_name(data: dict, ident: str) -> str:
    title = next((str(item.get("title") or "") for item in data["scenarios"] if str(item.get("id")) == str(ident)), "")
    lang = str(data["project"].get("lang") or "en")
    return (f"{title}({ident})" if lang in ("ko", "ja", "zh") else f"{title} ({ident})") if title else str(ident)


def step_name(data: dict, ident: str) -> str:
    title = (data.get("build_steps") or {}).get(ident)
    lang = str(data["project"].get("lang") or "en")
    return (f"{title}({ident})" if lang in ("ko", "ja", "zh") else f"{title} ({ident})") if title else ident


def plain(data: dict, text) -> str:
    text = REF.sub(lambda match: f"{res_name(data, match.group(1))} ({match.group(1)})" if match.group(1) in data["resources"] else match.group(0),
                   str(text if text is not None else ""))
    text = re.sub(r"(?<![`A-Za-z0-9_(-])(B-\d{2,})(?![`A-Za-z0-9_)])", lambda match: step_name(data, match.group(1)), text)
    return re.sub(r"(?<![`A-Za-z0-9_(-])(S-\d{2,})(?![`A-Za-z0-9_)])", lambda match: scenario_name(data, match.group(1)), text)


def res_list(data: dict, keys) -> str:
    keys = list(keys or [])
    if len(keys) <= 10:
        return " ".join(res_html(data, key) for key in keys)
    return (" ".join(res_html(data, key) for key in keys[:6]) + f' <details class="rest" style="display:inline-block"><summary>+{len(keys) - 6}</summary>'
            + " ".join(res_html(data, key) for key in keys[6:]) + "</details>")


def steps_html(data: dict, steps, labels: dict, base: str) -> str:
    rows, group = [], None
    for number, entry in enumerate(expand(data, steps), 1):
        if entry.get("_from") != group:
            group = entry.get("_from")
            if group:
                rows.append(f'<tr class="from"><td colspan="5">{html.escape(labels["from_release"] if entry.get("_release") else labels["from_block"])} <b>{inline(group)}</b></td></tr>')
        rows.append(f'<tr><td class="center">{number}</td><td><span class="sub">{rich(data, entry.get("where"), base)}</span>'
                    + ('<ol class="plain">' + "".join(f"<li>{rich(data, text, base)}</li>" for text in lines_of(entry.get("do"))) + "</ol>" if entry.get("_release")
                       else "<br>".join(rich(data, text, base) for text in lines_of(entry.get("do"))))
                    + (f'<span class="pill sec">{html.escape(labels["evidence_step"])}</span>' if entry.get("evidence") else "")
                    + f'</td><td>{rich(data, entry.get("look"), base)}</td><td><b class="pass">{rich(data, entry.get("pass"), base)}</b></td>'
                    f'<td>{rich(data, entry.get("else") or "", base)}</td></tr>')
    return (f'<div class="table-wrap"><table class="steps"><thead><tr><th></th><th style="min-width:190px">{html.escape(labels["do"])}</th><th style="min-width:110px">{html.escape(labels["look"])}</th>'
            f'<th style="min-width:96px">{html.escape(labels["pass"])}</th><th style="min-width:90px">{html.escape(labels["else"])}</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def confirm_html(data: dict, scenario: dict, labels: dict, base: str) -> str:
    rows = "".join(f'<tr><td class="center">{number}</td><td>{rich(data, entry.get("look"), base)}</td><td><b class="pass">{rich(data, entry.get("pass"), base)}</b></td></tr>'
                   for number, entry in enumerate([e for e in scenario.get("confirm") or [] if isinstance(e, dict)], 1))
    return (f'<div class="table-wrap"><table class="steps"><thead><tr><th></th><th style="min-width:300px">{html.escape(labels["confirm_look"])}</th>'
            f'<th style="min-width:200px">{html.escape(labels["confirm_pass"])}</th></tr></thead><tbody>{rows}</tbody></table></div>')


def page(title: str, kind: str, lang: str, meta: str, body: str, labels: dict, script: str = "") -> str:
    return (f'<!doctype html>\n<html lang="{esc(lang)}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(title)}</title>\n'
            f'<style>{CSS}\n{EXTRA_CSS}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{kind}</p>\n<h1>{esc(title)}</h1>\n<dl class="meta">{meta}</dl>\n{body}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n{script}</body>\n</html>\n')


def helpers(data: dict, labels: dict):
    org = data["org"]
    roles = {role["key"]: role for role in org.get("roles") or [] if isinstance(role, dict) and role.get("key")}
    severities = {str(entry["key"]): entry for entry in org.get("severities") or [] if isinstance(entry, dict) and entry.get("key")}
    role_name = lambda key: str((roles.get(key) or {}).get("name") or key or "")
    sev_name = lambda key: str((severities.get(str(key)) or {}).get("name") or key or "")
    sev_pill = lambda key: f'<span class="pill sev sev-{esc(key)}">{esc(sev_name(key))}</span>' if key not in (None, "") else ""
    return roles, severities, role_name, sev_name, sev_pill


def way_text(data: dict, way: dict, labels: dict) -> str:
    if not way.get("alarm"):
        return str(way.get("how"))
    name = str(res_name(data, way["alarm"]))      # a resource titled "Alarm: API errors" is not labelled "Alarm:" a second time
    return name if name.lower().startswith(str(labels["alarm"]).lower()) else f'{labels["alarm"]}: {name}'


def todo_of(data: dict, scenario: dict) -> tuple[int, list[str]]:
    """For the reader of a draft: how many parts are not written yet, and the decisions it waits on."""
    found = gaps_of(data, scenario)
    waits = sorted({ident for line in found if line.startswith("waits on ") for ident in line[9:].split(", ")})
    return sum(1 for line in found if not line.startswith("waits on ")), waits


def gaps_of(data: dict, scenario: dict) -> list[str]:
    org = data["org"]
    roles = {role["key"]: role for role in org.get("roles") or [] if isinstance(role, dict) and role.get("key")}
    severities = {str(entry["key"]): entry for entry in org.get("severities") or [] if isinstance(entry, dict) and entry.get("key")}
    return gaps(data, scenario, roles, severities)


def state_pill(scenario: dict, labels: dict) -> str:
    state = state_of(scenario)
    css = {"confirmed": "stage-confirmed", "draft": "stage-draft", "candidate": "", "accepted": ""}[state]
    return f'<span class="pill {css}">{html.escape(labels["state_" + state])}</span>'


def render_scenario(data: dict, scenario: dict, labels: dict) -> str:
    roles, severities, role_name, sev_name, sev_pill = helpers(data, labels)
    base, ident, kind = "../", scenario["id"], kind_of(scenario)
    count = [0]

    def sec(title):
        count[0] += 1
        return f'<h2 class="sec-h"><span class="num">{count[0]}</span>{html.escape(title)}</h2>'

    def line(label, value):
        return f'<p class="step-line"><span class="step-label">{html.escape(label)}</span>{value}</p>' if value else ""

    objective = scenario.get("objective") if isinstance(scenario.get("objective"), dict) else None
    tested = scenario.get("tested") if isinstance(scenario.get("tested"), dict) else None
    body = ""
    parts, waits = todo_of(data, scenario) if state_of(scenario) == "draft" else (0, [])
    if parts or waits:
        body += (f'<div class="proposed asking"><h2>{html.escape(labels["todo"])}</h2>'
                 + (f'<p class="note">{html.escape(labels["todo_parts"])}: <b>{parts}</b></p>' if parts else "")
                 + (f'<p class="note">{html.escape(labels["todo_waits"])}</p>' + "".join(
                     f'<span class="ask-line"><b>?</b> <code>{esc(ident)}</code> {inline((data["register"].get(ident) or {}).get("question") or (data["register"].get(ident) or {}).get("summary") or (data["register"].get(ident) or {}).get("title") or "")} '
                     f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, (data["register"].get(ident) or {}).get("waiting_on") or [])))}</span></span>'
                     for ident in waits) if waits else "") + "</div>")
    if kind != "routine" and scenario.get("confirm"):
        body += sec(labels["confirm"]) + f'<p class="note">{html.escape(labels["confirm_note"])}</p>' + confirm_html(data, scenario, labels, base)
    body += sec(labels["before"])
    if scenario.get("risk"):
        body += f'<div class="warn"><b>{html.escape(labels["risk"])}</b> {rich(data, scenario.get("risk"), base)}</div>'
    body += line(labels["platform"], rich(data, scenario.get("platform") or "", base))
    if objective:
        body += line(labels["objective"], (f'{html.escape(labels["rto"])} <b>{inline(objective.get("rto"))}</b> · {html.escape(labels["rpo"])} <b>{inline(objective.get("rpo"))}</b> ' if objective.get("rto")
                                           else html.escape(labels["undecided"]) + " ") + f'<span class="sub">{inline(objective.get("basis") or "")}</span>')
    body += line(labels["tools"], inline(scenario.get("tools") or "")) + line(labels["permissions"], inline(scenario.get("permissions") or ""))
    if scenario.get("steps"):
        body += sec(labels["response"] if kind != "routine" else labels["steps"]) + steps_html(data, scenario.get("steps"), labels, base)
        body += line(labels["escalate"], esc(role_name(scenario.get("escalate"))) if scenario.get("escalate") else "")
    if lines_of(scenario.get("after")):
        body += sec(labels["after"]) + '<ul class="plain">' + "".join(f"<li>{rich(data, text, base)}</li>" for text in lines_of(scenario.get("after"))) + "</ul>"
    related = [other for other in data["scenarios"] if ident in (other.get("for") or []) and state_of(other) != "accepted"]
    if related:
        body += (f'<h2 class="sec-h">{html.escape(labels["related"])}</h2><ul class="plain">'
                 + "".join((f'<li><a class="go" href="../{esc(other["id"])}/{esc(other["id"])}.html">{esc(other["id"])} {inline(other.get("title"))}</a>' if written(other)
                            else f'<li>{esc(other["id"])} {inline(other.get("title"))}') + f' {state_pill(other, labels)} <span class="sub-inline">{inline(other.get("when") or "")}</span></li>' for other in related) + "</ul>")
    body += line(labels["basis"], basis_html(data, {key: value for key, value in scenario.items() if key != "decisions"}, labels))
    if scenario.get("restores") or tested:
        body += line(labels["tested"], f'{esc(tested["on"])} · {inline(tested.get("by"))} · {inline(tested.get("result"))}' if tested else f'<span class="pill sec">{html.escape(labels["never_tested"])}</span>')
    state = state_pill(scenario, labels) + (f' {inline(scenario.get("confirmed_by") or "")} {esc(scenario.get("confirmed_on") or "")}' if state_of(scenario) == "confirmed" else "")
    meta = f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>'
    if kind == "routine":
        targets = " ".join(rich(data, target, base) for target in scenario.get("for") or [])
        meta += (f'<dt>{html.escape(labels["without_it"])}</dt><dd class="wide">{rich(data, scenario.get("without_it") or "", base)}</dd>'
                 f'<dt>{html.escape(labels["when_done"])}</dt><dd class="wide">{inline(scenario.get("when") or "")}</dd>'
                 + (f'<dt>{html.escape(labels["for_scenario"])}</dt><dd class="wide">{targets}</dd>' if targets else ""))
    else:
        meta += (f'<dt>{html.escape(labels["cause"])}</dt><dd class="wide">{rich(data, scenario.get("cause") or "", base)}</dd>'
                 f'<dt>{html.escape(labels["impact"])}</dt><dd class="wide">{sev_pill(scenario.get("severity"))} {inline(scenario.get("impact") or "")}</dd>'
                 f'<dt>{html.escape(labels["noticed"])}</dt><dd class="wide">{" · ".join(esc(way_text(data, way, labels)) for way in ways(scenario))}</dd>')
    meta += ((f'<dt>{html.escape(labels["about"])}</dt><dd class="wide">{res_list(data, scenario.get("resources"))}</dd>' if scenario.get("resources") else "")
             + f'<dt>{html.escape(labels["by"])}</dt><dd class="wide">{esc(role_name(scenario.get("by")))}</dd>')
    back = f'<a class="backbtn" href="../../operation.html">← {html.escape(labels["back"])}</a>'
    return page(f'{ident} {scenario.get("title")}', html.escape(labels["kind_" + kind]) + back, data["project"]["lang"], meta, body, labels)


def by_ways(data: dict, labels: dict) -> list[tuple[list[str], list[dict]]]:
    """For everything that can be noticed, the written scenarios it can mean. Ways with the same scenarios are put together."""
    by_way: dict[str, list[dict]] = {}
    for scenario in data["scenarios"]:
        if written(scenario) and kind_of(scenario) != "routine" and scenario.get("confirm"):
            for way in ways(scenario):
                by_way.setdefault(way_text(data, way, labels), []).append(scenario)
    merged: dict[tuple, list[str]] = {}
    for text, found in by_way.items():
        merged.setdefault(tuple(scenario["id"] for scenario in found), []).append(text)
    return [(texts, by_way[texts[0]]) for texts in merged.values()]


def suggestion_text(data: dict, entry: dict, labels: dict) -> str:
    return labels["suggest_" + entry["what"]]


def render(data: dict, labels: dict) -> str:
    project, org, security = data["project"], data["org"], data["security"]
    roles, severities, role_name, sev_name, sev_pill = helpers(data, labels)
    status, waits, base = project.get("status", "draft"), all_waiting(data), "scenario/"
    link = lambda scenario: (f'<a class="go" href="scenario/{esc(scenario["id"])}/{esc(scenario["id"])}.html">{esc(scenario["id"])}</a>'
                             if written(scenario) else f'<span class="code">{esc(scenario["id"])}</span>')
    counts = {state: sum(1 for scenario in data["scenarios"] if state_of(scenario) == state) for state in STATES}
    scen_tab = (f'<p class="note">{html.escape(labels["scenarios_note"])}</p><p class="note">'
                + " · ".join(f'{html.escape(labels["state_" + state])} <b>{counts[state]}</b>' for state in STATES) + "</p>")
    for kind in KINDS:
        found = [scenario for scenario in data["scenarios"] if kind_of(scenario) == kind]
        if not found:
            continue
        rows = []
        for scenario in found:
            state, accepted = state_of(scenario), scenario.get("accepted") if isinstance(scenario.get("accepted"), dict) else {}
            note = ""
            if state == "accepted":
                note = f'<span class="sub">{inline(accepted.get("reason"))} <span class="sub-inline">{inline(accepted.get("by") or "")} {esc(accepted.get("on") or "")}</span></span>{asks_html(data, accepted, labels)}'
            elif state == "draft":
                parts, held = todo_of(data, scenario)
                note = ((f'<span class="sub">{html.escape(labels["todo_parts"])}: <b>{parts}</b></span>' if parts else "")
                        + (f'<span class="sub">{html.escape(labels["todo_waits"])}: {esc(", ".join(held))}</span>' if held else ""))
            elif state == "candidate" and isinstance(scenario.get("raised"), dict):
                note = f'<span class="sub">{inline(scenario["raised"].get("why") or "")} <span class="sub-inline">{inline(scenario["raised"].get("by") or "")} {esc(scenario["raised"].get("on") or "")}</span></span>'
            middle = (f'<td>{inline(scenario.get("when") or "")}' + (f'<span class="sub">{html.escape(labels["for_scenario"])}: {" ".join(rich(data, target, base) for target in scenario.get("for") or [])}</span>' if scenario.get("for") else "") + "</td>" if kind == "routine"
                      else f'<td>{sev_pill(scenario.get("severity"))}<span class="below">{inline(scenario.get("impact") or "")}</span></td>')
            rows.append(f'<tr><td class="nowrap">{link(scenario)}</td><td><b>{inline(scenario.get("title"))}</b><span class="sub">{rich(data, scenario.get("cause") or scenario.get("without_it") or "", base)}</span></td>'
                        f'{middle}<td>{res_list(data, scenario.get("resources"))}</td><td>{state_pill(scenario, labels)}{note}</td></tr>')
        heads = ([labels["id"], labels["scenario"], labels["when_done"], labels["about"], labels["status"]] if kind == "routine"
                 else [labels["id"], labels["scenario"], labels["impact"], labels["about"], labels["status"]])
        scen_tab += f'<h2 class="sec-h">{html.escape(labels["kind_" + kind])} <span class="cc">{len(found)}</span></h2>' + table(heads, rows, (64, 280, 240, 220, 200))
    sections = [("scenarios", labels["scenarios"], scen_tab)]

    groups = by_ways(data, labels)
    if groups:
        unknown = org.get("unknown") if isinstance(org.get("unknown"), dict) else {}
        diag = f'<p class="note">{html.escape(labels["diagnose_note"])}</p>'
        for texts, found in groups:
            rows = []
            for scenario in found:
                checks = "".join(f'<li>{rich(data, entry.get("look"), base)} <span class="arrow">⇒</span> <b class="pass">{rich(data, entry.get("pass"), base)}</b></li>'
                                 for entry in scenario.get("confirm") or [] if isinstance(entry, dict))
                rows.append(f'<tr><td class="nowrap">{link(scenario)}</td><td><b>{inline(scenario.get("title"))}</b> {state_pill(scenario, labels) if state_of(scenario) != "confirmed" else ""}</td><td><ol class="plain">{checks}</ol></td></tr>')
            diag += (f'<section class="step"><header><b>{"<br>".join(esc(entry) for entry in texts)}</b><span class="step-meta">{html.escape(labels["candidates"])} <b>{len(found)}</b></span></header>'
                     + table([labels["id"], labels["scenario"], labels["confirmed_when"]], rows, (64, 240, 560)) + "</section>")
        if unknown:
            diag += (f'<div class="warn"><b>{html.escape(labels["unknown"])}</b> {inline(unknown.get("within"))}: {esc(role_name(unknown.get("to")))}. {inline(unknown.get("then"))}'
                     f'{asks_html(data, unknown, labels)}</div>')
        sections.append(("diagnose", labels["diagnose"], diag))

    if roles or severities:
        rows = [f'<tr><td><b>{inline(role.get("name"))}</b>' + (f'<span class="pill">{html.escape(labels["leads"])}</span>' if role.get("leads") else "")
                + f'</td><td>{inline(role.get("who"))}</td><td>{inline(role.get("duty"))}</td></tr>' for role in roles.values()]
        overview = f'<h2 class="sec-h">{html.escape(labels["roles"])}</h2>' + table([labels["role"], labels["who"], labels["duty"]], rows, (160, 240, 420))
        rows = [f'<tr><td>{sev_pill(key)}</td><td>{inline(entry.get("criteria"))}</td><td>{inline(entry.get("response"))}</td>'
                f'<td>{inline(entry.get("update") or "")}{asks_html(data, entry, labels)}</td></tr>' for key, entry in severities.items()]
        overview += f'<h2 class="sec-h">{html.escape(labels["severities"])}</h2>' + table([labels["severity"], labels["criteria"], labels["response"], labels["update"]], rows, (110, 320, 320, 180))
        if lines_of(org.get("declare")):
            overview += (f'<h2 class="sec-h">{html.escape(labels["declare"])}</h2><ul class="plain">' + "".join(f"<li>{inline(text)}</li>" for text in lines_of(org.get("declare"))) + "</ul>")
        rows = [f'<tr><td class="center">{number}</td><td>{esc(role_name(entry.get("to")))}</td><td>{inline(entry.get("when"))}</td><td>{inline(entry.get("how"))}'
                f'{asks_html(data, entry, labels)}</td></tr>' for number, entry in enumerate([e for e in org.get("escalation") or [] if isinstance(e, dict)], 1)]
        if rows:
            overview += f'<h2 class="sec-h">{html.escape(labels["escalation"])}</h2>' + table(["", labels["who_called"], labels["when"], labels["how"]], rows, (40, 180, 320, 320))
        rows = [f'<tr><td>{inline(entry.get("audience"))}</td><td>{inline(entry.get("when"))}</td><td>{inline(entry.get("how"))}</td><td>{esc(role_name(entry.get("by")))}</td></tr>'
                for entry in org.get("comms") or [] if isinstance(entry, dict)]
        if rows:
            overview += f'<h2 class="sec-h">{html.escape(labels["comms"])}</h2>' + table([labels["audience"], labels["when"], labels["how"], labels["by"]], rows, (180, 300, 300, 140))
        if org.get("handoff"):
            overview += f'<h2 class="sec-h">{html.escape(labels["handoff"])}</h2><ul class="plain">' + "".join(f"<li>{inline(text)}</li>" for text in lines_of(org["handoff"])) + "</ul>"
        if isinstance(security, dict) and (security.get("evidence") or security.get("reports")):
            rows = [f'<tr><td>{inline(entry.get("what"))}</td><td>{rich(data, entry.get("where"), base)}</td><td>{inline(entry.get("keep"))}{asks_html(data, entry, labels)}</td></tr>'
                    for entry in security.get("evidence") or [] if isinstance(entry, dict)]
            overview += f'<h2 class="sec-h">{html.escape(labels["evidence"])}</h2><p class="note">{html.escape(labels["security_note"])}</p>' + table([labels["what"], labels["kept_where"], labels["keep"]], rows, (240, 320, 360))
            rows = [f'<tr><td>{inline(entry.get("to"))}</td><td>{inline(entry.get("within")) if entry.get("within") else html.escape(labels["undecided"])}</td><td>{esc(role_name(entry.get("by")))}</td>'
                    f'<td>{inline(entry.get("how"))}</td><td>{basis_html(data, entry, labels)}</td></tr>' for entry in security.get("reports") or [] if isinstance(entry, dict)]
            overview += f'<h2 class="sec-h">{html.escape(labels["reports"])}</h2>' + table([labels["report_to"], labels["within"], labels["by"], labels["how"], labels["basis"]], rows, (200, 150, 120, 260, 280))
        sections.append(("overview", labels["overview"], overview))

    # What could still be talked about, and what waits
    trace = []
    if waits:
        rows = [f'<tr><td class="code nowrap">{ident}</td><td><b>{inline(item.get("title", ""))}</b><span class="sub">'
                f'{inline(item.get("question") or item.get("summary") or "")}</span></td><td>{"<br>".join(esc(place_name(data, place, labels)) for place in dict.fromkeys(places) if place)}</td>'
                f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for ident, (item, places) in sorted(waits.items())]
        trace.append(f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} <span class="pill stage-draft">{len(rows)}</span></h2>'
                     f'<p class="note">{html.escape(labels["open_note"])}</p>'
                     + table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]], rows, (80, 300, 220, 150)) + "</div>")
    ideas = suggestions(data)
    trace.append(f'<h2 class="sec-h">{html.escape(labels["suggestions"])} <span class="cc">{len(ideas)}</span></h2><p class="note">{html.escape(labels["suggestions_note"])}</p>')
    if ideas:
        rows = [f'<tr><td>{html.escape(suggestion_text(data, entry, labels))}</td><td>{res_list(data, entry["resources"])}</td></tr>' for entry in ideas]
        trace.append(table([labels["suggestion"], labels["about"]], rows, (420, 480)))
    skipped = [entry for entry in project.get("skipped") or [] if isinstance(entry, dict)]
    if skipped:
        rows = [f'<tr><td>{res_list(data, entry.get("resources"))}</td><td>{inline(entry.get("reason"))}{asks_html(data, entry, labels)}</td><td class="nowrap">{inline(entry.get("by") or "")} {esc(entry.get("on") or "")}</td></tr>' for entry in skipped]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["skipped"])}</h2>' + table([labels["about"], labels["reason"], labels["decided_by"]], rows, (360, 420, 150)))
    history = [entry for entry in project.get("history") or [] if isinstance(entry, dict)]
    if history:
        rows = [f'<tr><td class="center">{number}</td><td class="center nowrap">{esc(entry.get("date"))}</td><td>{changed(entry.get("summary"))}</td>'
                f'<td class="center">{inline(entry.get("by", ""))}</td></tr>' for number, entry in enumerate(history, 1)]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["history"])}</h2>' + table([labels["version"], labels["date"], labels["change_text"], labels["by"]], rows, (50, 96, 320, 80)))
    sections.append(("trace", labels["trace"], "".join(trace)))

    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{len(waits)}</span>' if key == "trace" and waits else "") + "</button>" for key, title, _ in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>' for key, title, body in sections)
    state = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    if status == "confirmed":
        state += f' {inline(project.get("confirmed_by", ""))} {esc(project.get("confirmed_on", ""))}'
    meta = (f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project["summary"])}</dd>'
            f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>'
            f'<dt>{html.escape(labels["operates"])}</dt><dd class="wide">{inline((data["env"] or {}).get("title") or "")} · <code>{esc(production(data))}</code></dd>')
    return page(project["title"], html.escape(labels["document"]), project["lang"], meta, tabs, labels, f"<script>{JS}\n</script>\n")


def steps_md(data: dict, steps, labels: dict) -> list[str]:
    cell = lambda text: plain(data, text).replace("|", "\\|").replace("\n", " ")
    out = ["", f"| # | {labels['do']} | {labels['look']} | {labels['pass']} | {labels['else']} |", "|---|---|---|---|---|"]
    for number, entry in enumerate(expand(data, steps), 1):
        out.append(f"| {number} | [{cell(entry.get('where'))}] " + "<br>".join(cell(text) for text in lines_of(entry.get("do")))
                   + f" | {cell(entry.get('look'))} | {cell(entry.get('pass'))} | {cell(entry.get('else') or '')} |")
    return out + [""]


def render_scenario_md(data: dict, scenario: dict, labels: dict) -> str:
    roles, severities, role_name, sev_name, sev_pill = helpers(data, labels)
    kind = kind_of(scenario)
    objective = scenario.get("objective") if isinstance(scenario.get("objective"), dict) else None
    tested = scenario.get("tested") if isinstance(scenario.get("tested"), dict) else None
    out = [f"# {scenario['id']} {scenario.get('title')}", "", f"- {labels['status']}: {labels['state_' + state_of(scenario)]}"
           + (f" ({scenario.get('confirmed_by')} {scenario.get('confirmed_on')})" if state_of(scenario) == "confirmed" else ""), f"- {labels['kind']}: {labels['kind_' + kind]}"]
    if kind == "routine":
        out += [f"- {labels['without_it']}: {plain(data, scenario.get('without_it') or '')}", f"- {labels['when_done']}: {scenario.get('when') or ''}"]
        out += [f"- {labels['for_scenario']}: " + ", ".join(scenario_name(data, target) for target in scenario["for"])] if scenario.get("for") else []
    else:
        out += [f"- {labels['cause']}: {plain(data, scenario.get('cause') or '')}", f"- {labels['impact']}: {sev_name(scenario.get('severity'))}. {scenario.get('impact') or ''}",
                f"- {labels['noticed']}: " + "; ".join(way_text(data, way, labels) for way in ways(scenario))]
    out += [f"- {labels['about']}: " + ", ".join(res_name(data, key) for key in scenario["resources"])] if scenario.get("resources") else []
    out += [f"- {labels['by']}: {role_name(scenario.get('by'))}"]
    parts, waits = todo_of(data, scenario) if state_of(scenario) == "draft" else (0, [])
    if parts or waits:
        out += ["", f"## {labels['todo']}", ""]
        out += [f"- {labels['todo_parts']}: {parts}"] if parts else []
        out += [f"- {labels['todo_waits']}: {ident} " + str((data["register"].get(ident) or {}).get("question") or (data["register"].get(ident) or {}).get("title") or "")
                + f" ({labels['waiting_on']}: " + ", ".join(map(str, (data["register"].get(ident) or {}).get("waiting_on") or [])) + ")" for ident in waits]
    if kind != "routine" and scenario.get("confirm"):
        out += ["", f"## {labels['confirm']}", "", labels["confirm_note"], ""]
        out += [f"{number}. {plain(data, entry.get('look'))} ⇒ **{plain(data, entry.get('pass'))}**" for number, entry in enumerate([e for e in scenario.get("confirm") or [] if isinstance(e, dict)], 1)]
    out += ["", f"## {labels['before']}", ""]
    out += [f"- {labels['risk']}: {plain(data, scenario['risk'])}"] if scenario.get("risk") else []
    out += [f"- {labels['platform']}: {plain(data, scenario['platform'])}"] if scenario.get("platform") else []
    if objective:
        out.append(f"- {labels['objective']}: " + (f"{labels['rto']} {objective.get('rto')}, {labels['rpo']} {objective.get('rpo')}" if objective.get("rto") else labels["undecided"])
                   + f" ({objective.get('basis') or ' '.join(objective.get('decisions') or [])})")
    out += [f"- {labels[name]}: {scenario[name]}" for name in ("tools", "permissions") if scenario.get(name)]
    if scenario.get("steps"):
        out += ["", f"## {labels['response'] if kind != 'routine' else labels['steps']}"] + steps_md(data, scenario.get("steps"), labels)
        out += [f"- {labels['escalate']}: {role_name(scenario.get('escalate'))}"] if scenario.get("escalate") else []
    if lines_of(scenario.get("after")):
        out += ["", f"## {labels['after']}", ""] + [f"- {plain(data, text)}" for text in lines_of(scenario.get("after"))]
    out += ["", f"- {labels['basis']}: " + "; ".join(part for part in [str(scenario.get("basis") or ""), " ".join(scenario.get("requirements") or []), " ".join(scenario.get("decisions") or [])] if part)]
    if scenario.get("restores") or tested:
        out.append(f"- {labels['tested']}: " + (f"{tested['on']}, {tested.get('by')}, {tested.get('result')}" if tested else labels["never_tested"]))
    return "\n".join(out) + "\n"


def render_md(data: dict, labels: dict) -> str:
    project, org, security = data["project"], data["org"], data["security"]
    roles, severities, role_name, sev_name, sev_pill = helpers(data, labels)
    cell = lambda text: plain(data, text).replace("|", "\\|").replace("\n", " ")
    out = [f"# {project['title']}", "", project["summary"], "", f"- {labels['status']}: {labels['status_' + project.get('status', 'draft')]}",
           f"- {labels['operates']}: {(data['env'] or {}).get('title') or ''} ({production(data)})", "", f"## {labels['scenarios']}"]
    for kind in KINDS:
        found = [scenario for scenario in data["scenarios"] if kind_of(scenario) == kind]
        if not found:
            continue
        middle = [labels["when_done"], labels["for_scenario"]] if kind == "routine" else [labels["severity"], labels["impact"]]
        out += ["", f"### {labels['kind_' + kind]}", "", f"| {labels['id']} | {labels['scenario']} | {middle[0]} | {middle[1]} | {labels['about']} | {labels['status']} |", "|---|---|---|---|---|---|"]
        for scenario in found:
            ident = f"[{scenario['id']}](scenario/{scenario['id']}/{scenario['id']}.md)" if written(scenario) else scenario["id"]
            accepted = scenario.get("accepted") if isinstance(scenario.get("accepted"), dict) else {}
            raised = scenario.get("raised") if isinstance(scenario.get("raised"), dict) else {}
            note = f": {accepted.get('reason')} ({accepted.get('by') or ''} {accepted.get('on') or ''})" if state_of(scenario) == "accepted" else ""
            if state_of(scenario) == "candidate" and raised:
                note = f": {raised.get('why') or ''} ({raised.get('by') or ''} {raised.get('on') or ''})"
            if state_of(scenario) == "draft":
                parts, held = todo_of(data, scenario)
                note = "".join(f"; {text}" for text in ((f"{labels['todo_parts']}: {parts}" if parts else ""), (f"{labels['todo_waits']}: {', '.join(held)}" if held else "")) if text)
            cells = ([cell(scenario.get("when") or ""), ", ".join(map(str, scenario.get("for") or []))] if kind == "routine"
                     else [sev_name(scenario.get("severity")) if scenario.get("severity") else "", cell(scenario.get("impact") or "")])
            out.append(f"| {ident} | **{cell(scenario.get('title'))}**<br>{cell(scenario.get('cause') or scenario.get('without_it') or '')} | {cells[0]} | {cells[1]} | "
                       f"{', '.join(res_name(data, key) for key in scenario.get('resources') or [])} | {labels['state_' + state_of(scenario)]}{cell(note)} |")
    groups = by_ways(data, labels)
    if groups:
        out += ["", f"## {labels['diagnose']}", "", labels["diagnose_note"]]
        for texts, found in groups:
            out += ["", f"### {' / '.join(texts)}", ""]
            for scenario in found:
                out.append(f"- **{scenario['id']} {scenario.get('title')}**: " + "; ".join(f"{plain(data, entry.get('look'))} ⇒ {plain(data, entry.get('pass'))}" for entry in scenario.get("confirm") or [] if isinstance(entry, dict)))
        unknown = org.get("unknown") if isinstance(org.get("unknown"), dict) else {}
        if unknown:
            out += ["", f"- {labels['unknown']}: {unknown.get('within')}, {role_name(unknown.get('to'))}. {unknown.get('then')}"]
    if roles or severities:
        out += ["", f"## {labels['overview']}", "", f"### {labels['roles']}", ""]
        out += [f"- **{entry.get('name')}**" + (f" ({labels['leads']})" if entry.get("leads") else "") + f": {entry.get('who')}. {entry.get('duty')}" for entry in roles.values()]
        out += ["", f"### {labels['severities']}", ""] + [f"- **{entry.get('name')}**: {entry.get('criteria')} {entry.get('response')} {entry.get('update') or ''}" for entry in severities.values()]
        if lines_of(org.get("declare")):
            out += ["", f"### {labels['declare']}", ""] + [f"- {text}" for text in lines_of(org.get("declare"))]
        out += ["", f"### {labels['escalation']}", ""] + [f"{number}. {role_name(entry.get('to'))}: {entry.get('when')}. {entry.get('how')}" for number, entry in enumerate([e for e in org.get("escalation") or [] if isinstance(e, dict)], 1)]
        out += ["", f"### {labels['comms']}", ""] + [f"- {entry.get('audience')}: {entry.get('when')}. {entry.get('how')} ({role_name(entry.get('by'))})" for entry in org.get("comms") or [] if isinstance(entry, dict)]
        if org.get("handoff"):
            out += ["", f"### {labels['handoff']}", ""] + [f"- {text}" for text in lines_of(org["handoff"])]
        if isinstance(security, dict) and security.get("reports"):
            out += ["", f"### {labels['evidence']}", ""] + [f"- {entry.get('what')}: {plain(data, entry.get('where'))}. {entry.get('keep')}" for entry in security.get("evidence") or [] if isinstance(entry, dict)]
            out += ["", f"### {labels['reports']}", ""] + [f"- {entry.get('to')}: {entry.get('within') or labels['undecided']}, {role_name(entry.get('by'))}, {entry.get('how')} ({entry.get('basis') or ' '.join(entry.get('decisions') or [])})"
                                                            for entry in security.get("reports") or [] if isinstance(entry, dict)]
    ideas = suggestions(data)
    if ideas:
        out += ["", f"## {labels['suggestions']}", "", labels["suggestions_note"], ""] + [f"- {suggestion_text(data, entry, labels)}: {', '.join(entry['resources'])}" for entry in ideas]
    waits = all_waiting(data)
    if waits:
        out += ["", f"## {labels['open_title']}", ""] + [f"- {ident} {item.get('title', '')}: {item.get('question') or ''} ({labels['waiting_on']}: {', '.join(map(str, item.get('waiting_on') or []))})"
                                                         for ident, (item, _) in sorted(waits.items())]
    history = [entry for entry in project.get("history") or [] if isinstance(entry, dict)]
    if history:
        out += ["", f"## {labels['history']}", ""] + [f"- {entry.get('date')} {entry.get('summary')} ({entry.get('by', '')})" for entry in history]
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
    parser.add_argument("root", help="the folder of the operation scenarios, normally docs/design/operation")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--next-id", action="store_true", help="print the next free scenario id")
    parser.add_argument("--suggest", action="store_true", help="list what the environment design suggests talking about and no scenario covers yet")
    parser.add_argument("--todo", action="store_true", help="list what each draft still lacks before it can be confirmed")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    name_ids(data, data.get("requirements"), data.get("register"))
    if args.next_id:
        numbers = [int(str(item["id"])[2:]) for item in data["scenarios"] if SCENARIO_ID.match(str(item.get("id") or ""))]
        print(f"S-{max(numbers, default=0) + 1:02d}")
        return
    if args.suggest:
        for entry in suggestions(data):
            hint = {"alarm": "what does it mean when this alarm fires?", "backup": "how is this backup used when it is needed?",
                    "resources": f"no scenario mentions these ({entry.get('area') or 'no area'}): what happens when one fails or is changed wrongly? Is it worth a scenario?"}[entry["what"]]
            print(f"{entry['what']}\t{', '.join(entry['resources'])}\t{hint}")
        return
    if args.todo:
        for scenario in data["scenarios"]:
            if state_of(scenario) == "draft":
                for text in gaps_of(data, scenario):
                    print(f"{scenario.get('id')}\t{text}")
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
    warnings += other_language(root, lang)
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    print("scenarios: " + ", ".join(f"{sum(1 for scenario in data['scenarios'] if state_of(scenario) == state)} {state}" for state in STATES))
    if args.check:
        return
    for name, text in (("operation.html", render(data, labels)), ("operation.md", render_md(data, labels))):
        (root / name).write_text(text, encoding="utf-8")
        print(f"wrote {root / name}")
    ready = [scenario for scenario in data["scenarios"] if written(scenario)]
    for scenario in ready:
        target = root / "scenario" / scenario["id"]
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{scenario['id']}.html").write_text(render_scenario(data, scenario, labels), encoding="utf-8")
        (target / f"{scenario['id']}.md").write_text(render_scenario_md(data, scenario, labels), encoding="utf-8")
    kept = {scenario["id"] for scenario in ready}
    for old in sorted((root / "scenario").iterdir()) if (root / "scenario").is_dir() else []:
        if old.is_dir() and SCENARIO_ID.match(old.name) and old.name not in kept:
            print(f"NOTE: {old} belongs to no scenario that is written any more; remove it if it is not needed", file=sys.stderr)
    print(f"wrote {len(ready)} scenario documents under {root / 'scenario'}")


if __name__ == "__main__":
    main()
