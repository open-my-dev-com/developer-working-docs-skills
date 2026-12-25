#!/usr/bin/env python3
"""Render a system architecture design from its JSON source.

    python3 render_spec.py docs/design/architecture            # HTML + Markdown
    python3 render_spec.py docs/design/architecture --check    # validate only
    python3 render_spec.py --icons queue                # find an icon by word

Standard library only. The source is under <root>/source; everything else under <root> is
generated and must not be edited by hand.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagram  # noqa: E402
import icons  # noqa: E402

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
REGISTER_STATUSES = ("waiting", "approved", "answered", "rejected", "withdrawn")
ACTOR_KINDS = {"person": "user", "team": "users", "system": "server", "organization": "building-2"}
COMPONENT_KINDS = {
    "web_client": ("globe", "client"), "mobile_client": ("smartphone", "client"),
    "desktop_client": ("monitor", "client"), "client": ("app-window", "client"), "library": ("package", "application"), "gateway": ("network", "edge"), "web_server": ("server", "edge"),
    "api": ("server", "application"), "application": ("app-window", "application"),
    "batch": ("clock", "application"), "worker": ("cog", "application"),
    "database": ("database", "data"), "cache": ("zap", "data"), "queue": ("list-ordered", "data"),
    "storage": ("hard-drive", "data"), "search": ("search", "data"), "other": ("box", "application"),
}
TIERS = ("client", "edge", "application", "data")
NODE_GROUPS = {"row": ("", "zone"), "column": ("", "zone"), "cloud": ("cloud", "boundary"), "region": ("map-pin", "boundary"), "datacenter": ("building-2", "boundary"),
               "network": ("network", "network"), "subnet": ("", "zone"), "zone": ("", "zone"), "group": ("", "zone")}
NODE_LEAVES = {"service": "box", "server": "server", "device": "monitor", "database": "database",
               "storage": "hard-drive", "load_balancer": "network", "cdn": "globe", "dns": "signpost",
               "firewall": "shield", "gateway": "door-open", "queue": "list-ordered", "cache": "zap",
               "monitoring": "activity", "secrets": "key-round", "registry": "package", "pipeline": "git-branch", "distribution": "package",
               "internet": "globe", "user": "user"}
SECURITY_TOPICS = ("authentication", "authorization", "transport_encryption", "storage_encryption", "secrets",
                   "network_access", "admin_access", "audit_log", "vulnerabilities", "personal_data")
OPERATIONS_TOPICS = ("deployment", "configuration", "scaling", "backup", "recovery", "logging", "monitoring",
                     "error_tracking", "alerting", "incident_response", "maintenance")
CONCERN_STATUSES = ("decided", "not_needed")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DEC_ID = re.compile(r"^DEC-(\d{3,})$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ARCHITECTURAL = ("nonfunctional", "constraint")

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
.arch .bx{fill:#fff; stroke:#9fb0ba; stroke-width:1.2}
.arch .bx.group{fill:#f7f9fa; stroke:#c3ced5}
.arch .bx.group.s-boundary{fill:#fbfcfc; stroke:#7d8f9b; stroke-width:1.4}
.arch .bx.group.s-network{fill:#f2f8f6; stroke:#8fbcb1}
.arch .bx.group.s-zone{fill:#fff; stroke:#c3ced5; stroke-dasharray:5 4}
.arch .bx.leaf.s-person{fill:#f3f6f7}
.arch .bx.leaf.s-external{fill:#f3f6f7; stroke-dasharray:5 3}
.arch .bx.leaf.s-data{fill:#f1f6fb; stroke:#8fa9c4}
.arch .bx.leaf.s-system{fill:#eef7f5; stroke:#0b6b5d; stroke-width:1.6}
.arch .bx.proposed{stroke:#c58a00; stroke-dasharray:2 3; stroke-width:2; fill:#fffbf0}
.arch .ico{stroke:#3b4a57}
.arch .gt{font-size:12px; font-weight:700; fill:#3b4a57}
.arch .gs{font-size:11px; font-weight:400; fill:#5d6b78}
.arch .nt{font-size:12.5px; font-weight:600; fill:#18222d}
.arch .ns{font-size:11px; fill:#5d6b78}
.arch .ln{fill:none; stroke:#6b7b88; stroke-width:1.3}
.arch .ln.dashed{stroke-dasharray:5 4}
.arch .head{fill:#6b7b88}
.arch .lb{fill:#fff; opacity:.92}
.arch .lt{font-size:10.5px; fill:#3b4a57}
.arch .bdg{fill:#0b6b5d} .arch .bdg-t{font-size:10px; font-weight:700; fill:#fff}
.arch .ask{fill:#f0a92b; stroke:#fff; stroke-width:1.5}
.arch .ask-t{font-size:12px; font-weight:800; fill:#fff}
.arch a{cursor:pointer; text-decoration:none}
.arch.focus .node:not(.grp):not(.hit){opacity:.3}
.arch.focus .ln:not(.hit){opacity:.12}
.arch.focus .ln.hit{stroke:#0b6b5d; stroke-width:2}
.ask-line b{display:inline-block; margin-right:4px; padding:0 6px; border-radius:999px; background:#f0a92b; color:#fff; font-size:11px; line-height:16px}
.ask-line{display:block; color:#6b4b00; font-size:12px; line-height:18px}
.who-waits{color:var(--muted)}
.asking h4.party{margin:12px 0 4px; font-size:13px}
.asking h4.party .count{margin-left:6px; color:var(--muted); font-weight:400}
.chg.ask-n{display:inline-block; padding:0 7px; border-radius:999px; color:#fff; background:#f0a92b; font-size:11px; line-height:16px}
.status-approved,.status-decided,.status-ok{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-proposed,.status-open,.status-concern,.status-unverified{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.status-rejected,.status-superseded,.status-not_needed{color:var(--muted)}
.kindpill{display:inline-block; padding:0 8px; border-radius:999px; font-size:11px; line-height:18px; font-weight:700; color:#fff}
.kind-proposal{background:#0b6b5d} .kind-question{background:#f0a92b}
.status-waiting{color:#8a5a00; border-color:#ead9b0; background:#fdf7e7}
.status-approved,.status-answered{color:var(--accent); border-color:#b9d8d2; background:#eef7f5}
.status-rejected,.status-withdrawn{color:var(--muted)}
.party{margin:26px 0 6px; font-size:15px; font-weight:700}
.party .count{margin-left:8px; padding:0 8px; border-radius:999px; background:var(--group); border:1px solid var(--line); color:var(--muted); font-size:12px; font-weight:600}
.outcome{margin:0 0 12px; padding:10px 14px; border-left:3px solid var(--accent); background:#f4f9f8; border-radius:0 6px 6px 0}
.outcome .opt{font-weight:700} td .below{display:block; margin-top:3px}
.outcome b{display:block; font-size:11px; color:var(--accent); letter-spacing:.04em}
.ask{margin:0 0 12px; padding:10px 14px; border-left:3px solid #f0a92b; background:#fffbf0; border-radius:0 6px 6px 0; font-size:15px}
.ask b{display:block; font-size:11px; color:#8a5a00; letter-spacing:.04em}
.who{display:inline-flex; align-items:center; gap:6px}
.who svg,.means svg{width:16px; height:16px; flex:none; fill:none; stroke:currentColor; stroke-width:2; stroke-linecap:round; stroke-linejoin:round}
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
  [].forEach.call(document.querySelectorAll('svg.arch'),function(svg){
    [].forEach.call(svg.querySelectorAll('.node:not(.grp)'),function(ent){
      ent.addEventListener('mouseenter',function(){
        var key=ent.dataset.key, hit={}; hit[key]=1; svg.classList.add('focus');
        [].forEach.call(svg.querySelectorAll('.ln'),function(e){
          var on=e.dataset.a===key||e.dataset.b===key; e.classList.toggle('hit',on);
          if(on){hit[e.dataset.a]=1; hit[e.dataset.b]=1;}
        });
        [].forEach.call(svg.querySelectorAll('.node:not(.grp)'),function(n){n.classList.toggle('hit',!!hit[n.dataset.key]);});
      });
      ent.addEventListener('mouseleave',function(){svg.classList.remove('focus');});
    });
  });
  [].forEach.call(document.querySelectorAll('.envs'),function(bar){
    var buttons=[].slice.call(bar.querySelectorAll('button'));
    function choose(id){
      buttons.forEach(function(b){b.classList.toggle('on',b.dataset.env===id);});
      [].forEach.call(bar.parentNode.querySelectorAll('.env'),function(e){e.classList.toggle('on',e.id===id);});
    }
    buttons.forEach(function(b){b.addEventListener('click',function(){choose(b.dataset.env);});});
    function fromHash(){
      var el=document.getElementById(location.hash.slice(1)), env=el&&el.closest?el.closest('.env'):null;
      if(env){choose(env.id); el.scrollIntoView({block:'center'});}
    }
    choose(buttons[0].dataset.env); window.addEventListener('hashchange',fromHash); fromHash();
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
table.cost td.name{min-width:180px; overflow-wrap:anywhere}
table.cost td.name .sub b.unk{color:#8a5a00}
table.cost td.num{min-width:72px}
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
    data = {"root": root, "project": project, "problems": [], "decisions": [], "register": {}}
    for name in ("context", "components", "infrastructure", "concerns", "costs"):
        value = read_json(source / f"{name}.json")
        if value is not None and not isinstance(value, dict):
            data["problems"].append(f"{name}.json: must hold one object")
            value = None
        data[name] = value or {}
    base = str(project.get("decisions_root") or "docs/decisions")
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        if (candidate / "source").is_dir():
            for path in sorted((candidate / "source").rglob("DEC-*.json"), key=lambda path: path.name):
                item = read_json(path)
                if isinstance(item, dict) and item.get("id"):
                    data["register"][item["id"]] = item
            break
    data["packs"] = {}
    index = read_json(root / "icons" / "index.json")
    for key, entry in (index or {}).items() if isinstance(index, dict) else []:
        path = root / "icons" / f"{key}.svg"
        if path.is_file():
            data["packs"][key] = dict(entry, svg=path.read_text(encoding="utf-8"))
    attach_register(data)
    return data


def attach_register(data: dict) -> None:
    """Mark everything that points at a waiting register item as proposed or as holding a question.

    Proposals and questions live in the decision register; the design only lists their ids
    under 'decisions'. The rest of this script reads the marks set here.
    """
    register = data["register"]
    used: dict[str, list[str]] = {}
    for where, name, item in holders(data):
        for field in ("proposed", "open"):
            if field in item:
                data["problems"].append(
                    f"{where}: '{field}' is not kept here. Register the proposal or the question with the "
                    "track-decisions skill and list its id under 'decisions'")
                item.pop(field)
        waiting = [register[ident] for ident in item.get("decisions") or []
                   if ident in register and register[ident].get("status") == "waiting"]
        proposals = [entry for entry in waiting if entry.get("kind") == "proposal"]
        questions = [entry for entry in waiting if entry.get("kind") == "question"]
        if proposals:
            item["proposed"] = True
            item["_proposals"] = [(entry["id"], str(entry.get("title", ""))) for entry in proposals]
        if questions:
            item["open"] = [{"id": entry["id"], "question": entry.get("question", ""),
                             "waiting_on": entry.get("waiting_on") or []} for entry in questions]
        for ident in item.get("decisions") or []:
            label = name or where
            if label not in used.setdefault(ident, []):
                used[ident].append(label)
    data["used"] = used
    data["decisions"] = [entry for ident, entry in sorted(register.items())
                         if ident in used or (entry.get("raised") or {}).get("doc") == "architecture"]


def actors(data: dict) -> list[dict]:
    return [actor for actor in data["context"].get("actors") or [] if isinstance(actor, dict)]


def components(data: dict) -> list[dict]:
    return [item for item in data["components"].get("components") or [] if isinstance(item, dict)]


def environments(data: dict) -> list[dict]:
    return [item for item in data["infrastructure"].get("environments") or [] if isinstance(item, dict)]


def nodes_of(items) -> list[dict]:
    found = []
    for node in items or []:
        if isinstance(node, dict):
            found.append(node)
            found += nodes_of(node.get("children"))
    return found


def scenarios(data: dict) -> list[dict]:
    return [item for item in data["project"].get("scenarios") or [] if isinstance(item, dict)]


def cost_items(data: dict) -> list[dict]:
    return [item for item in data["costs"].get("items") or [] if isinstance(item, dict)]


def concerns(data: dict, area: str) -> dict[str, dict]:
    return {str(item.get("topic")): item for item in data["concerns"].get(area) or [] if isinstance(item, dict)}


def exceptions(entry: dict) -> dict[str, dict]:
    """Where a security or operations topic is handled differently in one environment."""
    value = entry.get("except")
    return {str(key): item for key, item in value.items() if isinstance(item, dict)} if isinstance(value, dict) else {}


def concern_state(entry: dict, parent: dict | None = None) -> str:
    if entry.get("status") in CONCERN_STATUSES:
        return entry["status"]
    if entry.get("proposed"):
        return "proposed"
    if entry.get("open") and not entry.get("how"):
        return "open"
    return concern_state(parent) if parent is not None else "open"


def waiting_on(question: dict) -> list[str]:
    value = question.get("waiting_on")
    return [str(name) for name in value] if isinstance(value, list) else []


def holders(data: dict) -> list[tuple[str, str, dict]]:
    """Everything that can carry a basis, a proposal or a question: (where, name, item)."""
    found = [("project", "", data["project"])]
    found += [(f"context {actor.get('key')}", str(actor.get("name")), actor) for actor in actors(data)]
    found += [(f"component {item.get('key')}", str(item.get("name")), item) for item in components(data)]
    for environment in environments(data):
        found += [(f"{environment.get('key')} {node.get('key')}", str(node.get("name")), node)
                  for node in nodes_of(environment.get("nodes"))]
    for area in ("security", "operations"):
        for topic, item in concerns(data, area).items():
            found.append((f"{area} {topic}", topic, item))
            found += [(f"{area} {topic} ({key})", topic, entry) for key, entry in exceptions(item).items()]
    found += [(f"cost {item.get('key')}", str(item.get("name")), item) for item in cost_items(data)]
    return found


def open_items(data: dict) -> list[tuple[str, str, dict]]:
    """Questions of the register that the design waits on: (id, title, question)."""
    return [(entry["id"], str(entry.get("title", "")), entry) for entry in data["decisions"]
            if entry.get("status") == "waiting" and entry.get("kind") == "question"]


def proposed_items(data: dict) -> list[tuple[str, str, str]]:
    """Proposals of the register that the design waits on: (id, title, summary)."""
    return [(entry["id"], str(entry.get("title", "")), str(entry.get("summary", ""))) for entry in data["decisions"]
            if entry.get("status") == "waiting" and entry.get("kind") == "proposal"]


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


def check_basis(label: str, item: dict, decisions: dict, known: dict, errors: list[str], warnings: list[str],
                need: bool) -> None:
    cited = item.get("requirements") or []
    made = item.get("decisions") or []
    for ident in cited:
        if not REQ_ID.match(str(ident)):
            errors.append(f"{label}: '{ident}' is not a requirement id")
        elif known and ident not in known:
            errors.append(f"{label}: requirement {ident} does not exist")
        elif known and known[ident].get("status") != "agreed":
            warnings.append(f"{label}: rests on {ident}, which is {known[ident].get('status')}, not agreed")
    alive = []
    for ident in made:
        entry = decisions.get(ident)
        if entry is None:
            errors.append(f"{label}: {ident} is not in the decision register")
        elif entry.get("status") in ("rejected", "withdrawn"):
            errors.append(f"{label}: {ident} was {entry['status']}; remove what it stood for, or cite what replaced it")
        else:
            alive.append(ident)
            carried = entry.get("reflected_in") or []
            if entry.get("status") in ("approved", "answered") and carried and not set(carried) & set(cited):
                warnings.append(f"{label}: {ident} is settled and carried by {', '.join(carried)}; cite the requirement")
    if need and not cited and not alive:
        errors.append(f"{label}: nothing asks for this. Cite the requirement it comes from; or, when you recommend "
                      "it, register a proposal with the track-decisions skill and list its id under 'decisions'")


def check_checked(label: str, checked, errors: list[str]) -> None:
    if not isinstance(checked, dict) or not checked.get("ref") or not DATE.match(str(checked.get("on", ""))):
        errors.append(f"{label}: 'checked' needs 'ref', where you looked it up, and 'on', the date you did (YYYY-MM-DD). "
                      "Do not write a version or a price from memory")


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    if project.get("history") is not None and not isinstance(project["history"], list):
        errors.append("project.json: 'history' is a list")
    for number, entry in enumerate(project["history"] if isinstance(project.get("history"), list) else [], 1):
        if not isinstance(entry, dict) or not entry.get("date") or not entry.get("summary"):
            errors.append(f"project.json history[{number}]: needs 'date' and 'summary'")
    known = requirement_items(data)
    confirmed = project.get("status") == "confirmed"
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    if project.get("status") not in STATUSES:
        errors.append(f"project.json: 'status' must be one of {', '.join(STATUSES)}")
    if confirmed and not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on", "")))):
        errors.append("project.json: a confirmed design needs 'confirmed_by' and 'confirmed_on'")
    if project.get("requirements_root") and not known:
        warnings.append(f"project.json: no requirements found under '{project['requirements_root']}'; requirement ids are not checked")
    scenario_keys = [scenario.get("key") for scenario in scenarios(data)]
    if not scenario_keys:
        errors.append("project.json: 'scenarios' is required: the levels of use the design and its cost are worked "
                      "out for, at least the expected one")
    for scenario in scenarios(data):
        if not KEY.match(str(scenario.get("key", ""))) or not scenario.get("name"):
            errors.append("project.json: every scenario needs a 'key' and a 'name'")
    for entry in project.get("usage") or []:
        if not entry.get("name") or not isinstance(entry.get("values"), dict) or not entry.get("basis"):
            errors.append("project.json: every 'usage' entry needs 'name', 'values' by scenario, and 'basis', who "
                          "said so or how it was worked out")
        else:
            errors += [f"project.json: usage '{entry['name']}': unknown scenario '{key}'"
                       for key in entry["values"] if key not in scenario_keys]

    decisions = data["register"]

    keys: dict[str, str] = {"system": "the system"}
    for actor in actors(data):
        label = f"context.json: {actor.get('key')}"
        if not KEY.match(str(actor.get("key", ""))) or actor["key"] in keys:
            errors.append(f"{label}: 'key' must be lowercase, start with a letter, and be used once")
            continue
        keys[actor["key"]] = "actor"
        if actor.get("kind") not in ACTOR_KINDS or not actor.get("name") or not actor.get("description"):
            errors.append(f"{label}: needs 'name', 'description' and 'kind', one of {', '.join(ACTOR_KINDS)}")
        check_basis(label, actor, decisions, known, errors, warnings, need=True)
    for flow in data["context"].get("flows") or []:
        for end in (flow.get("from"), flow.get("to")):
            if end not in keys:
                errors.append(f"context.json: a flow names '{end}', which is neither an actor nor 'system'")
    if not actors(data):
        errors.append("context.json: 'actors' is required: who and what the system deals with")

    component_keys = {}
    for item in components(data):
        label = f"components.json: {item.get('key')}"
        if not KEY.match(str(item.get("key", ""))) or item["key"] in keys:
            errors.append(f"{label}: 'key' must be lowercase, start with a letter, and differ from every actor and component")
            continue
        keys[item["key"]] = "component"
        component_keys[item["key"]] = item
        if item.get("kind") not in COMPONENT_KINDS:
            errors.append(f"{label}: 'kind' must be one of {', '.join(COMPONENT_KINDS)}")
        if item.get("tier") and item["tier"] not in TIERS:
            errors.append(f"{label}: 'tier' must be one of {', '.join(TIERS)}")
        if not item.get("name") or not item.get("responsibility"):
            errors.append(f"{label}: 'name' and 'responsibility' are required")
        technology = item.get("technology")
        if not isinstance(technology, dict) or not technology.get("product"):
            if not item.get("open") and not item.get("proposed"):
                errors.append(f"{label}: 'technology' needs a 'product'; while it is undecided, list the waiting "
                              "register item under 'decisions'")
        else:
            if not technology.get("version") and technology.get("managed") is not True:
                errors.append(f"{label}: the technology needs a 'version'; a design without versions cannot be built or costed. "
                              "A managed service that has no version to choose says '\"managed\": true' instead")
            check_checked(f"{label}: technology", technology.get("checked"), errors)
            if technology.get("support_until") and not DATE.match(str(technology["support_until"])):
                errors.append(f"{label}: 'support_until' is a date, YYYY-MM-DD")
        if item.get("icon") and not icon_known(data, item["icon"]):
            errors.append(f"{label}: unknown icon '{item['icon']}'. Find one with --icons WORD")
        check_basis(label, item, decisions, known, errors, warnings, need=True)
    if not component_keys:
        errors.append("components.json: 'components' is required")
    for link in data["components"].get("connections") or []:
        for end in (link.get("from"), link.get("to")):
            if end not in keys or end == "system":
                errors.append(f"components.json: a connection names '{end}', which is neither a component nor an actor")
        if not link.get("label"):
            errors.append(f"components.json: the connection {link.get('from')} to {link.get('to')} needs a 'label': "
                          "the protocol and what goes over it")

    placed = set()
    for environment in environments(data):
        name = environment.get("key")
        if not KEY.match(str(name or "")) or not environment.get("name"):
            errors.append("infrastructure.json: every environment needs a 'key' and a 'name'")
        node_keys = {}
        for node in nodes_of(environment.get("nodes")):
            label = f"infrastructure.json: {name} {node.get('key')}"
            if not KEY.match(str(node.get("key", ""))) or node["key"] in node_keys:
                errors.append(f"{label}: 'key' must be lowercase, start with a letter, and be used once in the environment")
                continue
            node_keys[node["key"]] = node
            group = bool(node.get("children"))
            kinds = NODE_GROUPS if group else NODE_LEAVES
            if node.get("kind") not in kinds:
                errors.append(f"{label}: 'kind' must be one of {', '.join(kinds)}"
                              + (" for a node that holds others" if group else " for a node that holds nothing"))
            if not node.get("name") and node.get("kind") not in ("row", "column"):
                errors.append(f"{label}: 'name' is required")
            if node.get("name") and node.get("kind") in ("row", "column"):
                errors.append(f"{label}: a 'row' or 'column' only arranges what it holds and has no name; use 'group' "
                              "for a named frame")
            if node.get("icon") and not icon_known(data, node["icon"]):
                errors.append(f"{label}: unknown icon '{node['icon']}'. Find one with --icons WORD, or add a vendor "
                              "icon with vendor_icons.py")
            for key in node.get("runs") or []:
                if key not in component_keys:
                    errors.append(f"{label}: runs '{key}', which is not a component")
                placed.add(key)
            if not group and node.get("kind") not in ("internet", "user"):
                check_basis(label, node, decisions, known, errors, warnings, need=not node.get("runs"))
            else:
                check_basis(label, node, decisions, known, errors, warnings, need=False)
        for link in environment.get("connections") or []:
            for end in (link.get("from"), link.get("to")):
                if end not in node_keys:
                    errors.append(f"infrastructure.json: {name}: a connection names '{end}', which is not a node here")
    if environments(data):
        for key, item in component_keys.items():
            external = item.get("hosted") == "external"
            if key not in placed and not external and not item.get("proposed"):
                warnings.append(f"components.json: {key} runs on no node of any environment")
    elif confirmed:
        errors.append("infrastructure.json: a confirmed design shows where the components run")

    for area, topics in (("security", SECURITY_TOPICS), ("operations", OPERATIONS_TOPICS)):
        entries = concerns(data, area)
        for topic, entry in entries.items():
            label = f"concerns.json: {area} {topic}"
            if topic not in topics:
                errors.append(f"{label}: unknown topic; the topics are {', '.join(topics)}")
            status = entry.get("status")
            if status in CONCERN_STATUSES and entry.get("proposed"):
                errors.append(f"{label}: 'status' is {status}, yet {', '.join(ident for ident, _ in entry.get('_proposals') or [])} is a proposal that waits. "
                              "A topic whose answer is a waiting proposal has no 'status'; it gets one when the proposal is approved")
            if status == "decided":
                if not entry.get("how"):
                    errors.append(f"{label}: 'how' is required: what is done, in a sentence a newcomer understands")
                check_basis(label, entry, decisions, known, errors, warnings, need=True)
            elif status == "not_needed":
                if not entry.get("reason") or not entry.get("approved_by"):
                    errors.append(f"{label}: leaving a topic out is a decision too: give 'reason' and 'approved_by'")
                check_basis(label, entry, decisions, known, errors, warnings, need=False)
            elif entry.get("proposed"):
                if not entry.get("how"):
                    errors.append(f"{label}: a proposed answer says 'how' it would be done")
                check_basis(label, entry, decisions, known, errors, warnings, need=False)
            elif entry.get("open"):
                check_basis(label, entry, decisions, known, errors, warnings, need=False)
            else:
                errors.append(f"{label}: 'status' is decided or not_needed; while it is neither, list the waiting "
                              "register item (a question, or a proposal with 'how' it would be done) under 'decisions'")
        environment_names = [environment.get("key") for environment in environments(data)]
        for topic, entry in entries.items():
            if "except" in entry and not isinstance(entry["except"], dict):
                errors.append(f"concerns.json: {area} {topic}: 'except' maps an environment key to what differs there")
            for key, other in exceptions(entry).items():
                label = f"concerns.json: {area} {topic} ({key})"
                if key not in environment_names:
                    errors.append(f"{label}: '{key}' is not an environment")
                state = other.get("status")
                if state == "not_needed":
                    if not other.get("reason") or not other.get("approved_by"):
                        errors.append(f"{label}: leaving it out in one environment needs 'reason' and 'approved_by'")
                elif state not in (None, "decided"):
                    errors.append(f"{label}: 'status' is decided or not_needed")
                elif not other.get("how") and not other.get("open"):
                    errors.append(f"{label}: say 'how' it differs in this environment, or list a waiting question "
                                  "of the register under 'decisions'")
                check_basis(label, other, decisions, known, errors, warnings, need=False)
        missing = [topic for topic in topics if topic not in entries]
        if missing:
            message = f"concerns.json: {area}: not yet settled: {', '.join(missing)}"
            (errors if confirmed else warnings).append(message + (
                ". Each is decided, left out on purpose with a reason, or held as an open question" if confirmed else ""))

    currency = data["costs"].get("currency")
    items = cost_items(data)
    if items and not currency:
        errors.append("costs.json: 'currency' is required")
    cost_keys = set()
    environment_keys = [environment.get("key") for environment in environments(data)]
    for item in items:
        label = f"costs.json: {item.get('key')}"
        if not KEY.match(str(item.get("key", ""))) or item["key"] in cost_keys:
            errors.append(f"{label}: 'key' must be lowercase, start with a letter, and be used once")
            continue
        cost_keys.add(item["key"])
        if not item.get("name") or not item.get("unit"):
            errors.append(f"{label}: 'name' and 'unit' (what one unit of the price is) are required")
        if item.get("environment") not in environment_keys:
            errors.append(f"{label}: 'environment' must be one of {', '.join(map(str, environment_keys))}")
        quantity = item.get("quantity")
        if not isinstance(quantity, dict) or set(quantity) != set(scenario_keys) or not all(
                isinstance(value, (int, float)) and not isinstance(value, bool) for value in quantity.values()):
            errors.append(f"{label}: 'quantity' gives a number of units a month for every scenario "
                          f"({', '.join(map(str, scenario_keys))})")
        if not item.get("basis"):
            errors.append(f"{label}: 'basis' says how the quantity follows from the usage")
        price = item.get("unit_price")
        if price is None:
            if not item.get("open"):
                errors.append(f"{label}: no 'unit_price'. Look it up on the provider's price page, or list a waiting "
                              "question of the register under 'decisions'; never estimate a price")
        elif not isinstance(price, (int, float)) or isinstance(price, bool):
            errors.append(f"{label}: 'unit_price' is a number in {currency}")
        else:
            check_checked(label, item.get("checked"), errors)
        check_basis(label, item, decisions, known, errors, warnings, need=False)
    local = data["costs"].get("local")
    if local is not None:
        rate = local.get("rate") if isinstance(local, dict) else None
        if not isinstance(local, dict) or not local.get("currency") or not isinstance(rate, (int, float)) \
                or isinstance(rate, bool) or rate <= 0:
            errors.append("costs.json: 'local' needs 'currency', the currency the customer pays in, and 'rate', how "
                          f"many of it one {currency} is")
        else:
            check_checked("costs.json: local: the exchange rate", local.get("checked"), errors)
    if confirmed and not items:
        errors.append("costs.json: a confirmed design gives the expected cost of each service")
    for environment in environments(data):
        for node in nodes_of(environment.get("nodes")):
            if not node.get("children") and node.get("kind") not in ("internet", "user") and not node.get("free") \
                    and not any(item.get("node") == node.get("key") and item.get("environment") == environment.get("key")
                                for item in items):
                warnings.append(f"costs.json: {environment.get('key')} {node.get('key')} has no cost item; add one, or "
                                "mark the node \"free\": true when it costs nothing")

    cited = set()
    for _, _, item in holders(data):
        cited.update(item.get("requirements") or [])
    for ident, requirement in sorted(known.items()):
        if requirement.get("category") in ARCHITECTURAL and requirement.get("status") == "agreed" and ident not in cited \
                and ident not in {entry.get("id") for entry in project.get("not_architectural") or []}:
            warnings.append(f"{ident} ({requirement.get('category')}) is agreed but nothing in the design answers it")
    for entry in project.get("not_architectural") or []:
        if not entry.get("id") or not entry.get("reason") or (known and entry["id"] not in known):
            errors.append("project.json: every 'not_architectural' entry needs an existing 'id' and a 'reason'")

    for entry in data["decisions"]:
        if entry.get("status") == "waiting" and entry["id"] not in data["used"]:
            warnings.append(f"{entry['id']} was raised from the architecture and still waits, but nothing in the design "
                            "lists it. List it under 'decisions' where it belongs, or withdraw it in the register")
    if confirmed:
        waiting = proposed_items(data)
        asked = open_items(data)
        if waiting:
            errors.append(f"project.json: confirmed but {len(waiting)} proposal(s) still wait in the decision register")
        if asked:
            errors.append(f"project.json: confirmed but {len(asked)} question(s) still wait in the decision register")
    return errors, warnings


def icon_known(data: dict, name: str) -> bool:
    if name.startswith("pack:"):
        return name[5:] in data["packs"]
    return name in icons.ICONS


def icon_args(data: dict, name: str, default: str) -> dict:
    if name and name.startswith("pack:") and name[5:] in data["packs"]:
        return {"image": data["packs"][name[5:]]["svg"]}
    return {"icon": name if name and name in icons.ICONS else default}


def svg_icon(name: str) -> str:
    body = icons.ICONS.get(name)
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{body}</svg>' if body else ""


def table(headers: list[str], rows: list[str], cls: str = "") -> str:
    head = "".join(f"<th>{html.escape(text)}</th>" for text in headers)
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def refs(idents, named: bool = True) -> str:
    """Ids as the reader sees them: with their names, or bare where the name or the question stands right beside."""
    out = []
    for ident in idents or []:
        text = html.escape(str(ident))
        shown = html.escape(ref(ident)) if named else text
        out.append(f'<a class="ref" href="#{text}">{shown}</a>' if DEC_ID.match(str(ident)) else shown)
    return "<br>".join(out)


BASIS_SEEN: set = set()


def new_table() -> None:
    """A table names a decision the first time it cites it; later rows of the same table carry the id alone."""
    BASIS_SEEN.clear()


def first_time(idents) -> list:
    out = []
    for ident in idents or []:
        out.append((ident, ident not in BASIS_SEEN))
        BASIS_SEEN.add(ident)
    return out


def basis_cell(item: dict) -> str:
    if item.get("proposed"):
        BASIS_SEEN.update(ident for ident, _ in item.get("_proposals") or [])
    parts = [refs([ident], first) for ident, first in first_time((item.get("decisions") or []) + (item.get("requirements") or []))]
    return "<br>".join(parts)


def ask_lines(item: dict, labels: dict) -> str:
    out = ""
    if item.get("proposed"):
        out += "".join(f'<span class="sub warn">{html.escape(labels["proposed"])}: {refs([ident], False)} {inline(title)}</span>'
                       for ident, title in item.get("_proposals") or [])
    for question in item.get("open") or []:
        out += (f'<span class="ask-line"><b>{html.escape(labels["open"])}</b> {refs([question["id"]], False)} {inline(question.get("title") or question["question"])} '
                f'<span class="who-waits">{html.escape(labels["waiting_on"])}: '
                f'{inline(", ".join(waiting_on(question)))}</span></span>')
    return out


def tech_text(technology) -> str:
    if not isinstance(technology, dict) or not technology.get("product"):
        return ""
    return f'{technology["product"]} {technology.get("version", "")}'.strip()


def figure(svg: str, labels: dict, credit: str = "") -> str:
    return (f'<div class="diagram-bar"><button class="zoom" type="button" data-full="{html.escape(labels["zoom_full"])}" '
            f'data-fit="{html.escape(labels["zoom_fit"])}">{html.escape(labels["zoom_full"])}</button></div>'
            f'<div class="diagram">{svg}</div>' + (f'<p class="credit">{html.escape(credit)}</p>' if credit else ""))


def context_diagram(data: dict) -> tuple[diagram.Box, list[diagram.Line]]:
    project = data["project"]
    people = [actor for actor in actors(data) if actor.get("kind") in ("person", "team")]
    others = [actor for actor in actors(data) if actor.get("kind") not in ("person", "team")]

    def box(actor: dict) -> diagram.Box:
        style = "person" if actor.get("kind") in ("person", "team") else "external"
        return diagram.Box(actor["key"], actor["name"], style=style, href=f'#ctx-{actor["key"]}',
                           proposed=bool(actor.get("proposed")), asks=len(actor.get("open") or []),
                           **icon_args(data, actor.get("icon", ""), ACTOR_KINDS.get(actor.get("kind"), "user")))

    columns = []
    if people:
        columns.append(diagram.Box("g_people", "", children=[box(actor) for actor in people], layout="column"))
    columns.append(diagram.Box("system", str(project.get("system_name") or project["title"]), style="system",
                               icon="app-window"))
    if others:
        columns.append(diagram.Box("g_others", "", children=[box(actor) for actor in others], layout="column"))
    root = diagram.Box("root", "", children=columns, layout="row")
    lines = [diagram.Line(flow["from"], flow["to"], str(flow.get("label", "")), both=bool(flow.get("both")))
             for flow in data["context"].get("flows") or []]
    return root, lines


def component_tier(item: dict) -> str:
    return item.get("tier") or COMPONENT_KINDS.get(item.get("kind"), ("box", "application"))[1]


def component_diagram(data: dict, labels: dict) -> tuple[diagram.Box, list[diagram.Line]]:
    project = data["project"]
    links = [link for link in data["components"].get("connections") or []]
    used = {end for link in links for end in (link.get("from"), link.get("to"))}
    people = [actor for actor in actors(data) if actor["key"] in used and actor.get("kind") in ("person", "team")]
    others = [actor for actor in actors(data) if actor["key"] in used and actor.get("kind") not in ("person", "team")]

    def actor_box(actor: dict) -> diagram.Box:
        style = "person" if actor.get("kind") in ("person", "team") else "external"
        return diagram.Box(actor["key"], actor["name"], style=style,
                           **icon_args(data, actor.get("icon", ""), ACTOR_KINDS.get(actor.get("kind"), "user")))

    def box(item: dict) -> diagram.Box:
        return diagram.Box(item["key"], item["name"], sub=tech_text(item.get("technology")),
                           style="data" if component_tier(item) == "data" else "plain", href=f'#cmp-{item["key"]}',
                           proposed=bool(item.get("proposed")), asks=len(item.get("open") or []),
                           **icon_args(data, item.get("icon", ""), COMPONENT_KINDS.get(item.get("kind"), ("box",))[0]))

    tiers = []
    for tier in TIERS:
        members = [box(item) for item in components(data) if component_tier(item) == tier]
        if members:
            tiers.append(diagram.Box(f"tier_{tier}", labels["tier_" + tier], style="zone", children=members, layout="column"))
    columns = []
    if people:
        columns.append(diagram.Box("g_people", "", children=[actor_box(actor) for actor in people], layout="column"))
    columns.append(diagram.Box("g_system", str(project.get("system_name") or project["title"]), style="boundary",
                               children=tiers, layout="row"))
    if others:
        columns.append(diagram.Box("g_others", "", children=[actor_box(actor) for actor in others], layout="column"))
    lines = [diagram.Line(link["from"], link["to"], str(link.get("label", "")), dashed=bool(link.get("async")),
                          both=bool(link.get("both"))) for link in links]
    return diagram.Box("root", "", children=columns, layout="row"), lines


def infra_diagram(data: dict, environment: dict) -> tuple[diagram.Box, list[diagram.Line]]:
    names = {item["key"]: item["name"] for item in components(data)}

    def box(node: dict) -> diagram.Box:
        children = [box(child) for child in node.get("children") or [] if isinstance(child, dict)]
        if children:
            default, style = NODE_GROUPS.get(node.get("kind"), ("", "zone"))
            arrange = node["kind"] if node.get("kind") in ("row", "column") else str(node.get("layout", ""))
            return diagram.Box(node["key"], str(node.get("name", "")), sub=str(node.get("detail", "")), style=style,
                               layout=arrange, children=children,
                               **icon_args(data, node.get("icon", ""), default))
        sub = str(node.get("service") or "")
        if node.get("spec"):
            sub = f"{sub} {node['spec']}".strip()
        runs = [names.get(key, key) for key in node.get("runs") or []]
        title = node["name"] if node.get("name") else ", ".join(runs)
        count = node.get("count")
        return diagram.Box(node["key"], title, sub=sub, href=f'#node-{environment["key"]}-{node["key"]}',
                           style="data" if node.get("kind") in ("database", "storage", "cache", "queue") else
                           "person" if node.get("kind") in ("user", "internet") else "plain",
                           proposed=bool(node.get("proposed")), asks=len(node.get("open") or []),
                           badge=f"x{count}" if isinstance(count, int) and count > 1 else "",
                           **icon_args(data, node.get("icon", ""), NODE_LEAVES.get(node.get("kind"), "box")))

    top = [box(node) for node in environment.get("nodes") or [] if isinstance(node, dict)]
    lines = [diagram.Line(link["from"], link["to"], str(link.get("label", "")), dashed=bool(link.get("async")),
                          both=bool(link.get("both"))) for link in environment.get("connections") or []]
    return diagram.Box("root", "", children=top, layout=str(environment.get("layout") or "row")), lines


def pack_credit(data: dict, labels: dict) -> str:
    vendors = sorted({str(entry.get("vendor")) for entry in data["packs"].values() if entry.get("vendor")})
    return labels["icon_credit"].format(vendors=", ".join(vendors)) if vendors else ""


def waiting_html(data: dict, labels: dict) -> str:
    out = ""
    # the parts of the design that wait on an item, by the names the reader knows
    places_of = lambda ident: list(dict.fromkeys(place_name(data, where, name, labels) for where, name, holder in holders(data)
                                                 if ident in (holder.get("decisions") or []) and not DEC_ID.match(where)))
    asked = open_items(data)
    if asked:
        parties: list[str] = []
        for _, _, question in asked:
            parties += [name for name in waiting_on(question) if name not in parties]
        blocks = []
        for party in parties:
            rows = [f'<tr><td class="code nowrap">{refs([where], False)}</td><td>{inline(name)}</td>'
                    f'<td>{inline(question["question"])}</td><td>{"<br>".join(html.escape(place) for place in places_of(where))}</td></tr>'
                    for where, name, question in asked if party in waiting_on(question)]
            blocks.append(f'<h4 class="party">{inline(party)}<span class="count">{len(rows)}</span></h4>'
                          + table([labels["id"], labels["item"], labels["question"], labels["where"]], rows))
        out += (f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} '
                f'<span class="pill stage-draft">{len(asked)}</span></h2>'
                f'<p class="note">{html.escape(labels["open_note"])}</p>{"".join(blocks)}</div>')
    waiting = proposed_items(data)
    if waiting:
        rows = [f'<tr><td class="code nowrap">{refs([where], False) if DEC_ID.match(where) else html.escape(where)}</td>'
                f'<td>{inline(name)}</td><td>{inline(basis)}</td><td>{"<br>".join(html.escape(place) for place in places_of(where))}</td></tr>'
                for where, name, basis in waiting]
        out += (f'<div class="proposed"><h2>{html.escape(labels["proposed_title"])} '
                f'<span class="pill stage-draft">{len(waiting)}</span></h2>'
                f'<p class="note">{html.escape(labels["proposed_note"])}</p>'
                + table([labels["id"], labels["item"], labels["why"], labels["where"]], rows) + "</div>")
    return out


def render_overview(data: dict, labels: dict) -> str:
    project = data["project"]
    out = []
    names = [scenario["name"] for scenario in scenarios(data)]
    if project.get("usage"):
        rows = [f'<tr><td class="name">{inline(entry["name"])}</td>'
                + "".join(f'<td class="center">{inline(entry["values"].get(scenario["key"], ""))}</td>'
                          for scenario in scenarios(data))
                + f'<td>{inline(entry.get("basis", ""))}</td></tr>' for entry in project["usage"]]
        out.append(f'<h2 class="sec-h">{html.escape(labels["usage"])}</h2><p class="note">{html.escape(labels["usage_note"])}</p>'
                   + table([labels["measure"], *names, labels["based_on"]], rows))
    rows = [f'<tr><td class="name">{inline(scenario["name"])}</td><td>{inline(scenario.get("description", ""))}</td></tr>'
            for scenario in scenarios(data)]
    out.append(f'<h2 class="sec-h">{html.escape(labels["scenarios"])}</h2>' + table([labels["scenario"], labels["means"]], rows))
    if project.get("constraints"):
        rows = [f'<tr><td>{inline(entry.get("text", ""))}</td><td>{refs(entry.get("requirements"))}'
                f'{inline(entry.get("basis", ""))}</td></tr>' for entry in project["constraints"]]
        out.append(f'<h2 class="sec-h">{html.escape(labels["constraints"])}</h2>' + table([labels["constraint"], labels["based_on"]], rows))
    return "".join(out) + waiting_html(data, labels)


def render_context(data: dict, labels: dict) -> str:
    root, lines = context_diagram(data)
    new_table()
    rows = [f'<tr id="ctx-{actor["key"]}"><td class="name"><span class="who">'
            f'{svg_icon(ACTOR_KINDS.get(actor.get("kind"), "user"))}{inline(actor["name"])}</span></td>'
            f'<td class="center">{html.escape(labels["actor_" + str(actor.get("kind"))])}</td>'
            f'<td class="w">{inline(actor.get("description", ""))}{ask_lines(actor, labels)}</td>'
            f'<td>{basis_cell(actor)}</td></tr>' for actor in actors(data)]
    flows = [f'<tr><td>{inline(name_of(data, flow["from"]))}</td><td>{inline(name_of(data, flow["to"]))}</td>'
             f'<td>{inline(flow.get("label", ""))}</td><td>{inline(flow.get("description", ""))}</td></tr>'
             for flow in data["context"].get("flows") or []]
    return (f'<p class="note">{html.escape(labels["context_note"])}</p>'
            + figure(diagram.render(root, lines, "ctx"), labels, pack_credit(data, labels))
            + table([labels["actor"], labels["kind"], labels["description"], labels["based_on"]], rows, "wide")
            + (f'<h2 class="sec-h">{html.escape(labels["flows"])}</h2>'
               + table([labels["from"], labels["to"], labels["what"], labels["description"]], flows) if flows else ""))


def name_of(data: dict, key: str) -> str:
    if key == "system":
        return str(data["project"].get("system_name") or data["project"]["title"])
    for item in actors(data) + components(data):
        if item.get("key") == key:
            return str(item.get("name"))
    return key


def render_components(data: dict, labels: dict) -> str:
    root, lines = component_diagram(data, labels)
    new_table()
    rows = []
    for item in components(data):
        technology = item.get("technology") if isinstance(item.get("technology"), dict) else {}
        checked = technology.get("checked") or {}
        support = (f'<span class="sub">{html.escape(labels["support_until"])} {html.escape(str(technology["support_until"]))}</span>'
                   if technology.get("support_until") else "")
        looked = (f'<span class="sub">{html.escape(labels["checked"])} {html.escape(str(checked.get("on", "")))}: '
                  f'{inline(checked.get("ref", ""))}</span>' if checked else "")
        rows.append(
            f'<tr id="cmp-{item["key"]}"><td class="name"><span class="who">'
            f'{svg_icon(COMPONENT_KINDS.get(item.get("kind"), ("box",))[0])}{inline(item["name"])}</span>'
            f'<span class="sub">{html.escape(labels["kind_" + str(item.get("kind"))])}</span></td>'
            f'<td><b>{inline(tech_text(technology))}</b>{support}{looked}</td>'
            f'<td class="w">{inline(item.get("responsibility", ""))}{ask_lines(item, labels)}</td>'
            f'<td>{basis_cell(item)}</td></tr>')
    links = [f'<tr><td>{inline(name_of(data, link["from"]))}</td><td>{inline(name_of(data, link["to"]))}</td>'
             f'<td>{inline(link.get("label", ""))}</td><td class="center">'
             f'{html.escape(labels["async"] if link.get("async") else labels["sync"])}</td>'
             f'<td>{inline(link.get("description", ""))}</td></tr>' for link in data["components"].get("connections") or []]
    return (f'<p class="note">{html.escape(labels["components_note"])}</p>'
            + figure(diagram.render(root, lines, "cmp"), labels, pack_credit(data, labels))
            + table([labels["component"], labels["technology"], labels["responsibility"],
                     labels["based_on"]], rows, "wide")
            + f'<h2 class="sec-h">{html.escape(labels["connections"])}</h2>'
            + table([labels["from"], labels["to"], labels["what"], labels["mode"], labels["description"]], links))


def compare_environments(data: dict, labels: dict) -> str:
    """One row for each thing, one column for each environment, so the differences show."""
    found = environments(data)
    if len(found) < 2:
        return ""
    order: list[str] = []
    cells: dict[str, dict[str, dict]] = {}
    for environment in found:
        for node in nodes_of(environment.get("nodes")):
            if node.get("children") or node.get("kind") in ("internet", "user"):
                continue
            if node["key"] not in cells:
                order.append(node["key"])
                cells[node["key"]] = {}
            cells[node["key"]][environment["key"]] = node

    def text(node: dict | None) -> tuple:
        if node is None:
            return ("", "", 0)
        count = node.get("count")
        return (str(node.get("service", "")), str(node.get("spec", "")), count if isinstance(count, int) else 1)

    rows = []
    for key in order:
        per = cells[key]
        values = [text(per.get(environment["key"])) for environment in found]
        differs = len(set(values)) > 1
        first = next(iter(per.values()))
        row_class = ' class="differs"' if differs else ""
        row = (f'<tr{row_class}><td class="name">{inline(first["name"])}'
               f'<span class="sub">{inline(first.get("service", ""))}</span></td>')
        for environment in found:
            node = per.get(environment["key"])
            if node is None:
                row += f'<td class="center absent">{html.escape(labels["absent"])}</td>'
                continue
            service, spec, count = text(node)
            other = f'<span class="sub">{inline(service)}</span>' if service != str(first.get("service", "")) else ""
            row += (f'<td><a class="plainlink" href="#node-{environment["key"]}-{key}">{inline(spec) or "&#10003;"}'
                    + (f" <b>×{count}</b>" if count > 1 else "") + f"</a>{other}"
                    + ("" if not node.get("proposed") else f' <span class="pill status-proposed">{html.escape(labels["proposed"])}</span>')
                    + "</td>")
        rows.append(row + "</tr>")
    return (f'<h2 class="sec-h">{html.escape(labels["env_compare"])}</h2>'
            f'<p class="note">{html.escape(labels["env_compare_note"])}</p>'
            + table([labels["node"], *[environment["name"] for environment in found]], rows, "compare"))


def render_infrastructure(data: dict, labels: dict) -> str:
    names = {item["key"]: item["name"] for item in components(data)}
    out = [f'<p class="note">{html.escape(labels["infra_note"])}</p>', compare_environments(data, labels)]
    if len(environments(data)) > 1:
        out.append('<div class="envs"><span>' + html.escape(labels["environment"]) + "</span>" + "".join(
            f'<button type="button" data-env="env-{environment["key"]}">{inline(environment["name"])}</button>'
            for environment in environments(data)) + "</div>")
    for environment in environments(data):
        root, lines = infra_diagram(data, environment)
        new_table()
        rows = []

        def add(items, depth: int, path: str) -> None:
            for node in items or []:
                if not isinstance(node, dict):
                    continue
                if node.get("children"):
                    add(node["children"], depth + 1, " / ".join(part for part in (path, str(node.get("name", ""))) if part))
                    continue
                runs = ", ".join(names.get(key, key) for key in node.get("runs") or [])
                count = node.get("count")
                rows.append(
                    f'<tr id="node-{environment["key"]}-{node["key"]}"><td class="name">{inline(node["name"])}'
                    f'<span class="sub">{inline(path)}</span></td>'
                    f'<td>{inline(node.get("service", ""))}</td><td>{inline(node.get("spec", ""))}'
                    + (f'<span class="sub">{html.escape(labels["count"])} {count}</span>' if count else "")
                    + f'</td><td>{inline(runs)}</td>'
                    f'<td class="w">{inline(node.get("detail", ""))}{ask_lines(node, labels)}</td>'
                    f'<td>{basis_cell(node)}</td></tr>')

        add(environment.get("nodes"), 0, "")
        links = [f'<tr><td>{inline(node_name(environment, link["from"]))}</td><td>{inline(node_name(environment, link["to"]))}</td>'
                 f'<td>{inline(link.get("label", ""))}</td><td>{inline(link.get("description", ""))}</td></tr>'
                 for link in environment.get("connections") or []]
        out.append(
            f'<div class="env" id="env-{environment["key"]}"><h3>{inline(environment["name"])}</h3>'
            f'<p class="note">{inline(environment.get("purpose", ""))}</p>'
            + figure(diagram.render(root, lines, f'env-{environment["key"]}'), labels, pack_credit(data, labels))
            + table([labels["node"], labels["service"], labels["spec"], labels["runs"],
                     labels["description"], labels["based_on"]], rows, "wide")
            + (f'<h4 class="diagram-title">{html.escape(labels["network_rules"])}</h4>'
               + table([labels["from"], labels["to"], labels["what"], labels["description"]], links) if links else "")
            + "</div>")
    if not environments(data):
        out.append(f'<p class="note">{html.escape(labels["nothing_yet"])}</p>')
    return "".join(out)


def node_name(environment: dict, key: str) -> str:
    for node in nodes_of(environment.get("nodes")):
        if node.get("key") == key:
            return str(node.get("name"))
    return key


def render_concerns(data: dict, labels: dict, area: str, topics: tuple) -> str:
    new_table()
    entries = concerns(data, area)
    rows = []
    for topic in topics:
        entry = entries.get(topic)
        if entry is None:
            rows.append(f'<tr><td class="name">{html.escape(labels["topic_" + topic])}'
                        f'<span class="sub">{html.escape(labels["ask_" + topic])}</span></td>'
                        f'<td class="center"><span class="pill status-open">{html.escape(labels["status_unsettled"])}</span></td>'
                        f'<td></td><td></td></tr>')
            continue
        status = entry.get("status") or ("proposed" if entry.get("proposed") else "open")
        text = entry.get("reason") if status == "not_needed" else entry.get("how", "")
        approved = (f'<span class="sub">{html.escape(labels["approved_by"])} {inline(entry.get("approved_by", ""))}</span>'
                    if status == "not_needed" else "")
        names = {environment["key"]: environment["name"] for environment in environments(data)}
        differs = ""
        for key, other in exceptions(entry).items():
            state = concern_state(other, entry)
            words = other.get("reason") if state == "not_needed" else other.get("how", "")
            by = (f' <span class="who-waits">({html.escape(labels["approved_by"])} {inline(other.get("approved_by", ""))})</span>'
                  if state == "not_needed" else "")
            pill = (f'<span class="pill status-{state}">{html.escape(labels["status_" + state])}</span> '
                    if state != status else "")
            differs += (f'<div class="except"><b>{inline(names.get(key, key))}</b>{pill}{inline(words or "")}{by}'
                        f' {basis_cell(other)}{ask_lines(other, labels)}</div>')
        rows.append(f'<tr id="{area}-{topic}"><td class="name">{html.escape(labels["topic_" + topic])}'
                    f'<span class="sub">{html.escape(labels["ask_" + topic])}</span></td>'
                    f'<td class="center"><span class="pill status-{status}">{html.escape(labels["status_" + status])}</span></td>'
                    f'<td class="w">{inline(text or "")}{approved}{ask_lines(entry, labels)}{differs}</td>'
                    f'<td>{basis_cell(entry)}</td></tr>')
    return (f'<p class="note">{html.escape(labels[area + "_note"])}</p>'
            + table([labels["topic"], labels["status"], labels["how"], labels["based_on"]], rows, "wide"))


def unit_money(value: float) -> str:
    text = f"{value:,.4f}".rstrip("0").rstrip(".")
    return text if "." not in text or len(text.split(".")[1]) >= 2 else f"{value:,.2f}"


def money(value: float, currency: str) -> str:
    return f"{value:,.2f}" if abs(value) < 1000 and value != int(value) else f"{value:,.0f}"


def cost_totals(data: dict) -> tuple[dict, dict, bool]:
    """Monthly cost by environment and scenario, the totals, and whether any price is missing."""
    by_environment: dict[str, dict[str, float]] = {}
    totals = {scenario["key"]: 0.0 for scenario in scenarios(data)}
    missing = False
    for item in cost_items(data):
        price = item.get("unit_price")
        if not isinstance(price, (int, float)) or isinstance(price, bool):
            missing = True
            continue
        for key in totals:
            amount = round(price * float((item.get("quantity") or {}).get(key, 0)), 2)     # as shown on the row, so the rows add up to the totals
            by_environment.setdefault(item.get("environment"), {name: 0.0 for name in totals})[key] += amount
            totals[key] += amount
    return by_environment, {key: round(value, 2) for key, value in totals.items()}, missing


def local_money(data: dict) -> dict | None:
    """The customer's own currency and the rate to it, when the source gives one."""
    local = data["costs"].get("local")
    if isinstance(local, dict) and local.get("currency") and isinstance(local.get("rate"), (int, float)):
        return local
    return None


