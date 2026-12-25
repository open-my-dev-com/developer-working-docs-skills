#!/usr/bin/env python3
"""Render the environment design of a system from its source.

    python3 render_spec.py docs/design/environment            # environment.html and environment.md
    python3 render_spec.py docs/design/environment --check    # validate only
    python3 render_spec.py docs/design/environment --next-id  # the next free build step id

The design says which areas of building an environment it covers, which environments exist, what every
resource is set to in each of them and why (down to each firewall rule and each permission), who gets in and how, in which order an environment is built and how each step is
checked, and how software is released into it. It is the source the infrastructure code follows:
a setting names the place in the code that implements it, and the document shows what the code
does not cover yet. Secrets are never written here, only where they are kept.

Standard library only.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
STEP_ID = re.compile(r"^B-\d{3,}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RESULTS = ("ok", "partial", "rolled_back")
# Everything building an environment touches. Each area is answered: designed here, not applicable, or covered elsewhere.
AREAS = ("accounts", "people", "service_auth", "network", "domain", "compute", "data", "external", "delivery", "monitoring",
         "workstation", "licence")
SCOPE_STATES = ("designed", "not_applicable", "elsewhere", "pending")     # pending: designed here, not yet; a draft may have it
SECRET_WORDS = re.compile(r"(password|passwd|secret|token|private[_ ]?key|api[_ ]?key|credential|비밀번호|비밀 ?키|パスワード|秘密鍵)", re.I)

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
.rowset{padding:6px 0; border-top:1px dashed var(--line)} .rowset:first-child{padding-top:0; border-top:0} .rowset .sub{margin-top:3px}
table.ops.rows th, table.ops.rows td code{white-space:nowrap; overflow-wrap:normal; word-break:normal}
.sub.link{overflow-wrap:anywhere; word-break:break-all} td.brk{overflow-wrap:anywhere} table td.code.nowrap{white-space:nowrap}
.envvals{display:grid; gap:2px}
.envvals > div{display:grid; grid-template-columns:minmax(84px,max-content) 1fr; gap:10px; align-items:baseline}
.envvals > div > span:first-child{font-size:12px; color:var(--muted)}
details.res td{overflow-wrap:anywhere}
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


def nodes_of(entries, found=None) -> dict:
    """Every node of an architecture environment, by key."""
    found = {} if found is None else found
    for node in entries if isinstance(entries, list) else []:
        if isinstance(node, dict):
            if node.get("key"):
                found[node["key"]] = node
            nodes_of(node.get("children"), found)
    return found


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json", {}) or {}
    data = {"root": root, "project": project, "problems": [], "requirements": {}, "register": {}, "arch": {}, "arch_root": None,
            "environments": read_json(source / "environments.json", []) or [], "resources": [],
            "scope": read_json(source / "scope.json", {}) or {}, "types": {},
            "access": read_json(source / "access.json", {}) or {}, "build": [], "runs": [],
            "deploy": read_json(source / "deploy.json", {}) or {}}
    build = read_json(source / "build.json", []) or []
    data["build"] = build.get("steps") or [] if isinstance(build, dict) else build
    data["runs"] = build.get("runs") or [] if isinstance(build, dict) else []
    for path in sorted((source / "types").glob("*.json")) if (source / "types").is_dir() else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("type"):
            item["_file"] = path.name
            data["types"][item["type"]] = item
        else:
            data["problems"].append(f"{path}: must hold an object with 'type'")
    for path in sorted((source / "resources").rglob("*.json")) if (source / "resources").is_dir() else []:
        item = read_json(path)
        if isinstance(item, dict):
            item["_file"] = path.relative_to(source / "resources").as_posix()
            data["resources"].append(item)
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
    base = find_root(root, str(project.get("architecture_root") or "docs/design/architecture"))
    data["arch_root"] = base
    if base:
        infra = read_json(base / "source" / "infrastructure.json", {}) or {}
        for env in infra.get("environments") or [] if isinstance(infra, dict) else []:
            if isinstance(env, dict) and env.get("key"):
                data["arch"][env["key"]] = {"env": env, "nodes": nodes_of(env.get("nodes"))}
    apply_common(data)
    return data


def apply_common(data: dict) -> None:
    """A setting project.json answers once under 'common' holds on every resource whose type has that argument.

    A resource adds only what is its own (the `Name` among the tags): the two are put together here, so that every check
    and every reader of the code sees the whole value, while the document says the common part once."""
    common = data["project"].get("common") if isinstance(data.get("project"), dict) else None
    if not isinstance(common, dict):
        return
    for resource in data["resources"]:
        if resource.get("type") not in data["types"] or not isinstance(resource.setdefault("args", {}), dict):
            continue
        has = {entry.get("key") for entry in data["types"][resource["type"]].get("arguments") or [] if isinstance(entry, dict)}
        for key, shared in common.items():
            if key not in has or not isinstance(shared, dict):
                continue
            own = resource["args"].get(key)
            if own is None:
                resource["args"][key] = dict(shared, _common=True, _own=None)
            elif isinstance(own, dict) and isinstance(own.get("value"), dict) and isinstance(shared.get("value"), dict):
                merged = dict(own, value={**shared["value"], **own["value"]}, _common=True, _own=own["value"])
                for name in ("basis", "requirements", "decisions"):
                    if not any(own.get(other) for other in ("basis", "requirements", "decisions")) and shared.get(name):
                        merged[name] = shared[name]
                merged["_basis_own"] = any(own.get(other) for other in ("basis", "requirements", "decisions"))
                resource["args"][key] = merged


def waiting(data: dict, holder: dict) -> list[dict]:
    return [data["register"][ident] for ident in holder.get("decisions") or []
            if (data["register"].get(ident) or {}).get("status") == "waiting"]


def env_keys(data: dict) -> list[str]:
    return [env["key"] for env in data["environments"] if isinstance(env, dict) and env.get("key")]


def envs_of(data: dict, resource: dict) -> list[str]:
    """The environments a resource exists in."""
    every = env_keys(data)
    return [env for env in every if env in resource["environments"]] if isinstance(resource.get("environments"), list) else every


def arguments_of(data: dict, resource: dict) -> list[dict]:
    kind = data["types"].get(resource.get("type")) or {}
    return [entry for entry in kind.get("arguments") or [] if isinstance(entry, dict) and entry.get("key")]


def answers_of(resource: dict):
    """The answers a resource gives, as (argument key, answer)."""
    for key, answer in (resource.get("args") or {}).items():
        if isinstance(answer, dict):
            yield key, answer


def kind_of(answer: dict) -> str:
    """How an argument is answered."""
    for name in ("secret", "na", "rows", "refs", "ref", "values", "value"):
        if answer.get(name) is not None:
            return name
    if answer.get("default"):
        return "default"
    return "open"


def value_in(answer: dict, env: str):
    """What an argument is in one environment: its own value there, or the one common to all."""
    values = answer.get("values")
    if isinstance(values, dict) and env in values:
        return values[env]
    return answer.get("value")


def refs_in(value) -> list[str]:
    """Every resource an answer, a row or a cell points to."""
    found = []
    if isinstance(value, dict):
        if isinstance(value.get("ref"), str):
            found.append(value["ref"])
        found += [ref for ref in value.get("refs") or [] if isinstance(ref, str)]
        for key, inner in value.items():
            if key not in ("ref", "refs"):
                found += refs_in(inner)
    elif isinstance(value, list):
        for inner in value:
            found += refs_in(inner)
    return found


TOKEN = re.compile(r"\$\{([a-z][a-z0-9_]*)(?:\.([A-Za-z0-9_\[\]\"]+))?\}")
PLACEHOLDER = re.compile(r"<[A-Za-z][^<>]{0,40}>")
BUILT_IN_TOKENS = ("env",)


def strings_in(value):
    """Every string inside a value, however deep."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for inner in value.values():
            yield from strings_in(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from strings_in(inner)


def payload(answer: dict):
    """The parts of an answer that end up in what is built (not the reasons around them)."""
    for name in ("value", "values"):
        if answer.get(name) is not None:
            yield answer[name]
    for row in answer.get("rows") or []:
        if isinstance(row, dict):
            yield {key: cell for key, cell in row.items() if key not in ("basis", "requirements", "decisions", "environments", "note")}


def token_refs(data: dict, answer: dict) -> tuple[list[str], list[str], list[str]]:
    """In the values of an answer: resources referred to as ${key.attr}, tokens that resolve to nothing, and loose placeholders."""
    declared = set((data["project"].get("tokens") or {})) | set(BUILT_IN_TOKENS)
    keys = {resource.get("key") for resource in data["resources"]}
    found, unknown, loose = [], [], []
    for part in payload(answer):
        for text in strings_in(part):
            loose += PLACEHOLDER.findall(text)
            for match in TOKEN.finditer(text):
                name, attr = match.group(1), match.group(2)
                if attr and name in keys:
                    found.append(name)
                elif not attr and name in declared:
                    continue
                else:
                    unknown.append(match.group(0))
    return found, unknown, loose


def points_to(data: dict, resource: dict) -> set[str]:
    """Every other resource this one needs to exist first."""
    found = set(resource.get("depends_on") or [])
    for _, answer in answers_of(resource):
        found.update(refs_in(answer))
        found.update(token_refs(data, answer)[0])
    found.discard(resource.get("key"))
    return found


def attrs_used(data: dict) -> dict[str, dict[str, list[str]]]:
    """For every resource: the attributes other resources use, each with the resources that use it."""
    found: dict[str, dict[str, list[str]]] = {}

    def note(target, attr, user):
        users = found.setdefault(target, {}).setdefault(str(attr), [])
        if user not in users and user != target:
            users.append(user)

    def walk(value, user):
        if isinstance(value, dict):
            if value.get("attr"):
                for target in ([value["ref"]] if isinstance(value.get("ref"), str) else []) + [ref for ref in value.get("refs") or [] if isinstance(ref, str)]:
                    note(target, value["attr"], user)
            for inner in value.values():
                walk(inner, user)
        elif isinstance(value, list):
            for inner in value:
                walk(inner, user)

    keys = {resource.get("key") for resource in data["resources"]}
    for resource in data["resources"]:
        for _, answer in answers_of(resource):
            walk(answer, resource.get("key"))
            for part in payload(answer):
                for text in strings_in(part):
                    for match in TOKEN.finditer(text):
                        if match.group(2) and match.group(1) in keys:
                            note(match.group(1), match.group(2), resource.get("key"))
    return found


def cycle_in(graph: dict[str, set[str]]) -> list[str]:
    """One cycle of the graph as a list of keys, or nothing."""
    state: dict[str, int] = {}
    stack: list[str] = []

    def visit(node: str) -> list[str]:
        state[node] = 1
        stack.append(node)
        for other in sorted(graph.get(node, ())):
            if state.get(other) == 1:
                return stack[stack.index(other):] + [other]
            if other in graph and state.get(other) is None:
                found = visit(other)
                if found:
                    return found
        stack.pop()
        state[node] = 2
        return []

    for node in sorted(graph):
        if state.get(node) is None:
            found = visit(node)
            if found:
                return found
    return []


def root_of(data: dict, resource: dict) -> str | None:
    """The code root a resource is created in, from its 'code' (root/file: address)."""
    place = str(resource.get("code") or "").split(":")[0].strip()
    roots = [str(root.get("key")) for root in ((data["project"].get("code") or {}).get("roots") or []) if isinstance(root, dict)]
    return next((root for root in roots if place == root or place.startswith(root + "/")), None)


def step_of(data: dict) -> dict[str, str]:
    """Which build step creates which resource: by the code root the step runs, or by the resources it names."""
    found: dict[str, str] = {}
    for step in data["build"]:
        if not isinstance(step, dict):
            continue
        made = list(step.get("creates") or [])
        if step.get("root"):
            made += [resource["key"] for resource in data["resources"] if resource.get("key") and root_of(data, resource) == step["root"]]
        for key in made:
            found.setdefault(key, step.get("id"))
    return found


def holders(data: dict):
    """Everything that can carry requirements and decisions, with where it is."""
    for env in data["environments"]:
        if isinstance(env, dict):
            yield env, f'environment {env.get("key")}'
    for area, entry in (data["scope"] or {}).items() if isinstance(data["scope"], dict) else []:
        if isinstance(entry, dict):
            yield entry, f"scope {area}"
    for resource in data["resources"]:
        yield resource, f'{resource.get("key")}'
        for key, answer in answers_of(resource):
            yield answer, f'{resource.get("key")}.{key}'
            for number, row in enumerate(answer.get("rows") or [], 1):
                if isinstance(row, dict):
                    yield row, f'{resource.get("key")}.{key}#{number}'
    for rule in (data["access"].get("rules") or []) if isinstance(data["access"], dict) else []:
        if isinstance(rule, dict):
            yield rule, f'access {rule.get("role")}'
    for step in data["build"]:
        if isinstance(step, dict):
            yield step, str(step.get("id"))
    for target in (data["deploy"].get("targets") or []) if isinstance(data["deploy"], dict) else []:
        if isinstance(target, dict):
            yield target, f'deploy {target.get("key")}'


def based(holder: dict) -> bool:
    return bool(holder.get("basis") or holder.get("requirements") or holder.get("decisions"))


def unanswered(data: dict, resource: dict) -> tuple[list[dict], list[dict]]:
    """Arguments of the type the resource does not answer: (those that must be answered, those the agreed default covers)."""
    given = dict(answers_of(resource))
    must, covered = [], []
    for entry in arguments_of(data, resource):
        if entry["key"] in given or entry.get("deprecated"):
            continue
        (must if entry.get("required") or entry.get("security") or entry.get("condition") else covered).append(entry)
    return must, covered


def all_waiting(data: dict) -> dict[str, tuple[dict, list[str]]]:
    found: dict[str, tuple[dict, list[str]]] = {}
    for holder, where in list(holders(data)) + [(data["project"], "")]:
        for item in waiting(data, holder):
            found.setdefault(item["id"], (item, []))[1].append(where)
    return found


def place_name(data: dict, where: str, labels: dict) -> str:
    """Where something waits, as the reader finds it in the document: the name of the part, not the key of the source."""
    first, _, rest = where.partition(" ")
    if first == "environment":
        env = next((item for item in data["environments"] if isinstance(item, dict) and item.get("key") == rest), {})
        return f"{labels['environment']}: {env.get('name') or (data['arch'].get(rest) or {}).get('env', {}).get('name') or rest}"
    if first == "scope":
        return f"{labels['scope']}: {labels.get('area_' + rest, rest)}"
    if first == "access":
        roles = (data["access"].get("roles") or []) if isinstance(data["access"], dict) else []
        return f"{labels['access']}: " + str(next((role.get("name") for role in roles if isinstance(role, dict) and role.get("key") == rest), rest))
    if first == "deploy":
        targets = (data["deploy"].get("targets") or []) if isinstance(data["deploy"], dict) else []
        return f"{labels['deploy']}: " + str(next((target.get("name") for target in targets if isinstance(target, dict) and target.get("key") == rest), rest))
    step = next((item for item in data["build"] if isinstance(item, dict) and str(item.get("id")) == where), None)
    if step:
        return f"{where} {step.get('title') or ''}".strip()
    return setting_names(data).get(where.partition("#")[0], where)


SETTING_REF = re.compile(r"\{([a-z][a-z0-9_]*)(?:\.([a-z][a-z0-9_]*))?\}")


def operations(step: dict) -> list[dict]:
    """The operations of a build step, each as {do, where, expect}."""
    return [entry if isinstance(entry, dict) else {"do": str(entry)} for entry in step.get("steps") or [] if entry]


def setting_names(data: dict) -> dict[str, str]:
    found = {}
    for resource in data["resources"]:
        title = title_of(data, resource)
        found[str(resource.get("key"))] = title
        for entry in arguments_of(data, resource):
            found[f'{resource.get("key")}.{entry["key"]}'] = f'{title}: {entry["key"]}'
    return found


def with_settings(text, known: dict[str, str]) -> str:
    """Text of a step, with {resource.setting} shown as the name of that setting."""
    out, last = [], 0
    text = str(text if text is not None else "")
    for match in SETTING_REF.finditer(text):
        out.append(inline(text[last:match.start()]))
        key = match.group(1) + (f".{match.group(2)}" if match.group(2) else "")
        out.append(f'<span class="setref" title="{esc(key)}">{html.escape(known.get(key, key))}</span>')
        last = match.end()
    out.append(inline(text[last:]))
    return "".join(out)


LONG = 300


def lines_of(value) -> list[str]:
    """A text given as one string or as a list of them."""
    return [str(entry) for entry in value] if isinstance(value, list) else ([str(value)] if value not in (None, "") else [])


def too_long(data: dict) -> list[str]:
    """Paragraphs that list many things in one run of text: nobody reads those, and a change to one of them cannot be seen."""
    found = []

    def look(place, value):
        for text in lines_of(value):
            if len(text) > LONG and not (text.startswith("`") and text.endswith("`") and text.count("`") == 2):
                found.append(f"{place}: {len(text)} characters in one paragraph. Say it in one sentence and give the particulars one by one "
                             "('items' with 'name' and 'value' where the entry takes them, a list instead of one string for 'do', or separate entries)")

    project = data["project"]
    code = project.get("code") if isinstance(project.get("code"), dict) else {}
    for name in ("state", "environments", "accounts", "between_roots"):
        entry = code.get(name) if isinstance(code.get(name), dict) else {}
        look(f"project.json code.{name}.how", entry.get("how"))
        look(f"project.json code.{name}.basis", entry.get("basis"))
        for item in entry.get("items") or []:
            look(f"project.json code.{name} item '{item.get('name')}'", item.get("value") if isinstance(item, dict) else item)
    naming = project.get("naming") if isinstance(project.get("naming"), dict) else {}
    look("project.json naming.rule", naming.get("rule"))
    for item in naming.get("items") or []:
        look(f"project.json naming item '{item.get('name')}'", item.get("value") if isinstance(item, dict) else item)
    for name, token in (project.get("tokens") or {}).items():
        look(f"project.json tokens.{name}.how", token.get("how") if isinstance(token, dict) else None)
    for resource in data["resources"]:
        look(f"{resource.get('key')}: note", resource.get("note"))
        for key, answer in answers_of(resource):
            look(f"{resource.get('key')}.{key}: basis", answer.get("basis"))
            look(f"{resource.get('key')}.{key}: na", answer.get("na"))
    for step in data["build"]:
        for name in ("does", "check", "basis"):
            look(f"build.json {step.get('id')}: {name}", step.get(name))
        for number, entry in enumerate(operations(step), 1):
            for name in ("where", "do", "expect"):
                look(f"build.json {step.get('id')} operation {number}: {name}", entry.get(name))
    for target in (data["deploy"].get("targets") or []) if isinstance(data["deploy"], dict) else []:
        for name in ("how", "steps", "check", "rollback"):
            look(f"deploy.json {target.get('key')}: {name}", target.get(name))
    return found


def items_html(entry: dict) -> str:
    rows = [item for item in entry.get("items") or [] if isinstance(item, dict)]
    if not rows:
        return ""
    return ('<table class="items"><tbody>' + "".join(f'<tr><th>{inline(item.get("name"))}</th><td>{inline(item.get("value"))}</td></tr>' for item in rows)
            + "</tbody></table>")


def named(text, known: dict[str, str]) -> str:
    """Plain text of a step, with {resource} written as its title and key."""
    return SETTING_REF.sub(lambda match: (lambda key: f"{known[key]} ({key})" if key in known else match.group(0))(
        match.group(1) + (f".{match.group(2)}" if match.group(2) else "")), str(text if text is not None else ""))


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    status = project.get("status", "draft")
    if status not in STATUSES:
        errors.append(f"project.json: 'status' must be one of {', '.join(STATUSES)}")
    if not data["arch_root"]:
        errors.append("the system architecture (docs/design/architecture) is missing: the environments and the resources that are set "
                      "up come from its infrastructure. Design it with write-system-architecture-html first")
    envs = env_keys(data)
    if not envs:
        errors.append("environments.json lists the environments, each by the key it has in the architecture")
    seen = set()
    for env in data["environments"]:
        key = env.get("key") if isinstance(env, dict) else None
        if not key or key in seen:
            errors.append(f"environments.json: '{key}': every environment has a key, once")
            continue
        seen.add(key)
        if data["arch"] and key not in data["arch"]:
            errors.append(f"environments.json: '{key}' is not an environment of the architecture ({', '.join(data['arch']) or 'none'}). "
                          "An environment the architecture does not have is a gap there: add it to the architecture first")
        for name in ("users", "data"):
            if not env.get(name):
                errors.append(f"environments.json {key}: '{name}' is required (who uses it; what data it holds)")
    every_node = {key for found in data["arch"].values() for key in found["nodes"]}

    def refs(holder: dict, where: str) -> None:
        for req in holder.get("requirements") or []:
            if not REQ_ID.match(str(req)):
                errors.append(f"{where}: '{req}' is not a requirement id")
            elif data["requirements"] and req not in data["requirements"]:
                errors.append(f"{where}: requirement {req} does not exist")
            elif (data["requirements"].get(req) or {}).get("status") == "retired":
                errors.append(f"{where}: requirement {req} is retired")
        for ref in holder.get("decisions") or []:
            entry = data["register"].get(ref)
            if data["register"] and not entry:
                errors.append(f"{where}: {ref} is not in the decision register")

    for holder, where in holders(data):
        refs(holder, where)
    refs(project, "project.json")
    scope = data["scope"] if isinstance(data["scope"], dict) else {}
    used_areas = {resource.get("area") for resource in data["resources"]}
    for area in AREAS:
        entry = scope.get(area)
        if not isinstance(entry, dict) or entry.get("state") not in SCOPE_STATES:
            errors.append(f"scope.json: '{area}' is not answered. Every area is one of: designed (here), not_applicable (with 'reason'), "
                          "elsewhere (with 'where'), pending (designed here, later). Ask the user; do not leave an area out because nobody mentioned it")
            continue
        if entry["state"] == "not_applicable" and not entry.get("reason"):
            errors.append(f"scope.json {area}: not applicable needs 'reason'")
        if entry["state"] == "elsewhere" and not entry.get("where"):
            errors.append(f"scope.json {area}: covered elsewhere needs 'where' (the document or the rule that covers it)")
        if entry["state"] == "designed" and area not in used_areas \
                and not (area == "people" and (data["access"] or {}).get("roles")) and not (area == "delivery" and (data["deploy"] or {}).get("targets")):
            errors.append(f"scope.json {area}: said to be designed here, but no resource has \"area\": \"{area}\"")
    for area in set(scope) - set(AREAS):
        errors.append(f"scope.json: '{area}' is not an area ({', '.join(AREAS)})")
    naming = project.get("naming")
    if not (isinstance(naming, dict) and naming.get("rule") and (naming.get("basis") or naming.get("decisions"))):
        errors.append("project.json: 'naming' gives the rule resources are named by ('rule', an 'example', and its 'basis'): names are "
                      "settled once, before the first resource is named")
    keys = {resource.get("key") for resource in data["resources"]}
    seen_keys = set()
    for name, kind in data["types"].items():
        where = f"types/{kind.get('_file')}"
        source = kind.get("source") if isinstance(kind.get("source"), dict) else {}
        if not (source.get("ref") and DATE.match(str(source.get("on") or ""))):
            errors.append(f"{where}: 'source' says where the list of arguments was read ('ref': the page or document) and when ('on'). "
                          "A checklist written from memory is not a checklist")
        reviewed = kind.get("reviewed") if isinstance(kind.get("reviewed"), dict) else {}
        if not (reviewed.get("by") and DATE.match(str(reviewed.get("on") or ""))):
            errors.append(f"{where}: 'reviewed' says who went through the arguments and decided which are security-relevant, and when "
                          "('by', 'on'). The marking a tool proposes is only a first pass")
        entries = kind.get("arguments")
        if not isinstance(entries, list) or not entries or any(not (isinstance(entry, dict) and entry.get("key")) for entry in entries):
            errors.append(f"{where}: 'arguments' lists every argument of the type, each with 'key'")
    for resource in data["resources"]:
        key = resource.get("key")
        where = f"resources/{resource.get('_file')}"
        if not key or not KEY.match(str(key)) or key in seen_keys:
            errors.append(f"{where}: 'key' must be lowercase and used once")
            continue
        seen_keys.add(key)
        if resource.get("area") not in AREAS:
            errors.append(f"{where}: 'area' is one of {', '.join(AREAS)}")
        elif (scope.get(resource["area"]) or {}).get("state") in ("not_applicable", "elsewhere"):
            errors.append(f"{where}: is in the area '{resource['area']}', which scope.json says is not designed here")
        if not resource.get("title"):
            errors.append(f"{where}: 'title' says in a few words what the resource is")
        if resource.get("type") not in data["types"]:
            errors.append(f"{where}: its type '{resource.get('type')}' has no checklist under types/. Write the checklist from the "
                          "tool's or platform's own documentation first (checklist.py from-doc reads a Terraform provider page)")
            continue
        if isinstance(resource.get("environments"), list) and set(resource["environments"]) - set(envs):
            errors.append(f"{where}: 'environments' holds keys of environments.json")
        node = resource.get("node")
        if node and every_node and node not in every_node:
            errors.append(f"{where}: 'node' names '{node}', which is not a node of the architecture's infrastructure")
        if not node and not resource.get("outside"):
            errors.append(f"{where}: say which node of the architecture it realises ('node'), or in 'outside' why it is built without "
                          "being part of the architecture's diagram")
        present = envs_of(data, resource)
        known = {entry["key"]: entry for entry in arguments_of(data, resource)}
        for name, answer in answers_of(resource):
            place = f"{where} {name}"
            entry = known.get(name)
            if not entry:
                errors.append(f"{place}: is not an argument of {resource['type']} (see types/{data['types'][resource['type']].get('_file')})")
                continue
            how = kind_of(answer)
            if how == "open":
                if not waiting(data, answer):
                    errors.append(f"{place}: gives no answer. One of: 'value', 'values' (per environment), 'ref' or 'refs' (another "
                                  "resource of this design), 'rows', 'secret', 'na' (why it does not apply), 'default': true (the "
                                  "platform's default is kept), or 'decisions' naming the open entry it waits for")
                continue
            if how == "secret":
                if answer.get("value") is not None or answer.get("values"):
                    errors.append(f"{place}: a secret is never written here. Remove the value")
                if not (isinstance(answer["secret"], dict) and answer["secret"].get("kept_in")):
                    errors.append(f"{place}: 'secret' says where the value is kept: {{\"kept_in\": \"...\"}}")
            elif how in ("value", "values") and SECRET_WORDS.search(name) and not answer.get("not_secret") \
                    and any(isinstance(value, str) and value for value in [answer.get("value")] + list((answer.get("values") or {}).values())):
                errors.append(f"{place}: looks like a secret with its value written out. Replace the value with "
                              "\"secret\": {\"kept_in\": \"...\"}, or set \"not_secret\": true when it is not one")
            if how == "values":
                values = answer["values"]
                if not isinstance(values, dict) or set(values) - set(envs):
                    errors.append(f"{place}: 'values' gives the value per environment, by the keys {', '.join(envs)}")
                elif set(values) - set(present):
                    errors.append(f"{place}: gives a value for {', '.join(sorted(set(values) - set(present)))}, where the resource does not exist "
                                  "('environments' of the resource)")
                else:
                    missing = [env for env in present if env not in values and answer.get("value") is None]
                    if missing and not waiting(data, answer):
                        errors.append(f"{place}: has no value for {', '.join(missing)}. Give it, or name in 'decisions' the open entry it waits for")
            if how == "default" and entry.get("required"):
                errors.append(f"{place}: is required and cannot be left at a default")
            if how == "na" and entry.get("required"):
                errors.append(f"{place}: is required by the type and cannot be 'not applicable'")
            if how == "rows":
                fields = {field["key"]: field for field in entry.get("fields") or [] if isinstance(field, dict)}
                if not isinstance(answer["rows"], list):
                    errors.append(f"{place}: 'rows' is a list, one entry per rule or block")
                for number, row in enumerate(answer["rows"] if isinstance(answer["rows"], list) else [], 1):
                    spot = f"{place} row {number}"
                    if not isinstance(row, dict):
                        errors.append(f"{spot}: must be an object")
                        continue
                    cells = {field: value for field, value in row.items() if field not in ("basis", "requirements", "decisions", "environments", "note")}
                    if fields:
                        for field in set(cells) - set(fields):
                            errors.append(f"{spot}: '{field}' is not a field of {name}")
                        for field, spec in fields.items():
                            if spec.get("required") and field not in cells:
                                errors.append(f"{spot}: '{field}' is required")
                    if not based(row):
                        errors.append(f"{spot}: say what the row rests on: 'basis', 'requirements' or 'decisions'")
                    if set(row.get("environments") or []) - set(envs):
                        errors.append(f"{spot}: 'environments' holds keys of environments.json")
            elif how in ("value", "values", "ref", "refs", "secret") and not based(answer):
                errors.append(f"{place}: say what it rests on: 'basis' (who said it, the customer's standard and its section, the vendor's "
                              "documentation), 'requirements' or 'decisions'. A value nobody can account for is not a design")
            elif how == "default" and entry.get("security") and not based(answer):
                errors.append(f"{place}: is security-relevant; keeping the default is a decision and needs its 'basis'")
            if how in ("ref", "refs") and not answer.get("attr"):
                errors.append(f"{place}: a reference says which attribute of the other resource is used ('attr': id, arn, name, ...), "
                              "as the tool's documentation names it. Whoever builds must not have to choose")
            for row in answer.get("rows") or []:
                for field, cell_value in (row.items() if isinstance(row, dict) else []):
                    if isinstance(cell_value, dict) and (cell_value.get("ref") or cell_value.get("refs")) and not cell_value.get("attr"):
                        errors.append(f"{place} {field}: a reference says which attribute of the other resource is used ('attr')")
            _, unknown, loose = token_refs(data, answer)
            for token in unknown:
                errors.append(f"{place}: {token} resolves to nothing. Inside a value, ${{resource.attribute}} names an attribute of a resource "
                              "of this design, ${env} the key of the environment, and ${name} a token declared under 'tokens' in project.json")
            for mark in sorted(set(loose)):
                errors.append(f"{place}: '{mark}' is a placeholder. A value is written so that it can be used as it stands: the actual value, "
                              "${resource.attribute} for something another resource provides, or a declared token")
            for ref in refs_in(answer):
                if ref not in keys:
                    errors.append(f"{place}: refers to '{ref}', which is not a resource of this design. Everything a resource is "
                                  "attached to is designed here too, or is named by a value with its basis when it belongs to someone else")
                elif ref == key and name not in ("ingress", "egress"):
                    errors.append(f"{place}: refers to itself")
        for other in resource.get("depends_on") or []:
            if other not in keys:
                errors.append(f"{where}: 'depends_on' names '{other}', which is not a resource of this design")
        cycle_rule = resource.get("lifecycle")
        if cycle_rule is not None and not (isinstance(cycle_rule, dict) and based(cycle_rule)):
            errors.append(f"{where}: 'lifecycle' (ignore_changes, prevent_destroy, create_before_destroy) needs its 'basis'")
        must, covered = unanswered(data, resource)
        if must:
            errors.append(f"{where}: does not answer {len(must)} argument(s) that are required, required under a condition, or security-relevant: "
                          + ", ".join(entry["key"] for entry in must) + ". Ask about each; none of them is left to a default silently")
        agreed = resource.get("defaults_agreed")
        if covered and not (isinstance(agreed, dict) and agreed.get("by") and DATE.match(str(agreed.get("on") or ""))):
            errors.append(f"{where}: {len(covered)} other argument(s) are not answered (" + ", ".join(entry["key"] for entry in covered[:8])
                          + ("..." if len(covered) > 8 else "") + "). Go through them with the user: answer what matters, and record in "
                          "'defaults_agreed' ('by', 'on') that the rest stays at the platform's default")
    access = data["access"] if isinstance(data["access"], dict) else {}
    roles = {role.get("key") for role in access.get("roles") or [] if isinstance(role, dict)}
    for role in access.get("roles") or []:
        if not (isinstance(role, dict) and role.get("key") and role.get("name")):
            errors.append("access.json: a role needs 'key' and 'name'")
    for rule in access.get("rules") or []:
        if not isinstance(rule, dict) or rule.get("role") not in roles:
            errors.append(f"access.json: a rule names a role of 'roles'; got {rule.get('role') if isinstance(rule, dict) else rule}")
            continue
        if set(rule.get("environments") or []) - set(envs):
            errors.append(f"access.json {rule['role']}: 'environments' holds keys of environments.json")
        for name in ("can", "how"):
            if not rule.get(name):
                errors.append(f"access.json {rule['role']}: '{name}' is required (what they can do; how they get in)")
    ids = [step.get("id") for step in data["build"] if isinstance(step, dict)]
    for step in data["build"]:
        ident = step.get("id") if isinstance(step, dict) else None
        if not ident or not STEP_ID.match(str(ident)) or ids.count(ident) > 1:
            errors.append(f"build.json: '{ident}': a step id looks like B-010 and is used once")
            continue
        for name in ("title", "does", "check"):
            if not step.get(name):
                errors.append(f"build.json {ident}: '{name}' is required" + (" (how it is known that the step worked)" if name == "check" else ""))
        if set(step.get("environments") or []) - set(envs):
            errors.append(f"build.json {ident}: 'environments' holds keys of environments.json")
        done = operations(step)
        if not step.get("code") and not done:
            errors.append(f"build.json {ident}: a step that is done by hand lists its operations in 'steps', one operation each "
                          "(where it is done, what is done, what is seen afterwards); a step run by code names the command in 'code'")
        known = setting_names(data)
        for number, entry in enumerate(done, 1):
            if not entry.get("do"):
                errors.append(f"build.json {ident} operation {number}: needs 'do'")
            for text in (entry.get("where"), entry.get("do"), entry.get("expect")):
                for match in SETTING_REF.finditer(str(text or "")):
                    name = match.group(1) + (f".{match.group(2)}" if match.group(2) else "")
                    if name not in known:
                        errors.append(f"build.json {ident} operation {number}: {{{name}}} is not a resource or an argument of the design")
        for need in step.get("needs") or []:
            if need not in ids:
                errors.append(f"build.json {ident}: needs {need}, which is not a step")
            elif ids.index(need) > ids.index(ident):
                errors.append(f"build.json {ident}: needs {need}, which comes later. The steps are listed in the order they are done")
    graph = {resource["key"]: points_to(data, resource) & keys for resource in data["resources"] if resource.get("key") and resource.get("type") in data["types"]}
    loop = cycle_in(graph)
    if loop:
        errors.append("resources refer to each other in a circle and cannot be created in any order: " + " -> ".join(loop)
                      + ". Break the circle in the design (rules that connect two groups are usually resources of their own)")
    code = project.get("code") if isinstance(project.get("code"), dict) else None
    addresses: dict[str, str] = {}
    for resource in data["resources"]:
        place = str(resource.get("code") or "").strip()
        if place and not resource.get("no_code"):
            if place in addresses:
                errors.append(f"resources/{resource.get('_file')}: 'code' {place} is also the address of {addresses[place]}. Every resource has "
                              "its own address, including the instance key when several are made from one block (aws_subnet.app[\"a\"])")
            addresses[place] = str(resource.get("key"))
    if not code and any(resource.get("code") for resource in data["resources"]):
        errors.append("project.json: resources name their place in the code, so 'code' says how the code is set up: 'tool', 'version', 'root', "
                      "'providers', 'state', 'environments', 'accounts', 'roots'. Without it nobody can start writing the code")
    if code:
        for name, what in (("tool", "the tool"), ("version", "the version of the tool that is used"), ("root", "the folder of the code")):
            if not code.get(name):
                errors.append(f"project.json code: '{name}' is required ({what})")
        providers = code.get("providers")
        if not isinstance(providers, list) or not providers or any(not (isinstance(entry, dict) and entry.get("name") and entry.get("version")) for entry in providers):
            errors.append("project.json code: 'providers' lists each provider or plugin with 'name', 'version' and its 'settings' (region and the like)")
        for name, what in (("state", "where the tool keeps its state and how the environments are kept apart"),
                           ("environments", "how an environment is chosen when the code is run, with the command"),
                           ("accounts", "how the code reaches the account or project of each environment")):
            entry = code.get(name)
            if not (isinstance(entry, dict) and entry.get("how") and based(entry)):
                errors.append(f"project.json code: '{name}' says {what} ('how', and its 'basis')")
        roots = [root for root in code.get("roots") or [] if isinstance(root, dict) and root.get("key")]
        if not roots:
            errors.append("project.json code: 'roots' lists the units the code is run in (each 'key' is its folder under the code root, with a 'title')")
        crossing = False
        for resource in data["resources"]:
            if resource.get("no_code") or not resource.get("key"):
                continue
            if not resource.get("code"):
                continue
            mine = root_of(data, resource)
            if roots and mine is None:
                errors.append(f"resources/{resource.get('_file')}: 'code' {resource['code']} is in none of the code roots ({', '.join(root['key'] for root in roots)})")
            for other in graph.get(resource["key"], ()):
                target = next((entry for entry in data["resources"] if entry.get("key") == other), None)
                if target and target.get("code") and root_of(data, target) != mine:
                    crossing = True
        between = code.get("between_roots")
        if crossing and not (isinstance(between, dict) and between.get("how") and based(between)):
            errors.append("project.json code: resources refer to resources of another code root; 'between_roots' says how a value gets from "
                          "one root to another ('how', and its 'basis')")
    for name, token in (project.get("tokens") or {}).items() if isinstance(project.get("tokens"), dict) else []:
        if not (isinstance(token, dict) and token.get("how") and based(token)):
            errors.append(f"project.json tokens: '{name}' says what it stands for and where the value comes from ('how', and its 'basis')")
    made = step_of(data)
    order = {step.get("id"): index for index, step in enumerate(data["build"]) if isinstance(step, dict)}
    roots_known = {root.get("key") for root in ((code or {}).get("roots") or []) if isinstance(root, dict)}
    for step in data["build"]:
        if not isinstance(step, dict):
            continue
        if step.get("root") and step["root"] not in roots_known:
            errors.append(f"build.json {step.get('id')}: 'root' {step['root']} is not a code root of project.json")
        for key in step.get("creates") or []:
            if key not in keys:
                errors.append(f"build.json {step.get('id')}: 'creates' names '{key}', which is not a resource of this design")
        for entry in operations(step):
            for text in (entry.get("where"), entry.get("do"), entry.get("expect")):
                for match in SETTING_REF.finditer(str(text or "")):
                    used = match.group(1)
                    if used in made and order.get(made[used], -1) > order.get(step.get("id"), -1):
                        errors.append(f"build.json {step.get('id')}: uses {{{used}}}, which is only created in the later step {made[used]}")
    if data["build"]:
        missing = [resource["key"] for resource in data["resources"] if resource.get("key") and resource["key"] not in made]
        if missing:
            errors.append(f"build.json: {len(missing)} resource(s) are created by no step: " + ", ".join(missing[:12]) + ("..." if len(missing) > 12 else "")
                          + ". Every resource belongs to a step: a step names the code root it runs ('root') or the resources it makes ('creates')")
        for resource in data["resources"]:
            mine = made.get(resource.get("key"))
            for other in graph.get(resource.get("key"), ()):
                if mine and other in made and order.get(made[other], 0) > order.get(mine, 0):
                    errors.append(f"build.json: {resource['key']} is created in {mine} but needs {other}, which is only created in {made[other]}")
    for run in data["runs"]:
        if not (isinstance(run, dict) and run.get("environment") in envs and DATE.match(str(run.get("date") or "")) and run.get("by")
                and run.get("result") in ("ok", "partial")):
            errors.append("build.json: a run records 'environment', 'date' (YYYY-MM-DD), 'by' and 'result' (ok or partial), "
                          "and with partial a 'note' saying what is left")
    deploy = data["deploy"] if isinstance(data["deploy"], dict) else {}
    for target in deploy.get("targets") or []:
        key = target.get("key") if isinstance(target, dict) else None
        if not key:
            errors.append("deploy.json: a target needs 'key'")
            continue
        for name in ("name", "steps", "check", "rollback"):
            if not target.get(name):
                errors.append(f"deploy.json {key}: '{name}' is required" + (" (how a release is taken back)" if name == "rollback" else ""))
        # a rollback is used during an incident: it gives what is run, not only that something is taken back
        said = " ".join(str(line) for line in target.get("rollback") or []) if isinstance(target.get("rollback"), list) else str(target.get("rollback") or "")
        if said and not target.get("no_command") and not (re.search(r"`[^`]+`", said) or re.search(r"(?<![A-Za-z0-9_])B-\d{2,}(?![A-Za-z0-9_])", said)):
            (errors if status == "confirmed" else warnings).append(
                f"deploy.json {key}: 'rollback' does not say what is run. Write the command in backticks or name the build step whose command is run again (B-110); "
                "when nothing is run by command (done in a console, or the release cannot be taken back), say so in 'no_command' with the reason")
    for release in deploy.get("releases") or []:
        if not isinstance(release, dict) or not release.get("version") or not DATE.match(str(release.get("date") or "")):
            errors.append("deploy.json: a release needs 'version' and 'date' (YYYY-MM-DD)")
            continue
        if release.get("environment") not in envs:
            errors.append(f"deploy.json release {release['version']}: 'environment' is a key of environments.json")
        if release.get("result") not in RESULTS:
            errors.append(f"deploy.json release {release['version']}: 'result' is one of {', '.join(RESULTS)}")
    for entry in project.get("history") or []:
        if not (isinstance(entry, dict) and DATE.match(str(entry.get("date") or "")) and entry.get("summary")):
            errors.append("project.json: a history entry needs 'date' (YYYY-MM-DD) and 'summary'")
    waits = all_waiting(data)
    later = [area for area in AREAS if isinstance(scope.get(area), dict) and scope[area].get("state") == "pending"]
    if later and status != "confirmed":
        warnings.append("scope.json: still to be designed: " + ", ".join(later) + ". The design cannot be confirmed until each is designed, covered elsewhere or not applicable")
    if status == "confirmed":
        if later:
            errors.append("scope.json: confirmed, but still to be designed: " + ", ".join(later))
        if not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on") or ""))):
            errors.append("project.json: confirmed but has no 'confirmed_by' and 'confirmed_on'")
        if waits:
            errors.append("project.json: confirmed, but still waits for " + ", ".join(sorted(waits)))
    errors += too_long(data)
    return errors, warnings


FIT = 560     # px the columns of a table may ask for together: what a pane about 675 px wide shows


def table(headers: list[str], rows: list[str], mins: tuple = (), wide: int | None = None) -> str:
    """A table that keeps each column at least `mins` wide and scrolls sideways when the page is narrower. `wide` is the column that takes the room left over."""
    total = sum(width for width in mins if width)
    if total > FIT:     # wider than a narrow window: keep the proportions, so the table is read without scrolling sideways
        mins = tuple(max(56, int(width * FIT / total)) if width else width for width in mins)
    head = "".join((f'<th style="min-width:{mins[index]}px' + (";width:70%" if index == wide else "") + '">' if index < len(mins) and mins[index] else "<th>") + f"{html.escape(text)}</th>"
                   for index, text in enumerate(headers))
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def reqs_html(holder: dict) -> str:
    return "<br>".join(esc(ref(req)) for req in holder.get("requirements") or [])


def asks_html(data: dict, holder: dict, labels: dict) -> str:
    return "".join(f'<span class="ask-line"><b>?</b> <code>{item["id"]}</code> {inline(item.get("question") or item.get("summary") or "")} '
                   f'<span class="who-waits">{html.escape(labels["waiting_on"])}: {inline(", ".join(map(str, item.get("waiting_on") or [])))}</span></span>'
                   for item in waiting(data, holder))


def steps_html(entries) -> str:
    entries = [entry for entry in entries or [] if entry]
    return '<ol style="margin:0; padding-left:18px">' + "".join(f"<li>{inline(entry)}</li>" for entry in entries) + "</ol>" if entries else ""


EXTRA_CSS = """section.step{border:1px solid var(--line); border-radius:8px; padding:14px 16px; margin:0 0 12px; background:#fff} section.step header{display:flex; flex-wrap:wrap; align-items:baseline; gap:6px 14px; margin-bottom:4px} section.step header b{font-size:15px} .step-id{font-weight:700} .step-meta{font-size:12.5px; color:var(--muted, #5b6770)} .step-meta b{font-size:12.5px; font-weight:600; color:inherit} p.step-does{margin:2px 0 8px} pre.cmd{white-space:pre-wrap; overflow-wrap:anywhere; background:#f3f6f8; border:1px solid var(--line); border-radius:6px; padding:8px 10px; margin:6px 0; font-size:12.5px} p.step-check{margin:10px 0 0; padding-top:8px; border-top:1px dashed var(--line)} .step-label{display:inline-block; font-weight:600; margin-right:10px} section.step table.ops{width:100%; margin:8px 0} table.items{border-collapse:collapse; margin:8px 0 4px; width:100%} table.items th{width:190px; text-align:left; vertical-align:top; font-weight:600; padding:5px 12px 5px 0; background:none; border:0; border-top:1px solid var(--line, #e5e7eb)} table.items td{padding:5px 0; border:0; border-top:1px solid var(--line, #e5e7eb)} td.center .sub, td.center pre{white-space:normal} td.center pre.json{white-space:pre-wrap; text-align:left} pre.json{white-space:pre-wrap; overflow-wrap:anywhere} table.ops{table-layout:auto; max-width:100%} td code, p.note code{white-space:pre-wrap; overflow-wrap:anywhere; word-break:break-word} table.info th{background:var(--head); text-align:left; vertical-align:top} table.ops{margin-top:6px; font-size:12.5px} table.ops td{height:auto; padding:4px 8px; vertical-align:top} table.ops td:first-child{width:26px} table.ops td:last-child{width:38%; color:var(--muted)} details.res{margin:8px 0; border:1px solid var(--line); border-radius:6px; padding:0 12px} details.res[open]{padding-bottom:12px}
details.res > summary{padding:9px 0; cursor:pointer} details.rest{margin-top:8px; font-size:12.5px} details.rest summary{cursor:pointer; color:var(--muted)}
.sub-inline{color:var(--muted); font-size:12px; margin-left:6px} .pill.sec{background:#fde8e8; border-color:#e5a3a3; color:#8a1f1f} .pill.req{background:var(--group)}
pre.json{margin:0; text-align:left; font:12px/1.5 ui-monospace,Menlo,Consolas,monospace; white-space:pre-wrap} table.rows th{background:var(--head); font-weight:600; padding:4px 8px}
table.rows td:last-child{width:auto; color:inherit} button.chip{padding:3px 10px; border:1px solid var(--line); border-radius:999px; background:var(--paper); cursor:pointer; font-size:12px}
.setref{padding:0 5px; border:1px solid var(--line); border-radius:4px; background:var(--group); white-space:nowrap} .list-h{margin:14px 0 4px; font-size:13px; font-weight:700} .sec-h .cc{margin-left:6px; padding:1px 8px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 12px/18px ui-monospace,Menlo,Consolas,monospace}
"""

OPEN_JS = r"""
document.addEventListener('click', function (event) {
  var all = event.target.closest('[data-open-all]');
  if (all) { document.querySelectorAll('details.res').forEach(function (d) { d.open = true; }); return; }
  var link = event.target.closest('a[href^="#res-"]');
  if (!link) return;
  var target = document.getElementById(link.getAttribute('href').slice(1));
  if (!target) return;
  var tab = target.closest('section.tab');
  if (tab) { var button = document.querySelector('button[data-tab="' + tab.id.replace('tab-', '') + '"]'); if (button) button.click(); }
  target.open = true;
  setTimeout(function () { target.scrollIntoView({block: 'start'}); }, 30);
});
"""


def title_of(data: dict, resource: dict) -> str:
    return str(resource.get("title") or resource.get("key") or "")


def basis_html(data: dict, holder: dict, labels: dict) -> str:
    parts = [inline(holder["basis"])] if holder.get("basis") else []
    if holder.get("requirements"):
        parts.append(reqs_html(holder))
    settled = [key for key in holder.get("decisions") or [] if (data["register"].get(key) or {}).get("status") != "waiting"]
    if settled:
        parts.append("<br>".join(esc(ref(key)) for key in settled))
    return "<br>".join(parts) + asks_html(data, holder, labels)


def shown(value) -> str:
    """A value as it is read: lists one per line, true and false as words of the tool, objects as JSON."""
    if isinstance(value, bool):
        return f"<code>{str(value).lower()}</code>"
    if isinstance(value, (int, float)):
        return esc(value)
    if isinstance(value, list):
        return "<br>".join(shown(entry) for entry in value)
    if isinstance(value, dict):
        return f'<pre class="json">{html.escape(json.dumps(value, ensure_ascii=False, indent=2))}</pre>'
    return inline(value)


def ref_html(data: dict, key: str) -> str:
    target = next((resource for resource in data["resources"] if resource.get("key") == key), None)
    return f'<a class="ref" href="#res-{esc(key)}">{inline(title_of(data, target) if target else key)}</a>'


def answer_html(data: dict, answer, env: str | None, labels: dict) -> str:
    """One answer (or one cell of a row), for one environment or for all."""
    if not isinstance(answer, dict):
        return shown(answer)
    how = kind_of(answer)
    if how == "secret":
        return (f'<span class="sub">{html.escape(labels["secret"])}</span><span class="sub">{html.escape(labels["kept_in"])}: '
                f'{inline(answer["secret"].get("kept_in"))}</span>')
    if how == "na":
        return f'<span class="sub">{html.escape(labels["not_applicable"])}: {inline(answer["na"])}</span>'
    attr = f'<span class="sub-inline">.{esc(answer["attr"])}</span>' if answer.get("attr") else ""
    if how == "ref":
        return ref_html(data, answer["ref"]) + attr
    if how == "refs":
        return "<br>".join(ref_html(data, ref) + attr for ref in answer["refs"])
    if how == "default":
        return f'<span class="sub">{html.escape(labels["default_kept"])}</span>'
    if how in ("value", "values"):
        value = value_in(answer, env) if env else answer.get("value")
        if value is None and env and isinstance(answer.get("values"), dict) and env in answer["values"]:
            return f'<span class="sub">{html.escape(labels["not_set"])}</span>'
        if value == [] or value == {}:
            return f'<span class="sub">{html.escape(labels["no_rows"])}</span>'
        if value is None:
            return f'<span class="pill status-waiting">{html.escape(labels["undecided"])}</span>'
        return shown(value) + (f' {esc(answer["unit"])}' if answer.get("unit") else "")
    return f'<span class="pill status-waiting">{html.escape(labels["undecided"])}</span>'


def rows_in(data: dict, answer: dict, env: str, labels: dict) -> str:
    """The rows of a list answer that hold in one environment, a row a line."""
    skip = {"basis", "requirements", "decisions", "environments", "note"}
    found = [row for row in answer["rows"] if isinstance(row, dict) and (not row.get("environments") or env in row["environments"])]
    return "<br>".join(" · ".join(f"{esc(field)} {answer_html(data, value, None, labels)}" for field, value in row.items() if field not in skip)
                       for row in found) or f'<span class="sub">{html.escape(labels["no_rows"])}</span>'


def rows_html(data: dict, entry: dict, answer: dict, names: dict, labels: dict) -> str:
    fields = [field["key"] for field in entry.get("fields") or [] if isinstance(field, dict)]
    used = [field for field in fields if any(isinstance(row, dict) and field in row for row in answer["rows"])] or \
        sorted({field for row in answer["rows"] if isinstance(row, dict) for field in row} - {"basis", "requirements", "decisions", "environments", "note"})
    if not answer["rows"]:
        return f'<span class="sub">{html.escape(labels["no_rows"])}</span>'
    scoped = any(isinstance(row, dict) and row.get("environments") for row in answer["rows"])
    scope_of = lambda row: ", ".join(names[env] for env in row.get("environments") or []) or labels["all_environments"]
    why = lambda row: basis_html(data, row, labels) + (f'<span class="sub">{inline(row["note"])}</span>' if row.get("note") else "")
    if len(used) > 2 or len(answer["rows"]) == 1:       # nothing to compare down a column, or more fields than fit side by side: a field a line
        return "".join(
            '<div class="rowset"><div class="envvals">'
            + "".join(f'<div><span>{esc(field)}</span><span>{answer_html(data, row.get(field), None, labels)}</span></div>' for field in used if field in row)
            + (f'<div><span>{html.escape(labels["environment"])}</span><span>{esc(scope_of(row))}</span></div>' if scoped else "")
            + "</div>" + (f'<div class="sub">{why(row)}</div>' if why(row) else "") + "</div>" for row in answer["rows"])
    body = ""
    for row in answer["rows"]:
        body += ("<tr>" + "".join(f'<td>{answer_html(data, row.get(field), None, labels) if field in row else ""}</td>' for field in used)
                 + (f'<td class="center">{esc(scope_of(row))}</td>' if scoped else "") + f"<td>{why(row)}</td></tr>")
    head = ("".join(f"<th>{esc(field)}</th>" for field in used) + (f'<th>{html.escape(labels["environment"])}</th>' if scoped else "")
            + f'<th>{html.escape(labels["basis"])}</th>')
    return f'<table class="ops rows"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    envs = env_keys(data)
    names = {env["key"]: env.get("name") or (data["arch"].get(env["key"]) or {}).get("env", {}).get("name") or env["key"] for env in data["environments"]}
    status = project.get("status", "draft")
    waits = all_waiting(data)
    code = project.get("code") if isinstance(project.get("code"), dict) else None

    # Overview: the environments, and what differs between them
    rows = []
    for env in data["environments"]:
        arch = (data["arch"].get(env["key"]) or {}).get("env", {})
        rows.append(f'<tr><td><b>{inline(names[env["key"]])}</b><span class="sub"><code>{esc(env["key"])}</code></span></td>'
                    f'<td>{inline(env.get("purpose") or arch.get("purpose") or "")}</td><td>{inline(env.get("users"))}</td><td>{inline(env.get("data"))}</td>'
                    f'<td>{inline(env.get("differs") or "")}{asks_html(data, env, labels)}</td><td>{inline(env.get("availability") or "")}</td></tr>')
    overview = (f'<p class="note">{html.escape(labels["overview_note"])}</p>' + table(
        [labels["environment"], labels["purpose"], labels["users"], labels["data"], labels["differs"], labels["availability"]], rows, (120, 200, 140, 180, 220, 120)))
    naming = project.get("naming") or {}
    if naming.get("rule"):
        overview += (f'<h2 class="sec-h">{html.escape(labels["naming"])}</h2><div class="table-wrap"><table class="info"><tbody>'
                     f'<tr><th style="width:140px">{html.escape(labels["rule"])}</th><td>{inline(naming.get("rule"))}{items_html(naming)}</td></tr>'
                     + (f'<tr><th>{html.escape(labels["example"])}</th><td>{inline(naming.get("example"))}</td></tr>' if naming.get("example") else "")
                     + f'<tr><th>{html.escape(labels["basis"])}</th><td>{basis_html(data, naming, labels)}</td></tr></tbody></table></div>')
    scope = data["scope"] if isinstance(data["scope"], dict) else {}
    rows = []
    for area in AREAS:
        entry = scope.get(area) or {}
        inside = [resource for resource in data["resources"] if resource.get("area") == area]
        links = f'{len(inside)} {html.escape(labels["resources_count_one" if len(inside) == 1 else "resources_count"])}' if inside else ""
        if area == "people" and (data["access"] or {}).get("roles"):
            links += f' <span class="sub">{html.escape(labels["access"])}</span>'
        if area == "delivery" and (data["deploy"] or {}).get("targets"):
            links += f' <span class="sub">{html.escape(labels["deploy"])}</span>'
        detail = links if entry.get("state") == "designed" else inline(entry.get("reason") or entry.get("where") or entry.get("note") or "")
        rows.append(f'<tr><td><b>{html.escape(labels["area_" + area])}</b><span class="sub">{html.escape(labels["area_" + area + "_hint"])}</span></td>'
                    f'<td class="center"><span class="pill {"stage-confirmed" if entry.get("state") == "designed" else "stage-draft"}">'
                    f'{html.escape(labels["scope_" + str(entry.get("state"))])}</span></td><td>{detail}{asks_html(data, entry, labels)}</td></tr>')
    overview += (f'<h2 class="sec-h">{html.escape(labels["scope"])}</h2><p class="note">{html.escape(labels["scope_note"])}</p>'
                 + table([labels["area"], labels["scope_state"], labels["scope_detail"]], rows, (300, 110, 420)))
    if code:
        info = [(labels["tool"], f'{inline(code.get("tool"))} {esc(code.get("version") or "")} · <code>{esc(code.get("root") or "")}</code>'
                 + (f'<span class="sub">{inline(code.get("version_basis"))}</span>' if code.get("version_basis") else "")),
                (labels["providers"], "<br>".join(f'<code>{esc(entry.get("name"))}</code> {esc(entry.get("version"))}'
                                                   + ("".join(f'<span class="sub"><code>{esc(key)} = {esc(json.dumps(value, ensure_ascii=False))}</code></span>' for key, value in entry["settings"].items()) if isinstance(entry.get("settings"), dict) else "")
                                                   for entry in code.get("providers") or [] if isinstance(entry, dict)))]
        for name in ("state", "environments", "accounts", "between_roots"):
            entry = code.get(name)
            if isinstance(entry, dict):
                info.append((labels["code_" + name], inline(entry.get("how")) + items_html(entry) + (f'<span class="sub"><code>{esc(entry["command"])}</code></span>' if entry.get("command") else "")
                             + f'<span class="sub">{basis_html(data, entry, labels)}</span>'))
        info.append((labels["code_roots"], "<br>".join(f'<code>{esc(root.get("key"))}</code> {inline(root.get("title") or "")}' for root in code.get("roots") or [] if isinstance(root, dict))))
        overview += (f'<h2 class="sec-h">{html.escape(labels["code_setup"])}</h2><div class="table-wrap"><table class="info"><tbody>'
                     + "".join(f'<tr><th style="width:170px">{html.escape(label)}</th><td>{value}</td></tr>' for label, value in info) + "</tbody></table></div>")
    tokens = project.get("tokens") if isinstance(project.get("tokens"), dict) else {}
    rows = [f'<tr><td><code>${{env}}</code></td><td>{html.escape(labels["token_env"])}</td><td></td></tr>'] + [
        f'<tr><td><code>${{{esc(name)}}}</code></td><td>{inline(token.get("how"))}</td><td>{basis_html(data, token, labels)}</td></tr>' for name, token in tokens.items() if isinstance(token, dict)]
    rows.append(f'<tr><td><code>${{{html.escape(labels["token_res_example"])}}}</code></td><td>{html.escape(labels["token_res"])}</td><td></td></tr>')
    overview += (f'<h2 class="sec-h">{html.escape(labels["tokens"])}</h2><p class="note">{html.escape(labels["tokens_note"])}</p>'
                 + table([labels["token"], labels["meaning"], labels["basis"]], rows, (200, 460, 300)))
    used = attrs_used(data)
    by_key = {resource["key"]: resource for resource in data["resources"] if resource.get("key")}
    by_area = sorted(data["resources"], key=lambda entry: (AREAS.index(entry["area"]) if entry.get("area") in AREAS else 99, str(entry.get("type")), str(entry.get("key"))))
    rows, last_area = [], None
    for resource in by_area:
        present = envs_of(data, resource)
        must, covered = unanswered(data, resource)
        open_count = sum(1 for _, answer in answers_of(resource) if waiting(data, answer) or any(waiting(data, row) for row in answer.get("rows") or [] if isinstance(row, dict)))
        first = resource["area"] != last_area      # the area once, on the first of its rows
        last_area = resource["area"]
        rows.append(f'<tr><td>{html.escape(labels["area_" + resource["area"]]) if first else ""}</td><td><a class="ref" href="#res-{esc(resource["key"])}">{inline(title_of(data, resource))}</a>'
                    f'<span class="sub"><code>{esc(resource["key"])}</code> · <code>{esc(resource["type"])}</code></span>'
                    + (f'<span class="sub">{html.escape(labels["code"])}: ' + ("<code>" + esc(resource["code"]) + "</code>" if resource.get("code") else html.escape(labels["not_in_code"])) + "</span>"
                       if code and not resource.get("no_code") else "") + "</td>"
                    f'<td>{esc(", ".join(names[env] for env in present)) if len(present) < len(envs) else html.escape(labels["all_environments"])}</td>'
                    f'<td class="center">{len(dict(answers_of(resource)))}</td><td class="center">{len(covered) or ""}</td>'
                    f'<td class="center">{f"""<span class="pill status-waiting">{open_count}</span>""" if open_count else ""}</td>'
                    + "</tr>")
    overview += (f'<h2 class="sec-h">{html.escape(labels["inventory"])} <span class="cc">{len(rows)}</span></h2><p class="note">{html.escape(labels["inventory_note"])}</p>'
                 + table([labels["area"], labels["resource"], labels["environment"], labels["answered"], labels["defaults"], labels["open_count"]],
                         rows, (120, 260, 110, 60, 60, 56)))
    differing = []
    for resource in by_area:
        present = envs_of(data, resource)
        for key, answer in answers_of(resource):
            stated = lambda env: (json.dumps(value_in(answer, env), ensure_ascii=False)
                                  if env in (answer.get("values") or {}) or answer.get("value") is not None else "(open)")
            if kind_of(answer) == "values" and len({stated(env) for env in present}) > 1:
                differing.append((resource, key, answer))
            elif kind_of(answer) == "rows" and any(isinstance(row, dict) and row.get("environments") for row in answer["rows"]):
                differing.append((resource, key, answer))
    if differing and len(envs) > 1:
        rows = [f'<tr><td><a class="ref" href="#res-{esc(resource["key"])}">{inline(title_of(data, resource))}</a></td><td><code>{esc(key)}</code></td>'
                + '<td><div class="envvals">' + "".join(f'<div><span>{esc(names[env])}</span><span>{(rows_in(data, answer, env, labels) if kind_of(answer) == "rows" else answer_html(data, answer, env, labels)) if env in envs_of(data, resource) else html.escape(labels["not_there"])}</span></div>' for env in envs)
                + "</div></td></tr>" for resource, key, answer in differing]
        overview += (f'<h2 class="sec-h">{html.escape(labels["differences"])}</h2><p class="note">{html.escape(labels["differences_note"])}</p>'
                     + table([labels["resource"], labels["setting"], labels["value"]], rows, (180, 170, 220)))

    common = project.get("common") if isinstance(project.get("common"), dict) else {}
    if common:
        rows = [f'<tr><td><code>{esc(key)}</code></td><td>{answer_html(data, shared, None, labels)}</td><td>{basis_html(data, shared, labels)}</td>'
                f'<td class="center">{sum(1 for resource in data["resources"] if (resource.get("args") or {}).get(key, {}).get("_common"))}</td></tr>'
                for key, shared in common.items() if isinstance(shared, dict)]
        overview += (f'<h2 class="sec-h">{html.escape(labels["common_settings"])}</h2><p class="note">{html.escape(labels["common_settings_note"])}</p>'
                     + table([labels["setting"], labels["value"], labels["basis"], labels["resources"]], rows, (140, 260, 220, 70)))
    # Kept defaults that are the same wherever the argument exists are said once, not on every resource
    everywhere: dict[str, tuple[str, int]] = {}
    seen_default: dict[str, list] = {}
    for resource in by_area:
        answered = dict(answers_of(resource))
        _, kept = unanswered(data, resource)
        kept_keys = {entry["key"]: entry for entry in kept}
        for entry in arguments_of(data, resource):
            slot = seen_default.setdefault(entry["key"], [0, 0, set()])
            slot[0] += 1
            if entry["key"] in kept_keys and entry["key"] not in answered and entry.get("default"):
                slot[1] += 1
                slot[2].add(str(entry["default"]))
    for key, (has, kept_count, texts) in seen_default.items():
        if has >= 5 and kept_count == has and len(texts) == 1:
            everywhere[key] = (next(iter(texts)), has)
    if everywhere:
        rows = [f'<tr><td><code>{esc(key)}</code></td><td>{inline(text)}</td><td class="center">{count}</td></tr>' for key, (text, count) in sorted(everywhere.items())]
        overview += (f'<h2 class="sec-h">{html.escape(labels["defaults_everywhere"])}</h2><p class="note">{html.escape(labels["defaults_everywhere_note"])}</p>'
                     + table([labels["setting"], labels["default_is"], labels["resources"]], rows, (160, 300, 80)))

    # Settings: every resource with every argument it answers
    settings = [f'<p class="note">{html.escape(labels["settings_note"])}</p>'
                f'<p><button type="button" class="chip" data-open-all>{html.escape(labels["open_all"])}</button></p>']
    last_area = None
    for resource in by_area:
        if resource["area"] != last_area:
            settings.append(f'<h2 class="sec-h">{html.escape(labels["area_" + resource["area"]])}</h2>')
            last_area = resource["area"]
        present = envs_of(data, resource)
        kind = data["types"][resource["type"]]
        source = kind.get("source") or {}
        entries = {entry["key"]: entry for entry in arguments_of(data, resource)}
        given = dict(answers_of(resource))
        must, covered = unanswered(data, resource)
        rows = []
        for key in [name for name in entries if name in given]:
            entry, answer = entries[key], given[key]
            how = kind_of(answer)
            label = (f'<b><code>{esc(key)}</code></b>' + (f' <span class="pill sec">{html.escape(labels["security"])}</span>' if entry.get("security") else "")
                     + (f' <span class="pill req">{html.escape(labels["required"])}</span>' if entry.get("required") else "")
                     + (f'<span class="sub">{inline(answer["note"])}</span>' if answer.get("note") else ""))
            if answer.get("_common"):      # the common part is said once, in the overview; here only what this resource adds
                if answer.get("_own") is None:
                    continue
                rows.append(f'<tr><td>{label}</td><td>{shown(answer["_own"])}<span class="sub">+ {html.escape(labels["common_settings"])}</span></td>'
                            f'<td>{basis_html(data, answer, labels) if answer.get("_basis_own") else ""}</td></tr>')
                continue
            if how == "rows":
                rows.append(f'<tr><td>{label}</td><td colspan="2">{rows_html(data, entry, answer, names, labels)}{asks_html(data, answer, labels)}</td></tr>')
                continue
            if how == "values":
                per_env = [(env, answer_html(data, answer, env, labels)) for env in present]
                if len({text for _, text in per_env}) == 1:
                    cells = f'<td>{per_env[0][1]}</td>'
                else:      # one line per environment, so that three values are read downwards and the table stays narrow
                    cells = '<td><div class="envvals">' + "".join(f'<div><span>{esc(names[env])}</span><span>{text}</span></div>' for env, text in per_env) + "</div></td>"
            else:
                extra = f'<span class="sub">{html.escape(labels["default_is"])}: {inline(entry["default"])}</span>' if how == "default" and entry.get("default") else ""
                cells = f'<td>{answer_html(data, answer, None, labels)}{extra}</td>'
            rows.append(f'<tr><td>{label}</td>{cells}<td>{basis_html(data, answer, labels)}</td></tr>')
        agreed = resource.get("defaults_agreed") or {}
        rest = ""
        if covered:
            own = [entry for entry in covered if entry["key"] not in everywhere]
            stated = [entry for entry in own if entry.get("default")]
            unstated = [entry for entry in own if not entry.get("default")]
            shared = [entry for entry in covered if entry["key"] in everywhere]
            rest = (f'<details class="rest"><summary>{html.escape(labels["defaults"])} <b>{len(covered)}</b> · {html.escape(labels["agreed_by"])} '
                    f'{inline(agreed.get("by", ""))} {esc(agreed.get("on", ""))}</summary>'
                    + ('<table class="ops"><tbody>' + "".join(f'<tr><td><code>{esc(entry["key"])}</code></td><td>{inline(entry["default"])}</td></tr>' for entry in stated) + "</tbody></table>" if stated else "")
                    + (f'<p class="note">{html.escape(str(labels["defaults_unstated"]).format(len(unstated)))} ' + " ".join(f'<code>{esc(entry["key"])}</code>' for entry in unstated) + "</p>" if unstated else "")
                    + (f'<p class="note">{html.escape(labels["defaults_shared"])} ' + " ".join(f'<code>{esc(entry["key"])}</code>' for entry in shared) + "</p>" if shared else "")
                    + "</details>")
        where = (f'{html.escape(labels["node"])}: <code>{esc(resource["node"])}</code>' if resource.get("node")
                 else f'{html.escape(labels["outside"])}: {inline(resource.get("outside") or "")}')
        settings.append(
            f'<details class="res" id="res-{esc(resource["key"])}"><summary><b>{inline(title_of(data, resource))}</b> <span class="cc">{esc(resource["key"])}</span> '
            f'<code>{esc(resource["type"])}</code> <span class="sub-inline">{esc(", ".join(names[env] for env in present)) if len(present) < len(envs) else ""}</span></summary>'
            f'<p class="note">{where} · {html.escape(labels["checklist"])}: <a class="ref" href="{esc(source.get("ref"))}">{html.escape(labels["checklist_source"])} {esc(source.get("version") or "")}</a> '
            f'({esc(source.get("on"))})' + (f' · {html.escape(labels["code"])}: <code>{esc(resource["code"])}</code>' if resource.get("code") else "") + "</p>"
            + (f'<p class="note">{inline(resource["note"])}</p>' if resource.get("note") else "")
            + (f'<p class="note">{html.escape(labels["depends_on"])}: ' + ", ".join(ref_html(data, other) for other in resource["depends_on"]) + "</p>" if resource.get("depends_on") else "")
            + (f'<p class="note">{html.escape(labels["lifecycle"])}: <code>{esc(json.dumps({k: v for k, v in resource["lifecycle"].items() if k not in ("basis", "requirements", "decisions")}, ensure_ascii=False))}</code> '
               f'{basis_html(data, resource["lifecycle"], labels)}</p>' if isinstance(resource.get("lifecycle"), dict) else "")
            + (f'<p class="note">{html.escape(labels["used_attrs"])}: ' + " · ".join(
                f'<code>{esc(attr)}</code> ← ' + ", ".join(ref_html(data, user) + (f' <span class="sub-inline">({html.escape(labels["other_root"])} {esc(root_of(data, by_key[user]) or "")})</span>'
                                                                            if root_of(data, by_key[user]) != root_of(data, resource) else "") for user in users)
                for attr, users in sorted(used.get(resource["key"], {}).items())) + "</p>" if used.get(resource["key"]) else "")
            + asks_html(data, resource, labels)
            + table([labels["setting"], labels["value"], labels["basis"]], rows, (170, 220, 180)) + rest + "</details>")

    # Access
    access = data["access"] if isinstance(data["access"], dict) else {}
    role_names = {role["key"]: role for role in access.get("roles") or [] if isinstance(role, dict) and role.get("key")}
    access_tab = f'<p class="note">{html.escape(labels["access_note"])}</p>'
    if role_names:
        rows = [f'<tr><td><b>{inline(role.get("name"))}</b><span class="sub"><code>{esc(key)}</code></span></td><td>{inline(role.get("who") or "")}</td></tr>'
                for key, role in role_names.items()]
        access_tab += table([labels["role"], labels["who"]], rows, (180, 360))
        rows = []
        for rule in access.get("rules") or []:
            scope = ", ".join(names[env] for env in rule.get("environments") or envs)
            rows.append(f'<tr><td><b>{inline(role_names[rule["role"]].get("name"))}</b></td><td>{esc(scope)}</td><td>{inline(rule.get("can"))}</td>'
                        f'<td>{inline(rule.get("how"))}</td><td>{inline(rule.get("approval") or "")}{asks_html(data, rule, labels)}</td></tr>')
        access_tab += f'<h2 class="sec-h">{html.escape(labels["rules"])}</h2>' + table(
            [labels["role"], labels["environment"], labels["can"], labels["how"], labels["approval"]], rows, (150, 140, 240, 220, 180))

    # Build
    known = setting_names(data)
    made = step_of(data)
    rows = []
    for step in data["build"]:
        scope = ", ".join(names[env] for env in step.get("environments") or []) or labels["all_environments"]
        done = operations(step)
        detail = ""
        if done:
            detail = (f'<table class="ops"><thead><tr><th></th><th>{html.escape(labels["op_do"])}</th><th>{html.escape(labels["op_expect"])}</th></tr></thead><tbody>') + "".join(
                f'<tr><td class="center">{number}</td><td>' + (f'<span class="sub">{with_settings(entry["where"], known)}</span>' if entry.get("where") else "")
                + "<br>".join(with_settings(line, known) for line in lines_of(entry.get("do"))) + f'</td><td>{with_settings(entry.get("expect") or "", known)}</td></tr>'
                for number, entry in enumerate(done, 1)) + "</tbody></table>"
        makes = [key for key, ident in made.items() if ident == step["id"]]
        created = (f'<details class="rest"><summary>{html.escape(labels["creates"])} <b>{len(makes)}</b></summary>'
                   + ", ".join(ref_html(data, key) for key in makes) + "</details>") if makes else ""
        detail += created
        meta = [(labels["environment"], esc(scope)), (labels["by"], inline(step.get("by") or ""))]
        if step.get("needs"):
            meta.insert(1, (labels["needs"], ", ".join(f'<span class="code">{esc(need)}</span>' for need in step["needs"])))
        rows.append(f'<section class="step" id="step-{esc(step["id"])}"><header><span class="code step-id">{esc(step["id"])}</span><b>{inline(step.get("title"))}</b>'
                    + ("" if step.get("code") else f'<span class="pill stage-draft">{html.escape(labels["by_hand"])}</span>')
                    + "".join(f'<span class="step-meta">{html.escape(label)} <b>{value}</b></span>' for label, value in meta) + "</header>"
                    + f'<p class="step-does">{inline(step.get("does"))}</p>'
                    + (f'<pre class="cmd">{esc(step["code"])}</pre>' if step.get("code") else "")
                    + f'{detail}{asks_html(data, step, labels)}'
                    + f'<p class="step-check"><span class="step-label">{html.escape(labels["check"])}</span>{inline(step.get("check"))}</p>'
                    + (f'<p class="sub">{basis_html(data, step, labels)}</p>' if step.get("basis") else "") + "</section>")
    build_tab = f'<p class="note">{html.escape(labels["build_note"])}</p>' + "".join(rows)
    if data["runs"]:
        rows = [f'<tr><td>{esc(names.get(run["environment"], ""))}</td><td class="center nowrap">{esc(run["date"])}</td><td class="center">{inline(run["by"])}</td>'
                f'<td class="center"><span class="pill {"stage-confirmed" if run["result"] == "ok" else "status-waiting"}">{html.escape(labels["result_" + run["result"]])}</span></td>'
                f'<td>{inline(run.get("note") or "")}</td></tr>' for run in reversed(data["runs"])]
        build_tab += f'<h2 class="sec-h">{html.escape(labels["runs"])}</h2>' + table(
            [labels["environment"], labels["date"], labels["by"], labels["result"], labels["note"]], rows, (120, 100, 100, 100, 360))

    # Deploy and releases
    deploy = data["deploy"] if isinstance(data["deploy"], dict) else {}
    deploy_tab = f'<p class="note">{html.escape(labels["deploy_note"])}</p>'
    for target in deploy.get("targets") or []:
        rows = [(labels["how"], inline(target.get("how") or "")), (labels["approval"], inline(target.get("approval") or "")),
                (labels["window"], inline(target.get("window") or "")), (labels["steps"], steps_html(target.get("steps"))),
                (labels["check"], inline(target.get("check"))), (labels["rollback"], steps_html(target.get("rollback")) + (f'<span class="sub">{inline(target["no_command"])}</span>' if target.get("no_command") else ""))]
        deploy_tab += (f'<h2 class="sec-h">{inline(target.get("name"))} <span class="cc">{esc(target["key"])}</span></h2>{asks_html(data, target, labels)}'
                       '<div class="table-wrap"><table class="info"><tbody>'
                       + "".join(f'<tr><th style="width:140px">{html.escape(label)}</th><td>{value}</td></tr>' for label, value in rows if value) + "</tbody></table></div>")
    releases = deploy.get("releases") or []
    if releases:
        rows = [f'<tr><td class="code nowrap">{esc(release["version"])}</td><td class="center nowrap">{esc(release["date"])}</td><td>{esc(names.get(release["environment"], ""))}</td>'
                f'<td>{inline(release.get("what") or "")} {reqs_html(release)}</td><td class="center">{inline(release.get("by") or "")}</td>'
                f'<td class="center"><span class="pill {"stage-confirmed" if release["result"] == "ok" else "status-waiting"}">{html.escape(labels["result_" + release["result"]])}</span>'
                + (f'<span class="sub">{inline(release["note"])}</span>' if release.get("note") else "") + "</td></tr>" for release in reversed(releases)]
        deploy_tab += f'<h2 class="sec-h">{html.escape(labels["releases"])}</h2>' + table(
            [labels["version"], labels["date"], labels["environment"], labels["what"], labels["by"], labels["result"]], rows, (90, 100, 120, 320, 90, 120))

    # What waits, what the code does not cover, and where the requirements are met
    trace = []
    if waits:
        rows = [f'<tr><td class="code nowrap">{ident}</td><td><b>{inline(item.get("title", ""))}</b><span class="sub">'
                f'{inline(item.get("question") or item.get("summary") or "")}</span></td><td class="brk">{"<br>".join(esc(place_name(data, place, labels)) for place in dict.fromkeys(places) if place)}</td>'
                f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for ident, (item, places) in sorted(waits.items())]
        trace.append(f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} <span class="pill stage-draft">{len(rows)}</span></h2>'
                     f'<p class="note">{html.escape(labels["open_note"])}</p>'
                     + table([labels["id"], labels["matter"], labels["where"], labels["waiting_on"]], rows, (80, 300, 220, 150)) + "</div>")
    if code:
        countable = [resource for resource in data["resources"] if not resource.get("no_code")]
        missing = [resource for resource in countable if not resource.get("code")]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["code_title"])}</h2><p class="note">{html.escape(labels["code_note"])} '
                     f'<b>{inline(code.get("tool") or "")}</b> <code>{esc(code.get("root") or "")}</code> · {len(countable) - len(missing)} / {len(countable)}</p>')
        if missing:
            trace.append(table([labels["resource"], labels["type"]], [f'<tr><td>{ref_html(data, resource["key"])}</td><td><code>{esc(resource["type"])}</code></td></tr>'
                                                                       for resource in missing], (260, 260)))
    kinds = [kind for name, kind in sorted(data["types"].items()) if any(resource.get("type") == name for resource in data["resources"])]
    if kinds:
        rows = [f'<tr><td><code>{esc(kind["type"])}</code><span class="sub link">{html.escape(labels["read_from"])}: <a class="ref" href="{esc((kind.get("source") or {}).get("ref"))}">{esc((kind.get("source") or {}).get("ref"))}</a></span>'
                f'<span class="sub">{esc(" · ".join(str(part) for part in ((kind.get("source") or {}).get("version"), (kind.get("source") or {}).get("on")) if part))}</span></td>'
                f'<td class="center">{len(kind.get("arguments") or [])}</td>'
                f'<td class="center">{sum(1 for entry in kind.get("arguments") or [] if entry.get("security"))}</td></tr>' for kind in kinds]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["checklists"])}</h2><p class="note">{html.escape(labels["checklists_note"])}</p>'
                     + table([labels["type"], labels["arguments"], labels["security"]], rows, (400, 70, 70)))
    by_req: dict[str, list[str]] = {}
    for holder, where in holders(data):
        for req in holder.get("requirements") or []:
            by_req.setdefault(req, []).append(where)
    if by_req:
        rows = [f'<tr><td class="code nowrap">{esc(req)}</td><td>{inline((data["requirements"].get(req) or {}).get("title", ""))}</td>'
                f'<td>{" ".join(f"<code>{esc(place)}</code>" for place in places)}</td></tr>' for req, places in sorted(by_req.items())]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["trace_title"])}</h2>' + table([labels["requirement"], labels["title"], labels["where"]], rows, (110, 260, 320)))
    history = [entry for entry in project.get("history") or [] if isinstance(entry, dict)]
    if history:
        rows = [f'<tr><td class="center">{number}</td><td class="center nowrap">{esc(entry.get("date"))}</td><td>{changed(entry.get("summary"))}</td>'
                f'<td class="center">{inline(entry.get("by", ""))}</td></tr>' for number, entry in enumerate(history, 1)]
        trace.append(f'<h2 class="sec-h">{html.escape(labels["history"])}</h2>' + table([labels["version"], labels["date"], labels["change_text"], labels["by"]], rows, (50, 96, 320, 80)))

    sections = [("overview", labels["overview"], overview), ("settings", labels["settings"], "".join(settings)), ("access", labels["access"], access_tab),
                ("build", labels["build"], build_tab), ("deploy", labels["deploy"], deploy_tab), ("trace", labels["trace"], "".join(trace))]
    buttons = "".join(f'<button data-tab="{key}">{html.escape(title)}'
                      + (f'<span class="pill stage-draft">{len(waits)}</span>' if key == "trace" and waits else "") + "</button>" for key, title, _ in sections)
    tabs = f'<nav class="tabs">{buttons}</nav>' + "".join(
        f'<section class="tab" id="tab-{key}"><h2 class="stage-title no-js-only">{html.escape(title)}</h2>{body}</section>' for key, title, body in sections)
    state = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    if status == "confirmed":
        state += f' {inline(project.get("confirmed_by", ""))} {esc(project.get("confirmed_on", ""))}'
    meta = (f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project["summary"])}</dd>'
            f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>'
            + (f'<dt>{html.escape(labels["code"])}</dt><dd class="wide">{inline(code.get("tool") or "")} <code>{esc(code.get("root") or "")}</code></dd>' if code else ""))
    return (f'<!doctype html>\n<html lang="{esc(project["lang"])}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(project["title"])}</title>\n'
            f'<style>{CSS}\n{EXTRA_CSS}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{html.escape(labels["document"])}</p>\n<h1>{esc(project["title"])}</h1>\n<dl class="meta">{meta}</dl>\n{tabs}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n<script>{JS}\n{OPEN_JS}</script>\n</body>\n</html>\n')


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    envs = env_keys(data)
    names = {env["key"]: env.get("name") or (data["arch"].get(env["key"]) or {}).get("env", {}).get("name") or env["key"] for env in data["environments"]}
    cell_md = lambda text: str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>")
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project["summary"]), "", f"## {labels['overview']}", "",
           f"| {labels['environment']} | {labels['users']} | {labels['data']} | {labels['differs']} |", "| --- | --- | --- | --- |"]
    out += [f"| {cell_md(names[env['key']])} (`{env['key']}`) | {cell_md(env.get('users'))} | {cell_md(env.get('data'))} | {cell_md(env.get('differs') or '')} |"
            for env in data["environments"]]
    basis_md = lambda holder: " ".join(part for part in (str(holder.get("basis") or ""), ", ".join(ref(key) for key in (holder.get("requirements") or []) + (holder.get("decisions") or []))) if part)
    naming = project.get("naming") or {}
    if naming.get("rule"):
        out += ["", f"## {labels['naming']}", "", f"- {labels['rule']}: {naming.get('rule')}"]
        out += [f"  - {item.get('name')}: {item.get('value')}" for item in naming.get("items") or [] if isinstance(item, dict)]
        out += [f"- {labels['example']}: {naming['example']}"] if naming.get("example") else []
        out += [f"- {labels['basis']}: {basis_md(naming)}"] if basis_md(naming) else []
    scope = data["scope"] if isinstance(data["scope"], dict) else {}
    if scope:
        out += ["", f"## {labels['scope']}", "", labels["scope_note"], "", f"| {labels['area']} | {labels['scope_state']} | {labels['scope_detail']} |", "| --- | --- | --- |"]
        for area in AREAS:
            entry = scope.get(area) or {}
            inside = sum(1 for resource in data["resources"] if resource.get("area") == area)
            detail = (f"{inside} {labels['resources_count_one' if inside == 1 else 'resources_count']}" if inside else "") if entry.get("state") == "designed" else str(entry.get("reason") or entry.get("where") or entry.get("note") or "")
            out.append(f"| {labels['area_' + area]} | {labels['scope_' + str(entry.get('state'))]} | {cell_md(detail)} |")
    waits = all_waiting(data)
    if waits:
        out += ["", f"## {labels['open_title']}", "", labels["open_note"], "", f"| {labels['id']} | {labels['matter']} | {labels['where']} | {labels['waiting_on']} |", "| --- | --- | --- | --- |"]
        out += [f"| `{ident}` | **{cell_md(item.get('title', ''))}**<br>{cell_md(item.get('question') or item.get('summary') or '')} | {cell_md('<br>'.join(place_name(data, place, labels) for place in dict.fromkeys(places) if place))} | "
                f"{cell_md(', '.join(map(str, item.get('waiting_on') or [])))} |" for ident, (item, places) in sorted(waits.items())]
    code = project.get("code") if isinstance(project.get("code"), dict) else None
    if code:
        out += ["", f"## {labels['code_setup']}", "", f"- {labels['tool']}: {code.get('tool')} {code.get('version') or ''}, `{code.get('root') or ''}`"
                + (f" ({code.get('version_basis')})" if code.get("version_basis") else "")]
        out += [f"- {labels['providers']}: `{entry.get('name')}` {entry.get('version')} {json.dumps(entry.get('settings') or {}, ensure_ascii=False)}" for entry in code.get("providers") or [] if isinstance(entry, dict)]
        for name in ("state", "environments", "accounts", "between_roots"):
            entry = code.get(name)
            if isinstance(entry, dict):
                out.append(f"- {labels['code_' + name]}: {entry.get('how')}" + (f" ({entry['basis']})" if entry.get("basis") else ""))
                out += [f"  - {item.get('name')}: {item.get('value')}" for item in entry.get("items") or [] if isinstance(item, dict)]
                out += [f"  - `{entry['command']}`"] if entry.get("command") else []
        out.append(f"- {labels['code_roots']}: " + ", ".join(f"`{root.get('key')}` ({root.get('title') or ''})" for root in code.get("roots") or [] if isinstance(root, dict)))
    out += ["", f"## {labels['tokens']}", "", labels["tokens_note"], "", f"- `${{env}}`: {labels['token_env']}"]
    out += [f"- `${{{name}}}`: {token.get('how')}" for name, token in (project.get("tokens") or {}).items() if isinstance(token, dict)]
    out.append(f"- `${{{labels['token_res_example']}}}`: {labels['token_res']}")
    out.append(f"- `{{{labels['token_step_example']}}}`: {labels['token_step']}")
    used = attrs_used(data)
    out += ["", f"## {labels['settings']}"]
    common = project.get("common") if isinstance(project.get("common"), dict) else {}
    if common:
        out += ["", f"### {labels['common_settings']}", "", labels["common_settings_note"], "", f"| {labels['setting']} | {labels['value']} | {labels['basis']} |", "| --- | --- | --- |"]
        out += [f"| `{key}` | {cell_md(json.dumps(shared.get('value'), ensure_ascii=False) if isinstance(shared.get('value'), (dict, list, bool)) else shared.get('value'))} | {cell_md(basis_md(shared))} |"
                for key, shared in common.items() if isinstance(shared, dict)]
    plain = lambda value: json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list, bool)) else str(value)
    for resource in sorted(data["resources"], key=lambda entry: (AREAS.index(entry["area"]) if entry.get("area") in AREAS else 99, str(entry.get("type")), str(entry.get("key")))):
        present = envs_of(data, resource)
        out += ["", f"### {title_of(data, resource)} (`{resource['key']}`, `{resource['type']}`)", ""]
        out += [f"- {labels['code']}: `{resource['code']}`"] if resource.get("code") else []
        out += [f"- {labels['depends_on']}: " + ", ".join(f"`{other}`" for other in resource["depends_on"])] if resource.get("depends_on") else []
        if isinstance(resource.get("lifecycle"), dict):
            out.append(f"- {labels['lifecycle']}: `" + json.dumps({k: v for k, v in resource["lifecycle"].items() if k not in ("basis", "requirements", "decisions")}, ensure_ascii=False) + f"` ({resource['lifecycle'].get('basis') or ''})")
        out += [f"- {labels['used_attrs']}: " + "; ".join(f"`{attr}` <- " + ", ".join(users) for attr, users in sorted(used[resource["key"]].items()))] if used.get(resource["key"]) else []
        out += [f"- {resource['note']}"] if resource.get("note") else []
        out += ["", f"| {labels['setting']} | {labels['value']} | {labels['basis']} |", "| --- | --- | --- |"]
        for key, answer in answers_of(resource):
            how = kind_of(answer)
            if answer.get("_common"):
                if answer.get("_own") is not None:
                    out.append(f"| `{key}` | {cell_md(plain(answer['_own']))} + {labels['common_settings']} | {cell_md(basis_md(answer)) if answer.get('_basis_own') else ''} |")
                continue
            if how == "rows":
                text = "<br>".join("; ".join(f"{field}={plain(value.get('ref') or value.get('refs')) + '.' + str(value.get('attr') or '') if isinstance(value, dict) and (value.get('ref') or value.get('refs')) else plain(value)}"
                                             for field, value in row.items() if field not in ("basis", "requirements", "decisions", "environments", "note"))
                                   + (f" [{', '.join(names[env] for env in row['environments'])}]" if row.get("environments") else "")
                                   + f" ({row.get('basis') or ' '.join((row.get('requirements') or []) + (row.get('decisions') or []))})" for row in answer["rows"] if isinstance(row, dict))
                out.append(f"| `{key}` | {cell_md(text)} | |")
                continue
            def one(env):
                if how == "secret": return labels["secret"]
                if how == "na": return f"{labels['not_applicable']}: {answer['na']}"
                if how == "ref": return f"-> {answer['ref']}.{answer.get('attr') or ''}"
                if how == "refs": return "-> " + ", ".join(f"{ref}.{answer.get('attr') or ''}" for ref in answer["refs"])
                if how == "default": return labels["default_kept"]
                value = value_in(answer, env)
                if value is None:
                    return labels["not_set"] if how == "values" and env in answer["values"] else labels["undecided"]
                return plain(value) + (f" {answer['unit']}" if answer.get("unit") else "")
            basis = " ".join(part for part in (str(answer.get("basis") or ""), ", ".join(ref(key) for key in (answer.get("requirements") or []) + (answer.get("decisions") or []))) if part)
            per_env = [(env, one(env)) for env in present]
            value = per_env[0][1] if len({text for _, text in per_env}) == 1 else "<br>".join(f"{names[env]}: {text}" for env, text in per_env)
            out.append(f"| `{key}` | {cell_md(value)} | {cell_md(basis)} |")
        answered = dict(answers_of(resource))
        kept = [entry for entry in unanswered(data, resource)[1] if entry["key"] not in answered]
        if kept:
            out += ["", f"{labels['defaults']}: " + ", ".join(f"`{entry['key']}`" + (f" ({entry['default']})" if entry.get("default") else "") for entry in kept)]
    access = data["access"] if isinstance(data["access"], dict) else {}
    roles = {role["key"]: role for role in access.get("roles") or [] if isinstance(role, dict) and role.get("key")}
    if roles:
        out += ["", f"## {labels['access']}", "", labels["access_note"], "", f"| {labels['role']} | {labels['who']} |", "| --- | --- |"]
        out += [f"| {cell_md(role.get('name'))} (`{key}`) | {cell_md(role.get('who') or '')} |" for key, role in roles.items()]
        out += ["", f"| {labels['role']} | {labels['environment']} | {labels['can']} | {labels['how']} | {labels['approval']} |", "| --- | --- | --- | --- | --- |"]
        out += [f"| {cell_md(roles[rule['role']].get('name'))} | {cell_md(', '.join(names[env] for env in rule.get('environments') or envs))} | {cell_md(rule.get('can'))} | "
                f"{cell_md(rule.get('how'))} | {cell_md(rule.get('approval') or '')} |" for rule in access.get("rules") or [] if isinstance(rule, dict) and rule.get("role") in roles]
    known = setting_names(data)
    if data["build"]:
        out += ["", f"## {labels['build']}", "", f"| {labels['id']} | {labels['step']} | {labels['needs']} | {labels['check']} |", "| --- | --- | --- | --- |"]
        out += [f"| {step['id']} | {cell_md(step.get('title'))}: {cell_md(step.get('does'))}" + (f"<br>`{cell_md(step['code'])}`" if step.get("code") else "")
                + "".join(f"<br>{number}. " + (f"[{cell_md(named(entry['where'], known))}] " if entry.get("where") else "") + "<br>".join(cell_md(named(line, known)) for line in lines_of(entry.get("do"))) + (f" ({cell_md(named(entry['expect'], known))})" if entry.get("expect") else "") for number, entry in enumerate(operations(step), 1))
                + f" | {', '.join(step.get('needs') or [])} | {cell_md(step.get('check'))} |" for step in data["build"]]
    deploy = data["deploy"] if isinstance(data["deploy"], dict) else {}
    if deploy.get("targets"):
        out += ["", f"## {labels['deploy']}"]
        for target in deploy["targets"]:
            out += ["", f"### {target.get('name')} (`{target['key']}`)", ""] + [f"{number}. {step}" for number, step in enumerate(target.get("steps") or [], 1)]
            out += ["", f"- {labels['check']}: {target.get('check')}", f"- {labels['rollback']}: " + "; ".join(map(str, target.get("rollback") or [])) + (f" ({target['no_command']})" if target.get("no_command") else "")]
    kinds = [kind for name, kind in sorted(data["types"].items()) if any(resource.get("type") == name for resource in data["resources"])]
    if kinds:
        out += ["", f"## {labels['checklists']}", "", labels["checklists_note"], ""]
        out += [f"- `{kind['type']}`: {(kind.get('source') or {}).get('ref')} ({' · '.join(str(part) for part in ((kind.get('source') or {}).get('version'), (kind.get('source') or {}).get('on')) if part)})" for kind in kinds]
    history = [entry for entry in project.get("history") or [] if isinstance(entry, dict)]
    if history:
        out += ["", f"## {labels['history']}", "", f"| {labels['version']} | {labels['date']} | {labels['change_text']} | {labels['by']} |", "| --- | --- | --- | --- |"]
        out += [f"| {number} | {entry.get('date')} | {cell_md(entry.get('summary'))} | {cell_md(entry.get('by', ''))} |" for number, entry in enumerate(history, 1)]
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
        if path.parent.name == "types":      # a checklist holds the wording of the platform's own documentation, taken as it is
            continue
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
UNREAD_MAPS = ("args", "tokens", "common")
UNREAD_FREE = ("labels", "value", "values", "default", "rows", "settings", "lifecycle")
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
    parser.add_argument("root", help="the environment design folder, normally docs/design/environment")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--next-id", action="store_true", help="print the next free build step id")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    name_ids(data, data.get("requirements"), data.get("register"))
    if args.next_id:
        numbers = [int(step["id"][2:]) for step in data["build"] if isinstance(step, dict) and STEP_ID.match(str(step.get("id") or ""))]
        print(numbered("B-", (max(numbers) // 10 + 1) * 10 if numbers else 10, [step["id"] for step in data["build"] if isinstance(step, dict) and STEP_ID.match(str(step.get("id") or ""))]))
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
    settings = sum(len(dict(answers_of(resource))) for resource in data["resources"])
    print(f"environments: {len(data['environments'])}, resources: {len(data['resources'])}, settings: {settings}, build steps: {len(data['build'])}")
    if args.check:
        return
    for name, text in (("environment.html", render(data, labels)), ("environment.md", render_md(data, labels))):
        (root / name).write_text(text, encoding="utf-8")
        print(f"wrote {root / name}")


if __name__ == "__main__":
    main()
