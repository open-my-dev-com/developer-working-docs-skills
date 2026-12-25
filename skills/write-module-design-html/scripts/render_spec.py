#!/usr/bin/env python3
"""Render the module design of a project from its source folder to HTML and Markdown.

A module is a unit of code inside one separately run part of the system. This document says, for each module, what it
is responsible for, what it holds, what it can be asked to do, and in which steps it does it, in enough detail to
write the code from. What the system must do stays in the requirements, the parts that run separately in the system
architecture, what other programs call in the API design, and closed lists of values in the code definitions; this
document points to those by their ids.

Usage:
    python render_spec.py docs/design/modules            write modules.html, modules.md and md/<id>.md
    python render_spec.py docs/design/modules --no-md    write only the HTML
    python render_spec.py docs/design/modules --check    validate the source and write nothing
    python render_spec.py docs/design/modules --brief [ID ...]
                                                         print every module with its operations by name and write
                                                         nothing; with ids, those modules in full

Source:
    docs/design/modules/source/project.json              title, language, summary, history
    docs/design/modules/source/modules/MOD-<AREA>-<NNN>.json   one module per file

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
STATUSES = ("draft", "confirmed")
WHENS = ("call", "interval", "event", "start", "stop")
SOURCE_KINDS = ("requirement", "decision", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQ = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DEC = re.compile(r"^DEC-\d{3,}$")
MOD = re.compile(r"^MOD-[A-Z0-9]{2,4}-\d{3,}$")
CALLER = re.compile(r"^(?:(?:SCR|BP|MOD)-[A-Z0-9]{2,4}-\d{3,}|API(?:-[A-Z0-9]+)*-\d{2,})$")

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


IDENT = re.compile(r"(?<![A-Za-z0-9_/(#\"'-])((?:SCR|REQ|BP|MOD)-[A-Z0-9]{2,4}-\d{3,}|API(?:-[A-Z0-9]+)*-\d{2,}|DEC-\d{3,})(?![A-Za-z0-9_/\"'-]|\.[A-Za-z0-9])")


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


TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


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


def names_of(item: dict) -> dict:
    """Every name a module gives, with its label."""
    found: dict = {}

    def add(entries, key: str = "name", label: str = "label") -> None:
        for entry in entries or []:
            if isinstance(entry, dict) and entry.get(key) and entry.get(label):
                found.setdefault(str(entry[key]), str(entry[label]))

    add(item.get("holds"))
    for entry in item.get("data") or []:
        if isinstance(entry, dict):
            add([entry])
            add(entry.get("fields"))
    for entry in item.get("states") or []:
        if isinstance(entry, dict):
            add(entry.get("values"), "key")
    add(item.get("values"), "key")
    for entry in item.get("calculations") or []:
        if isinstance(entry, dict):
            add([entry], "key", "name")
            add(entry.get("terms"))
    for entry in item.get("outside") or []:
        if isinstance(entry, dict):
            add([entry], "key", "name")
            add(entry.get("sends"))
            add(entry.get("receives"))
            add(entry.get("outcomes"), "key")
    return found


def names_of_operation(operation: dict) -> dict:
    found: dict = {}
    for field, key in (("names", "name"), ("gives", "name"), ("takes", "name"), ("fails", "key")):
        for entry in operation.get(field) or []:
            if isinstance(entry, dict) and entry.get(key) and entry.get("label"):
                found[str(entry[key])] = str(entry["label"])
    return found


def md_cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", "<br>").replace("\x1f", "<br>")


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


NOT_PROSE = ("expr", "only_if", "formula", "from", "sends", "result", "each", "as_one", "sql", "ddl", "code", "command", "query", "html", "css", "svg", "markup", "template", "definition", "expression", "pattern")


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


NOT_PROSE_KEYS = ("expr", "only_if", "formula", "from", "sends", "result", "each", "as_one", "sql", "ddl", "code", "command", "query", "html", "css", "svg", "markup", "template", "definition", "expression", "pattern")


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
    """Another document of the project: the folder `base` as written, under this document, or beside one of the folders above it."""
    here = root.resolve()
    for candidate in (Path(base), here / base, *(up / base for up in list(here.parents)[:4])):
        if (candidate / "source").is_dir():
            return candidate
    return None



SPEC_SOURCE = re.compile(r'<script type="application/json" id="spec-source">\s*(.*?)\s*</script>', re.S)
# Words of the page that came after the first label sets. A project that brings its own 'labels' for a language
# without a file was written before them, so for these the English word stands in until its labels are next edited.
LATER_LABELS = ("unit_tests", "unit_tests_none")


def unit_tests(root: Path, project: dict) -> list[dict] | None:
    """The unit test specifications of the project, each with the modules and operations it names under 'modules', read
    from the source every page carries. None when the project has no folder of unit test specifications. The folder is
    docs/test/unit under this document or beside one of the folders above it, or what 'unit_tests_root' says."""
    here = root.resolve()
    given = project.get("unit_tests_root")
    base = str(given or "docs/test/unit")
    folder = next((candidate for candidate in (*([Path(base)] if given else []), here / base, *(up / base for up in list(here.parents)[:4]))
                   if candidate.is_dir()), None)
    if folder is None:
        return None
    found = []
    for page in sorted(folder.glob("*/*.html")):
        if page.stem != page.parent.name:
            continue
        try:
            match = SPEC_SOURCE.search(page.read_text(encoding="utf-8"))
            spec = json.loads(match.group(1).replace("<\\/", "</")) if match else None
        except (OSError, ValueError):
            continue
        if not isinstance(spec, dict):
            continue
        named = {}
        for one in spec.get("modules") if isinstance(spec.get("modules"), list) else []:
            if isinstance(one, dict) and one.get("id"):
                named[str(one["id"])] = [str(key) for key in one.get("operations") or []] if isinstance(one.get("operations"), list) else []
        found.append({"code": str(spec.get("code") or page.stem), "title": str(spec.get("title") or ""), "modules": named})
    return found


def tested_by(data: dict, ident: str) -> list[str] | None:
    """The unit test specifications that name a module, each as its code, its title and the operations it names. None when
    the project has no unit test specification at all: then there is nothing to say about any module."""
    if not data.get("unit_tests"):
        return None
    return [f"{spec['code']} {spec['title']}".strip() + (f" ({', '.join(f'`{key}`' for key in spec['modules'][ident])})" if spec["modules"][ident] else "")
            for spec in data["unit_tests"] if ident in spec["modules"]]


def state_pill(labels: dict, state: str) -> str:
    return f'<span class="pill status-{"agreed" if state in ("confirmed", "in_use") else "retired" if state == "retired" else "reviewing"}">{html.escape(labels["status_" + state])}</span>'


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "modules": [], "problems": [], "requirements": None, "register": None,
            "components": None, "apis": None, "screens": None, "processes": None}
    folder = source / "modules"
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        item = read_json(path)
        if not isinstance(item, dict):
            data["problems"].append(f"modules/{path.name}: must hold one module")
            continue
        item["_file"] = path.stem
        data["modules"].append(item)

    def other(name: str, default: str) -> Path | None:
        return find_root(root, str(project.get(name) or default))

    base = other("requirements_root", "docs/requirements")
    if base:
        data["requirements"] = {}
        for path in (base / "source").rglob("REQ-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["requirements"][str(item["id"])] = item
    base = other("decisions_root", "docs/decisions")
    if base:
        data["register"] = {}
        for path in (base / "source").rglob("DEC-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["register"][str(item["id"])] = item
    base = other("architecture_root", "docs/design/architecture")
    if base:
        parts = read_json(base / "source" / "components.json")
        listed = parts.get("components") if isinstance(parts, dict) else parts
        if isinstance(listed, list):
            data["components"] = {str(part.get("key")): str(part.get("name") or part.get("key")) for part in listed if isinstance(part, dict) and part.get("key")}
    base = other("api_root", "docs/design/api")
    if base:
        data["apis"] = {}
        for path in (base / "source" / "apis").glob("API-*.json") if (base / "source" / "apis").is_dir() else []:
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["apis"][str(item["id"])] = {"title": str(item.get("title") or ""), "text": json.dumps(item, ensure_ascii=False)}
    base = other("screens_root", "docs/design/screens")
    if base:
        data["screens"] = {}
        for path in (base / "source").rglob("SCR-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["screens"][str(item["id"])] = str(item.get("name") or "")
    base = other("processes_root", "docs/processes")
    if base:
        data["processes"] = {}
        for path in (base / "source").rglob("BP-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["processes"][str(item["id"])] = str(item.get("title") or "")
    data["db"] = {}       # the database design, when there is one: entity or table -> names of its attributes and columns
    data["db_sets"] = {}  # entity.attribute -> the code set the database design gives it
    base = other("database_root", "docs/design/database")
    for path in sorted((base / "source").glob("*/*.json")) if base else []:
        entity = read_json(path)
        if isinstance(entity, dict) and entity.get("key") and isinstance(entity.get("attributes"), list):
            physical = entity.get("physical") if isinstance(entity.get("physical"), dict) else {}
            columns = [column for column in physical.get("columns") or [] if isinstance(column, dict)]
            names = {str(attribute.get("key")) for attribute in entity["attributes"] if isinstance(attribute, dict)} | {str(column.get("name")) for column in columns}
            given = {str(attribute.get("key")): str(attribute["code_set"]) for attribute in entity["attributes"] if isinstance(attribute, dict) and attribute.get("code_set")}
            given.update({str(column.get("name")): given[str(column.get("attribute"))] for column in columns if str(column.get("attribute")) in given})
            for own in {str(entity["key"]), str(physical.get("table") or entity["key"])}:
                data["db"][own] = names
                data["db_sets"].update({f"{own}.{name}": key for name, key in given.items()})
    attach_codes(data)
    data["unit_tests"] = unit_tests(root, project)
    return data


def typed_of(item: dict) -> list[tuple[str, dict]]:
    """Every place of a module that declares a value with a type, with where it is: the module variables, the fields of
    the data structures, what an external interface sends and receives, and what an operation takes, gives and names."""
    found = [(f"holds '{entry.get('name')}'", entry) for entry in parts_of(item, "holds")]
    found += [(f"data '{entry.get('name')}' field '{part.get('name')}'", part) for entry in parts_of(item, "data") for part in parts_of(entry, "fields")]
    found += [(f"outside '{entry.get('key')}' {field} '{part.get('name')}'", part) for entry in parts_of(item, "outside")
              for field in ("sends", "receives") for part in parts_of(entry, field)]
    found += [(f"operation '{entry.get('key')}' {field} '{part.get('name')}'", part) for entry in operations_of(item)
              for field in ("takes", "gives", "names") for part in parts_of(entry, field)]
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
    """Find the code set of every typed value that points to one, in the code definitions. One that is not there is refused."""
    sets = data["codes"] = code_sets(data["root"], data["project"])
    SETS.clear()
    SETS.update(sets or {})
    for item in data["modules"]:
        for at, entry in typed_of(item):
            if entry.get("code_set") is not None:
                code_set_of(sets, entry["code_set"], f"modules/{item['_file']}.json {at}", data["problems"])


SETS: dict = {}     # the code sets of the project by key, for the tables that show a type
UNDER = "\x1f"      # in a cell of a table: what follows stands under the first line


def type_cell(entry: dict) -> str:
    """The type of a value as the tables show it. Under the type of a value that points to a code set stand the set and
    its codes, the retired ones too, since data that has them is still read."""
    said = f"`{entry['type']}`" if entry.get("type") else ""
    found = SETS.get(str(entry.get("code_set"))) if entry.get("code_set") is not None else None
    if not found:
        return said
    return f"{said}{UNDER}{set_name(found)}: " + " · ".join(f"`{value['code']}`" for value in code_values(found, True))


ENTITY = re.compile(r"[a-z][a-z0-9_]*")


def same_name(name) -> str:
    """A name as it is compared with the database design: `orderId`, `order_id` and `OrderID` are one name. A program
    writes a name its own way, and a warning for the spelling would only get the field renamed to quiet it."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def source_checks(data: dict) -> list[str]:
    """A data structure that names an entity of the database design in 'source' is compared with it, when the project has one."""
    found, absent = [], {}
    for item in data["modules"] if data.get("db") else []:
        for entry in parts_of(item, "data"):
            source = entry.get("source")
            if not isinstance(source, str) or not ENTITY.fullmatch(source):
                continue      # words, as before: nothing to compare
            if source not in data["db"]:
                absent.setdefault(source, []).append(f"{item.get('id')} {entry.get('name')}")
                continue
            for part in parts_of(entry, "fields"):
                at = f"{item.get('id')} data {entry.get('name')} field {part.get('name')}"
                known = {same_name(name): name for name in data["db"][source]}
                if same_name(part.get("name")) not in known:
                    found.append(f"{at}: 'source' {source}: entity '{source}' of the database design has no attribute or column '{part.get('name')}'")
                    continue
                kept = {same_name(key.split(".", 1)[1]): value for key, value in data["db_sets"].items() if key.startswith(source + ".")}
                from_db = kept.get(same_name(part.get("name")))
                if from_db and str(part.get("code_set") or "") != from_db:
                    found.append(f"{at}: {source}.{part.get('name')} is the code set '{from_db}' in the database design; "
                                 f"give the field 'code_set': '{from_db}' so that it takes the same values")
    found += [f"the database design has no entity '{entity}', which 'source' names on {len(places)} data structure(s): {', '.join(places[:4])}"
              + (" ..." if len(places) > 4 else "") for entity, places in sorted(absent.items())]
    return found