def render_costs(data: dict, labels: dict) -> str:
    items = cost_items(data)
    if not items:
        return f'<p class="note">{html.escape(labels["nothing_yet"])}</p>'
    currency = str(data["costs"].get("currency", ""))
    by_environment, totals, missing = cost_totals(data)
    keys = [scenario["key"] for scenario in scenarios(data)]
    summary = []
    for environment in environments(data):
        if environment["key"] in by_environment:
            summary.append(f'<tr><td class="name">{inline(environment["name"])}</td>' + "".join(
                f'<td class="num">{money(by_environment[environment["key"]][key], currency)}</td>' for key in keys) + "</tr>")
    summary.append(f'<tr class="total"><td>{html.escape(labels["total_month"])} ({html.escape(currency)})</td>'
                   + "".join(f'<td class="num">{money(totals[key], currency)}</td>' for key in keys) + "</tr>")
    if local_money(data):
        rate = local_money(data)
        summary.append(f'<tr class="total local"><td>{html.escape(labels["total_month"])} ({html.escape(str(rate["currency"]))})</td>'
                       + "".join(f'<td class="num">{money(totals[key] * rate["rate"], "")}</td>' for key in keys) + "</tr>")
    by_env = (f'<h2 class="sec-h">{html.escape(labels["cost_by_env"])}</h2><div class="table-wrap"><table class="cost short">'
              f'<thead><tr><th>{html.escape(labels["environment"])}</th>'
              + "".join(f'<th class="num">{html.escape(scenario["name"])}</th>' for scenario in scenarios(data))
              + f'</tr></thead><tbody>{"".join(summary)}</tbody></table></div>'
              + (f'<p class="note warn">{html.escape(labels["total_incomplete"])}</p>' if missing else "")
              + f'<h2 class="sec-h">{html.escape(labels["cost_by_service"])}</h2>')
    head = (f'<thead><tr><th>{html.escape(labels["service"])}</th>'
            + "".join(f'<th class="num">{html.escape(scenario["name"])}</th>' for scenario in scenarios(data)) + "</tr></thead>")
    body = []
    for environment in environments(data):
        group = [item for item in items if item.get("environment") == environment["key"]]
        if not group:
            continue
        body.append(f'<tr><td class="group" colspan="{1 + len(keys)}">{inline(environment["name"])}</td></tr>')
        for item in group:
            price = item.get("unit_price")
            known = isinstance(price, (int, float)) and not isinstance(price, bool)
            cells = ""
            for key in keys:
                quantity = float((item.get("quantity") or {}).get(key, 0))
                cells += (f'<td class="num">{money(price * quantity, currency)}<span class="sub">× {quantity:g}</span></td>'
                          if known else f'<td class="num unk">{html.escape(labels["unverified"])}<span class="sub">× {quantity:g}</span></td>')
            checked = item.get("checked") or {}
            source = (f'{inline(checked.get("ref", ""))}<span class="sub">{html.escape(labels["checked"])} '
                      f'{html.escape(str(checked.get("on", "")))}</span>' if known else "")
            # one line of facts under the name: what is priced, at what price, why this quantity, where the price was read
            priced = (f'{html.escape(labels["unit_price"])} <b>{unit_money(price)}</b> / {inline(item.get("unit", ""))}' if known
                      else f'{html.escape(labels["unit_price"])} <b class="unk">{html.escape(labels["unverified"])}</b> / {inline(item.get("unit", ""))}')
            body.append(f'<tr id="cost-{item["key"]}"><td class="name">{inline(item["name"])}'
                        f'<span class="sub">{priced}</span>'
                        + (f'<span class="sub">{inline(item["basis"])}</span>' if item.get("basis") else "")
                        + (f'<span class="sub">{source}</span>' if source else "")
                        + f'{ask_lines(item, labels)}</td>{cells}</tr>')
        body.append(f'<tr class="sum"><td>{html.escape(labels["subtotal"])}: {inline(environment["name"])}</td>'
                    + "".join(f'<td class="num">{money(by_environment[environment["key"]][key], currency)}</td>' if environment["key"] in by_environment
                              else f'<td class="num unk">{html.escape(labels["unverified"])}</td>' for key in keys) + "</tr>")
    body.append(f'<tr class="total"><td>{html.escape(labels["total_month"])} ({html.escape(currency)})'
                + (f'<span class="sub">{html.escape(labels["total_incomplete"])}</span>' if missing else "") + "</td>"
                + "".join(f'<td class="num">{money(totals[key], currency)}</td>' for key in keys) + "</tr>")
    local = local_money(data)
    notes = ""
    if local:
        checked = local.get("checked") or {}
        body.append(f'<tr class="total local"><td>{html.escape(labels["total_month"])} '
                    f'({html.escape(str(local["currency"]))})</td>'
                    + "".join(f'<td class="num">{money(totals[key] * local["rate"], "")}</td>' for key in keys)
                    + "</tr>")
        notes += '<p class="note">' + html.escape(labels["exchange_note"].format(
            base=currency, local=local["currency"], rate=f'{local["rate"]:,.4f}'.rstrip("0").rstrip("."),
            on=checked.get("on", ""), ref=checked.get("ref", ""))) + "</p>"
    notes += "".join(f'<p class="note">{inline(note)}</p>' for note in data["costs"].get("notes") or [])
    return (f'<p class="note">{html.escape(labels["cost_note"])}</p>{by_env}'
            f'<div class="table-wrap"><table class="cost">{head}<tbody>{"".join(body)}</tbody></table></div>{notes}')


