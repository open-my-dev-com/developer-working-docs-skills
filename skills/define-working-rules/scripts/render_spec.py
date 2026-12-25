#!/usr/bin/env python3
"""Render the working rules of a project from their source folder to HTML and Markdown.

The working rules say how the team works together: version control (branches, commits, review, merging),
the issue tool, the formats of names and messages, the templates, and the tools the team talks and keeps
things in, with where things are and what an agent may do there.

Usage:
    python render_spec.py docs/rules            write rules.html and rules.md
    python render_spec.py docs/rules --no-md    write only the HTML
    python render_spec.py docs/rules --check    validate the source and write nothing

Source:
    docs/rules/source/project.json      title, language, version control, issue tool, roles, history
    docs/rules/source/rules.json        the rules, and the points that are not decided yet
    docs/rules/source/formats.json      branch names, commit messages, references: shape, pattern, examples
    docs/rules/source/templates.json    what an issue and a change request must say
    docs/rules/source/tools.json        the tools of the team: purpose, places, how an agent reaches them
    docs/local/rules/tools.json         places that must not be shared (never committed; shown in docs/local only)

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
SYSTEMS = ("git", "svn", "none")
HOSTINGS = ("github", "gitlab", "bitbucket-cloud", "bitbucket-dc", "other", "none")
ISSUE_TOOLS = ("github", "gitlab", "jira", "redmine", "backlog", "other", "none")
TOPICS = ("branch", "commit", "review", "merge", "release", "issue", "documents", "agents", "communication", "other")
NEEDED = {"git": ("branch", "commit", "review", "merge"), "svn": ("branch", "commit", "review", "merge")}
AUDIENCE = ("people", "agents")
LEVELS = ("must", "should")
REACH = ("mcp", "cli", "browser", "none")
MAY = ("yes", "ask", "no")
STATUSES = ("draft", "confirmed")
SOURCE_KINDS = ("requirement", "decision", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal", "repository")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DEC = re.compile(r"^DEC-\d{3,}$")
RULE_ID = re.compile(r"^WR-\d{3,}$")
KEY = re.compile(r"^[a-z][a-z0-9_-]*$")
# A value that is a credential, not an address. The rules say where a secret is kept, never the secret.
SECRET_KEYS = re.compile(r"(?i)(token|password|passwd|secret|api[_-]?key|private[_-]?key|credential)")
SECRET_VALUES = re.compile(r"(xox[abprs]-[A-Za-z0-9-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{15,}|AKIA[0-9A-Z]{16}"
                           r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|https?://[^/\s:@]+:[^/\s@]+@)")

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
a.plainlink{color:inherit; text-decoration:none; border-bottom:1px solid var(--line)}
.detail .card .table-wrap>table{min-width:760px}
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
    if(tab){show(tab.id.slice(4)); if(el.classList.contains('card')){pick(el);} if(el!==tab){el.scrollIntoView();}}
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
  [].forEach.call(document.querySelectorAll('svg.erd'),function(svg){
    [].forEach.call(svg.querySelectorAll('.ent'),function(ent){
      ent.addEventListener('mouseenter',function(){
        var key=ent.dataset.key, hit={}; hit[key]=1; svg.classList.add('focus');
        [].forEach.call(svg.querySelectorAll('.edge'),function(e){
          var on=e.dataset.a===key||e.dataset.b===key; e.classList.toggle('hit',on);
          if(on){hit[e.dataset.a]=1; hit[e.dataset.b]=1;}
        });
        [].forEach.call(svg.querySelectorAll('.ent'),function(n){n.classList.toggle('hit',!!hit[n.dataset.key]);});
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


def inline(text) -> str:
    """Escape text and turn `code` spans into <code>."""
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


def table(headers: list[str], rows: list[str], cls: str = "") -> str:
    head = "".join(f"<th>{html.escape(text)}</th>" for text in headers)
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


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
        elif isinstance(value, str) and len(value) > LONG and (key not in NOT_PROSE or (key == "definition" and "indexes[" not in where)) and "\n" not in value:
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
        elif isinstance(value, str) and key not in NOT_TEXT and (key not in NOT_PROSE_KEYS or (key == "definition" and "indexes[" not in where)) and judge(value, key):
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


def load_labels(lang: str) -> dict | None:
    for name in (lang, lang.split("-")[0]):
        path = LABELS_DIR / f"{name}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    return None


def find_root(root: Path, base: str) -> Path | None:
    here = root.resolve()
    for candidate in (Path(base), here / base, *(up / base for up in list(here.parents)[:4])):
        if (candidate / "source").is_dir():
            return candidate
    return None


def project_folder(root: Path) -> Path:
    """The folder of the project: the one that holds docs/, when the rules are at docs/rules; else the parent of the rules."""
    here = root.resolve()
    return here.parent.parent if here.parent.name == "docs" else here.parent


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "problems": [], "register": None, "private": []}
    for name, kind in (("rules", list), ("formats", dict), ("templates", dict), ("tools", list)):
        path = source / f"{name}.json"
        value = read_json(path) if path.is_file() else kind()
        if not isinstance(value, kind):
            data["problems"].append(f"{name}.json: must be {'a list' if kind is list else 'an object'}")
            value = kind()
        data[name] = value
    local = project_folder(root) / "docs" / "local" / "rules" / "tools.json"
    if local.is_file():
        value = read_json(local)
        if isinstance(value, list):
            data["private"] = value
        else:
            data["problems"].append(f"{local}: must be a list of tools, like tools.json")
    data["private_path"] = local
    listed = project.get("repositories")
    if isinstance(listed, list):      # a project with several repositories: each has its own version control
        data["repos"] = [dict(entry, vcs=entry.get("vcs") if isinstance(entry.get("vcs"), dict) else {}) for entry in listed if isinstance(entry, dict)]
    else:
        data["repos"] = [{"key": "", "name": "", "vcs": project.get("vcs") if isinstance(project.get("vcs"), dict) else {}}]
    base = find_root(root, str(project.get("decisions_root") or "docs/decisions"))
    if base:
        data["register"] = {}
        for path in (base / "source").rglob("DEC-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["register"][str(item["id"])] = item
    return data


def repo_of(data: dict, key: str | None) -> dict:
    """The repository a command is about: the only one, or the one named."""
    repos = data["repos"]
    if len(repos) == 1 and not repos[0]["key"]:
        if key:
            fail(["this project has one repository; leave --repository out"])
        return repos[0]
    for repo in repos:
        if repo.get("key") == key:
            return repo
    fail([f"this project has several repositories; say which with --repository: {', '.join(str(repo.get('key')) for repo in repos)}"])


def applies(rule: dict, repo: dict) -> bool:
    return not repo["key"] or not rule.get("repositories") or repo["key"] in rule["repositories"]


def formats_for(data: dict, repo: dict) -> dict:
    """The formats of a repository: the shared ones, with what formats.json gives for this repository in their place."""
    shared = {name: entry for name, entry in data["formats"].items() if name != "repositories"}
    own = (data["formats"].get("repositories") or {}).get(repo["key"]) if repo["key"] else None
    return dict(shared, **own) if isinstance(own, dict) else shared


def waiting(data: dict, holder) -> list[str]:
    register = data["register"] or {}
    return [ident for ident in (holder.get("decisions") or [] if isinstance(holder, dict) else [])
            if ident in register and register[ident].get("status") == "waiting"]


def in_force(rule: dict) -> bool:
    """A rule binds once a person agreed to it. Until then it is a proposal of whoever wrote it down."""
    agreed = rule.get("agreed")
    return bool(rule.get("rule")) and isinstance(agreed, dict) and bool(agreed.get("by")) and bool(DATE.match(str(agreed.get("on"))))


def secrets_in(value, where: str, found: list) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if SECRET_KEYS.search(str(key)) and key not in ("secrets_kept",):
                found.append(f"{where}: the field '{key}' looks like a credential. The rules never hold a secret; say where it is kept in 'secrets_kept'")
            secrets_in(item, f"{where}.{key}", found)
    elif isinstance(value, list):
        for number, item in enumerate(value, 1):
            secrets_in(item, f"{where}[{number}]", found)
    elif isinstance(value, str) and SECRET_VALUES.search(value):
        found.append(f"{where}: holds what looks like a credential (a token, a key or a password inside an address). Remove it and revoke it if it was real; "
                     "the rules say only where a secret is kept")


def check_decisions(data: dict, holder: dict, where: str, errors: list) -> None:
    for ident in holder.get("decisions") or []:
        if not DEC.match(str(ident)):
            errors.append(f"{where}: decisions: {ident!r} is not an id of the decision register")
        elif data["register"] is not None and ident not in data["register"]:
            errors.append(f"{where}: {ident} is not in the decision register")


def undecided(data: dict, holder: dict, field: str, where: str, what: str, errors: list, warnings: list, confirmed: bool) -> bool:
    """A choice that is not made yet is left empty and points to the question that is open. It is never filled with the usual answer."""
    if holder.get(field) not in (None, ""):
        return False
    if not holder.get("decisions"):
        (errors if confirmed else warnings).append(
            f"{where}: {what} is not decided and no question is registered. Ask the user; when they cannot say, register a question with the "
            "track-decisions skill and list its id under 'decisions' here")
    elif confirmed:
        errors.append(f"{where}: {what} is not decided ({', '.join(holder['decisions'])}); the rules cannot be confirmed before that")
    return True


def check_format(name: str, entry, errors: list, warnings: list) -> None:
    where = f"formats.json {name}"
    if not isinstance(entry, dict) or not entry.get("shape"):
        errors.append(f"{where}: needs 'shape', the form in words a person can follow (feature/<issue number>-<short-name>)")
        return
    if entry.get("level", "must") not in LEVELS:
        errors.append(f"{where}: 'level' is must (the default: a name that does not fit is refused) or should (a name that does not fit gets a warning)")
    pattern = entry.get("pattern")
    examples, wrong = entry.get("examples") or [], entry.get("counter_examples") or []
    if not examples:
        errors.append(f"{where}: needs 'examples', at least one name or message that is right")
    if pattern is None:
        warnings.append(f"{where}: no 'pattern' (a regular expression), so nothing can check a name against the rule")
        return
    try:
        compiled = re.compile(str(pattern))
    except re.error as problem:
        errors.append(f"{where}: 'pattern' is not a valid regular expression: {problem}")
        return
    for example in examples:
        if not compiled.search(str(example).split("\n")[0]):
            errors.append(f"{where}: the example {example!r} does not match the pattern, so the document would show a wrong example or a wrong rule")
    for example in wrong:
        if compiled.search(str(example).split("\n")[0]):
            errors.append(f"{where}: the counter example {example!r} matches the pattern; it is given as wrong")


def check_tool(tool, where: str, keys: list, errors: list, warnings: list, shared: bool) -> None:
    if not isinstance(tool, dict) or not KEY.match(str(tool.get("key"))):
        errors.append(f"{where}: needs 'key' (lowercase letters, digits, - and _)")
        return
    where = f"{where} {tool['key']}"
    known = tool["key"] in keys
    if shared and known:
        errors.append(f"{where}: the key is used twice")
    keys.append(tool["key"])
    if shared or not known:
        for field in ("name", "purpose"):
            if not tool.get(field):
                errors.append(f"{where}: '{field}' is required" + (": what the team uses this tool for, and what it does not use it for" if field == "purpose" else ""))
    for number, place in enumerate(tool.get("places") or [], 1):
        if not isinstance(place, dict) or not place.get("name") or not place.get("holds"):
            errors.append(f"{where} places[{number}]: needs 'name' (as people call it) and 'holds' (what is found there), and 'url' or 'id' when it has one")
    if not shared and known:
        return
    reach = tool.get("reach")
    if not isinstance(reach, dict) or reach.get("by") not in REACH:
        errors.append(f"{where}: 'reach' says how an agent gets to this tool: {{ 'by': {' | '.join(REACH)}, 'name': the connector or the command, 'checked_on' }}")
    elif reach["by"] != "none":
        if not reach.get("name"):
            errors.append(f"{where}: reach.name: which connector or command")
        if not DATE.match(str(reach.get("checked_on"))):
            errors.append(f"{where}: reach.checked_on (YYYY-MM-DD): the day the connection was seen to work. A connection that was not tried is 'by': 'none'")
    agent = tool.get("agent")
    if not isinstance(agent, dict) or agent.get("read") not in MAY or agent.get("write") not in MAY:
        errors.append(f"{where}: 'agent' says what an agent may do there: {{ 'read': {' | '.join(MAY)}, 'write': {' | '.join(MAY)} }} (ask: only after the user agreed to that one action)")
    if not tool.get("cite"):
        warnings.append(f"{where}: no 'cite': how something found there is pointed to in a document (which link, with what beside it)")


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for field in ("title", "lang", "summary"):
        if not project.get(field):
            errors.append(f"project.json: '{field}' is required")
    status = project.get("status", "draft")
    confirmed = status == "confirmed"
    if status not in STATUSES:
        errors.append(f"project.json: 'status' must be one of {', '.join(STATUSES)}")
    if confirmed and not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on")))):
        errors.append("project.json: confirmed rules need 'confirmed_by' and 'confirmed_on' (YYYY-MM-DD), as the user reports them")
    found: list[str] = []
    for name in ("project", "rules", "formats", "templates", "tools", "private"):
        secrets_in(data[name], f"{name}.json" if name != "private" else str(data["private_path"]), found)
    errors += found
    # version control and the issue tool
    several = isinstance(project.get("repositories"), list)
    if several and project.get("vcs") is not None:
        errors.append("project.json: has 'repositories' and 'vcs'. With several repositories each one has its own 'vcs'; take the one at the top away")
    if not several and not isinstance(project.get("vcs"), dict):
        errors.append("project.json: 'vcs' is required: { 'system': git | svn | none, 'hosting', 'url', ... }; leave a value out when it is not decided. "
                      "A project with several repositories lists them under 'repositories' instead, each with 'key', 'name', 'holds' and its own 'vcs'")
    if several and len(data["repos"]) < 2:
        errors.append("project.json: 'repositories' is for a project with two or more; with one, use 'vcs' at the top")
    repo_keys = []
    for repo in data["repos"]:
        where = f"project.json repository {repo.get('key')}" if several else "project.json vcs"
        if several:
            if not KEY.match(str(repo.get("key"))) or not repo.get("name") or not repo.get("holds"):
                errors.append(f"{where}: needs 'key' (lowercase), 'name' and 'holds' (what is kept in it)")
                continue
            if repo["key"] in repo_keys:
                errors.append(f"{where}: the key is used twice")
            repo_keys.append(repo["key"])
        vcs = repo["vcs"]
        check_decisions(data, vcs, where, errors)
        system = vcs.get("system")
        if not undecided(data, vcs, "system", where, "the version control system", errors, warnings, confirmed) and system not in SYSTEMS:
            errors.append(f"{where}: system must be one of {', '.join(SYSTEMS)}")
        if system in ("git", "svn"):
            if not undecided(data, vcs, "hosting", where, "where the repository is hosted", errors, warnings, confirmed):
                if vcs["hosting"] not in HOSTINGS:
                    errors.append(f"{where}: hosting must be one of {', '.join(HOSTINGS)}")
                elif vcs["hosting"] == "other" and not vcs.get("hosting_name"):
                    errors.append(f"{where}: hosting 'other' needs 'hosting_name'")
            if system == "git" and vcs.get("hosting") and not vcs.get("default_branch"):
                errors.append(f"{where}: 'default_branch' is required for git: the branch changes end up in")
            if system == "svn" and not isinstance(vcs.get("layout"), dict):
                errors.append(f"{where}: 'layout' is required for svn: {{ 'trunk', 'branches', 'tags' }} as the paths are in this repository")
    issues = project.get("issues")
    if not isinstance(issues, dict):
        errors.append("project.json: 'issues' is required: { 'tool': " + " | ".join(ISSUE_TOOLS) + ", 'name', 'url', 'key' }; leave 'tool' out when it is not decided")
        issues = {}
    check_decisions(data, issues, "project.json issues", errors)
    if not undecided(data, issues, "tool", "project.json issues", "the issue tool", errors, warnings, confirmed):
        if issues["tool"] not in ISSUE_TOOLS:
            errors.append(f"project.json issues.tool must be one of {', '.join(ISSUE_TOOLS)}")
        elif issues["tool"] == "other" and not issues.get("name"):
            errors.append("project.json issues: tool 'other' needs 'name'")
    for number, role in enumerate(project.get("roles") or [], 1):
        if not isinstance(role, dict) or not role.get("role") or not role.get("does"):
            errors.append(f"project.json roles[{number}]: needs 'role' and 'does' (and 'who' when a person is named)")
    for number, entry in enumerate(project.get("history") or [], 1):
        if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("summary") or not entry.get("by"):
            errors.append(f"project.json: history[{number}] needs 'date' (YYYY-MM-DD), 'summary' and 'by'")
        elif not isinstance(entry.get("source"), dict) or entry["source"].get("kind") not in SOURCE_KINDS or not entry["source"].get("label"):
            errors.append(f"project.json: history[{number}].source needs 'kind' (one of {', '.join(SOURCE_KINDS)}) and 'label': where the change came from")
    # the rules
    seen, topics, proposals = set(), set(), []
    for number, rule in enumerate(data["rules"], 1):
        where = f"rules.json [{number}]"
        if not isinstance(rule, dict) or not RULE_ID.match(str(rule.get("id"))):
            errors.append(f"{where}: needs 'id' as WR-001; a number is never reused")
            continue
        where = f"rules.json {rule['id']}"
        if rule["id"] in seen:
            errors.append(f"{where}: the id is used twice")
        seen.add(rule["id"])
        if rule.get("topic") not in TOPICS:
            errors.append(f"{where}: 'topic' must be one of {', '.join(TOPICS)}")
            continue
        scope = rule.get("repositories")
        if scope is not None and (not several or not isinstance(scope, list) or not scope or any(key not in repo_keys for key in scope)):
            errors.append(f"{where}: 'repositories' lists the repositories the rule holds for, by key ({', '.join(repo_keys) or 'this project has one repository'}); "
                          "leave it out for a rule that holds everywhere")
            continue
        for repo in data["repos"]:
            if applies(rule, repo):
                topics.add((repo["key"], rule["topic"]))
        check_decisions(data, rule, where, errors)
        audience = rule.get("for", list(AUDIENCE))
        if not isinstance(audience, list) or not audience or any(entry not in AUDIENCE for entry in audience):
            errors.append(f"{where}: 'for' lists who the rule binds: {', '.join(AUDIENCE)} (both when left out)")
        if rule.get("level", "must") not in LEVELS:
            errors.append(f"{where}: 'level' is must (the default: no exception without changing the rule) or should (kept unless there is a reason, which is said)")
        if rule.get("undecided"):
            if rule.get("rule") or rule.get("agreed"):
                errors.append(f"{where}: has 'undecided' and a rule. A point is either decided, and then it is a rule, or open, and then it only says what is open")
            if not rule.get("decisions"):
                (errors if confirmed else warnings).append(f"{where}: is open and no question is registered. Register it with the track-decisions skill and list its id under 'decisions'")
            elif confirmed:
                errors.append(f"{where}: is still open ({', '.join(rule['decisions'])}); the rules cannot be confirmed before that")
            continue
        if not rule.get("rule"):
            errors.append(f"{where}: needs 'rule' (one sentence that can be followed and checked), or 'undecided' (what is open)")
            continue
        if rule.get("agreed") is not None and not in_force(rule):
            errors.append(f"{where}: 'agreed' is {{ 'by': who agreed, 'on': YYYY-MM-DD }}, as the user reports it")
        if not in_force(rule):
            proposals.append(rule)
        if waiting(data, rule) and in_force(rule):
            errors.append(f"{where}: is agreed and waits for {', '.join(waiting(data, rule))}. Settle the question first, or take 'agreed' away")
    register = data["register"] or {}
    unasked = [str(rule["id"]) for rule in proposals if not rule.get("decisions")]
    answered = [f"{rule['id']} ({ident}: {register[ident].get('status')})" for rule in proposals for ident in rule.get("decisions") or []
                if ident in register and register[ident].get("status") not in (None, "waiting")]
    asked = [str(rule["id"]) for rule in proposals if rule.get("decisions")]
    if unasked:
        (errors if confirmed else warnings).append(
            "these rules are proposals nobody agreed to and nobody is asked about, so they bind nobody and are not given to agents: " + ", ".join(unasked)
            + ". Ask the user now; an accepted rule gets 'agreed': { 'by', 'on' }, a refused one is removed. For those that stay without an answer, "
            "register a proposal with the track-decisions skill, one for the rules of one topic (kind 'proposal', raised.doc 'rules', the rules with "
            "their ids in its text), and list its id under 'decisions' of each rule it covers, so that they stand in the decision register and can be "
            "answered there")
    if answered:
        (errors if confirmed else warnings).append(
            "the decision register holds the answer and it is not carried to these rules: " + ", ".join(answered) + ". A rule that was approved gets "
            "'agreed': { 'by', 'on' } from the answer; one that was not is taken out, or written as it was decided")
    elif asked and confirmed:
        errors.append("these rules are still proposals, waiting in the decision register: " + ", ".join(asked) + "; the rules cannot be confirmed before that")
    for repo in data["repos"]:
        for topic in NEEDED.get(repo["vcs"].get("system"), ()):
            if (repo["key"], topic) not in topics:
                (errors if confirmed else warnings).append(
                    f"rules.json: nothing about '{topic}'" + (f" for the repository {repo['key']}" if repo["key"] else "") + f". With {repo['vcs']['system']}, "
                    "the team needs a rule there, or an entry with 'undecided' that says what is open")
    if issues.get("tool") not in (None, "", "none") and not any(topic == "issue" for _, topic in topics):
        (errors if confirmed else warnings).append("rules.json: nothing about 'issue' although the project has an issue tool: how an issue is tied to a change and to a requirement")
    # formats and templates
    groups = [("", {name: entry for name, entry in data["formats"].items() if name != "repositories"})]
    per_repo = data["formats"].get("repositories")
    if per_repo is not None:
        if not several or not isinstance(per_repo, dict) or any(key not in repo_keys for key in per_repo):
            errors.append(f"formats.json: 'repositories' gives formats per repository, by key ({', '.join(repo_keys) or 'this project has one repository'})")
        else:
            groups += [(f"repositories.{key} ", entry) for key, entry in per_repo.items() if isinstance(entry, dict)]
    for prefix, group in groups:
        for name, entry in group.items():
            if name not in ("branch", "commit", "issue_reference", "tag"):
                errors.append(f"formats.json: unknown format '{prefix}{name}' (branch, commit, issue_reference, tag)")
            else:
                check_format(prefix + name, entry, errors, warnings)
    for repo in data["repos"]:
        commit = formats_for(data, repo).get("commit")
        if repo["vcs"].get("system") == "git" and isinstance(commit, dict) and any(str(example).lstrip().startswith("#") for example in commit.get("examples") or []):
            errors.append("formats.json commit: an example starts with '#'. To git such a line is a comment: it is dropped when the message is written in an editor, "
                          "so the first line would be lost. Put the issue reference elsewhere in the line (at the end, or after a word such as 'refs')")
    templates = data["templates"]
    keys = []
    for number, kind in enumerate(templates.get("issues") or [], 1):
        where = f"templates.json issues[{number}]"
        if not isinstance(kind, dict) or not KEY.match(str(kind.get("key"))) or not kind.get("name") or not kind.get("about"):
            errors.append(f"{where}: needs 'key', 'name' and 'about' (when this kind of issue is used)")
            continue
        if kind["key"] in keys:
            errors.append(f"{where}: the key {kind['key']} is used twice")
        keys.append(kind["key"])
        fields = kind.get("fields")
        if not isinstance(fields, list) or not fields or not all(isinstance(field, dict) and field.get("label") for field in fields):
            errors.append(f"{where}: 'fields' lists what the issue must say: {{ 'label', 'hint', 'required' }}")
    change = templates.get("change")
    if change is not None:
        sections = change.get("sections") if isinstance(change, dict) else None
        if not isinstance(sections, list) or not sections or not all(isinstance(section, dict) and section.get("label") for section in sections):
            errors.append("templates.json change: 'sections' lists what a change request must say: { 'label', 'hint' }; 'checklist' is a list of sentences")
    # the tools
    tool_keys: list[str] = []
    for number, tool in enumerate(data["tools"], 1):
        check_tool(tool, f"tools.json [{number}]", tool_keys, errors, warnings, True)
    for number, tool in enumerate(data["private"], 1):
        check_tool(tool, f"{data['private_path']} [{number}]", tool_keys, errors, warnings, False)
    return errors, warnings


def merged_tools(data: dict, private: bool) -> list[dict]:
    """The tools with their places. With private, the places and tools of docs/local are added and marked."""
    tools = [dict(tool, places=[dict(place) for place in tool.get("places") or []]) for tool in data["tools"] if isinstance(tool, dict)]
    if private:
        by_key = {tool.get("key"): tool for tool in tools}
        for extra in data["private"]:
            if not isinstance(extra, dict):
                continue
            places = [dict(place, private=True) for place in extra.get("places") or [] if isinstance(place, dict)]
            if extra.get("key") in by_key:
                by_key[extra["key"]]["places"] += places
            else:
                tools.append(dict(extra, places=places, private=True))
    return tools


def may_text(labels: dict, tool: dict) -> str:
    agent = tool.get("agent") or {}
    return f'{labels["read"]}: {labels["may_" + str(agent.get("read", "no"))]} · {labels["write"]}: {labels["may_" + str(agent.get("write", "no"))]}'


def reach_text(labels: dict, tool: dict) -> str:
    reach = tool.get("reach") or {}
    if reach.get("by", "none") == "none":
        return labels["reach_none"]
    return f'{labels["reach_" + reach["by"]]}: {reach.get("name")} ({labels["checked"]} {reach.get("checked_on")})'


def facts(data: dict, labels: dict, only: dict | None = None) -> list[tuple[str, str]]:
    """What the project rests on, as (name, value). With `only`, for that repository."""
    project = data["project"]
    issues = project.get("issues") or {}
    open_text = lambda holder: labels["undecided"] + (f' ({", ".join(ref(ident) for ident in holder.get("decisions") or [])})' if holder.get("decisions") else "")
    rows = []
    for repo in [only] if only else data["repos"]:
        vcs = repo["vcs"]
        head = f'{repo["name"]} (`{repo["key"]}`): ' if repo["key"] and not only else ""
        if repo["key"] and not only:
            rows.append((labels["repository"], f'{repo["name"]} (`{repo["key"]}`): {repo.get("holds") or ""}'))
        rows.append((labels["vcs"], head + (labels["system_" + vcs["system"]] if vcs.get("system") in SYSTEMS else open_text(vcs))))
        if vcs.get("system") in ("git", "svn"):
            hosting = vcs.get("hosting")
            text = (vcs.get("hosting_name") if hosting == "other" else labels["hosting_" + hosting]) if hosting in HOSTINGS else open_text(vcs)
            rows.append((labels["hosting"], head + str(text) + (f' · {vcs["url"]}' if vcs.get("url") else "")))
            if vcs.get("system") == "git" and vcs.get("default_branch"):
                rows.append((labels["default_branch"], head + f'`{vcs["default_branch"]}`'))
            if vcs.get("system") == "svn" and isinstance(vcs.get("layout"), dict):
                rows.append((labels["layout"], head + " · ".join(f'`{vcs["layout"].get(part)}`' for part in ("trunk", "branches", "tags") if vcs["layout"].get(part))))
    tool = issues.get("tool")
    text = (issues.get("name") if tool == "other" else labels["issues_" + tool]) if tool in ISSUE_TOOLS else open_text(issues)
    rows.append((labels["issue_tool"], str(text) + (f' · {issues["url"]}' if issues.get("url") else "") + (f' · {labels["key"]} `{issues["key"]}`' if issues.get("key") else "")))
    return rows


def rule_rows(data: dict, labels: dict, topic: str) -> list[dict]:
    rows = []
    for rule in data["rules"]:
        if not isinstance(rule, dict) or rule.get("topic") != topic:
            continue
        audience = rule.get("for", list(AUDIENCE))
        who = labels["for_all"] if set(audience) == set(AUDIENCE) else labels["for_" + audience[0]]
        if rule.get("repositories"):
            who += " · " + ", ".join(rule["repositories"])
        if rule.get("level") == "should" and not rule.get("undecided"):
            who += " · " + labels["level_should"]
        waits = ", ".join(ref(ident) for ident in rule.get("decisions") or [])
        if rule.get("undecided"):
            rows.append({"id": rule["id"], "text": rule["undecided"], "why": waits, "state": "undecided", "who": who})
        else:
            agreed = rule.get("agreed") or {}
            rows.append({"id": rule["id"], "text": rule["rule"], "why": rule.get("why") or "", "who": who,
                         "state": "agreed" if in_force(rule) else "proposed",
                         "agreed": f'{agreed.get("by")}, {agreed.get("on")}' if in_force(rule) else waits})
    return rows


def format_groups(data: dict, labels: dict) -> list[tuple[str, str, dict]]:
    """Every format to show, as (title, name, entry): the shared ones, then those a repository has of its own."""
    out = [(labels["format_" + name], name, data["formats"][name]) for name in ("branch", "commit", "issue_reference", "tag") if isinstance(data["formats"].get(name), dict)]
    for repo in data["repos"]:
        own = (data["formats"].get("repositories") or {}).get(repo["key"]) if repo["key"] else None
        for name in ("branch", "commit", "issue_reference", "tag"):
            if isinstance(own, dict) and isinstance(own.get(name), dict):
                out.append((f'{labels["format_" + name]}: {repo["name"]} ({repo["key"]})', name, own[name]))
    return out


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    esc = html.escape
    pill = lambda state: f'<span class="pill status-{"agreed" if state == "agreed" else "reviewing"}">{esc(labels["state_" + state])}</span>'
    overview = "".join(f"<dt>{esc(name)}</dt><dd class=\"wide\">{inline(value)}</dd>" for name, value in facts(data, labels))
    roles = ""
    if project.get("roles"):
        roles = f'<h3>{esc(labels["roles"])}</h3>' + table([labels["role"], labels["who"], labels["does"]],
                                                           [f'<tr><td class="name">{inline(role["role"])}</td><td>{inline(role.get("who") or "")}</td><td>{inline(role["does"])}</td></tr>'
                                                            for role in project["roles"]])
    blocks = []
    for topic in TOPICS:
        rows = rule_rows(data, labels, topic)
        if not rows:
            continue
        body = [f'<tr data-part="{esc((row["id"] + " " + row["text"]).lower())}"><td class="nowrap mono">{esc(row["id"])}</td><td>{inline(row["text"])}'
                + (f'<span class="sub">{inline(row["why"])}</span>' if row["why"] else "") + f'</td><td>{esc(row["who"])}</td>'
                f'<td class="center">{pill(row["state"])}' + (f'<span class="sub">{esc(row.get("agreed") or "")}</span>' if row.get("agreed") else "") + "</td></tr>" for row in rows]
        blocks.append(f'<section class="card" id="t-{topic}"><h3>{esc(labels["topic_" + topic])}</h3>'
                      + table([labels["id"], labels["rule"], labels["binds"], labels["state"]], body) + "</section>")
    rules_tab = "".join(blocks) or f'<p class="none">{esc(labels["no_rules"])}</p>'
    formats = []
    for title, name, entry in format_groups(data, labels):
        lines = [f'<dt>{esc(labels["shape"])}</dt><dd class="wide"><code>{esc(str(entry.get("shape")))}</code> · {esc(labels["level_" + entry.get("level", "must")])}</dd>']
        if entry.get("pattern"):
            lines.append(f'<dt>{esc(labels["pattern"])}</dt><dd class="wide"><code>{esc(str(entry["pattern"]))}</code></dd>')
        if entry.get("examples"):
            lines.append(f'<dt>{esc(labels["right"])}</dt><dd class="wide">' + "<br>".join(f"<code>{esc(str(example))}</code>" for example in entry["examples"]) + "</dd>")
        if entry.get("counter_examples"):
            lines.append(f'<dt>{esc(labels["wrong"])}</dt><dd class="wide">' + "<br>".join(f"<code>{esc(str(example))}</code>" for example in entry["counter_examples"]) + "</dd>")
        if entry.get("note"):
            lines.append(f'<dt>{esc(labels["note"])}</dt><dd class="wide">{inline(entry["note"])}</dd>')
        formats.append(f'<section class="card"><h3>{esc(title)}</h3><dl class="meta">{"".join(lines)}</dl></section>')
    templates = data["templates"]
    for kind in templates.get("issues") or []:
        rows = [f'<tr><td class="name">{inline(field["label"])}</td><td class="center">{"●" if field.get("required") else ""}</td><td>{inline(field.get("hint") or "")}</td></tr>'
                for field in kind["fields"]]
        formats.append(f'<section class="card"><h3>{esc(labels["issue_kind"])}: {inline(kind["name"])}</h3><p class="def">{inline(kind["about"])}</p>'
                       + table([labels["field"], labels["required"], labels["hint"]], rows) + "</section>")
    change = templates.get("change")
    if isinstance(change, dict):
        rows = [f'<tr><td class="name">{inline(section["label"])}</td><td>{inline(section.get("hint") or "")}</td></tr>' for section in change["sections"]]
        checklist = ("<ul>" + "".join(f"<li>{inline(item)}</li>" for item in change.get("checklist") or []) + "</ul>") if change.get("checklist") else ""
        formats.append(f'<section class="card"><h3>{esc(labels["change_request"])}</h3>' + table([labels["field"], labels["hint"]], rows)
                       + (f'<h4>{esc(labels["checklist"])}</h4>{checklist}' if checklist else "") + "</section>")
    formats_tab = "".join(formats) or f'<p class="none">{esc(labels["no_formats"])}</p>'
    tools = []
    for tool in merged_tools(data, False):
        places = [f'<tr data-part="{esc((place["name"] + " " + place["holds"]).lower())}"><td class="name">{inline(place["name"])}</td><td>{inline(place["holds"])}</td>'
                  f'<td>{(f"""<a class="ref" href="{esc(place["url"])}">{esc(place["url"])}</a>""" if str(place.get("url") or "").startswith("http") else esc(str(place.get("url") or "")))}'
                  + (f'<span class="sub mono">{esc(str(place["id"]))}</span>' if place.get("id") else "") + "</td></tr>" for place in tool["places"]]
        meta = (f'<dl class="meta"><dt>{esc(labels["reach"])}</dt><dd class="wide">{esc(reach_text(labels, tool))}</dd>'
                f'<dt>{esc(labels["agent_may"])}</dt><dd class="wide">{esc(may_text(labels, tool))}'
                + (f'<span class="sub">{inline(tool["agent"]["note"])}</span>' if (tool.get("agent") or {}).get("note") else "") + "</dd>"
                + (f'<dt>{esc(labels["cite"])}</dt><dd class="wide">{inline(tool["cite"])}</dd>' if tool.get("cite") else "")
                + (f'<dt>{esc(labels["secrets_kept"])}</dt><dd class="wide">{inline(tool["secrets_kept"])}</dd>' if tool.get("secrets_kept") else "")
                + (f'<dt>{esc(labels["address"])}</dt><dd class="wide">{esc(str(tool["url"]))}</dd>' if tool.get("url") else "") + "</dl>")
        tools.append(f'<section class="card" id="tool-{esc(tool["key"])}"><h3>{inline(tool["name"])}<span class="cc">{esc(tool["key"])}</span></h3>'
                     f'<p class="def">{inline(tool["purpose"])}</p>{meta}'
                     + (table([labels["place"], labels["holds"], labels["address"]], places) if places else f'<p class="none">{esc(labels["no_places"])}</p>') + "</section>")
    tools_tab = ("".join(tools) or f'<p class="none">{esc(labels["no_tools"])}</p>') + f'<p class="note">{esc(labels["private_note"])}</p>'
    history = ""
    if project.get("history"):
        history = (f'<details class="fold"><summary>{esc(labels["history"])}<span class="count">{len(project["history"])}</span></summary>'
                   + table([labels["date"], labels["change"], labels["based_on"], labels["by"]],
                           [f'<tr><td class="center nowrap">{esc(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                            f'<td>{inline(" ".join(part for part in (entry["source"].get("label"), entry["source"].get("ref")) if part))}</td>'
                            f'<td class="center">{inline(entry["by"])}</td></tr>' for entry in project["history"]]) + "</details>")
    status = project.get("status", "draft")
    state = labels["status_" + status] + (f' ({project.get("confirmed_by")}, {project.get("confirmed_on")})' if status == "confirmed" else "")
    return (f'<!doctype html>\n<html lang="{esc(str(project.get("lang") or "en"))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(project["title"])}</title>\n<style>{CSS}\n'
            f'.card h4{{margin:16px 0 6px; font-size:13px}} .sheet h3{{margin:18px 0 8px; font-size:15px}}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{esc(labels["document_kind"])}</p>\n<h1>{esc(project["title"])}</h1>\n'
            f'<dl class="meta"><dt>{esc(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>'
            f'<dt>{esc(labels["status"])}</dt><dd class="wide">{esc(state)}</dd>{overview}'
            f'<dt>{esc(labels["how_to_read"])}</dt><dd class="wide">{esc(labels["how_to_read_text"])}</dd></dl>\n{roles}\n{history}\n'
            f'<nav class="tabs"><button data-tab="rules">{esc(labels["rules"])}</button><button data-tab="formats">{esc(labels["formats"])}</button>'
            f'<button data-tab="tools">{esc(labels["tools"])}</button></nav>\n'
            f'<section class="tab" id="tab-rules"><h2 class="stage-title no-js-only">{esc(labels["rules"])}</h2>{rules_tab}</section>\n'
            f'<section class="tab" id="tab-formats"><h2 class="stage-title no-js-only">{esc(labels["formats"])}</h2>{formats_tab}</section>\n'
            f'<section class="tab" id="tab-tools"><h2 class="stage-title no-js-only">{esc(labels["tools"])}</h2>{tools_tab}</section>\n'
            f'<p class="note" style="margin-top:28px">{esc(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def md_tools(data: dict, labels: dict, private: bool, level: str = "##") -> list[str]:
    lines = []
    for tool in merged_tools(data, private):
        if private and not (tool.get("private") or any(place.get("private") for place in tool["places"])):
            continue
        lines += [f"{level} {tool.get('name') or tool['key']} (`{tool['key']}`)", ""]
        if not private or tool.get("private"):
            lines += [str(tool.get("purpose") or ""), "", f"- {labels['reach']}: {reach_text(labels, tool)}", f"- {labels['agent_may']}: {may_text(labels, tool)}"
                      + (f". {tool['agent']['note']}" if (tool.get("agent") or {}).get("note") else "")]
            if tool.get("cite"):
                lines.append(f"- {labels['cite']}: {tool['cite']}")
            if tool.get("secrets_kept"):
                lines.append(f"- {labels['secrets_kept']}: {tool['secrets_kept']}")
            if tool.get("url"):
                lines.append(f"- {labels['address']}: {tool['url']}")
            lines.append("")
        places = [place for place in tool["places"] if not private or place.get("private") or tool.get("private")]
        if places:
            lines += [f"| {labels['place']} | {labels['holds']} | {labels['address']} |", "|---|---|---|"]
            lines += [f"| {md_cell(place['name'])} | {md_cell(place['holds'])} | {md_cell(' '.join(str(part) for part in (place.get('url'), place.get('id')) if part))} |" for place in places]
            lines.append("")
    return lines


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    status = project.get("status", "draft")
    lines = [f"# {project['title']}", "", f"{labels['document_kind']} · [{labels['html_version']}](rules.html)", "", project.get("summary", ""), "",
             f"- {labels['status']}: {labels['status_' + status]}" + (f" ({project.get('confirmed_by')}, {project.get('confirmed_on')})" if status == "confirmed" else "")]
    lines += [f"- {name}: {value}" for name, value in facts(data, labels)]
    lines += ["", labels["how_to_read_text"], ""]
    if project.get("roles"):
        lines += [f"## {labels['roles']}", "", f"| {labels['role']} | {labels['who']} | {labels['does']} |", "|---|---|---|"]
        lines += [f"| {md_cell(role['role'])} | {md_cell(role.get('who') or '')} | {md_cell(role['does'])} |" for role in project["roles"]]
        lines.append("")
    lines += [f"## {labels['rules']}", ""]
    for topic in TOPICS:
        rows = rule_rows(data, labels, topic)
        if not rows:
            continue
        lines += [f"### {labels['topic_' + topic]}", "", f"| {labels['id']} | {labels['rule']} | {labels['binds']} | {labels['state']} |", "|---|---|---|---|"]
        for row in rows:
            text = md_cell(with_names(row["text"])) + (f"<br>{md_cell(with_names(row['why']))}" if row["why"] else "")
            lines.append(f"| {row['id']} | {text} | {row['who']} | {labels['state_' + row['state']]}" + (f" ({row['agreed']})" if row.get("agreed") else "") + " |")
        lines.append("")
    formats = format_groups(data, labels)
    templates = data["templates"]
    if formats or templates:
        lines += [f"## {labels['formats']}", ""]
    for title, name, entry in formats:
        lines += [f"### {title}", "", f"- {labels['shape']}: `{entry.get('shape')}` ({labels['level_' + entry.get('level', 'must')]})"]
        if entry.get("pattern"):
            lines.append(f"- {labels['pattern']}: `{entry['pattern']}`")
        lines += [f"- {labels['right']}: `{str(example)}`" for example in entry.get("examples") or []]
        lines += [f"- {labels['wrong']}: `{str(example)}`" for example in entry.get("counter_examples") or []]
        if entry.get("note"):
            lines.append(f"- {labels['note']}: {entry['note']}")
        lines.append("")
    for kind in templates.get("issues") or []:
        lines += [f"### {labels['issue_kind']}: {kind['name']}", "", kind["about"], "", f"| {labels['field']} | {labels['required']} | {labels['hint']} |", "|---|---|---|"]
        lines += [f"| {md_cell(field['label'])} | {'●' if field.get('required') else ''} | {md_cell(field.get('hint') or '')} |" for field in kind["fields"]]
        lines.append("")
    if isinstance(templates.get("change"), dict):
        change = templates["change"]
        lines += [f"### {labels['change_request']}", "", f"| {labels['field']} | {labels['hint']} |", "|---|---|"]
        lines += [f"| {md_cell(section['label'])} | {md_cell(section.get('hint') or '')} |" for section in change["sections"]]
        lines += ["", *[f"- [ ] {item}" for item in change.get("checklist") or []], ""]
    lines += [f"## {labels['tools']}", ""]
    lines += md_tools(data, labels, False, "###") or [labels["no_tools"], ""]
    lines += [labels["private_note"], ""]
    if project.get("history"):
        lines += [f"## {labels['history']}", "", f"| {labels['date']} | {labels['change']} | {labels['based_on']} | {labels['by']} |", "|---|---|---|---|"]
        lines += [f"| {entry['date']} | {md_cell(with_names(entry['summary']))} | {md_cell(' '.join(part for part in (entry['source'].get('label'), entry['source'].get('ref')) if part))} | {md_cell(entry['by'])} |"
                  for entry in project["history"]]
    return "\n".join(lines).rstrip() + "\n"


def prepare(root: Path) -> tuple[dict, dict, list[str], list[str]]:
    data = load(root)
    NAMES.clear()
    NAMES.update({str(key): str(value.get("title") or value.get("name") or "") for key, value in (data["register"] or {}).items() if isinstance(value, dict)})
    lang = str(data["project"].get("lang") or "en")
    WIDE[0] = lang in ("ko", "ja")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    missing = sorted(set(load_labels("en") or {}) - set(labels))
    if missing:
        fail([f"labels for language '{lang}' lack: {', '.join(missing)}. Give them in a 'labels' object in project.json, using labels/en.json as the list of keys"])
    errors, warnings = validate(data)
    errors += decisions_out_of_force(str(root), data["project"])
    return data, labels, errors, warnings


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
UNREAD_MAPS = ("repositories",)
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
    parser.add_argument("root", help="the folder of the working rules, normally docs/rules")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data, labels, errors, warnings = prepare(root)
    warnings += unread_source(root)
    if not errors:
        import rules as generated      # the other script of this skill: what it generates must still match the source
        warnings += generated.stale(data, labels, root, NAMES, WIDE[0])
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    rules = [rule for rule in data["rules"] if isinstance(rule, dict)]
    summary = (f"rules: {sum(1 for rule in rules if in_force(rule))} agreed, {sum(1 for rule in rules if rule.get('rule') and not in_force(rule))} proposed, "
               f"{sum(1 for rule in rules if rule.get('undecided'))} open; tools: {len(data['tools'])}")
    if args.check:
        print(f"ok: {summary}")
        return
    (root / "rules.html").write_text(render(data, labels), encoding="utf-8")
    print(summary)
    print(f"wrote {root / 'rules.html'}")
    if not args.no_md:
        (root / "rules.md").write_text(render_md(data, labels), encoding="utf-8")
        print(f"wrote {root / 'rules.md'}")
    private = md_tools(data, labels, True)
    out = data["private_path"].with_suffix(".md")
    if private:
        out.write_text(f"# {labels['private_title']}\n\n{labels['private_text']}\n\n" + "\n".join(private).rstrip() + "\n", encoding="utf-8")
        print(f"wrote {out} (private, not committed)")
    elif out.is_file():
        out.unlink()


if __name__ == "__main__":
    main()