def waiting(data: dict, holder: dict) -> list[dict]:
    register = data["register"] or {}
    return [register[ident] for ident in holder.get("decisions") or [] if ident in register and register[ident].get("status") == "waiting"]


def operations_of(item: dict) -> list[dict]:
    return [operation for operation in item.get("operations") or [] if isinstance(operation, dict)]


def walk(steps, prefix: str = ""):
    """Every step, those inside another step too: its number ('2', '2.1'), the step, how deep it is, and whether
    another step follows it at its own level."""
    listed = [step for step in steps or [] if isinstance(step, dict)] if isinstance(steps, list) else []
    for number, step in enumerate(listed, 1):
        yield f"{prefix}{number}", step, prefix.count("."), number < len(listed)
        yield from walk(step.get("steps"), f"{prefix}{number}.")


def steps_of(operation: dict) -> list[dict]:
    return [step for _, step, _, _ in walk(operation.get("steps"))]


def parts_of(item: dict, field: str) -> list[dict]:
    return [entry for entry in item.get(field) or [] if isinstance(entry, dict)] if isinstance(item.get(field), list) else []


def target(call) -> tuple[str, str]:
    """What a step calls: (module id, operation key), either of which may be empty."""
    return (str(call.get("module") or ""), str(call.get("operation") or "")) if isinstance(call, dict) else ("", "")