def source_text(source) -> str:
    if not isinstance(source, dict):
        return ""
    return " ".join(str(part) for part in (source.get("label"), source.get("ref")) if part)


def asks(item: dict) -> str:
    """What is put to the person: the question, or the proposal in plain words."""
    return str(item.get("question") if item.get("kind") == "question" else item.get("summary") or "")


def came_from(item: dict, labels: dict) -> str:
    raised = item.get("raised") if isinstance(item.get("raised"), dict) else {}
    doc = labels.get("doc_" + str(raised.get("doc")), str(raised.get("doc", "")))
    return f'{doc}: {raised["where"]}' if raised.get("where") else doc

def render_decision(data: dict, item: dict, labels: dict) -> str:
    status, kind = item.get("status", "waiting"), item["kind"]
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

    row(labels["situation"], inline(item.get("context", "")))
    if item.get("recommended") or item.get("reason"):
        row(labels["recommended"], f'<b>{inline(item.get("recommended", ""))}</b>'
            f'<span class="sub">{inline(item.get("reason", ""))}</span>')
    row(labels["waiting_on"], inline(", ".join(waiting_on(item))) if status == "waiting" else "")
    row(labels["came_from"], f'{inline(came_from(item, labels))}<span class="sub">{html.escape(str(raised.get("on", "")))} '
        f'{inline(raised.get("by", ""))}. {inline(source_text(raised.get("source")))}</span>')
    reflected = " ".join(f"<code>{html.escape(str(ident))}</code>" for ident in item.get("reflected_in") or [])
    row(labels["reflected_in"], reflected or inline(item.get("no_requirement", "")))
    row(labels["withdrawn_reason"], inline(item.get("withdrawn_reason", ""))
        + (f'<span class="sub">{html.escape(str(item.get("withdrawn_on", "")))}</span>' if item.get("withdrawn_on") else ""))
    row(labels["related"], " ".join(refs([other]) for other in item.get("related") or []))
    row(labels["used_by"], inline(", ".join(dict.fromkeys(place_name(data, where, name, labels) for where, name, holder in holders(data)
                                                         if item["id"] in (holder.get("decisions") or [])))))
    out.append("</tbody></table>")
    options = [option for option in item.get("options") or [] if isinstance(option, dict)]
    if options:
        chosen = (outcome or {}).get("option") or item.get("recommended")
        word = labels["chosen"] if outcome and outcome.get("option") else labels["recommended"]
        rows = []
        for option in options:
            picked = option.get("name") == chosen
            cls = ' class="pick-yes"' if picked else ""
            mark = f' <span class="pill status-approved">{html.escape(word)}</span>' if picked else ""
            rows.append(f'<tr><td{cls}><b>{inline(option["name"])}</b>{mark}<span class="sub">{inline(option.get("description", ""))}</span></td>'
                        f'<td{cls}><ul>{"".join(f"<li>{inline(text)}</li>" for text in option.get("pros") or [])}</ul></td>'
                        f'<td{cls}><ul>{"".join(f"<li>{inline(text)}</li>" for text in option.get("cons") or [])}</ul></td>'
                        f'<td{cls}>{inline(option.get("cost", ""))}</td><td{cls}>{inline(option.get("operations", ""))}</td></tr>')
        out.append(f'<h4>{html.escape(labels["options"])}</h4>'
                   + table([labels["option"], labels["pros"], labels["cons"], labels["cost"], labels["operations_load"]], rows, "opts"))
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

