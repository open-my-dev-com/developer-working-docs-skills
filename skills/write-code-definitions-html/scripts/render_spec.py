#!/usr/bin/env python3
"""Render the code definitions of a project from their source folder to HTML and Markdown.

A code set is a closed list of values a field can take (an order status, a member type, a reason
for cancelling). This document is the one place such values are written down; the database, screen
and API designs point to a set by its key instead of listing the values again.

Usage:
    python render_spec.py docs/design/codes            write codes.html, codes.md and md/<key>.md
    python render_spec.py docs/design/codes --no-md    write only the HTML
    python render_spec.py docs/design/codes --check    validate the source and write nothing

Source:
    docs/design/codes/source/project.json              title, language, summary, history
    docs/design/codes/source/sets/<key>.json           one code set per file

Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
NATURES = ("state", "classification", "reason", "other")
STATUSES = ("draft", "confirmed")
VALUE_STATES = ("in_use", "retired")
SOURCE_KINDS = ("requirement", "decision", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQ = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
DEC = re.compile(r"^DEC-\d{3,}$")
AREA = re.compile(r"^[A-Z0-9]{2,4}$")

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
    """Another document of the project: the folder `base` as written, under this document, or beside one of the folders above it."""
    here = root.resolve()
    for candidate in (Path(base), here / base, *(up / base for up in list(here.parents)[:4])):
        if (candidate / "source").is_dir():
            return candidate
    return None


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "sets": [], "problems": [], "requirements": None, "register": None, "uses": {}, "areas": None}
    for path in sorted((source / "sets").glob("*.json")) if (source / "sets").is_dir() else []:
        item = read_json(path)
        if not isinstance(item, dict):
            data["problems"].append(f"sets/{path.name}: must hold one code set")
            continue
        item["_file"] = path.stem
        data["sets"].append(item)
    base = find_root(root, str(project.get("requirements_root") or "docs/requirements"))
    if base:
        data["requirements"] = {}
        listed = read_json(base / "source" / "areas.json")
        if isinstance(listed, list):
            data["areas"] = {str(entry.get("code")): str(entry.get("name") or "") for entry in listed if isinstance(entry, dict) and entry.get("code")}
        for path in (base / "source").rglob("REQ-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["requirements"][str(item["id"])] = item
    if data["areas"] is None and isinstance(project.get("areas"), list):      # a project without a requirements specification names its areas here
        data["areas"] = {str(entry.get("code")): str(entry.get("name") or "") for entry in project["areas"] if isinstance(entry, dict) and entry.get("code")}
    base = find_root(root, str(project.get("decisions_root") or "docs/decisions"))
    if base:
        data["register"] = {}
        for path in (base / "source").rglob("DEC-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["register"][str(item["id"])] = item
    collect_uses(data)
    return data


def use(data: dict, key, group: str, text: str, link: Path | None, anchor: str = "") -> None:
    if isinstance(key, str) and key:
        href = (os.path.relpath(link.resolve(), data["root"].resolve()).replace(os.sep, "/") + anchor) if link and link.is_file() else ""
        data["uses"].setdefault(key, []).append({"group": group, "text": text, "href": href})


def collect_uses(data: dict) -> None:
    """Every place in the database, screen, API and module designs that points to a code set with 'code_set'."""
    root, project = data["root"], data["project"]
    data["found"] = {"database": False, "screens": False, "api": False, "modules": False}
    base = find_root(root, str(project.get("database_root") or "docs/design/database"))
    if base:
        data["found"]["database"] = True
        for path in sorted((base / "source").glob("*/*.json")):
            entity = read_json(path)
            for attribute in (entity.get("attributes") or []) if isinstance(entity, dict) else []:
                if isinstance(attribute, dict) and attribute.get("code_set"):
                    use(data, attribute["code_set"], "database", f'{entity.get("name")} ({entity.get("key")}): {attribute.get("name")} ({attribute.get("key")})',
                        base / "database.html", f'#l-{entity.get("key")}')
    base = find_root(root, str(project.get("screens_root") or "docs/design/screens"))
    if base:
        data["found"]["screens"] = True
        for path in sorted((base / "source").glob("*/SCR-*.json")):
            screen = read_json(path)
            for item in (screen.get("items") or []) if isinstance(screen, dict) else []:
                if isinstance(item, dict) and item.get("code_set"):
                    ident = str(screen.get("id"))
                    use(data, item["code_set"], "screens", f'{screen.get("name")} ({ident}): {item.get("label") or item.get("name") or item.get("key")}',
                        base / "screen" / ident / f"{ident}.html")
    base = find_root(root, str(project.get("api_root") or "docs/design/api"))
    if base:
        data["found"]["api"] = True
        for path in sorted((base / "source" / "apis").glob("API-*.json")):
            api = read_json(path)
            if not isinstance(api, dict):
                continue
            ident = str(api.get("id"))
            request = api.get("request") if isinstance(api.get("request"), dict) else {}
            responses = api.get("responses") if isinstance(api.get("responses"), dict) else {}
            groups = [request.get("path"), request.get("query"), (request.get("body") or {}).get("items") if isinstance(request.get("body"), dict) else None,
                      (responses.get("body") or {}).get("items") if isinstance(responses.get("body"), dict) else None]
            for items in groups:
                for item in items if isinstance(items, list) else []:
                    if isinstance(item, dict) and item.get("code_set"):
                        use(data, item["code_set"], "api", f'{api.get("title")} ({ident}): {item.get("name")}', base / "detail" / ident / f"{ident}.html")
    base = find_root(root, str(project.get("modules_root") or "docs/design/modules"))
    if base:
        data["found"]["modules"] = True

        def listed(holder, field: str) -> list[dict]:
            return [entry for entry in holder.get(field) or [] if isinstance(entry, dict)] if isinstance(holder.get(field), list) else []

        def named(entry: dict, key: str = "name", label: str = "label") -> str:
            return f'{entry.get(label)} ({entry.get(key)})' if entry.get(label) else str(entry.get(key))

        for path in sorted((base / "source" / "modules").glob("MOD-*.json")):
            module = read_json(path)
            if not isinstance(module, dict):
                continue
            ident = str(module.get("id"))
            # every place of a module that declares a value with a type, each with what it is inside
            places = [("", entry) for entry in listed(module, "holds")]
            places += [(named(entry), part) for entry in listed(module, "data") for part in listed(entry, "fields")]
            places += [(named(entry, "key", "name"), part) for entry in listed(module, "outside") for field in ("sends", "receives") for part in listed(entry, field)]
            places += [(named(entry, "key", "name"), part) for entry in listed(module, "operations") for field in ("takes", "gives", "names") for part in listed(entry, field)]
            for inside, part in places:
                if part.get("code_set"):
                    use(data, part["code_set"], "modules", f'{module.get("name")} ({ident}): ' + (f"{inside}: " if inside else "") + named(part),
                        base / "modules.html", f"#m-{ident}")


def values_of(item: dict) -> list[dict]:
    return [value for value in item.get("values") or [] if isinstance(value, dict)]


def waiting(data: dict, holder: dict) -> list[dict]:
    register = data["register"] or {}
    return [register[ident] for ident in holder.get("decisions") or [] if ident in register and register[ident].get("status") == "waiting"]


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    project = data["project"]
    for field in ("title", "lang", "summary"):
        if not project.get(field):
            errors.append(f"project.json: '{field}' is required")
    if "code_min_length" in project and (not isinstance(project["code_min_length"], int) or isinstance(project["code_min_length"], bool) or project["code_min_length"] < 1):
        errors.append("project.json: 'code_min_length' is the smallest number of characters a code may have, a whole number from 1 (2 when it is left out)")
    for number, entry in enumerate(project.get("history") or [], 1):
        if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("summary") or not entry.get("by"):
            errors.append(f"project.json: history[{number}] needs 'date' (YYYY-MM-DD), 'summary' and 'by'")
        elif not isinstance(entry.get("source"), dict) or entry["source"].get("kind") not in SOURCE_KINDS or not entry["source"].get("label"):
            errors.append(f"project.json: history[{number}].source needs 'kind' (one of {', '.join(SOURCE_KINDS)}) and 'label': where the change came from")
    if not data["sets"]:
        warnings.append("no code set yet: source/sets/ is empty")
    seen = {}
    for item in data["sets"]:
        where = f"sets/{item['_file']}.json"
        key = item.get("key")
        if not isinstance(key, str) or not KEY.match(key) or key != item["_file"]:
            errors.append(f"{where}: 'key' must be lowercase letters, digits and underscores, and the file is named after it")
            continue
        for field in ("name", "definition"):
            if not item.get(field):
                errors.append(f"{where}: '{field}' is required")
        if item.get("nature") not in NATURES:
            errors.append(f"{where}: 'nature' says what kind of thing the values tell: one of {', '.join(NATURES)}")
        status = item.get("status", "draft")
        confirmed = status == "confirmed"
        areas = item.get("areas")
        if areas is None:
            (errors if confirmed else warnings).append(
                f"{where}: 'areas' says which parts of the business mainly use this set, as area codes of the requirements (more than one is fine): "
                + (", ".join(sorted(data["areas"])) if data["areas"] else 'for example ["ORD"]'))
        elif not isinstance(areas, list) or not areas or not all(isinstance(code, str) and AREA.match(code) for code in areas) or len(set(areas)) != len(areas):
            errors.append(f"{where}: 'areas' is a list of area codes, each once")
        elif data["areas"] is not None:
            unknown = [code for code in areas if code not in data["areas"]]
            if unknown:
                errors.append(f"{where}: areas {', '.join(unknown)} are not areas of the requirements ({', '.join(sorted(data['areas']))})")
        if status not in STATUSES:
            errors.append(f"{where}: 'status' must be one of {', '.join(STATUSES)}")
        if confirmed and not (item.get("confirmed_by") and DATE.match(str(item.get("confirmed_on")))):
            errors.append(f"{where}: a confirmed set needs 'confirmed_by' and 'confirmed_on' (YYYY-MM-DD): the person who confirmed it, as the user reports")
        # where the set comes from
        requirements, decisions = item.get("requirements") or [], item.get("decisions") or []
        origin = item.get("origin")
        for ident in requirements:
            if not REQ.match(str(ident)):
                errors.append(f"{where}: requirements: {ident!r} is not a requirement id")
            elif data["requirements"] is not None and ident not in data["requirements"]:
                errors.append(f"{where}: {ident} is not in the requirements specification")
            elif data["requirements"] is not None and data["requirements"][ident].get("status") in ("retired", "removed"):
                errors.append(f"{where}: {ident} was retired; a set cannot rest on it")
        if origin is not None and not (isinstance(origin, dict) and origin.get("name")):
            errors.append(f"{where}: 'origin' names what defines the values outside this project: {{ 'name': the standard or the system, 'ref': where to read it }}")
        if not requirements and not decisions and not origin:
            (errors if confirmed else warnings).append(
                f"{where}: nothing says where this set comes from. Name the requirements that state it ('requirements'), the decisions that settled it "
                "('decisions'), or the standard or outside system that defines it ('origin')")
        holders = [(where, item)] + [(f"{where} value {value.get('code')!r}", value) for value in values_of(item)]
        for place, holder in holders:
            for ident in holder.get("decisions") or []:
                if not DEC.match(str(ident)):
                    errors.append(f"{place}: decisions: {ident!r} is not an id of the decision register")
                elif data["register"] is not None and ident not in data["register"]:
                    errors.append(f"{place}: {ident} is not in the decision register")
            if holder.get("proposed") is not None:
                errors.append(f"{place}: 'proposed' is not kept here. Register the proposal with the track-decisions skill and list its id under 'decisions'")
            open_items = waiting(data, holder)
            if open_items and confirmed:
                errors.append(f"{place}: waits for {', '.join(entry['id'] for entry in open_items)}; the set cannot be confirmed before that is settled")
        # the values
        values = item.get("values")
        if not isinstance(values, list) or not values or not all(isinstance(value, dict) for value in values):
            errors.append(f"{where}: 'values' lists the values of the set, in the order they are shown")
            continue
        codes, stored = [], []
        shortest = project.get("code_min_length", 2)
        if not isinstance(shortest, int) or isinstance(shortest, bool) or shortest < 1:
            shortest = 2
        for number, value in enumerate(values, 1):
            code = value.get("code")
            place = f"{where} values[{number}]"
            if not isinstance(code, str) or not code.strip():
                errors.append(f"{place}: 'code' is the value as programs exchange it, as text")
                continue
            codes.append(code)
            for field in ("code", "stored"):
                if value.get(field) is not None and len(str(value[field]).strip()) < shortest:
                    errors.append(f"{place}: '{field}' {str(value[field])!r} is shorter than {shortest} characters. A value that short tells a reader nothing and is "
                                  f"easily mixed up with another; write it out (PAID, not P). A project that must keep shorter values of an existing system "
                                  f"sets 'code_min_length' in project.json")
            if not value.get("name"):
                errors.append(f"{place} ({code}): 'name' is the word people see for this value")
            if not value.get("meaning"):
                errors.append(f"{place} ({code}): 'meaning' says when something has this value, in a sentence a builder can test")
            state = value.get("status", "in_use")
            if state not in VALUE_STATES:
                errors.append(f"{place} ({code}): 'status' must be one of {', '.join(VALUE_STATES)}")
            elif state == "retired" and not DATE.match(str(value.get("retired_on"))):
                errors.append(f"{place} ({code}): a retired value needs 'retired_on' (YYYY-MM-DD)")
            if value.get("stored") is not None:
                stored.append(str(value["stored"]))
        for group, label in ((codes, "code"), (stored, "stored value")):
            twice = sorted({entry for entry in group if group.count(entry) > 1})
            if twice:
                errors.append(f"{where}: {label} used twice: {', '.join(twice)}")
        if stored and len(stored) != len(codes):
            errors.append(f"{where}: some values give 'stored' and some do not. When the database keeps another form than the code, every value says which")
        if not any(value.get("status", "in_use") == "in_use" for value in values):
            warnings.append(f"{where}: every value is retired")
        # how a state changes
        steps = item.get("transitions")
        if steps is not None:
            if item.get("nature") != "state":
                errors.append(f"{where}: 'transitions' belongs to a set whose nature is state")
            elif not isinstance(steps, list) or not steps:
                errors.append(f"{where}: 'transitions' lists the changes that are allowed: {{ 'from', 'to', 'when' }}")
            else:
                for number, step in enumerate(steps, 1):
                    if not isinstance(step, dict) or step.get("to") not in codes or step.get("from") not in codes + [None, ""] or not step.get("when"):
                        errors.append(f"{where} transitions[{number}]: 'from' and 'to' are codes of this set ('from' is empty for the value something starts with), "
                                      "and 'when' says what makes the change happen")
        elif item.get("nature") == "state":
            warnings.append(f"{where}: a state without 'transitions' leaves the builder to guess which changes are allowed and what something starts as")
        for number, entry in enumerate(item.get("history") or [], 1):
            if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("change") or not entry.get("by"):
                errors.append(f"{where}: history[{number}] needs 'date' (YYYY-MM-DD), 'change' and 'by'")
        if key in seen:
            errors.append(f"{where}: the key {key} is also in {seen[key]}")
        seen[key] = where
        if any(data["found"].values()) and key not in data["uses"]:
            warnings.append(f"{where}: no database, screen, API or module design points to this set yet ('code_set': '{key}')")
    known = {item.get("key") for item in data["sets"]}
    for key, places in sorted(data["uses"].items()):
        if key not in known:
            errors.append(f"code set '{key}' does not exist, and these point to it: " + "; ".join(place["text"] for place in places))
    return errors, warnings


def areas_text(data: dict, item: dict) -> str:
    """The areas of a set, each as its name with the code behind it."""
    known = data["areas"] or {}
    gap = "" if WIDE[0] else " "
    return ", ".join(f"{known[code]}{gap}({code})" if known.get(code) else code for code in item.get("areas") or [])


def state_pill(labels: dict, state: str) -> str:
    return f'<span class="pill status-{"agreed" if state in ("confirmed", "in_use") else "retired" if state == "retired" else "reviewing"}">{html.escape(labels["status_" + state])}</span>'


def basis_html(data: dict, item: dict, labels: dict) -> str:
    parts = [html.escape(ref(ident)) for ident in (item.get("requirements") or []) + (item.get("decisions") or [])]
    origin = item.get("origin") or {}
    if origin.get("name"):
        parts.append(f'{html.escape(labels["origin"])}: {inline(origin["name"])}' + (f' ({inline(origin["ref"])})' if origin.get("ref") else ""))
    return "<br>".join(parts) or html.escape(labels["none"])


def uses_html(data: dict, key: str, labels: dict) -> str:
    places = data["uses"].get(key) or []
    if not places:
        return f'<p class="none">{html.escape(labels["used_nowhere"])}</p>'
    rows = []
    for group in ("database", "screens", "api", "modules"):
        own = [place for place in places if place["group"] == group]
        if own:
            cells = "<br>".join((f'<a class="ref" href="{html.escape(place["href"])}">{html.escape(place["text"])}</a>' if place["href"] else html.escape(place["text"]))
                                for place in own)
            rows.append(f'<tr><td class="nowrap">{html.escape(labels["in_" + group])}</td><td>{cells}</td></tr>')
    return table([labels["document"], labels["place"]], rows)


def waits_text(data: dict, holder: dict) -> str:
    return ", ".join(ref(entry["id"]) for entry in waiting(data, holder))


def card(data: dict, item: dict, labels: dict) -> str:
    values = values_of(item)
    with_stored = any(value.get("stored") is not None for value in values)
    rows = []
    for number, value in enumerate(values, 1):
        state = value.get("status", "in_use")
        note = inline(value["meaning"])
        if state == "retired":
            note += f'<span class="sub">{html.escape(labels["retired_on"])} {html.escape(str(value.get("retired_on")))}' + (f'. {inline(value["note"])}' if value.get("note") else "") + "</span>"
        elif value.get("note"):
            note += f'<span class="sub">{inline(value["note"])}</span>'
        if waits_text(data, value):
            note += f'<span class="sub">{html.escape(labels["waiting"])}: {html.escape(waits_text(data, value))}</span>'
        part = html.escape(f'{value["code"]} {value["name"]}'.lower())
        rows.append(f'<tr data-part="{part}"><td class="n">{number}</td><td class="nowrap"><code>{html.escape(value["code"])}</code></td>'
                    + (f'<td class="nowrap"><code>{html.escape(str(value.get("stored")))}</code></td>' if with_stored else "")
                    + f'<td class="name">{inline(value["name"])}</td><td>{note}</td><td class="center">{state_pill(labels, state)}</td></tr>')
    headers = ["#", labels["code"]] + ([labels["stored"]] if with_stored else []) + [labels["name"], labels["meaning"], labels["state"]]
    names = {value["code"]: value["name"] for value in values}
    moves = ""
    if item.get("transitions"):
        show = lambda code: f'{inline(names[code])} <code>{html.escape(code)}</code>' if code else html.escape(labels["start"])
        moves = (f'<h4>{html.escape(labels["transitions"])}</h4>'
                 + table([labels["from"], labels["to"], labels["when"]],
                         [f'<tr><td>{show(step.get("from"))}</td><td>{show(step["to"])}</td><td>{inline(step["when"])}</td></tr>' for step in item["transitions"]])
                 + f'<p class="note">{html.escape(labels["transitions_note"])}</p>')
    history = ""
    if item.get("history"):
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}<span class="count">{len(item["history"])}</span></summary>'
                   + table([labels["date"], labels["change"], labels["by"]],
                           [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["change"])}</td><td class="center">{inline(entry["by"])}</td></tr>'
                            for entry in item["history"]]) + "</details>")
    status = item.get("status", "draft")
    confirmed = (f' {inline(item.get("confirmed_by"))}, {html.escape(str(item.get("confirmed_on")))}' if status == "confirmed" else "")
    facts = (f'<dl class="meta"><dt>{html.escape(labels["nature"])}</dt><dd class="wide">{html.escape(labels["nature_" + item["nature"]])}</dd>'
             + (f'<dt>{html.escape(labels["areas"])}</dt><dd class="wide">{html.escape(areas_text(data, item))}</dd>' if item.get("areas") else "") + "</dl>"
             f'<dl class="meta">'
             f'<dt>{html.escape(labels["basis"])}</dt><dd class="wide">{basis_html(data, item, labels)}</dd>'
             + (f'<dt>{html.escape(labels["rule"])}</dt><dd class="wide">{inline(item["rule"])}</dd>' if item.get("rule") else "")
             + (f'<dt>{html.escape(labels["waiting"])}</dt><dd class="wide">{html.escape(waits_text(data, item))}</dd>' if waits_text(data, item) else "")
             + (f'<dt>{html.escape(labels["confirmed"])}</dt><dd class="wide">{confirmed}</dd>' if confirmed else "") + "</dl>")
    return (f'<section class="card" id="s-{item["key"]}"><h3>{inline(item["name"])}<span class="cc">{html.escape(item["key"])}</span>'
            f'<span class="right">{state_pill(labels, status)}</span></h3>'
            f'<p class="def">{inline(item["definition"])}</p>{facts}'
            + table(headers, rows) + moves
            + f'<h4>{html.escape(labels["used_in"])}</h4>' + uses_html(data, item["key"], labels) + history + "</section>")


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    sets = data["sets"]
    picks, cards = [], []
    for item in sets:
        values = values_of(item)
        own = f'{item["key"]} {item["name"]} {areas_text(data, item)}'.lower()
        parts = "|".join(f'{value["name"]} {value["code"]}' for value in values)
        picks.append(f'<li><a class="pick" href="#s-{item["key"]}" data-own="{html.escape(own)}" data-search="{html.escape((own + " " + parts).lower())}" '
                     f'data-parts="{html.escape(parts)}"><b>{inline(item["name"])}</b><span class="pmeta"><span class="mono">{html.escape(item["key"])}</span>'
                     f'<span>{len(values)} {html.escape(labels["values_short"])}</span><span>{html.escape(labels["nature_" + item["nature"]])}</span>'
                     + (f'<span>{html.escape(", ".join(item["areas"]))}</span>' if item.get("areas") else "") + "</span>"
                     '<span class="hitline"></span></a></li>')
        cards.append(card(data, item, labels))
    browse = (f'<div class="browse"><aside class="picker"><div class="tools"><input class="filter" type="search" placeholder="{html.escape(labels["filter"])}"></div>'
              f'<div class="shown"><b>{len(sets)}</b> / {len(sets)}</div><ul class="picks">{"".join(picks)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>'
              f'<div class="detail">{"".join(cards)}</div></div>') if sets else f'<p class="none">{html.escape(labels["no_sets"])}</p>'
    rows = []
    for item in sets:
        places = data["uses"].get(item["key"]) or []
        count = lambda group: str(sum(1 for place in places if place["group"] == group) or "")
        rows.append(f'<tr><td class="name"><a class="ref" href="#s-{item["key"]}">{inline(item["name"])}</a><span class="sub mono">{html.escape(item["key"])}</span></td>'
                    f'<td>{html.escape(areas_text(data, item))}</td>'
                    f'<td>{html.escape(labels["nature_" + item["nature"]])}</td><td class="center">{len(values_of(item))}</td>'
                    f'<td class="center">{count("database")}</td><td class="center">{count("screens")}</td><td class="center">{count("api")}</td><td class="center">{count("modules")}</td>'
                    f'<td class="center">{state_pill(labels, item.get("status", "draft"))}</td></tr>')
    overview = table([labels["set"], labels["areas"], labels["nature"], labels["values"], labels["in_database"], labels["in_screens"], labels["in_api"], labels["in_modules"], labels["status"]], rows)
    history = ""
    if project.get("history"):
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}<span class="count">{len(project["history"])}</span></summary>'
                   + table([labels["date"], labels["change"], labels["based_on"], labels["by"]],
                           [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                            f'<td>{inline(" ".join(part for part in (entry["source"].get("label"), entry["source"].get("ref")) if part))}</td>'
                            f'<td class="center">{inline(entry["by"])}</td></tr>' for entry in project["history"]]) + "</details>")
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{html.escape(project["title"])}</title>\n<style>{CSS}\n'
            f'.card h4{{margin:16px 0 6px; font-size:13px}} .card dl.meta{{margin:0 0 12px}}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{html.escape(labels["document_kind"])}</p>\n<h1>{html.escape(project["title"])}</h1>\n'
            f'<dl class="meta"><dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>'
            f'<dt>{html.escape(labels["how_to_read"])}</dt><dd class="wide">{html.escape(labels["how_to_read_text"])}</dd></dl>\n{history}\n'
            f'<nav class="tabs"><button data-tab="sets">{html.escape(labels["sets"])}</button><button data-tab="overview">{html.escape(labels["overview"])}</button></nav>\n'
            f'<section class="tab" id="tab-sets"><h2 class="stage-title no-js-only">{html.escape(labels["sets"])}</h2>{browse}</section>\n'
            f'<section class="tab" id="tab-overview"><h2 class="stage-title no-js-only">{html.escape(labels["overview"])}</h2>{overview}</section>\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def md_set(data: dict, item: dict, labels: dict) -> str:
    values = values_of(item)
    with_stored = any(value.get("stored") is not None for value in values)
    status = item.get("status", "draft")
    lines = [f"# {item['name']} (`{item['key']}`)", "", item["definition"], "",
             f"- {labels['nature']}: {labels['nature_' + item['nature']]}",
             *([f"- {labels['areas']}: {areas_text(data, item)}"] if item.get("areas") else []),
             f"- {labels['status']}: {labels['status_' + status]}" + (f" ({item.get('confirmed_by')}, {item.get('confirmed_on')})" if status == "confirmed" else "")]
    basis = [ref(ident) for ident in (item.get("requirements") or []) + (item.get("decisions") or [])]
    if (item.get("origin") or {}).get("name"):
        basis.append(f"{labels['origin']}: {item['origin']['name']}" + (f" ({item['origin']['ref']})" if item["origin"].get("ref") else ""))
    lines.append(f"- {labels['basis']}: {', '.join(basis) or labels['none']}")
    if item.get("rule"):
        lines.append(f"- {labels['rule']}: {with_names(item['rule'])}")
    if waits_text(data, item):
        lines.append(f"- {labels['waiting']}: {waits_text(data, item)}")
    head = ["#", labels["code"]] + ([labels["stored"]] if with_stored else []) + [labels["name"], labels["meaning"], labels["state"]]
    lines += ["", f"## {labels['values']}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for number, value in enumerate(values, 1):
        state = value.get("status", "in_use")
        meaning = md_cell(with_names(value["meaning"])) + (f" ({labels['retired_on']} {value.get('retired_on')})" if state == "retired" else "")
        if value.get("note"):
            meaning += "<br>" + md_cell(with_names(value["note"]))
        if waits_text(data, value):
            meaning += f"<br>{labels['waiting']}: {waits_text(data, value)}"
        cells = [str(number), f"`{value['code']}`"] + ([f"`{value.get('stored')}`"] if with_stored else []) + [md_cell(value["name"]), meaning, labels["status_" + state]]
        lines.append("| " + " | ".join(cells) + " |")
    if item.get("transitions"):
        names = {value["code"]: value["name"] for value in values}
        show = lambda code: f"{names[code]} `{code}`" if code else labels["start"]
        lines += ["", f"## {labels['transitions']}", "", f"| {labels['from']} | {labels['to']} | {labels['when']} |", "|---|---|---|"]
        lines += [f"| {show(step.get('from'))} | {show(step['to'])} | {md_cell(with_names(step['when']))} |" for step in item["transitions"]]
        lines += ["", labels["transitions_note"]]
    lines += ["", f"## {labels['used_in']}", ""]
    places = data["uses"].get(item["key"]) or []
    lines += [f"- {labels['in_' + place['group']]}: {place['text']}" for place in places] or [labels["used_nowhere"]]
    if item.get("history"):
        lines += ["", f"## {labels['history']}", "", f"| {labels['date']} | {labels['change']} | {labels['by']} |", "|---|---|---|"]
        lines += [f"| {entry['date']} | {md_cell(with_names(entry['change']))} | {md_cell(entry['by'])} |" for entry in item["history"]]
    return "\n".join(lines) + "\n"


def md_index(data: dict, labels: dict) -> str:
    project = data["project"]
    lines = [f"# {project['title']}", "", f"{labels['document_kind']} · [{labels['html_version']}](codes.html)", "", project.get("summary", ""), "",
             labels["how_to_read_text"], "", f"## {labels['sets']}", "",
             f"| {labels['set']} | {labels['areas']} | {labels['nature']} | {labels['values']} | {labels['status']} |", "|---|---|---|---|---|"]
    for item in data["sets"]:
        codes = ", ".join(f"`{value['code']}` {value['name']}" for value in values_of(item) if value.get("status", "in_use") == "in_use")
        lines.append(f"| [{md_cell(item['name'])}](md/{item['key']}.md) (`{item['key']}`) | {md_cell(areas_text(data, item))} | {labels['nature_' + item['nature']]} | {md_cell(codes)} | {labels['status_' + item.get('status', 'draft')]} |")
    if project.get("history"):
        lines += ["", f"## {labels['history']}", "", f"| {labels['date']} | {labels['change']} | {labels['based_on']} | {labels['by']} |", "|---|---|---|---|"]
        lines += [f"| {entry['date']} | {md_cell(with_names(entry['summary']))} | {md_cell(' '.join(part for part in (entry['source'].get('label'), entry['source'].get('ref')) if part))} | {md_cell(entry['by'])} |"
                  for entry in project["history"]]
    return "\n".join(lines) + "\n"


def write_outputs(root: Path, data: dict, labels: dict, with_md: bool) -> list[Path]:
    written = [root / "codes.html"]
    written[0].write_text(render(data, labels), encoding="utf-8")
    if not with_md:
        return written
    (root / "codes.md").write_text(md_index(data, labels), encoding="utf-8")
    written.append(root / "codes.md")
    folder = root / "md"
    folder.mkdir(exist_ok=True)
    keys = set()
    for item in data["sets"]:
        path = folder / f"{item['key']}.md"
        path.write_text(md_set(data, item, labels), encoding="utf-8")
        written.append(path)
        keys.add(item["key"])
    for path in folder.glob("*.md"):      # a set that was removed leaves a file behind
        if path.stem not in keys and KEY.match(path.stem):
            path.unlink()
    return written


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
    parser.add_argument("root", help="the folder of the code definitions, normally docs/design/codes")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    NAMES.clear()
    for group in (data["requirements"], data["register"]):
        NAMES.update({str(key): str(value.get("title") or value.get("name") or "") for key, value in (group or {}).items() if isinstance(value, dict)})
    lang = str(data["project"].get("lang") or "en")
    WIDE[0] = lang in ("ko", "ja")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    # A label that came after projects wrote their own: such a project keeps rendering, with the English word until it gives its own.
    labels.setdefault("in_modules", (load_labels("en") or {}).get("in_modules", "Module design"))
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
        print(f"ok: {len(data['sets'])} code sets")
        return
    written = write_outputs(root, data, labels, not args.no_md)
    print(f"code sets: {len(data['sets'])}, confirmed: {sum(1 for item in data['sets'] if item.get('status') == 'confirmed')}, "
          f"places that point here: {sum(len(places) for places in data['uses'].values())}")
    for path in written[:2]:
        print(f"wrote {path}")
    if len(written) > 2:
        print(f"wrote {len(written) - 2} files under {root / 'md'}")


if __name__ == "__main__":
    main()