def callers(data: dict, ident: str, key: str) -> list[tuple[str, str]]:
    """Who asks a module for an operation: what the operation names in `called_by`, and every step of another module
    that calls it. Each is (id, the operation of that module when it is one)."""
    module = next((item for item in data["modules"] if item.get("id") == ident), {})
    operation = next((entry for entry in operations_of(module) if entry.get("key") == key), {})
    found = [(str(caller), "") for caller in (operation.get("called_by") or []) + [name for name in operation.get("callers") or [] if isinstance(name, str)]]
    for other in data["modules"]:
        for entry in operations_of(other):
            if any(target(step.get("calls")) == (ident, key) for step in steps_of(entry)) and (other.get("id") != ident or entry.get("key") != key):
                if (str(other.get("id")), str(entry.get("key"))) not in found:
                    found.append((str(other.get("id")), str(entry.get("key"))))
    return found


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for field in ("title", "lang", "summary"):
        if not project.get(field):
            errors.append(f"project.json: '{field}' is required")
    for number, entry in enumerate(project.get("history") or [], 1):
        if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("summary") or not entry.get("by"):
            errors.append(f"project.json: history[{number}] needs 'date' (YYYY-MM-DD), 'summary' and 'by'")
        elif not isinstance(entry.get("source"), dict) or entry["source"].get("kind") not in SOURCE_KINDS or not entry["source"].get("label"):
            errors.append(f"project.json: history[{number}].source needs 'kind' (one of {', '.join(SOURCE_KINDS)}) and 'label': where the change came from")
    if not data["modules"]:
        warnings.append("no module yet: source/modules/ is empty")
    conventions = project.get("conventions")
    if conventions is not None and (not isinstance(conventions, list) or not all(isinstance(entry, dict) and entry.get("name") and entry.get("what") for entry in conventions)):
        errors.append("project.json: 'conventions' is a list of { 'name', 'what' }: what holds in every module")
    elif data["modules"] and not conventions:
        warnings.append("project.json: 'conventions' says once what holds in every module, so that no builder decides it: what a time is and how fine, how the length of "
                        "a text is counted, how large a number may be, how an error reaches the caller, what is written to the log. { 'name', 'what' } each")
    numbers: dict[str, str] = {}
    for item in data["modules"]:
        for entry in parts_of(item, "values"):
            if isinstance(entry.get("value"), int) and not isinstance(entry.get("value"), bool) and abs(entry["value"]) >= 10 and isinstance(entry.get("key"), str):
                numbers.setdefault(str(entry["value"]), (f"{entry['key']} of {item.get('id')}", str(entry.get("unit") or "")))
    known = {str(item.get("id")): item for item in data["modules"] if isinstance(item.get("id"), str)}
    for item in data["modules"]:
        where = f"modules/{item['_file']}.json"
        ident = item.get("id")
        if not isinstance(ident, str) or not MOD.match(ident) or ident != item["_file"]:
            errors.append(f"{where}: 'id' is MOD-<AREA>-<NNN> (MOD-ORD-001), and the file is named after it")
            continue
        status = item.get("status", "draft")
        confirmed = status == "confirmed"
        strict = errors if confirmed else warnings      # what a draft may still lack, a confirmed module may not
        for field in ("name", "responsibility"):
            if not str(item.get(field) or "").strip():
                errors.append(f"{where}: '{field}' is required" + (": one sentence saying what this module is there for" if field == "responsibility" else ""))
        if status not in STATUSES:
            errors.append(f"{where}: 'status' must be one of {', '.join(STATUSES)}")
        if confirmed and not (item.get("confirmed_by") and DATE.match(str(item.get("confirmed_on")))):
            errors.append(f"{where}: a confirmed module needs 'confirmed_by' and 'confirmed_on' (YYYY-MM-DD): the person who confirmed it, as the user reports")
        if confirmed and waiting(data, item):
            errors.append(f"{where}: confirmed, but waits on {', '.join(entry['id'] for entry in waiting(data, item))} in the decision register")
        if data["components"] is not None:
            if not item.get("component"):
                strict.append(f"{where}: 'component' says which part of the system architecture this module is inside: one of {', '.join(sorted(data['components']))}")
            elif item["component"] not in data["components"]:
                errors.append(f"{where}: component '{item['component']}' is not in the system architecture ({', '.join(sorted(data['components']))})")
        if data["components"] is None and not str(item.get("component") or "").strip():
            strict.append(f"{where}: 'component' says which program this module is inside (the app on the buyer's device, the order service, the nightly job), so that "
                          "nobody takes a module of one program for a module of another. Use the same words for every module of the same program")
        cited = item.get("requirements")
        if not isinstance(cited, list) or not all(isinstance(entry, str) and REQ.match(entry) for entry in cited):
            errors.append(f"{where}: 'requirements' is a list of requirement ids: what this module is there to meet")
        else:
            if not cited:
                strict.append(f"{where}: no requirement stands behind this module. Cite the requirements it meets, or the decision that asked for it in 'decisions'"
                              if not item.get("decisions") else f"{where}: 'requirements' is empty; a decision alone stands behind this module")
            if data["requirements"] is not None:
                errors += [f"{where}: {entry} is not in the requirements" for entry in cited if entry not in data["requirements"]]
        for entry in item.get("decisions") or []:
            if not isinstance(entry, str) or not DEC.match(entry):
                errors.append(f"{where}: 'decisions' is a list of DEC ids")
            elif data["register"] is not None and entry not in data["register"]:
                errors.append(f"{where}: {entry} is not in the decision register")
        holds = item.get("holds")
        if not isinstance(holds, list):
            strict.append(f"{where}: 'holds' lists what the module keeps between two calls (its state, a cache, a counter): "
                          "{ 'name', 'type', 'what' } each. An empty list says it keeps nothing")
        else:
            for number, entry in enumerate(holds, 1):
                if not isinstance(entry, dict) or not all(str(entry.get(field) or "").strip() for field in ("name", "type", "what")):
                    errors.append(f"{where} holds[{number}]: needs 'name', 'type' and 'what': first what it is used for and by which operation, then when its value changes")
        typed = [(at, entry.get("type")) for at, entry in typed_of(item) if not at.startswith("outside ")]
        for at, kind in typed:
            if any(len(piece.split()) > 2 for piece in re.split(r"[<>\[\](),|?]", str(kind or ""))):
                warnings.append(f"{where} {at}: the type \"{kind}\" reads as a description, and a builder cannot write it down as a type. Write a basic type, "
                                "a name that 'data', 'states' or the code definitions define, or a collection of those in a fixed form (list<T>, set<T>, "
                                "map<K, V>, T[][]); in the types of the language when the conventions name one. What the value means, how large it is "
                                "and its unit go in the description")
        operation_keys = {entry.get("key") for entry in operations_of(item)}
        unnamed = []
        for field, key, kind in (("holds", "name", "holds"), ("values", "key", "values")):
            unnamed += [f"{kind} '{entry.get(key)}'" for entry in parts_of(item, field) if entry.get(key) and not str(entry.get("label") or "").strip()]
        for entry in parts_of(item, "data"):
            unnamed += [f"data '{part.get('name')}'" for part in [entry] + parts_of(entry, "fields") if part.get("name") and not str(part.get("label") or "").strip()]
        for entry in parts_of(item, "states"):
            unnamed += [f"state '{part.get('key')}'" for part in parts_of(entry, "values") if part.get("key") and not str(part.get("label") or "").strip()]
        for entry in operations_of(item):
            for field, key in (("takes", "name"), ("gives", "name"), ("fails", "key")):
                unnamed += [f"{entry.get('key')}.{field} '{part.get(key)}'" for part in parts_of(entry, field) if part.get(key) and not str(part.get("label") or "").strip()]
            known_names = {**names_of(item), **names_of_operation(entry)}
            for _number, step, _depth, _more in walk(entry.get("steps")):
                texts = [str(step.get("expr") or "")] + ([str(step["calls"].get("result") or "")] if isinstance(step.get("calls"), dict) else [])
                for text in texts:
                    for name in re.findall(r"^`?([a-z_][a-z0-9_]*)`? = ", text):
                        if name not in known_names:
                            unnamed.append(f"{entry.get('key')} names '{name}' in a step (list it in the operation's 'names': {{ 'name', 'label', 'type', 'what' }})")
        if unnamed:
            strict.append(f"{where}: these names have no 'label', the name a reader would call them by, so the page can show only the name code uses: "
                          + ", ".join(dict.fromkeys(unnamed)))
        if not str(item.get("unexpected") or "").strip():
            strict.append(f"{where}: 'unexpected' says what is done when something fails that no step names (what the module reads or writes cannot be reached, "
                          "a value breaks a rule the caller was to keep, a fault in the program): what the caller gets, what is left as it was, and whether it is logged")
        for field, hint in (("data", "the shapes of data this module works with"), ("states", "what has a state, and how the state may change"),
                            ("values", "the fixed values the steps use"), ("calculations", "what is worked out, as a formula"),
                            ("outside", "what the module talks to outside the program")):
            if item.get(field) is not None and (not isinstance(item[field], list) or not all(isinstance(entry, dict) for entry in item[field])):
                errors.append(f"{where}: '{field}' is a list: {hint}")
        for number, entry in enumerate(parts_of(item, "data"), 1):
            at = f"{where} data[{number}]"
            if not str(entry.get("name") or "").strip() or not str(entry.get("what") or "").strip():
                errors.append(f"{at}: needs 'name' and 'what' (what one of these stands for)")
            fields = entry.get("fields")
            if not isinstance(fields, list) or (not fields and not entry.get("source")):
                strict.append(f"{at}: 'fields' lists what it is made of: {{ 'name', 'type', 'rule' }} each. When another design defines it (a table of the "
                              "database design, a response of the API design), name that in 'source' and list the fields this module reads or writes")
            for index, part in enumerate(fields if isinstance(fields, list) else [], 1):
                if not isinstance(part, dict) or not all(str(part.get(key) or "").strip() for key in ("name", "type")):
                    errors.append(f"{at} fields[{index}]: needs 'name' and 'type', and 'rule' for what values it may take")
        for number, entry in enumerate(parts_of(item, "states"), 1):
            at = f"{where} states[{number}]"
            values = parts_of(entry, "values")
            keys = [str(value.get("key")) for value in values]
            if (not str(entry.get("name") or "").strip() or not str(entry.get("what") or "").strip() or len(values) < 2 or len(set(keys)) != len(keys)
                    or any(not NAME.match(key) or not str(value.get("what") or "").strip() for key, value in zip(keys, values))):
                errors.append(f"{at}: needs 'name', 'what' (the thing whose state it is) and 'values': at least two {{ 'key', 'what' }}, each key once")
                continue
            if entry.get("start") not in keys:
                strict.append(f"{at}: 'start' is the state it begins in: one of {', '.join(keys)}")
            moves = entry.get("moves")
            if not isinstance(moves, list) or not moves:
                strict.append(f"{at}: 'moves' lists every change that is allowed: {{ 'from', 'to', 'when', 'by' }} each. A change that is not listed is not allowed")
            onward: dict[str, set] = {}
            for index, move in enumerate(moves if isinstance(moves, list) else [], 1):
                if not isinstance(move, dict) or move.get("from") not in keys or move.get("to") not in keys or not str(move.get("when") or "").strip():
                    errors.append(f"{at} moves[{index}]: needs 'from' and 'to' (each one of {', '.join(keys)}) and 'when' (what makes it change)")
                    continue
                onward.setdefault(move["from"], set()).add(move["to"])
                if move.get("by") is not None and move["by"] not in operation_keys:
                    errors.append(f"{at} moves[{index}]: 'by' names the operation of this module that makes the change; '{move['by']}' is not one")
            if entry.get("start") in keys and onward:
                reached, todo = {entry["start"]}, [entry["start"]]
                while todo:
                    for nxt in onward.get(todo.pop(), ()):
                        if nxt not in reached:
                            reached.add(nxt)
                            todo.append(nxt)
                for key in keys:
                    if key not in reached:
                        warnings.append(f"{at}: the state '{key}' is never reached from '{entry['start']}'. A move is missing, or the state is not needed")
        mentioned = json.dumps([item.get("operations"), item.get("calculations"), item.get("states"), item.get("data"), item.get("outside")], ensure_ascii=False)
        seen_keys: set = set()
        for number, entry in enumerate(parts_of(item, "values"), 1):
            at = f"{where} values[{number}]"
            key = entry.get("key")
            if not isinstance(key, str) or not NAME.match(key) or entry.get("value") is None or not str(entry.get("what") or "").strip():
                errors.append(f"{at}: needs 'key', 'value' and 'what' (what the value stands for), and 'unit' when it has one")
                continue
            if key in seen_keys:
                errors.append(f"{at}: the key '{key}' is used twice")
            seen_keys.add(key)
            if entry.get("requirement") and data["requirements"] is not None and entry["requirement"] not in data["requirements"]:
                errors.append(f"{at}: {entry['requirement']} is not in the requirements")
            if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(key)}(?![A-Za-z0-9_])", mentioned):
                warnings.append(f"{at}: nothing names {key}. Write the key in the step or the formula that uses the value, in place of the bare number, or take it out")
        for number, entry in enumerate(parts_of(item, "calculations"), 1):
            at = f"{where} calculations[{number}]"
            key = entry.get("key")
            if not isinstance(key, str) or not NAME.match(key) or not all(str(entry.get(field) or "").strip() for field in ("name", "formula")):
                errors.append(f"{at}: needs 'key', 'name' and 'formula'")
                continue
            if key in seen_keys:
                errors.append(f"{at}: the key '{key}' is used twice")
            seen_keys.add(key)
            terms = entry.get("terms")
            if not isinstance(terms, list) or not all(isinstance(term, dict) and term.get("name") and term.get("what") for term in terms):
                strict.append(f"{at}: 'terms' says what each name in the formula is: {{ 'name', 'what' }} each, with its unit and the range it may have")
            examples = entry.get("examples")
            if not isinstance(examples, list) or not examples or not all(isinstance(example, dict) and example.get("given") and example.get("result") is not None for example in examples):
                strict.append(f"{at}: 'examples' works the formula out with numbers: {{ 'given', 'result' }} each. One at an edge settles rounding and limits "
                              "better than a sentence does")
            if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(key)}(?![A-Za-z0-9_])", json.dumps([item.get("operations"), item.get("states")], ensure_ascii=False)):
                warnings.append(f"{at}: no step names {key}. Write the key in the step that works it out, or take it out")
        outside = {}
        for number, entry in enumerate(parts_of(item, "outside"), 1):
            at = f"{where} outside[{number}]"
            key = entry.get("key")
            if not isinstance(key, str) or not KEY.match(key) or not all(str(entry.get(field) or "").strip() for field in ("name", "what")):
                errors.append(f"{at}: needs 'key', 'name' and 'what' (what is asked of it)")
                continue
            if key in outside:
                errors.append(f"{at}: the key '{key}' is used twice")
            outside[key] = entry
            for field in ("sends", "receives"):
                if entry.get(field) is not None and (not isinstance(entry[field], list) or not all(
                        isinstance(part, dict) and part.get("name") and part.get("type") for part in entry[field])):
                    errors.append(f"{at}: '{field}' is a list of {{ 'name', 'type', 'what' }}")
            outcomes = entry.get("outcomes")
            if not isinstance(outcomes, list) or not outcomes:
                strict.append(f"{at}: 'outcomes' lists every way it can come out, the bad ones too (refused, no answer in time, cannot be reached): "
                              "{ 'key', 'when' } each")
            elif not all(isinstance(part, dict) and isinstance(part.get("key"), str) and KEY.match(part["key"]) and part.get("when") for part in outcomes):
                errors.append(f"{at}: each of 'outcomes' needs 'key' and 'when' (how this outcome is told from the others)")
        asked_outside: set = set()
        used = {}
        for number, entry in enumerate(item.get("uses") or [], 1):
            if not isinstance(entry, dict) or not isinstance(entry.get("module"), str) or not str(entry.get("for") or "").strip():
                errors.append(f"{where} uses[{number}]: needs 'module' (the id of the module it asks) and 'for' (what it asks it for)")
            elif entry["module"] == ident:
                errors.append(f"{where} uses[{number}]: a module does not list itself")
            elif entry["module"] not in known:
                errors.append(f"{where} uses[{number}]: {entry['module']} is not a module of this design")
            else:
                used[entry["module"]] = entry
        operations = item.get("operations")
        if not isinstance(operations, list) or not operations:
            strict.append(f"{where}: 'operations' lists what the module can be asked to do, or does by itself. Without them nobody can build it")
            operations = []
        seen = set()
        called = set()
        for number, operation in enumerate(operations, 1):
            if not isinstance(operation, dict) or not isinstance(operation.get("key"), str) or not KEY.match(operation["key"]):
                errors.append(f"{where} operations[{number}]: 'key' is lowercase letters, digits and underscores")
                continue
            at = f"{where} operation '{operation['key']}'"
            if operation["key"] in seen:
                errors.append(f"{at}: the key is used twice")
            seen.add(operation["key"])
            if not str(operation.get("name") or "").strip():
                errors.append(f"{at}: 'name' is required")
            if confirmed and not str(operation.get("summary") or "").strip():
                warnings.append(f"{at}: 'summary' says in a few words what the operation does, for the list of operations. Without it the list shows the start of 'purpose'")
            if not str(operation.get("purpose") or "").strip():
                strict.append(f"{at}: 'purpose' says in a sentence or two what the operation is for and who needs it, before the steps say how")
            when = operation.get("when")
            if not isinstance(when, dict) or when.get("kind") not in WHENS:
                errors.append(f"{at}: 'when' says what makes it happen: {{ 'kind': one of {', '.join(WHENS)}, 'text' }}")
                when = {}
            elif when["kind"] == "interval" and not all(str(when.get(field) or "").strip() for field in ("starts", "if_fails")):
                strict.append(f"{at}: a timed operation needs 'when.starts' (who starts the timing, and when the first run is), 'when.if_fails' (what becomes of the "
                              "later runs when one run ends in something unexpected) and, when it ever stops, 'when.stops'")
            if isinstance(when, dict) and when.get("kind") in ("interval", "event") and not str(when.get("text") or "").strip():
                errors.append(f"{at}: 'when.text' says " + ("how often, and what the interval is counted from" if when["kind"] == "interval" else "which event, and who raises it"))
            asked_by = operation.get("called_by") or []
            if not isinstance(asked_by, list) or not all(isinstance(entry, str) and CALLER.match(entry) for entry in asked_by):
                errors.append(f"{at}: 'called_by' is a list of ids of what asks for it from outside this design: an API, a screen, a business process (API-..., SCR-..., BP-...)")
                asked_by = []
            if operation.get("callers") is not None and (not isinstance(operation["callers"], list) or not all(isinstance(name, str) and name.strip() for name in operation["callers"])):
                errors.append(f"{at}: 'callers' is a list of names: who calls it that no design of this project describes (another system, a scheduler outside the program)")
            for entry in asked_by:
                if entry.startswith("MOD-"):
                    errors.append(f"{at}: called_by names {entry}. A call from another module is written in the step of that module ('calls'), and is shown here from there")
                group = data["apis"] if entry.startswith("API") else data["screens"] if entry.startswith("SCR") else data["processes"] if entry.startswith("BP") else None
                if group is not None and entry not in group:
                    errors.append(f"{at}: called_by names {entry}, which does not exist")
                elif entry.startswith("API") and data["apis"] is not None and ident not in data["apis"][entry]["text"]:
                    warnings.append(f"{at}: {entry} is said to call this, but the API design of {entry} does not name {ident}. Name the module in the step of its flow that hands over to it")
            for field, parts, hint in (("takes", ("name", "type"), "what it is given: { 'name', 'type', 'required', 'rule' } each"),
                                       ("gives", ("name", "type"), "what it hands back: { 'name', 'type', 'what' } each")):
                listed = operation.get(field)
                if not isinstance(listed, list):
                    strict.append(f"{at}: '{field}' lists {hint}. An empty list says nothing")
                    continue
                for index, entry in enumerate(listed, 1):
                    if not isinstance(entry, dict) or not all(str(entry.get(part) or "").strip() for part in parts):
                        errors.append(f"{at} {field}[{index}]: needs {' and '.join(repr(part) for part in parts)}")
                    elif field == "takes" and not isinstance(entry.get("required"), bool):
                        errors.append(f"{at} takes[{index}]: 'required' is true or false")
            fails = {}
            for index, entry in enumerate(operation.get("fails") or [], 1):
                if not isinstance(entry, dict) or not isinstance(entry.get("key"), str) or not KEY.match(entry["key"]) or not entry.get("when") or not entry.get("then"):
                    errors.append(f"{at} fails[{index}]: needs 'key', 'when' (what went wrong) and 'then' (what the caller gets, and what is left unchanged)")
                elif entry["key"] in fails or entry["key"] == "ok":
                    errors.append(f"{at} fails[{index}]: the key '{entry['key']}' is used twice or is 'ok'")
                else:
                    fails[entry["key"]] = entry
            steps = operation.get("steps")
            if not isinstance(steps, list) or not steps:
                strict.append(f"{at}: 'steps' says what is done, in order. Without them the builder decides the order and the cases")
                steps = []
            reached = set()
            for index, step, _depth, more in walk(steps):
                if not str(step.get("does") or "").strip():
                    errors.append(f"{at} steps[{index}]: 'does' says in a sentence what the program does in this step (it checks, reads, sets, asks). "
                                  "The condition and the expression, in the names code uses, go in 'only_if' and 'expr'")
                    continue
                shown = str(step.get("flow") or "").strip() or bare(str(step.get("does") or "")).split(". ")[0].rstrip(".")
                room = FLOW_ASK if step.get("only_if") else FLOW_BOX
                if len(wrapped(shown, room, 9)) > 2:
                    warnings.append(f"{at} steps[{index}]: the words of this step do not fit its shape in the flowchart and are cut off there. 'flow' gives the few "
                                    "words it has in the chart: what is done, as a verb and what it is done to (a question for a step with 'only_if'). The shape "
                                    "carries the number of the step, so the whole sentence is read in the steps below and is not repeated in the chart")
                if str(step.get("does_flow") or "").strip() and len(wrapped(str(step["does_flow"]), FLOW_BOX, 9)) > 2:
                    warnings.append(f"{at} steps[{index}]: 'does_flow' does not fit its box in the flowchart and is cut off there. Say it in a few words")
                said = " ".join(str(step.get(field) or "") for field in ("does", "only_if", "each"))
                for found in re.finditer(r"(?<![A-Za-z0-9_.,])\d{2,}(?:,\d{3})*(?![A-Za-z0-9_.])", said):
                    number = found.group(0)
                    named, unit = numbers.get(number.replace(",", ""), ("", ""))
                    if named and (not unit or said[found.end():].lstrip().startswith(unit)):     # 30 days is not the 30 of "30 %"
                        warnings.append(f"{at} steps[{index}]: writes the number {number}, which is the fixed value {named}. "
                                        "Write the name, so that the two cannot drift apart")
                if step.get("steps") is not None and (not isinstance(step["steps"], list) or not step["steps"]):
                    errors.append(f"{at} steps[{index}]: 'steps' holds the steps done inside this one, in order. Take it out when there are none")
                if step.get("steps") and not any(str(step.get(field) or "").strip() for field in ("each", "only_if", "as_one")):
                    errors.append(f"{at} steps[{index}]: has steps inside, so say what holds them together: 'each' (for each of what, in which order), "
                                  "'only_if' (in which case) or 'as_one' (they take effect all together or not at all, and what undoes them)")
                branch_ends: list = []
                asks = step.get("asks")
                if asks is not None:
                    if not isinstance(asks, dict) or asks.get("outside") not in outside:
                        errors.append(f"{at} steps[{index}]: 'asks.outside' names one of 'outside' of this module ({', '.join(sorted(outside)) or 'none is listed'})")
                    else:
                        asked_outside.add(asks["outside"])
                        possible = [part.get("key") for part in outside[asks["outside"]].get("outcomes") or [] if isinstance(part, dict)]
                        handled = asks.get("on") if isinstance(asks.get("on"), list) else []
                        for part in handled:
                            if not isinstance(part, dict) or part.get("outcome") not in possible or not str(part.get("then") or "").strip():
                                errors.append(f"{at} steps[{index}]: each of 'asks.on' needs 'outcome' (one of {', '.join(map(str, possible))}) and 'then' (what is done)")
                        branch_ends += [part.get("ends") for part in handled if isinstance(part, dict) and part.get("ends") is not None]
                        left = [key for key in possible if key not in {part.get("outcome") for part in handled if isinstance(part, dict)}]
                        if left:
                            strict.append(f"{at} steps[{index}]: does not say what is done when '{asks['outside']}' comes out as {', '.join(map(str, left))} ('asks.on')")
                if step.get("calls") is not None:
                    module, asked = target(step["calls"])
                    module = module or ident
                    if not asked:
                        errors.append(f"{at} steps[{index}]: 'calls' needs 'operation' (and 'module' when it is another module's)")
                    elif module not in known:
                        errors.append(f"{at} steps[{index}]: calls {module}, which is not a module of this design")
                    elif asked not in {entry.get("key") for entry in operations_of(known[module])}:
                        errors.append(f"{at} steps[{index}]: calls '{asked}' of {module}, which has no such operation")
                    else:
                        if module != ident:
                            called.add(module)
                            if module not in used:
                                errors.append(f"{at} steps[{index}]: calls {module}, which 'uses' does not list. Every module this one asks is listed there with what for")
                        call = step["calls"]
                        callee = next(entry for entry in operations_of(known[module]) if entry.get("key") == asked)
                        if isinstance(callee.get("takes"), list):
                            takes = {str(entry.get("name")): entry for entry in callee["takes"] if isinstance(entry, dict)}
                            passes = call.get("passes")
                            if not isinstance(passes, list):
                                if takes:
                                    strict.append(f"{at} steps[{index}]: 'calls.passes' says what is handed over for each thing '{asked}' takes "
                                                  f"({', '.join(takes)}): {{ 'name', 'from' }} each")
                            else:
                                for part in passes:
                                    if not isinstance(part, dict) or not str(part.get("name") or "").strip() or not str(part.get("from") or "").strip():
                                        errors.append(f"{at} steps[{index}]: each of 'calls.passes' needs 'name' (what '{asked}' takes) and 'from' (where the value comes from)")
                                    elif part["name"] not in takes:
                                        errors.append(f"{at} steps[{index}]: hands over '{part['name']}', which '{asked}' of {module} does not take "
                                                      f"(it takes: {', '.join(takes) or 'nothing'})")
                                handed = {part.get("name") for part in passes if isinstance(part, dict)}
                                missing = [name for name, entry in takes.items() if entry.get("required") and name not in handed]
                                if missing:
                                    strict.append(f"{at} steps[{index}]: '{asked}' of {module} requires {', '.join(missing)}, which the step does not hand over")
                        can_fail = [str(entry.get("key")) for entry in callee.get("fails") or [] if isinstance(entry, dict)]
                        handled = call.get("on_fail") if isinstance(call.get("on_fail"), list) else []
                        for part in handled:
                            if not isinstance(part, dict) or part.get("key") not in can_fail or not str(part.get("then") or "").strip():
                                errors.append(f"{at} steps[{index}]: each of 'calls.on_fail' needs 'key' (a failure of '{asked}': {', '.join(can_fail) or 'it has none'}) "
                                              "and 'then' (what is done)")
                        branch_ends += [part.get("ends") for part in handled if isinstance(part, dict) and part.get("ends") is not None]
                        left = [key for key in can_fail if key not in {part.get("key") for part in handled if isinstance(part, dict)}]
                        if left:
                            strict.append(f"{at} steps[{index}]: '{asked}' of {module} can fail with {', '.join(left)}, and the step does not say what is done then "
                                          "('calls.on_fail': { 'key', 'then' } each)")
                for entry in step.get("requirements") or []:
                    if not isinstance(entry, str) or not REQ.match(entry):
                        errors.append(f"{at} steps[{index}]: 'requirements' is a list of requirement ids: the rule this step carries out")
                    elif data["requirements"] is not None and entry not in data["requirements"]:
                        errors.append(f"{at} steps[{index}]: {entry} is not in the requirements")
                for ends in branch_ends:
                    if ends != "ok" and ends not in fails:
                        errors.append(f"{at} steps[{index}]: a case ends with '{ends}', which is neither 'ok' nor a key of 'fails'")
                    reached.add(ends)
                ends = step.get("ends")
                if ends is not None:
                    if ends != "ok" and ends not in fails:
                        errors.append(f"{at} steps[{index}]: ends with '{ends}', which is neither 'ok' nor a key of 'fails'")
                    reached.add(ends)
                    if not str(step.get("only_if") or "").strip() and more:
                        errors.append(f"{at} steps[{index}]: ends the operation in every case, so the steps after it are never done. Give 'only_if', or take them out")
            for key in fails:
                if steps and key not in reached:
                    warnings.append(f"{at}: no step ends with '{key}'. Say in which step it fails that way ('ends')")
            for index, entry in enumerate(operation.get("limits") or [], 1):
                if not isinstance(entry, dict) or not entry.get("text"):
                    errors.append(f"{at} limits[{index}]: needs 'text', and 'requirement' when a requirement sets it")
                elif entry.get("requirement") and data["requirements"] is not None and entry["requirement"] not in data["requirements"]:
                    errors.append(f"{at} limits[{index}]: {entry['requirement']} is not in the requirements")
            if confirmed and when.get("kind") == "call" and not callers(data, ident, operation["key"]):
                warnings.append(f"{at}: nothing calls it: no 'called_by', no 'callers', and no step of another module. Say who asks for it "
                                "('called_by' for an API, a screen or a business process of this project, 'callers' for a caller no design describes), or take it out")
        for key in outside:
            if operations and key not in asked_outside:
                warnings.append(f"{where}: 'outside' lists '{key}', but no step asks it ('asks')")
        for module in used:
            if operations and module not in called:
                warnings.append(f"{where}: 'uses' lists {module}, but no step calls it")
        if data["apis"] is not None:
            named = {entry for operation in operations_of(item) for entry in operation.get("called_by") or []}
            for api, held in sorted(data["apis"].items()):
                if ident in held["text"] and api not in named:
                    warnings.append(f"{where}: the API design of {api} names this module, but no operation here lists {api} in 'called_by'")
        for number, entry in enumerate(item.get("history") or [], 1):
            if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("change") or not entry.get("by"):
                errors.append(f"{where}: history[{number}] needs 'date' (YYYY-MM-DD), 'change' and 'by'")
    # a module that asks a module that asks it back cannot be built or tested alone
    graph = {ident: [entry.get("module") for entry in item.get("uses") or [] if isinstance(entry, dict) and entry.get("module") in known] for ident, item in known.items()}
    for start in sorted(graph):
        trail, node = [start], start
        while True:
            onward = [nxt for nxt in graph.get(node, []) if nxt == start or nxt not in trail]
            if not onward:
                break
            node = onward[0]
            if node == start:
                if start == min(trail):
                    warnings.append("these modules use each other in a ring: " + " > ".join(trail + [start]) + ". One of them should not need the other")
                break
            trail.append(node)
    return errors, warnings + source_checks(data)