def render_decisions(data: dict, labels: dict) -> str:
    if not data["decisions"]:
        return f'<p class="note">{html.escape(labels["nothing_yet"])}</p>'
    items, cards = [], []
    for item in data["decisions"]:
        status, kind = item.get("status", "waiting"), item["kind"]
        parts = "|".join(str(option.get("name")) for option in item.get("options") or [] if isinstance(option, dict))
        own = f'{item["id"]} {item.get("title", "")}'.lower()
        everything = " ".join([own, asks(item), parts, " ".join(waiting_on(item)), came_from(item, labels),
                               str((item.get("outcome") or {}).get("decided", "")),
                               " ".join(item.get("reflected_in") or [])]).lower()
        items.append(
            f'<li><a class="pick" href="#{item["id"]}" data-area="{status}" data-own="{html.escape(own)}" '
            f'data-search="{html.escape(everything)}" data-parts="{html.escape(parts)}"><b>{inline(item.get("title", ""))}</b>'
            f'<span class="pmeta"><span class="mono">{item["id"]}</span><span class="kindpill kind-{kind}">'
            f'{html.escape(labels["kind_" + kind])}</span><span class="pill status-{status}">'
            f'{html.escape(labels["status_" + status])}</span></span><span class="hitline"></span></a></li>')
        cards.append(render_decision(data, item, labels))
    states = [status for status in ("waiting", "approved", "answered", "rejected", "withdrawn")
              if any(item.get("status") == status for item in data["decisions"])]
    options = "".join(f'<option value="{status}">{html.escape(labels["status_" + status])}</option>' for status in states)
    total = len(cards)
    picker = (f'<aside class="picker"><div class="tools"><input class="filter" type="search" '
              f'placeholder="{html.escape(labels["filter"])}">'
              + (f'<select class="area"><option value="">{html.escape(labels["status"])}: {html.escape(labels["all"])}'
                 f'</option>{options}</select>' if len(states) > 1 else "")
              + f'</div><div class="shown"><b>{total}</b> / {total}</div>'
              f'<ul class="picks">{"".join(items)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>')
    return (f'<p class="note">{html.escape(labels["decisions_note"])}</p>'
            f'<div class="browse">{picker}<div class="detail">{"".join(cards)}</div></div>')