# ---------------------------------------------------------------- pages

def who(data: dict, ident: str, key: str = "") -> str:
    """A caller as people read it: its name with the id, and the operation when it is a module's."""
    module = next((item for item in data["modules"] if item.get("id") == ident), None)
    if module is None:
        return ref(ident)
    operation = next((entry for entry in operations_of(module) if entry.get("key") == key), None)
    return ref(ident) + (f": {operation.get('name')}" if operation else "")


def when_text(operation: dict, labels: dict) -> str:
    when = operation.get("when") if isinstance(operation.get("when"), dict) else {}
    return labels.get("when_" + str(when.get("kind")), "") + (f": {when['text']}" if when.get("text") else "")


def when_more(operation: dict, labels: dict) -> list[tuple[str, str]]:
    when = operation.get("when") if isinstance(operation.get("when"), dict) else {}
    return [(labels["when_" + field], str(when[field])) for field in ("starts", "stops", "if_fails") if when.get(field)]


def basis(item: dict) -> list[str]:
    return [ref(ident) for ident in (item.get("requirements") or []) + (item.get("decisions") or [])]


def users_of(data: dict, ident: str) -> list[str]:
    return [str(other["id"]) for other in data["modules"] if any(isinstance(entry, dict) and entry.get("module") == ident for entry in other.get("uses") or [])]