def place_name(data: dict, where: str, name: str, labels: dict) -> str:
    """A place of the design as the reader knows it: the name of a part, not the key of the source."""
    first, _, rest = where.partition(" ")
    names = {environment["key"]: str(environment.get("name") or environment["key"]) for environment in environments(data)}
    if first in ("security", "operations"):
        topic, _, env = rest.partition(" (")
        text = f"{labels[first]}: {labels.get('topic_' + topic, topic)}"
        return text + (f" ({names.get(env.rstrip(')'), env.rstrip(')'))})" if env else "")
    if first in names:
        return f"{names[first]}: {name}"
    if first == "project":
        return labels.get("constraints", name or where)
    return name or where


def trace(data: dict, labels: dict) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for where, name, item in holders(data):
        for ident in item.get("requirements") or []:
            text = place_name(data, where, name, labels)
            if text not in found.setdefault(ident, []):
                found[ident].append(text)
    return found


def render_trace(data: dict, labels: dict) -> str:
    known = requirement_items(data)
    cited = trace(data, labels)
    skipped = {entry.get("id"): entry.get("reason") for entry in data["project"].get("not_architectural") or []}
    rows = []
    for ident in sorted(set(cited) | {key for key, item in known.items() if item.get("category") in ARCHITECTURAL}):
        requirement = known.get(ident, {})
        places = cited.get(ident) or []
        if places:
            answer = "<br>".join(html.escape(place) for place in places)
        elif ident in skipped:
            answer = f'<span class="sub">{html.escape(labels["not_architectural"])}: {inline(skipped[ident])}</span>'
        else:
            answer = f'<span class="pill status-open">{html.escape(labels["unanswered"])}</span>'
        rows.append(f'<tr><td class="code nowrap">{html.escape(ident)}</td>'
                    f'<td class="center">{html.escape(str(requirement.get("category", "")))}'
                    + (f'<span class="sub">{html.escape(str(requirement["quality"]))}</span>' if requirement.get("quality") else "")
                    + f'</td><td class="w">{inline(requirement.get("title", ""))}'
                    f'<span class="sub">{inline(requirement.get("statement", ""))}</span></td><td>{answer}</td></tr>')
    body = (table([labels["requirement"], labels["kind"], labels["what"], labels["answered_by"]], rows, "wide")
            if rows else f'<p class="note">{html.escape(labels["no_requirements"])}</p>')
    return (f'<h2 class="sec-h">{html.escape(labels["trace_title"])}</h2>'
            f'<p class="note">{html.escape(labels["trace_note"])}</p>' + body)


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    status = project.get("status", "draft")
    states = Counter(entry.get("status") for entry in data["decisions"])
    _, totals, missing = cost_totals(data)
    currency = str(data["costs"].get("currency", ""))
    cost = " / ".join(f'{html.escape(scenario["name"])} <b>{money(totals[scenario["key"]], currency)}</b>'
                      for scenario in scenarios(data)) if cost_items(data) else html.escape(labels["nothing_yet"])
    state = f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span>'
    if status == "confirmed":
        state += f' {inline(project.get("confirmed_by", ""))} {html.escape(str(project.get("confirmed_on", "")))}'
    meta = [f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>',
            f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{state}</dd>',
            f'<dt>{html.escape(labels["decisions"])}</dt><dd class="wide">'
            + " ".join(f'<span class="pill status-{name}">{html.escape(labels["status_" + name])} <b>{states[name]}</b></span>'
                       for name in REGISTER_STATUSES if states[name]) + "</dd>",
            f'<dt>{html.escape(labels["cost_month"])}</dt><dd class="wide">{cost} {html.escape(currency)}'
            + (" <span class=\"sub\" style=\"display:block\">" + " / ".join(
                f'{html.escape(scenario["name"])} <b>{money(totals[scenario["key"]] * local_money(data)["rate"], "")}</b>'
                for scenario in scenarios(data)) + f' {html.escape(str(local_money(data)["currency"]))}</span>'
               if cost_items(data) and local_money(data) else "")
            + (f' <span class="warn">({html.escape(labels["total_incomplete"])})</span>' if missing else "") + "</dd>"]
    history = ""
    if project.get("history"):
        rows = [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                f'<td>{inline(" ".join(part for part in ((entry.get("source") or {}).get("label"), (entry.get("source") or {}).get("ref")) if part))}</td>'
                f'<td class="center">{inline(entry.get("by", ""))}</td></tr>' for entry in project["history"]]
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}'
                   f'<span class="count">{len(rows)}</span></summary>'
                   + table([labels["date"], labels["change_text"], labels["based_on"], labels["by"]], rows) + "</details>")
    waiting = len(proposed_items(data)) + len(open_items(data))
    sections = [("overview", labels["overview"], render_overview(data, labels)),
                ("context", labels["context"], render_context(data, labels)),
                ("components", labels["components"], render_components(data, labels)),
                ("infrastructure", labels["infrastructure"], render_infrastructure(data, labels)),
                ("security", labels["security"], render_concerns(data, labels, "security", SECURITY_TOPICS)),
                ("operations", labels["operations"], render_concerns(data, labels, "operations", OPERATIONS_TOPICS)),
                ("cost", labels["cost"], render_costs(data, labels)),
                ("decisions", labels["decisions"], render_decisions(data, labels)),
                ("trace", labels["trace"], render_trace(data, labels))]
    buttons = "".join(
        f'<button data-tab="{key}">{html.escape(title)}'
        + (f'<span class="pill stage-draft">{waiting}</span>' if key == "trace" and waiting else "") + "</button>"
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


def md_table(headers: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    return out + ["| " + " | ".join(md_cell(cell) for cell in row) + " |" for row in rows]


def md_basis(item: dict) -> str:
    return "<br>".join(ref(ident) if first else str(ident)
                       for ident, first in first_time((item.get("decisions") or []) + (item.get("requirements") or [])))


def md_asks(item: dict, labels: dict) -> str:
    out = ""
    if item.get("proposed"):
        out += "".join(f" ({labels['proposed']} {ident}: {title})" for ident, title in item.get("_proposals") or [])
    for question in item.get("open") or []:
        out += f" [{labels['open']} {question['id']}: {question['question']} ({labels['waiting_on']}: {', '.join(waiting_on(question))})]"
    return out


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    currency = str(data["costs"].get("currency", ""))
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project.get("summary", "")), "",
           f"- {labels['status']}: {labels['status_' + project.get('status', 'draft')]}"]
    asked, waiting = open_items(data), proposed_items(data)
    if asked:
        out += ["", f"## {labels['open_title']}", ""]
        out += [f"- {where} {name}: {question['question']} ({labels['waiting_on']}: {', '.join(waiting_on(question))})"
                for where, name, question in asked]
    if waiting:
        out += ["", f"## {labels['proposed_title']}", ""] + [f"- {where} {name}: {basis}" for where, name, basis in waiting]
    if project.get("usage"):
        out += ["", f"## {labels['usage']}", ""]
        out += md_table([labels["measure"], *[scenario["name"] for scenario in scenarios(data)], labels["based_on"]],
                        [[entry["name"], *[entry["values"].get(scenario["key"], "") for scenario in scenarios(data)],
                          entry.get("basis", "")] for entry in project["usage"]])
    out += ["", f"## {labels['scenarios']}", ""]
    out += md_table([labels["scenario"], labels["means"]], [[scenario["name"], scenario.get("description", "")] for scenario in scenarios(data)])
    if project.get("constraints"):
        out += ["", f"## {labels['constraints']}", ""]
        out += md_table([labels["constraint"], labels["based_on"]],
                        [[entry.get("text", ""), " ".join(part for part in (", ".join(ref(ident) for ident in entry.get("requirements") or []),
                                                                             str(entry.get("basis", ""))) if part)] for entry in project["constraints"]])
    root, lines = context_diagram(data)
    new_table()
    out += ["", f"## {labels['context']}", "", "```mermaid", diagram.mermaid(root, lines), "```", ""]
    out += md_table([labels["actor"], labels["kind"], labels["description"], labels["based_on"]],
                    [[actor["name"], labels["actor_" + str(actor.get("kind"))],
                      str(actor.get("description", "")) + md_asks(actor, labels), md_basis(actor)] for actor in actors(data)])
    root, lines = component_diagram(data, labels)
    new_table()
    out += ["", f"## {labels['components']}", "", "```mermaid", diagram.mermaid(root, lines), "```", ""]
    out += md_table([labels["component"], labels["kind"], labels["technology"], labels["responsibility"], labels["based_on"]],
                    [[item["name"], labels["kind_" + str(item.get("kind"))], tech_text(item.get("technology")),
                      str(item.get("responsibility", "")) + md_asks(item, labels), md_basis(item)] for item in components(data)])
    stores = [item for item in components(data) if item.get("kind") == "database"]
    if stores:
        out += ["", f"### {labels['data_stores']}", ""]
        out += md_table([labels["component"], labels["technology"]],
                        [[item["name"], tech_text(item.get("technology"))] for item in stores])
    out += ["", f"### {labels['connections']}", ""]
    out += md_table([labels["from"], labels["to"], labels["what"], labels["description"]],
                    [[name_of(data, link["from"]), name_of(data, link["to"]), link.get("label", ""), link.get("description", "")]
                     for link in data["components"].get("connections") or []])
    out += ["", f"## {labels['infrastructure']}"]
    names = {item["key"]: item["name"] for item in components(data)}
    for environment in environments(data):
        root, lines = infra_diagram(data, environment)
        new_table()
        out += ["", f"### {environment['name']}", "", str(environment.get("purpose", "")), "", "```mermaid",
                diagram.mermaid(root, lines), "```", ""]
        out += md_table([labels["node"], labels["service"], labels["spec"], labels["count"], labels["runs"], labels["description"], labels["based_on"]],
                        [[str(node["name"]) + md_asks(node, labels), node.get("service", ""), node.get("spec", ""),
                          node.get("count", ""), ", ".join(names.get(key, key) for key in node.get("runs") or []), node.get("detail", ""),
                          md_basis(node)] for node in nodes_of(environment.get("nodes")) if not node.get("children")])
        if environment.get("connections"):
            out += ["", f"**{labels['network_rules']}**", ""]
            out += md_table([labels["from"], labels["to"], labels["what"], labels["description"]],
                            [[node_name(environment, link["from"]), node_name(environment, link["to"]), link.get("label", ""), link.get("description", "")]
                             for link in environment["connections"]])
    for area, topics in (("security", SECURITY_TOPICS), ("operations", OPERATIONS_TOPICS)):
        entries = concerns(data, area)
        out += ["", f"## {labels[area]}", ""]
        new_table()
        rows = []
        for topic in topics:
            entry = entries.get(topic)
            if entry is None:
                rows.append([labels["topic_" + topic], labels["status_unsettled"], "", ""])
                continue
            status = entry.get("status") or ("proposed" if entry.get("proposed") else "open")
            text = entry.get("reason") if status == "not_needed" else entry.get("how", "")
            names = {environment["key"]: environment["name"] for environment in environments(data)}
            extra = ""
            for key, other in exceptions(entry).items():
                state = concern_state(other, entry)
                words = other.get("reason") if state == "not_needed" else other.get("how", "")
                extra += (f"<br>**{names.get(key, key)}**: "
                          + (f"({labels['status_' + state]}) " if state != status else "")
                          + str(words or "") + md_asks(other, labels))
            rows.append([labels["topic_" + topic], labels["status_" + status],
                         str(text or "") + md_asks(entry, labels) + extra, md_basis(entry)])
        out += md_table([labels["topic"], labels["status"], labels["how"], labels["based_on"]], rows)
    if cost_items(data):
        by_environment, totals, missing = cost_totals(data)
        out += ["", f"## {labels['cost']} ({currency})", ""]
        names = {environment["key"]: environment["name"] for environment in environments(data)}
        rows = []
        for environment in environments(data):
            group = [item for item in cost_items(data) if item.get("environment") == environment["key"]]
            for item in group:
                price = item.get("unit_price")
                known = isinstance(price, (int, float)) and not isinstance(price, bool)
                checked = item.get("checked") or {}
                rows.append([names.get(item.get("environment"), item.get("environment", "")), item["name"] + md_asks(item, labels),
                             (unit_money(price) if known else labels["unverified"]) + " / " + str(item.get("unit", "")),
                             str(item.get("basis", "")),
                             *[(money(price * float(item["quantity"].get(scenario["key"], 0)), currency) if known else labels["unverified"])
                               + f" (× {float(item['quantity'].get(scenario['key'], 0)):g})" for scenario in scenarios(data)],
                             (f"{checked.get('ref', '')} ({labels['checked']} {checked.get('on', '')})" if known else "")])
            if group:
                rows.append([f"**{labels['subtotal']}: {environment['name']}**", "", "", "",
                             *[f"**{money(by_environment[environment['key']][scenario['key']], currency)}**" if environment["key"] in by_environment
                               else labels["unverified"] for scenario in scenarios(data)], ""])
        rows.append([f"**{labels['total_month']}**", "", "", "",
                     *[f"**{money(totals[scenario['key']], currency)}**" for scenario in scenarios(data)],
                     labels["total_incomplete"] if missing else ""])
        local = local_money(data)
        if local:
            rows.append([f"**{labels['total_month']} ({local['currency']})**", "", "", "",
                         *[f"**{money(totals[scenario['key']] * local['rate'], '')}**" for scenario in scenarios(data)],
                         labels["exchange_note"].format(
                             base=currency, local=local["currency"], rate=f"{local['rate']:,.4f}".rstrip("0").rstrip("."),
                             on=(local.get("checked") or {}).get("on", ""), ref=(local.get("checked") or {}).get("ref", ""))])
        out += md_table([labels["environment"], labels["service"], labels["unit_price"], labels["quantity_basis"],
                         *[scenario["name"] for scenario in scenarios(data)], labels["price_source"]], rows)
    out += ["", f"## {labels['decisions']}", ""]
    out += md_table([labels["id"], labels["kind"], labels["status"], labels["matter"], labels["decided"]],
                    [[f"`{entry['id']}`", labels["kind_" + str(entry.get("kind"))], labels["status_" + str(entry.get("status"))],
                      f"**{entry.get('title', '')}**: {asks(entry)}",
                      " ".join(part for part in (f"**{(entry.get('outcome') or {}).get('option')}**." if (entry.get("outcome") or {}).get("option") else "",
                                                 str((entry.get("outcome") or {}).get("decided", ""))) if part) or
                      (f"{labels['recommended']}: {entry['recommended']}" if entry.get("recommended") else "")]
                     for entry in data["decisions"]])
    for entry in data["decisions"]:
        options = [option for option in entry.get("options") or [] if isinstance(option, dict)]
        if not options:
            continue
        outcome = entry.get("outcome") or {}
        chosen, word = outcome.get("option") or entry.get("recommended"), labels["chosen"] if outcome.get("option") else labels["recommended"]
        out += ["", f"### {entry['id']} {entry.get('title', '')}: {labels['options']}", ""]
        out += md_table([labels["option"], labels["pros"], labels["cons"], labels["cost"], labels["operations_load"]],
                        [[f"**{option['name']}**" + (f" ({word})" if option.get("name") == chosen else "") + (f": {option['description']}" if option.get("description") else ""),
                          "<br>".join(map(str, option.get("pros") or [])), "<br>".join(map(str, option.get("cons") or [])),
                          option.get("cost", ""), option.get("operations", "")] for option in options])
    return "\n".join(out) + "\n"