def graph_svg(data: dict) -> str:
    """Which module asks which, drawn from left (asks) to right (is asked). Modules that ask nobody stand at the right."""
    modules = [item for item in data["modules"] if isinstance(item.get("id"), str)]
    edges = [(str(item["id"]), str(entry["module"])) for item in modules for entry in item.get("uses") or []
             if isinstance(entry, dict) and any(entry.get("module") == other.get("id") for other in modules)]
    if not edges:
        return ""
    depth = {str(item["id"]): 0 for item in modules}
    for _ in modules:                                   # the longest way from a module that nobody asks
        for asking, asked in edges:
            if depth[asked] < depth[asking] + 1 and depth[asking] + 1 <= len(modules):
                depth[asked] = depth[asking] + 1
    columns: dict[int, list[dict]] = {}
    for item in modules:
        columns.setdefault(depth[str(item["id"])], []).append(item)
    box_w, box_h, gap_x, gap_y = 210, 46, 90, 18
    tall = max(len(column) for column in columns.values())
    place = {}
    for level, column in sorted(columns.items()):
        top = (tall - len(column)) * (box_h + gap_y) / 2
        for index, item in enumerate(column):
            place[str(item["id"])] = (20 + level * (box_w + gap_x), 20 + top + index * (box_h + gap_y))
    width = 40 + (max(columns) + 1) * box_w + max(columns) * gap_x
    height = 40 + tall * box_h + (tall - 1) * gap_y
    out = [f'<svg class="graph" viewBox="0 0 {width} {int(height)}" width="{width}" height="{int(height)}" xmlns="http://www.w3.org/2000/svg" role="img">'
           '<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           '<path d="M0 0L10 5L0 10z" fill="#6b7a80"/></marker></defs>']
    for asking, asked in edges:
        (x1, y1), (x2, y2) = place[asking], place[asked]
        if x2 > x1:
            out.append(f'<path d="M{x1 + box_w} {y1 + box_h / 2} C{x1 + box_w + gap_x / 2} {y1 + box_h / 2} {x2 - gap_x / 2} {y2 + box_h / 2} {x2} {y2 + box_h / 2}" '
                       'fill="none" stroke="#6b7a80" stroke-width="1.3" marker-end="url(#tip)"/>')
        else:                                           # a ring: drawn underneath, dashed
            out.append(f'<path d="M{x1 + box_w / 2} {y1 + box_h} Q{(x1 + x2) / 2 + box_w / 2} {max(y1, y2) + box_h + 40} {x2 + box_w / 2} {y2 + box_h}" '
                       'fill="none" stroke="#b3541e" stroke-width="1.3" stroke-dasharray="5 4" marker-end="url(#tip)"/>')
    for item in modules:
        x, y = place[str(item["id"])]
        name = str(item.get("name") or "")
        name = name if len(name) <= 26 else name[:25] + "\u2026"
        out.append(f'<a href="#m-{html.escape(str(item["id"]))}"><rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="6" fill="#fff" stroke="#9fb4b0"/>'
                   f'<text x="{x + 12}" y="{y + 19}" font-size="13" font-weight="600" fill="#1c2b30">{html.escape(name)}</text>'
                   f'<text x="{x + 12}" y="{y + 36}" font-size="11" fill="#6b7a80" font-family="ui-monospace,monospace">{html.escape(str(item["id"]))}</text></a>')
    out.append("</svg>")
    return "".join(out)


def bare(text) -> str:
    return str(text if text is not None else "").replace("`", "")


def step_strings(step: dict) -> list[str]:
    """Everything in a step that is written in the names code uses."""
    found = [str(step.get(field) or "") for field in ("only_if", "expr", "each", "as_one")]
    call = step.get("calls") if isinstance(step.get("calls"), dict) else {}
    found += [str(part.get("from") or "") for part in call.get("passes") or [] if isinstance(part, dict)] + [str(call.get("result") or "")]
    asks = step.get("asks") if isinstance(step.get("asks"), dict) else {}
    found.append(str(asks.get("sends") or ""))
    return found


def names_table(item: dict, operation: dict, labels: dict) -> list[list[str]]:
    """What an operation takes, gives back and names in its steps, and what its expressions mention of the module: its
    variables, fixed values and states. One table, so that no name in the steps has to be looked up elsewhere."""
    rows = []
    own = set()
    for field, kind, text in (("takes", "kind_in", "rule"), ("gives", "kind_out", "what"), ("names", "kind_local", "what")):
        for entry in parts_of(operation, field):
            own.add(str(entry.get("name")))
            note = str(entry.get(text) or entry.get("what") or entry.get("rule") or "")
            if field == "takes" and entry.get("required") is False:
                note = f"({labels['optional']}) {note}"
            rows.append([labels[kind], str(entry.get("label") or ""), f"`{entry.get('name')}`", type_cell(entry), note])
    tokens = set()
    for step in steps_of(operation):
        for text in step_strings(step):
            tokens.update(TOKEN.findall(bare(text)))
    for entry in parts_of(item, "holds"):
        if entry.get("name") in tokens and entry.get("name") not in own:
            rows.append([labels["kind_var"], str(entry.get("label") or ""), f"`{entry['name']}`", type_cell(entry), str(entry.get("what") or "")])
    for entry in parts_of(item, "values"):
        if entry.get("key") in tokens:
            rows.append([labels["kind_const"], str(entry.get("label") or ""), f"`{entry['key']}`", "",
                         f"{entry.get('value')}{' ' + str(entry['unit']) if entry.get('unit') else ''}. {entry.get('what') or ''}"])
    for state in parts_of(item, "states"):
        for entry in parts_of(state, "values"):
            if entry.get("key") in tokens:
                rows.append([labels["kind_state"], str(entry.get("label") or ""), f"`{entry['key']}`", "", str(entry.get("what") or "")])
    return rows


def fail_label(operation: dict, key, labels: dict) -> str:
    if key == "ok":
        return labels["ends_ok"]
    named = next((entry for entry in parts_of(operation, "fails") if entry.get("key") == key), {})
    return f"{labels['error']}: {named.get('label') or key}"


def call_text(data: dict, item: dict, step: dict) -> str:
    """A call as code would write it: MOD-ORD-002.may_cancel(status = order.status, now = now)."""
    module, asked = target(step.get("calls"))
    if not asked:
        return ""
    passes = ", ".join(f"{part.get('name')} = {bare(part.get('from'))}" for part in step["calls"].get("passes") or [] if isinstance(part, dict))
    return f"{module + '.' if module and module != item.get('id') else ''}{asked}({passes})"


def units(text: str) -> int:
    return sum(2 if ord(char) > 0x2e7f else 1 for char in text)


FLOW_BOX, FLOW_ASK = 27, 21    # what fits on one line of a box and of a diamond of the flowchart, in half-width characters


def wrapped(text: str, room: int, most: int = 3) -> list[str]:
    lines = [""]
    for word in str(text).split():
        while units(word) > room:                     # a word longer than a line (a language written without spaces): broken where the line is full
            cut, used = 0, units(lines[-1]) + (1 if lines[-1] else 0)
            while cut < len(word) and used + units(word[cut]) <= room:
                used += units(word[cut])
                cut += 1
            if cut:
                lines[-1] = (lines[-1] + " " + word[:cut]).strip()
                word = word[cut:]
            lines.append("")
        if not lines[-1] or units(lines[-1]) + units(word) + 1 <= room:
            lines[-1] = (lines[-1] + " " + word).strip()
        else:
            lines.append(word)
    lines = [line for line in lines if line] or [""]
    if len(lines) > most:
        lines = lines[:most]
        lines[-1] = lines[-1].rstrip(".,") + "…"
    return lines


def flow_svg(data: dict, item: dict, operation: dict, labels: dict) -> str:
    """The steps of an operation as a flowchart read from the top down: a rounded box where it starts and ends, a
    rectangle for what is done, a diamond for a question with its yes and no, and an exit to the side where it ends early."""
    box, tall, diamond, gap, column = 210, 42, 68, 26, 276
    shapes: list[str] = []
    far = [0.0]

    def reach(x: float) -> None:
        """Everything drawn says how far to the right it goes, so that the picture is as wide as what is in it."""
        far[0] = max(far[0], x)

    def text(cx: float, cy: float, said: str, cls: str, room: int, most: int = 3) -> None:
        lines = wrapped(said, room, most)
        top = cy - (len(lines) - 1) * 8 + 4
        shapes.extend(f'<text x="{cx:g}" y="{top + index * 16:g}" class="{cls}">{html.escape(line)}</text>' for index, line in enumerate(lines))
        reach(cx + max(units(line) for line in lines) * 3.4)

    def arrow(x1: float, y1: float, x2: float, y2: float) -> None:
        shapes.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" class="fl"/>')
        reach(max(x1, x2))

    def path(points: list) -> None:
        shapes.append('<polyline points="' + " ".join(f"{x:g},{y:g}" for x, y in points) + '" class="fl2"/>')
        reach(max(x for x, _ in points))

    def terminal(left: float, cy: float, ends) -> None:
        said = fail_label(operation, ends, labels)
        width = max(110, units(said) * 6.4 + 26)
        shapes.append(f'<rect x="{left:g}" y="{cy - 15:g}" width="{width:g}" height="30" rx="15" class="{"fo" if ends == "ok" else "fe"}"/>')
        text(left + width / 2, cy, said, "ftt", 60)
        reach(left + width)

    def badge(left: float, top: float, number: str) -> None:
        """The number the step has in the list of steps below, at the corner of its shape: the chart says it in a few words, the list in full."""
        wide = 12 + 6.2 * len(number)
        shapes.append(f'<rect x="{left:g}" y="{top:g}" width="{wide:g}" height="16" rx="8" class="fno"/>'
                      f'<text x="{left + wide / 2:g}" y="{top + 11.5:g}" class="fnt">{html.escape(number)}</text>')

    def short(step: dict) -> str:
        return bare(step.get("flow") or str(step.get("does") or "").split(". ")[0].rstrip("."))

    def side_exits(step: dict) -> list:
        call = step.get("calls") if isinstance(step.get("calls"), dict) else {}
        asks = step.get("asks") if isinstance(step.get("asks"), dict) else {}
        found = [part.get("ends") for part in (call.get("on_fail") or []) + (asks.get("on") or []) if isinstance(part, dict) and part.get("ends") is not None]
        return list(dict.fromkeys(found))

    def process(step: dict, cx: float, y: float, said: str = "", number: str = "") -> float:
        shapes.append(f'<rect x="{cx - box / 2:g}" y="{y:g}" width="{box}" height="{tall}" rx="3" class="act"/>')
        reach(cx + box / 2)
        if number:
            badge(cx - box / 2 - 6, y - 8, number)
        text(cx, y + tall / 2, said or short(step), "ft", FLOW_BOX, 2)
        exits = side_exits(step)
        for index, ends in enumerate(exits):
            cy = y + tall / 2 + (index - (len(exits) - 1) / 2) * 34
            arrow(cx + box / 2, y + tall / 2, cx + box / 2 + 38, cy)
            terminal(cx + box / 2 + 38, cy, ends)
        return y + tall + max(0, (len(exits) - 1) * 17)

    def question(step: dict, cx: float, y: float, number: str = "") -> float:
        cy = y + diamond / 2
        if number:
            badge(cx - box / 2 - 6, y - 2, number)
        shapes.append(f'<polygon points="{cx:g},{y:g} {cx + box / 2:g},{cy:g} {cx:g},{y + diamond:g} {cx - box / 2:g},{cy:g}" class="chk"/>')
        text(cx, cy, short(step), "ft", FLOW_ASK, 2)
        shapes.append(f'<text x="{cx + box / 2 + 6:g}" y="{cy - 6:g}" class="yn">{html.escape(labels["yes"])}</text>'
                      f'<text x="{cx + 8:g}" y="{y + diamond + 16:g}" class="yn">{html.escape(labels["no"])}</text>')
        reach(cx + box / 2 + 6 + units(labels["yes"]) * 6.4)
        return cy

    def sequence(steps: list, cx: float, y: float, prefix: str = "") -> tuple[float, bool]:
        """Draws the steps downward from y. Gives the y below the last one, and whether the flow goes on from there."""
        reach(cx + box / 2)
        steps = [step for step in steps if isinstance(step, dict)]
        open_end = True
        for index, step in enumerate(steps):
            inner = [entry for entry in step.get("steps") or [] if isinstance(entry, dict)]
            ends = step.get("ends")
            number = f"{prefix}{index + 1}"
            if step.get("only_if") and ends is not None and not inner and not step.get("expr") and not step.get("calls") and not step.get("asks"):
                cy = question(step, cx, y, number)
                arrow(cx + box / 2, cy, cx + box / 2 + 38, cy)
                terminal(cx + box / 2 + 38, cy, ends)
                y += diamond
            elif step.get("only_if"):
                cy = question(step, cx, y, number)
                right = cx + column + (150 if any(entry.get("only_if") for entry in steps[index + 1:index + 2]) else 0)
                path([(cx + box / 2, cy), (right, cy)])
                arrow(right, cy, right, y + diamond + gap)
                if inner:
                    below, goes_on = sequence(inner, right, y + diamond + gap, number + ".")
                else:
                    below, goes_on = process(step, right, y + diamond + gap, bare(step.get("does_flow") or step.get("does") or "").split(". ")[0].rstrip(".")), True
                if ends is not None:
                    arrow(right, below, right, below + gap)
                    terminal(right - 55, below + gap + 15, ends)
                    below, goes_on = below + gap + 30, False
                merge = max(below, y + diamond) + gap
                if goes_on:
                    path([(right, below), (right, merge), (cx + 8, merge)])
                    arrow(cx + 30, merge, cx + 1, merge)
                path([(cx, y + diamond), (cx, merge)])
                y = merge
            elif inner:
                top, before = y, far[0]
                said = f'{number}  {labels["for_each"] if step.get("each") else labels["as_one"]}: {short(step)}'
                shapes.append(f'<text x="{cx - box / 2 - 2:g}" y="{y + 12:g}" class="yn">{html.escape(said)}</text>')
                far[0] = cx - box / 2 - 2 + units(said) * 6
                y, open_end = sequence(inner, cx, y + 24, number + ".")
                # The frame goes round everything drawn inside it, the branches to the right too.
                wide = far[0] + 10 - (cx - box / 2 - 10)
                shapes.append(f'<rect x="{cx - box / 2 - 10:g}" y="{top - 6:g}" width="{wide:g}" height="{y - top + 16:g}" rx="6" class="frame"/>')
                far[0] = max(before, far[0] + 10)
                y += 10
            else:
                y = process(step, cx, y, "", number)
                if ends is not None:
                    arrow(cx, y, cx, y + gap)
                    terminal(cx - 55, y + gap + 15, ends)
                    return y + gap + 30, False
            if index < len(steps) - 1:
                arrow(cx, y, cx, y + gap)
                y += gap
        return y, open_end

    cx = box / 2 + 14
    shapes.append(f'<rect x="{cx - 45:g}" y="6" width="90" height="28" rx="14" class="st"/>')
    text(cx, 20, labels["flow_start"], "ftw", 20)
    arrow(cx, 34, cx, 34 + gap)
    y, goes_on = sequence(operation.get("steps") or [], cx, 34 + gap)
    if goes_on:
        arrow(cx, y, cx, y + gap)
        terminal(cx - 55, y + gap + 15, "ok")
        y += gap + 30
    return (f'<svg class="flow" viewBox="0 0 {far[0] + 12:g} {y + 10:g}" width="{far[0] + 12:g}" height="{y + 10:g}" role="img">'
            '<defs><marker id="fa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#5d6b78"/></marker></defs>'
            + "".join(shapes) + "</svg>")


def in_lines(text: str, condition: bool = False) -> str:
    """An expression with a line break where a reader would make one: after each statement (a semicolon), and, in a
    condition too long for one line, before each 'and' or 'or' that joins its parts. Breaks are made outside brackets and outside quoted text only."""
    text = str(text)
    marks = (" and ", " or ", " && ", " || ") if condition and units(text) > 64 else ()
    out, depth, index, start, quote = [], 0, 0, 0, ""
    while index < len(text):
        char = text[index]
        if (quote or char == '"') and text.count('"') % 2 == 0:     # nothing is broken inside a quoted text
            quote = "" if char == quote else quote or char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif char == "\n" or (char == ";" and not depth and not condition):
            out.append(text[start:index].strip())
            start = index + 1
        elif not depth and char == " " and index > start:
            mark = next((mark for mark in marks if text.startswith(mark, index)), "")
            if mark:
                out.append(text[start:index].strip())
                start = index + 1
                index += len(mark) - 1
                continue
        index += 1
    out.append(text[start:].strip())
    out = [part for part in out if part]
    return "\n".join([out[0]] + [("  " if condition else "") + part for part in out[1:]]) if out else ""


def step_lines(data: dict, item: dict, operation: dict, step: dict, labels: dict) -> list[tuple[str, str]]:
    """What stands under the sentence of a step, as (tag, text): the condition and the expression in the names code uses,
    the call it makes and what is done with what comes back."""
    lines = [(labels[label], in_lines(bare(step[field]), field == "only_if"))
             for field, label in (("each", "for_each"), ("as_one", "as_one"), ("only_if", "only_if")) if step.get(field)]
    if step.get("expr"):
        lines.append(("", in_lines(bare(step["expr"]))))
    call = step.get("calls") if isinstance(step.get("calls"), dict) else {}
    if call:
        lines.append((labels["calls"], call_text(data, item, step) + f"  [{who(data, target(call)[0] or str(item['id']), target(call)[1])}]"))
        if call.get("result"):
            lines.append((labels["result_use"], bare(call["result"])))
        for part in call.get("on_fail") or []:
            if isinstance(part, dict):
                lines.append((f"{labels['on_fail']} {part.get('key')}", bare(part.get("then")) + (f" → {fail_label(operation, part['ends'], labels)}" if part.get("ends") is not None else "")))
    asks = step.get("asks") if isinstance(step.get("asks"), dict) else {}
    if asks.get("outside"):
        named = next((entry for entry in parts_of(item, "outside") if entry.get("key") == asks["outside"]), {})
        lines.append((labels["asks"], f"{asks['outside']}  [{named.get('name') or ''}]"))
        if asks.get("sends"):
            lines.append((labels["sends"], bare(asks["sends"])))
        for part in asks.get("on") or []:
            if isinstance(part, dict):
                lines.append((f"{labels['outcome']} {part.get('outcome')}", bare(part.get("then")) + (f" → {fail_label(operation, part['ends'], labels)}" if part.get("ends") is not None else "")))
    return lines


def steps_html(data: dict, item: dict, operation: dict, labels: dict) -> str:
    def end_pill(ends) -> str:
        return "" if ends is None else f' <span class="pill {"status-confirmed" if ends == "ok" else "status-reviewing"}">{html.escape(fail_label(operation, ends, labels))}</span>'

    def listed(steps, prefix: str = "") -> str:
        out = []
        for number, step in enumerate([entry for entry in steps or [] if isinstance(entry, dict)], 1):
            under = "".join(f'<div class="x">{f"<span class=tag>{html.escape(tag)}</span>" if tag else ""}'
                            f'<span class="xs">{html.escape(said)}</span></div>'
                            for tag, said in step_lines(data, item, operation, step, labels))
            more = f'<div class="sub">{inline(step["why"])}</div>' if step.get("why") else ""
            basis_of = (f'<div class="sub">{html.escape(labels["basis"])}: {", ".join(html.escape(ref(entry)) for entry in step["requirements"])}</div>' if step.get("requirements") else "")
            inner = listed(step.get("steps"), f"{prefix}{number}.") if step.get("steps") else ""
            out.append(f'<li><span class="no">{prefix}{number}</span><div class="b"><div class="w">{inline(step.get("does") or "")}{end_pill(step.get("ends"))}</div>'
                       f'{under}{more}{basis_of}</div>{inner}</li>')
        return f'<ol class="sl{" sub" if prefix else ""}">{"".join(out)}</ol>'

    return listed(operation.get("steps"))


def steps_md(data: dict, item: dict, operation: dict, labels: dict) -> list[str]:
    lines = []
    for number, step, depth, _more in walk(operation.get("steps")):
        pad = "    " * depth
        ends = step.get("ends")
        lines.append(f"{pad}- **{number}** " + " ".join(str(step.get("does") or "").split()) + (f" **[{fail_label(operation, ends, labels)}]**" if ends is not None else ""))
        for tag, said in step_lines(data, item, operation, step, labels):
            lines.append(f"{pad}    - {tag + ': ' if tag else ''}" + "<br>".join(f"`{part.strip()}`" for part in said.split("\n")))
        if step.get("why"):
            lines.append(f"{pad}    - {step['why']}")
        if step.get("requirements"):
            lines.append(f"{pad}    - {labels['basis']}: {', '.join(ref(entry) for entry in step['requirements'])}")
    return lines


def document(data: dict, item: dict, labels: dict) -> list[tuple]:
    """One module as a design document, in the order a builder reads it: what it is and who it deals with, what it can
    do, what it keeps, each operation in full, what the operations refer to, and what holds for all of them. Blocks:
    ('h', level, number, title, anchor), ('p', text), ('table', headers, rows), ('list', items), ('code', text),
    ('flow', operation), ('steps', operation), ('open', anchor), ('close',)."""
    ident = str(item["id"])
    yes_no = lambda entry: labels["yes"] if entry.get("required", True) else labels["no"]     # noqa: E731
    out: list[tuple] = []
    operations = operations_of(item)
    # 1 overview
    out += [("h", 2, "1", labels["overview_of"], ""), ("p", str(item.get("responsibility") or ""))]
    relations = []
    asked: dict = {}
    for operation in operations:
        for caller, at in callers(data, ident, str(operation["key"])):
            asked.setdefault(who(data, caller, ""), []).append(str(operation.get("name")))
    relations += [[labels["rel_caller"], name, ", ".join(dict.fromkeys(what))] for name, what in asked.items()]
    relations += [[labels["rel_calls"], ref(entry["module"]), str(entry.get("for") or "")] for entry in parts_of(item, "uses")]
    relations += [[labels["rel_outside"], f"{entry.get('name')} (`{entry.get('key')}`)", str(entry.get("what") or "")] for entry in parts_of(item, "outside")]
    relations += [[labels["rel_data"], str(entry.get("name") or ""), str(entry.get("for") or "")] for entry in parts_of(item, "stores")]
    if relations:
        out.append(("table", [labels["relation"], labels["target"], labels["content"]], relations, "rel"))
    # 2 operations
    out.append(("h", 2, "2", labels["operation_list"], ""))
    kind_of = lambda operation: labels.get("when_" + str((operation.get("when") or {}).get("kind")), "") if isinstance(operation.get("when"), dict) else ""     # noqa: E731
    out.append(("table", ["#", labels["operation"], labels["physical"], labels["when"], labels["does"]],
                [[f"4.{number}", f"[{operation.get('name')}](#m-{ident}-{operation['key']})", f"`{operation['key']}`", kind_of(operation),
                  str(operation.get("summary") or str(operation.get("purpose") or "").split(". ")[0])]
                 for number, operation in enumerate(operations, 1)], "oplist"))
    # 3 variables
    out.append(("h", 2, "3", labels["holds"], ""))
    if parts_of(item, "holds"):
        out.append(("table", [labels["logical"], labels["physical"], labels["type"], labels["meaning"]],
                    [[str(entry.get("label") or ""), f"`{entry.get('name')}`", type_cell(entry), str(entry.get("what") or "")] for entry in parts_of(item, "holds")]))
    else:
        out.append(("p", labels["holds_nothing"]))
    # 4 each operation
    out.append(("h", 2, "4", labels["operation_detail"], ""))
    for number, operation in enumerate(operations, 1):
        key = str(operation["key"])
        out += [("open", f"m-{ident}-{key}"), ("h", 3, f"4.{number}", f"{operation.get('name')} `{key}`", ""), ("p", str(operation.get("purpose") or ""))]
        facts = [[labels["when"], when_text(operation, labels)]] + [[label, said] for label, said in when_more(operation, labels)]
        asked_by = "; ".join(who(data, caller, at) for caller, at in callers(data, ident, key))
        if asked_by:
            facts.append([labels["rel_caller"], asked_by])
        if operation.get("requirements"):
            facts.append([labels["basis"], ", ".join(ref(entry) for entry in operation["requirements"])])
        out.append(("facts", facts))
        named = names_table(item, operation, labels)
        if named:
            out += [("h", 4, "", labels["names_title"], ""), ("table", [labels["kind"], labels["logical"], labels["physical"], labels["type"], labels["meaning"]], named)]
        if steps_of(operation):
            out += [("h", 4, "", labels["flow_title"], ""), ("flow", operation), ("h", 4, "", labels["steps"], ""), ("steps", operation)]
        if parts_of(operation, "fails"):
            out += [("h", 4, "", labels["fails"], ""), ("table", [labels["error"], labels["physical"], labels["condition"], labels["then"]],
                                                     [[str(entry.get("label") or ""), f"`{entry.get('key')}`", str(entry.get("when") or ""), str(entry.get("then") or "")] for entry in parts_of(operation, "fails")])]
        for field in ("keeps", "notes"):
            if isinstance(operation.get(field), list) and operation[field]:
                out += [("h", 4, "", labels[field], ""), ("list", [str(entry) for entry in operation[field]])]
        if parts_of(operation, "limits"):
            out += [("h", 4, "", labels["limits"], ""), ("list", [str(entry["text"]) + (f" ({ref(entry['requirement'])})" if entry.get("requirement") else "") for entry in parts_of(operation, "limits")])]
        out.append(("close",))
    # 5 reference
    reference: list[tuple] = []
    count = 0

    def part(title: str) -> None:
        nonlocal count
        count += 1
        reference.append(("h", 3, f"5.{count}", title, ""))

    if parts_of(item, "data"):
        part(labels["data"])
        for entry in parts_of(item, "data"):
            reference += [("h", 4, "", f"{entry.get('label') or ''} `{entry.get('name')}`", ""), ("p", str(entry.get("what") or ""))]
            if entry.get("source"):
                reference.append(("p", f"{labels['data_source']}: {entry['source']}"))
            if parts_of(entry, "fields"):
                reference.append(("table", [labels["logical"], labels["physical"], labels["type"], labels["required"], labels["rule"]],
                                  [[str(field.get("label") or ""), f"`{field.get('name')}`", type_cell(field), yes_no(field), str(field.get("rule") or field.get("what") or "")]
                                   for field in parts_of(entry, "fields")]))
            if isinstance(entry.get("rules"), list) and entry["rules"]:
                reference.append(("list", [str(text) for text in entry["rules"]]))
    names = {str(operation.get("key")): f"4.{number} {operation.get('name')}" for number, operation in enumerate(operations, 1)}
    if parts_of(item, "states"):
        part(labels["states"])
        for entry in parts_of(item, "states"):
            reference += [("h", 4, "", str(entry.get("name") or ""), ""), ("p", str(entry.get("what") or "") + (f" {labels['start_state']}: `{entry['start']}`" if entry.get("start") else ""))]
            reference.append(("table", [labels["logical"], labels["physical"], labels["meaning"]],
                              [[str(value.get("label") or ""), f"`{value.get('key')}`", str(value.get("what") or "")] for value in parts_of(entry, "values")]))
            said = {str(value.get("key")): str(value.get("label") or value.get("key")) for value in parts_of(entry, "values")}
            if parts_of(entry, "moves"):
                reference.append(("table", [labels["from"], labels["to"], labels["condition"], labels["operation"]],
                                  [[said.get(str(move.get("from")), ""), said.get(str(move.get("to")), ""), str(move.get("when") or ""), names.get(str(move.get("by")), "")] for move in parts_of(entry, "moves")]))
    if parts_of(item, "values"):
        part(labels["values"])
        reference.append(("table", [labels["logical"], labels["physical"], labels["value"], labels["meaning"]],
                          [[str(entry.get("label") or ""), f"`{entry.get('key')}`", f"{entry.get('value')}{' ' + str(entry['unit']) if entry.get('unit') else ''}",
                            str(entry.get("what") or "") + (f" ({ref(entry['requirement'])})" if entry.get("requirement") else "")] for entry in parts_of(item, "values")]))
    if parts_of(item, "calculations"):
        part(labels["calculations"])
        for entry in parts_of(item, "calculations"):
            reference += [("h", 4, "", f"{entry.get('name')} `{entry.get('key')}`", ""), ("code", str(entry.get("formula") or ""))]
            if parts_of(entry, "terms"):
                reference.append(("table", [labels["logical"], labels["physical"], labels["meaning"]],
                                  [[str(term.get("label") or ""), f"`{term.get('name')}`", str(term.get("what") or "")] for term in parts_of(entry, "terms")]))
            if entry.get("rounding"):
                reference.append(("p", f"{labels['rounding']}: {entry['rounding']}"))
            if parts_of(entry, "examples"):
                reference.append(("table", [labels["given"], labels["result"]], [[str(example.get("given")), str(example.get("result"))] for example in parts_of(entry, "examples")]))
    if parts_of(item, "outside"):
        part(labels["outside"])
        for entry in parts_of(item, "outside"):
            reference += [("h", 4, "", f"{entry.get('name')} `{entry.get('key')}`", ""), ("p", str(entry.get("what") or ""))]
            for field in ("sends", "receives"):
                if parts_of(entry, field):
                    reference += [("p", labels[field]), ("table", [labels["logical"], labels["physical"], labels["type"], labels["meaning"]],
                                                           [[str(value.get("label") or ""), f"`{value.get('name')}`", type_cell(value), str(value.get("what") or "")] for value in parts_of(entry, field)])]
            if parts_of(entry, "outcomes"):
                reference.append(("table", [labels["outcome"], labels["physical"], labels["condition"]],
                                  [[str(value.get("label") or ""), f"`{value.get('key')}`", str(value.get("when") or "")] for value in parts_of(entry, "outcomes")]))
            if isinstance(entry.get("limits"), list) and entry["limits"]:
                reference.append(("list", [str(text) for text in entry["limits"]]))
    if reference:
        out += [("h", 2, "5", labels["reference"], "")] + reference
    # 6 what holds for every operation
    common: list[tuple] = []
    if isinstance(item.get("keeps"), list) and item["keeps"]:
        common += [("h", 3, "6.1", labels["module_rules"], ""), ("list", [str(text) for text in item["keeps"]])]
    if item.get("unexpected"):
        common.append(("h", 3, f"6.{2 if common else 1}", labels["unexpected"], ""))
        common.append(("list", [str(text) for text in item["unexpected"]]) if isinstance(item["unexpected"], list) else ("p", str(item["unexpected"])))
    if common:
        out += [("h", 2, "6" if reference else "5", labels["common"], "")] + [
            (block[0], block[1], block[2].replace("6.", "6." if reference else "5.", 1), *block[3:]) if block[0] == "h" else block for block in common]
    return out


def card(data: dict, item: dict, labels: dict) -> str:
    ident = str(item["id"])
    status = item.get("status", "draft")
    component = (data["components"] or {}).get(str(item.get("component")), item.get("component"))
    waits = ", ".join(ref(entry["id"]) for entry in waiting(data, item))
    confirmed = f'{inline(item.get("confirmed_by"))}, {html.escape(str(item.get("confirmed_on")))}' if status == "confirmed" else ""
    tests = tested_by(data, ident)
    head = ('<dl class="meta">'
            + (f'<dt>{html.escape(labels["component"])}</dt><dd class="wide">{inline(component)}</dd>' if component else "")
            + f'<dt>{html.escape(labels["status"])}</dt><dd class="wide">{html.escape(labels["status_" + status])}{" (" + confirmed + ")" if confirmed else ""}</dd>'
            + f'<dt>{html.escape(labels["basis"])}</dt><dd class="wide">{"<br>".join(html.escape(text) for text in basis(item)) or html.escape(labels["none"])}</dd>'
            + (f'<dt>{html.escape(labels["waiting"])}</dt><dd class="wide">{html.escape(waits)}</dd>' if waits else "")
            + (f'<dt>{html.escape(labels["unit_tests"])}</dt><dd class="wide">'
               + ("<br>".join(inline(text) for text in tests) or f'<span style="color:var(--muted)">{html.escape(labels["unit_tests_none"])}</span>') + "</dd>"
               if tests is not None else "")
            + (f'<dt>{html.escape(labels["files"])}</dt><dd class="wide">{"<br>".join(f"<code>{html.escape(str(path))}</code>" for path in item["files"])}</dd>' if item.get("files") else "")
            + "</dl>")
    if item.get("history"):
        head += (f'<h5>{html.escape(labels["history"])}</h5>' + table([labels["date"], labels["change"], labels["by"]],
                 [f'<tr><td class="center nowrap">{html.escape(str(entry["date"]))}</td><td>{changed(entry["change"])}</td><td class="center">{inline(entry["by"])}</td></tr>'
                  for entry in item["history"]]))

    def cell(said: str) -> str:
        linked = re.match(r"^\[(.+)\]\((#[^)]+)\)$", said)
        if linked:
            return f'<a class="ref" href="{html.escape(linked.group(2))}">{inline(linked.group(1))}</a>'
        first, _, under = said.partition(UNDER)     # the code set of a type
        return inline(first) + (f'<span class="sub">{inline(under)}</span>' if under else "")

    body = []
    for block in document(data, item, labels):
        kind = block[0]
        if kind == "h":
            _, level, number, title, _anchor = block
            body.append(f'<h{level + 1} class="sec{level}">{f"<span class=num>{html.escape(number)}</span>" if number else ""}{inline(title)}</h{level + 1}>')
        elif kind == "p" and block[1]:
            body.append(f"<p>{inline(block[1])}</p>")
        elif kind == "table":
            body.append(table(block[1], ["<tr>" + "".join(f"<td>{cell(said)}</td>" for said in row) + "</tr>" for row in block[2]], block[3] if len(block) > 3 else ""))
        elif kind == "facts":
            body.append('<dl class="meta">' + "".join(f'<dt>{html.escape(label)}</dt><dd class="wide">{inline(said)}</dd>' for label, said in block[1]) + "</dl>")
        elif kind == "list":
            body.append("<ul>" + "".join(f"<li>{inline(said)}</li>" for said in block[1]) + "</ul>")
        elif kind == "code":
            body.append(f'<pre class="formula">{html.escape(block[1])}</pre>')
        elif kind == "flow":
            body.append('<div class="flow-wrap">' + flow_svg(data, item, block[1], labels) + '</div>')
        elif kind == "steps":
            body.append(steps_html(data, item, block[1], labels))
        elif kind == "open":
            body.append(f'<section class="op" id="{html.escape(block[1])}">')
        elif kind == "close":
            body.append("</section>")
    return (f'<section class="card" id="m-{html.escape(ident)}"><h3>{inline(item["name"])}<span class="cc">{html.escape(ident)}</span>'
            f'<span class="right">{state_pill(labels, status)}</span></h3>{head}{"".join(body)}</section>')


def by_requirement(data: dict) -> dict[str, list[tuple[dict, dict | None]]]:
    """Every requirement this design cites, with the modules and operations that carry it."""
    found: dict[str, list[tuple[dict, dict | None]]] = {}
    for item in data["modules"]:
        for ident in item.get("requirements") or []:
            found.setdefault(str(ident), []).append((item, None))
        for operation in operations_of(item):
            cited = set(operation.get("requirements") or []) | {entry for step in steps_of(operation) for entry in step.get("requirements") or []}
            for ident in sorted(cited):
                found.setdefault(str(ident), []).append((item, operation))
    return dict(sorted(found.items()))


EXTRA_CSS = (".card h4{margin:18px 0 6px; font-size:13px} .card h5{margin:12px 0 4px; font-size:12px; color:var(--muted)} .card dl.meta{margin:0 0 12px} "
             ".op{margin:10px 0 16px; padding:12px 14px; border:1px solid var(--line); border-radius:8px} .op h4{display:flex; gap:10px; align-items:center; margin:0 0 8px} "
             ".op h4 .cc{padding:1px 8px; border:1px solid var(--line); border-radius:999px; background:var(--group); font:600 11px/17px ui-monospace,monospace} "
             ".graph{max-width:100%; height:auto; margin:8px 0 18px} .graph a{text-decoration:none} td .sub{display:block; color:var(--muted); font-size:12px; margin-top:4px} "
             ".steps{list-style:none; margin:6px 0; padding:0} .steps .steps{margin:8px 0 0; padding-left:12px; border-left:2px solid var(--line)} "
             ".step{display:flex; gap:10px; padding:8px 0; border-top:1px solid var(--line)} .steps>.step:first-child{border-top:0} "
             ".step .no{flex:0 0 auto; min-width:26px; height:22px; padding:0 6px; border-radius:11px; background:var(--group); font:600 11px/22px ui-monospace,monospace; text-align:center} "
             ".step .body{flex:1; min-width:0} .step .does{line-height:1.6} .step .sub{color:var(--muted); font-size:12px; margin-top:3px} "
             ".gate{margin:0 0 4px; font-size:13px; color:var(--ink)} .tag{display:inline-block; margin-right:6px; padding:0 7px; border:1px solid var(--line); border-radius:4px; "
             "background:var(--group); font-size:11px; line-height:18px; color:var(--muted)} .tag.loop{border-style:dashed} "
             ".join{margin:6px 0 2px; padding:6px 10px; border:1px solid var(--line); border-radius:6px; background:var(--group)} .join-head{font-size:13px; font-weight:600} "
             ".join table{width:auto; margin:4px 0 0; border:0; font-size:12px} .join th{padding:2px 10px 2px 0; border:0; background:none; color:var(--muted); font-weight:400; "
             "text-align:left; white-space:nowrap; vertical-align:top} .join td{padding:2px 10px 2px 0; border:0; vertical-align:top} "
             ".card .sec2{margin:30px 0 10px; padding-bottom:5px; border-bottom:2px solid var(--ink); font-size:16px} .card .sec3{margin:4px 0 6px; font-size:15px} .card .sec4{margin:16px 0 6px; font-size:12px; color:var(--muted)} "
             ".card .num{display:inline-block; min-width:1.9em; color:var(--accent)} .card p{margin:6px 0} "
             ".flow-wrap{overflow-x:auto; margin:6px 0 10px} .flow{display:block; max-width:none} .flow .act{fill:#fff; stroke:#5d6b78; stroke-width:1.2} .flow .chk{fill:#fff; stroke:#0b6b5d; stroke-width:1.5} "
             ".flow .fl{stroke:#5d6b78; stroke-width:1.3; marker-end:url(#fa)} .flow .fl2{stroke:#5d6b78; stroke-width:1.3; fill:none} .flow .ft{font-size:12.5px; text-anchor:middle; fill:#18222d} "
             ".flow .ftt{font-size:12px; text-anchor:middle; fill:#18222d} .flow .ftw{font-size:12px; font-weight:700; text-anchor:middle; fill:#fff} .flow .yn{font-size:11px; fill:#5d6b78} "
             ".flow .fno{fill:#18222d} .flow .fnt{font-size:10px; font-weight:700; text-anchor:middle; fill:#fff} .flow .fe{fill:#fdf1dc; stroke:#e2b76a} .flow .fo{fill:#e3f3ea; stroke:#8cc7a3} .flow .st{fill:#18222d} .flow .frame{fill:none; stroke:#9aa7b1; stroke-dasharray:5 4} "
             ".sl{list-style:none; margin:6px 0; padding:0} .sl>li{display:flex; gap:10px; padding:8px 0; border-top:1px solid var(--line); flex-wrap:wrap} .sl>li:first-child{border-top:0} "
             ".sl .no{flex:0 0 auto; min-width:30px; height:22px; padding:0 6px; border-radius:11px; background:var(--group); font:600 11px/22px ui-monospace,monospace; text-align:center} "
             ".sl .b{flex:1; min-width:0} .sl .x{margin-top:3px; color:#3d4b58; font:12.5px/1.6 ui-monospace,Menlo,Consolas,monospace; overflow-wrap:anywhere} .sl .x{display:flex; gap:6px; align-items:flex-start} .sl .x .tag{font-family:inherit; flex:none} .sl .x .xs{white-space:pre-wrap; min-width:0} "
             ".sl .sub{color:var(--muted); font-size:12px; margin-top:3px} .sl.sub{flex-basis:100%; margin:2px 0 0 40px; padding-left:12px; border-left:2px solid var(--line)} "
             ".detail .card .table-wrap>table{min-width:0} .rel td:first-child, .rel th:first-child{white-space:nowrap; width:1%} "
             "@media (max-width:760px){.oplist td:nth-child(-n+4), .oplist th:nth-child(-n+4){white-space:normal}} "
             ".oplist td:nth-child(-n+4), .oplist th:nth-child(-n+4){white-space:nowrap} .oplist td:first-child{width:1%; color:var(--muted)} .oplist a.ref{font:inherit; font-weight:600} "
             ".lg{font-weight:600} .formula{margin:6px 0; padding:8px 10px; border:1px solid var(--line); border-radius:6px; background:var(--group); font:12px/1.6 ui-monospace,monospace; white-space:pre-wrap}")


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    modules = data["modules"]
    picks, cards = [], []
    placed = data["components"] or {}
    modules = sorted(modules, key=lambda item: (str(placed.get(str(item.get("component")), item.get("component") or "")), str(item.get("id"))))
    last = None
    for item in modules:
        operations = operations_of(item)
        inside = str(placed.get(str(item.get("component")), item.get("component") or ""))
        if inside != last and inside:
            picks.append(f'<li class="group">{html.escape(inside)}</li>')
        last = inside
        own = f'{item["id"]} {item["name"]} {item.get("component") or ""}'.lower()
        parts = "|".join(f'{operation.get("name")} {operation.get("key")}' for operation in operations)
        picks.append(f'<li><a class="pick" href="#m-{html.escape(item["id"])}" data-own="{html.escape(own)}" data-search="{html.escape((own + " " + parts).lower())}" '
                     f'data-parts="{html.escape(parts)}"><b>{inline(item["name"])}</b><span class="pmeta"><span class="mono">{html.escape(item["id"])}</span>'
                     f'<span>{len(operations)} {html.escape(labels["operations"])}</span></span><span class="hitline"></span></a></li>')
        cards.append(card(data, item, labels))
    browse = (f'<div class="browse"><aside class="picker"><div class="tools"><input class="filter" type="search" placeholder="{html.escape(labels["filter"])}"></div>'
              f'<div class="shown"><b>{len(modules)}</b> / {len(modules)}</div><ul class="picks">{"".join(picks)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>'
              f'<div class="detail">{"".join(cards)}</div></div>') if modules else f'<p class="none">{html.escape(labels["no_modules"])}</p>'
    components = data["components"] or {}
    common = (f'<h3>{html.escape(labels["conventions"])}</h3>' + table([labels["name"], labels["meaning"]], [
        f'<tr><td class="name">{inline(entry["name"])}</td><td>{inline(entry["what"])}</td></tr>' for entry in project["conventions"] if isinstance(entry, dict)])) if project.get("conventions") else ""
    overview = common + table([labels["module"], labels["component"], labels["responsibility"], labels["operations"], labels["status"]],
                     [f'<tr><td class="name"><a class="ref" href="#m-{html.escape(item["id"])}">{inline(item["name"])}</a><span class="sub mono">{html.escape(item["id"])}</span></td>'
                      f'<td>{inline(components.get(str(item.get("component")), item.get("component") or ""))}</td><td>{inline(item["responsibility"])}</td>'
                      f'<td class="center">{len(operations_of(item))}</td><td class="center">{state_pill(labels, item.get("status", "draft"))}</td></tr>' for item in modules])
    links = []
    for item in modules:
        for operation in operations_of(item):
            asked = callers(data, str(item["id"]), str(operation["key"]))
            asks = [target(step.get("calls")) for step in steps_of(operation) if target(step.get("calls"))[1]]
            if asked or asks:
                links.append(f'<tr><td>{"<br>".join(html.escape(who(data, caller, at)) for caller, at in asked)}</td>'
                             f'<td class="name"><a class="ref" href="#m-{html.escape(item["id"])}-{html.escape(operation["key"])}">{html.escape(ref(item["id"]))}: {inline(operation.get("name"))}</a>'
                             f'<span class="sub">{inline(when_text(operation, labels))}</span></td>'
                             f'<td>{"<br>".join(html.escape(who(data, module or str(item["id"]), at)) for module, at in asks)}</td></tr>')
    relations = graph_svg(data) + (table([labels["called_by"], labels["operation"], labels["calls"]], links) if links else f'<p class="none">{html.escape(labels["none"])}</p>')
    carried = by_requirement(data)
    trace = table([labels["requirement"], labels["module"]],
                  [f'<tr><td class="name">{html.escape(ref(ident))}</td><td>' + "<br>".join(
                      f'<a class="ref" href="#m-{html.escape(item["id"])}{"-" + html.escape(operation["key"]) if operation else ""}">{html.escape(ref(item["id"]))}'
                      + (f': {inline(operation.get("name"))}' if operation else "") + "</a>" for item, operation in places) + "</td></tr>"
                   for ident, places in carried.items()]) if carried else f'<p class="none">{html.escape(labels["none"])}</p>'
    history = ""
    if project.get("history"):
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}<span class="count">{len(project["history"])}</span></summary>'
                   + table([labels["date"], labels["change"], labels["based_on"], labels["by"]],
                           [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                            f'<td>{inline(" ".join(part for part in (entry["source"].get("label"), entry["source"].get("ref")) if part))}</td>'
                            f'<td class="center">{inline(entry["by"])}</td></tr>' for entry in project["history"]]) + "</details>")
    tabs = (("modules", browse), ("overview", overview), ("relations", relations), ("by_requirement", trace))
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{html.escape(project["title"])}</title>\n<style>{CSS}\n{EXTRA_CSS}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{html.escape(labels["document_kind"])}</p>\n<h1>{html.escape(project["title"])}</h1>\n'
            f'<dl class="meta"><dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>'
            f'<dt>{html.escape(labels["how_to_read"])}</dt><dd class="wide">{html.escape(labels["how_to_read_text"])}</dd></dl>\n{history}\n'
            '<nav class="tabs">' + "".join(f'<button data-tab="{name}">{html.escape(labels[name])}</button>' for name, _ in tabs) + "</nav>\n"
            + "".join(f'<section class="tab" id="tab-{name}"><h2 class="stage-title no-js-only">{html.escape(labels[name])}</h2>{body}</section>\n' for name, body in tabs)
            + f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def md_module(data: dict, item: dict, labels: dict) -> str:
    ident = str(item["id"])
    components = data["components"] or {}
    lines = [f"# {item['name']} ({ident})", "", f"- {labels['status']}: {labels['status_' + item.get('status', 'draft')]}"]
    if item.get("component"):
        lines.append(f"- {labels['component']}: {components.get(str(item['component']), item['component'])}")
    lines.append(f"- {labels['basis']}: {', '.join(basis(item)) or labels['none']}")
    waits = ", ".join(ref(entry["id"]) for entry in waiting(data, item))
    if waits:
        lines.append(f"- {labels['waiting']}: {waits}")
    tests = tested_by(data, ident)
    if tests is not None:
        lines.append(f"- {labels['unit_tests']}: {', '.join(tests) or labels['unit_tests_none']}")
    if item.get("files"):
        lines.append(f"- {labels['files']}: " + ", ".join(f"`{path}`" for path in item["files"]))
    if item.get("history"):
        lines += ["", f"## {labels['history']}", "", f"| {labels['date']} | {labels['change']} | {labels['by']} |", "|---|---|---|"]
        lines += [f"| {entry['date']} | {md_cell(entry['change'])} | {md_cell(entry['by'])} |" for entry in item["history"]]
    for block in document(data, item, labels):
        kind = block[0]
        if kind == "h":
            _, level, number, title, _anchor = block
            lines += ["", f"{'#' * level} {number + ' ' if number else ''}{title}"]
        elif kind == "p" and block[1]:
            lines += ["", block[1]]
        elif kind == "table":
            lines += ["", "| " + " | ".join(block[1]) + " |", "|" + "---|" * len(block[1])]
            lines += ["| " + " | ".join(md_cell(re.sub(r"^\[(.+)\]\(#[^)]+\)$", r"\1", said)) for said in row) + " |" for row in block[2]]
        elif kind == "facts":
            lines += [""] + [f"- {label}: {said}" for label, said in block[1]]
        elif kind == "list":
            lines += [""] + [f"- {said}" for said in block[1]]
        elif kind == "code":
            lines += ["", "```", block[1], "```"]
        elif kind == "flow":
            del lines[-2:]                      # the chart is a picture of the steps below it; Markdown keeps the steps
        elif kind == "steps":
            lines += [""] + steps_md(data, item, block[1], labels)
    return "\n".join(with_names(line) if not line.startswith("|---") else line for line in lines) + "\n"


def md_index(data: dict, labels: dict) -> str:
    project = data["project"]
    components = data["components"] or {}
    lines = [f"# {project['title']}", "", str(project.get("summary", ""))]
    if project.get("conventions"):
        lines += ["", f"## {labels['conventions']}", "", f"| {labels['name']} | {labels['meaning']} |", "|---|---|"]
        lines += [f"| {md_cell(entry['name'])} | {md_cell(entry['what'])} |" for entry in project["conventions"] if isinstance(entry, dict)]
    lines += ["", f"## {labels['modules']}", "",
             f"| {labels['module']} | {labels['component']} | {labels['responsibility']} | {labels['operations']} | {labels['status']} |", "|---|---|---|---|---|"]
    for item in data["modules"]:
        lines.append(f"| [{md_cell(item['name'])} ({item['id']})](md/{item['id']}.md) | {md_cell(components.get(str(item.get('component')), item.get('component') or ''))} | "
                     f"{md_cell(item['responsibility'])} | {', '.join(str(operation.get('name')) for operation in operations_of(item))} | {labels['status_' + item.get('status', 'draft')]} |")
    carried = by_requirement(data)
    if carried:
        lines += ["", f"## {labels['by_requirement']}", "", f"| {labels['requirement']} | {labels['module']} |", "|---|---|"]
        for ident, places in carried.items():
            lines.append(f"| {md_cell(ref(ident))} | " + "; ".join(sorted({ref(item['id']) + (f": {operation.get('name')}" if operation else "") for item, operation in places})) + " |")
    if project.get("history"):
        lines += ["", f"## {labels['history']}", "", f"| {labels['date']} | {labels['change']} | {labels['based_on']} | {labels['by']} |", "|---|---|---|---|"]
        lines += [f"| {entry['date']} | {md_cell(entry['summary'])} | {md_cell(' '.join(part for part in (entry['source'].get('label'), entry['source'].get('ref')) if part))} | {md_cell(entry['by'])} |"
                  for entry in project["history"]]
    return "\n".join(lines) + "\n"