def write_outputs(root: Path, data: dict, labels: dict, with_md: bool) -> list[Path]:
    written = [root / "architecture.html"]
    written[0].write_text(render(data, labels), encoding="utf-8")
    path = root / "architecture.md"
    if with_md:
        path.write_text(render_md(data, labels), encoding="utf-8")
        written.append(path)
    elif path.exists():
        path.unlink()
    return written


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
UNREAD_MAPS = ("except",)
UNREAD_FREE = ("labels", "quantity", "values")
UNREAD_NOTES = ("vendor_icons",)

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
    parser.add_argument("root", nargs="?", help="the architecture folder, normally docs/design/architecture")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--icons", nargs="+", metavar="WORD",
                        help="list the icons whose name or tags hold every word, and stop")
    args = parser.parse_args()
    set_up_or_stop(args)
    if args.icons:
        found = icons.search(args.icons)
        for name, tags in found:
            print(f"{name}\t{tags}")
        if not found:
            print("no icon matches every word; try one word, or a more general one", file=sys.stderr)
        return
    if not args.root:
        parser.error("the architecture folder is required")
    root = Path(args.root)
    data = load(root)
    name_ids(data, requirement_items(data), {str(entry.get("id")): entry for entry in data.get("decisions") or [] if isinstance(entry, dict)})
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
    errors += long_paragraphs(data["root"])
    warnings += other_language(data["root"], str(lang))
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    asked = open_items(data)
    if asked:
        people = Counter(name for _, _, question in asked for name in waiting_on(question))
        print(f"WARNING: {len(asked)} question(s) wait in the decision register: "
              + ", ".join(f"{name} {count}" for name, count in people.most_common()), file=sys.stderr)
    waiting = proposed_items(data)
    if waiting:
        print(f"WARNING: {len(waiting)} proposal(s) wait in the decision register: "
              + ", ".join(where for where, _, _ in waiting), file=sys.stderr)
    if errors:
        fail(errors)
    print(f"register items: {len(data['decisions'])}, components: {len(components(data))}, "
          f"environments: {len(environments(data))}, cost items: {len(cost_items(data))}")
    if args.check:
        return
    for path in write_outputs(root, data, labels, not args.no_md):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