def write_outputs(root: Path, data: dict, labels: dict, with_md: bool) -> list[Path]:
    written = [root / "modules.html"]
    written[0].write_text(render(data, labels), encoding="utf-8")
    if not with_md:
        return written
    (root / "modules.md").write_text(md_index(data, labels), encoding="utf-8")
    written.append(root / "modules.md")
    folder = root / "md"
    folder.mkdir(exist_ok=True)
    kept = set()
    for item in data["modules"]:
        path = folder / f"{item['id']}.md"
        path.write_text(md_module(data, item, labels), encoding="utf-8")
        written.append(path)
        kept.add(item["id"])
    for path in folder.glob("MOD-*.md"):      # a module that was removed leaves a file behind
        if path.stem not in kept:
            path.unlink()
    return written


def brief(root: Path, idents: list[str]) -> int:
    """What the design holds, so that a change to one module does not start with reading every file. Without an id:
    every module in a line, with its operations by name and what it uses. With ids: those modules as their files hold them."""
    found = {}
    for path in sorted((root / "source" / "modules").glob("MOD-*.json")) if (root / "source" / "modules").is_dir() else []:
        item = read_json(path)
        if isinstance(item, dict) and item.get("id"):
            found[str(item["id"])] = (path.relative_to(root).as_posix(), item)
    if idents:
        unknown = [ident for ident in idents if ident not in found]
        if unknown:
            print(f"no module with this id: {', '.join(unknown)}. Ids: {', '.join(sorted(found))}", file=sys.stderr)
            return 1
        print(json.dumps([{"file": found[ident][0], **found[ident][1]} for ident in idents], ensure_ascii=False, indent=1))
        return 0
    print(f"{len(found)} modules. A module in full: --brief ID ...")
    for ident, (where, item) in found.items():
        cites = ", ".join(map(str, (item.get("requirements") or []) + (item.get("decisions") or [])))
        print(f"\n{ident}  [{item.get('status', 'draft')}]  {item.get('name')}" + (f"  in {item['component']}" if item.get("component") else "") + (f"  ({cites})" if cites else "") + f"  {where}")
        print(f"  {' '.join(str(item.get('responsibility') or '').split())}")
        for operation in operations_of(item):
            when = operation.get("when") if isinstance(operation.get("when"), dict) else {}
            print(f"  {operation.get('key')}: {operation.get('name')}  [{when.get('kind', '')}]" + (f"  called by {', '.join(map(str, operation['called_by']))}" if operation.get("called_by") else ""))
        uses = [str(entry.get("module")) for entry in item.get("uses") or [] if isinstance(entry, dict)]
        if uses:
            print("  uses: " + ", ".join(uses))
        for field, name in (("data", "name"), ("states", "name"), ("values", "key"), ("calculations", "key"), ("outside", "key")):
            if parts_of(item, field):
                print(f"  {field}: " + ", ".join(str(entry.get(name)) for entry in parts_of(item, field)))
    return 0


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
    if {"--check", "--kit", "--brief", "-h", "--help"} & set(sys.argv[1:]) or os.environ.get("DEVDOCS_NO_INDEX"):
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
    parser.add_argument("root", help="the folder of the module design, normally docs/design/modules")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--brief", nargs="*", metavar="ID", default=None,
                        help="print what the design holds and write nothing: every module in a line with its operations; with ids, those modules in full")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    if args.brief is not None:
        sys.exit(brief(root, args.brief))
    data = load(root)
    NAMES.clear()
    for group in (data["requirements"], data["register"]):
        NAMES.update({str(key): str(value.get("title") or value.get("name") or "") for key, value in (group or {}).items() if isinstance(value, dict)})
    NAMES.update({str(key): value["title"] for key, value in (data["apis"] or {}).items()})
    NAMES.update({str(key): value for group in (data["screens"], data["processes"]) for key, value in (group or {}).items()})
    NAMES.update({str(item["id"]): str(item.get("name") or "") for item in data["modules"] if item.get("id")})
    lang = str(data["project"].get("lang") or "en")
    WIDE[0] = lang in ("ko", "ja")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    for key in LATER_LABELS:
        labels.setdefault(key, (load_labels("en") or {}).get(key, key))
    missing = sorted(set(load_labels("en") or {}) - set(labels))
    if missing:
        fail([f"labels for language '{lang}' lack: {', '.join(missing)}. Give them in a 'labels' object in project.json, using labels/en.json as the list of keys"])
    errors, warnings = validate(data)
    warnings += unread_source(root)
    errors += decisions_out_of_force(args.root, data["project"])
    errors += long_paragraphs(data["root"])
    warnings += other_language(data["root"], lang, ("name",))
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    if args.check:
        print(f"ok: {len(data['modules'])} modules")
        return
    written = write_outputs(root, data, labels, not args.no_md)
    print(f"modules: {len(data['modules'])}, confirmed: {sum(1 for item in data['modules'] if item.get('status') == 'confirmed')}, "
          f"operations: {sum(len(operations_of(item)) for item in data['modules'])}")
    for path in written[:2]:
        print(f"wrote {path}")
    if len(written) > 2:
        print(f"wrote {len(written) - 2} files under {root / 'md'}")


if __name__ == "__main__":
    main()

