#!/usr/bin/env python3
"""Render the coding rules of a project from their source folder to HTML and Markdown.

The coding rules say what code in each repository has to satisfy: the stack with its versions, the
commands that must pass (format, lint, types, tests), and the rules no tool checks (names of business
terms, structure, error handling, tests). Names that a design document already fixes are not repeated
here; the document says where they come from.

Usage:
    python render_spec.py docs/rules/coding            write coding.html and coding.md
    python render_spec.py docs/rules/coding --no-md    write only the HTML
    python render_spec.py docs/rules/coding --check    validate the source and write nothing

Source:
    docs/rules/coding/source/project.json              title, language, summary, history
    docs/rules/coding/source/targets/<key>.json        one file per repository (one file `main.json` when there is one)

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
TOPICS = ("naming", "structure", "errors", "logging", "tests", "comments", "dependencies", "security", "other")
EXPECTED = ("naming", "structure", "errors", "tests")
LEVELS = ("must", "should")
STATUSES = ("draft", "confirmed")
SOURCE_KINDS = ("requirement", "decision", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal", "repository")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DEC = re.compile(r"^DEC-\d{3,}$")
RULE_ID = re.compile(r"^CR-\d{3,}$")
KEY = re.compile(r"^[a-z][a-z0-9_-]*$")
DESIGNS = (("glossary", "docs/requirements"), ("database", "docs/design/database"), ("codes", "docs/design/codes"), ("api", "docs/design/api"), ("screens", "docs/design/screens"))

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
    for candidate in (Path(base), here / base, *(up / base for up in list(here.parents)[:5])):
        if (candidate / "source").is_dir():
            return candidate
    return None


def project_folder(root: Path) -> Path:
    """The folder of the project: the one that holds docs/ when the coding rules are at docs/rules/coding."""
    here = root.resolve()
    for up in here.parents:
        if up.name == "docs":
            return up.parent
    return here.parent


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "targets": [], "problems": [], "register": None, "components": None, "repos": None, "glossary": None, "designs": {}}
    for path in sorted((source / "targets").glob("*.json")) if (source / "targets").is_dir() else []:
        item = read_json(path)
        if not isinstance(item, dict):
            data["problems"].append(f"targets/{path.name}: must hold one target")
            continue
        item["_file"] = path.stem
        data["targets"].append(item)
    base = find_root(root, str(project.get("decisions_root") or "docs/decisions"))
    if base:
        data["register"] = {}
        for path in (base / "source").rglob("DEC-*.json"):
            item = read_json(path)
            if isinstance(item, dict) and item.get("id"):
                data["register"][str(item["id"])] = item
    base = find_root(root, str(project.get("architecture_root") or "docs/design/architecture"))
    listed = read_json(base / "source" / "components.json") if base else None
    if isinstance(listed, dict) and isinstance(listed.get("components"), list):
        data["components"] = {str(item.get("key")): item for item in listed["components"] if isinstance(item, dict) and item.get("key")}
    base = find_root(root, str(project.get("working_rules_root") or "docs/rules"))
    rules = read_json(base / "source" / "project.json") if base else None
    if isinstance(rules, dict) and isinstance(rules.get("repositories"), list):
        data["repos"] = {str(item.get("key")): item for item in rules["repositories"] if isinstance(item, dict) and item.get("key")}
    for name, default in DESIGNS:
        found = find_root(root, str(project.get(("requirements" if name == "glossary" else name) + "_root") or default))
        if found and (name != "glossary" or (found / "source" / "glossary.json").is_file()):
            data["designs"][name] = found
    if "glossary" in data["designs"]:
        terms = read_json(data["designs"]["glossary"] / "source" / "glossary.json")
        if isinstance(terms, list):
            data["glossary"] = {str(item.get("term")) for item in terms if isinstance(item, dict)} | {str(alias) for item in terms if isinstance(item, dict) for alias in item.get("aliases") or []}
    return data


def target_folder(data: dict, target: dict) -> Path | None:
    """Where the code of a target is on this computer: the project folder, or the folder of its repository in the working rules."""
    project = project_folder(data["root"])
    if data["repos"] is None:
        return project
    repo = data["repos"].get(str(target.get("key")))
    if repo and repo.get("path"):
        folder = (project / str(repo["path"])).resolve()
        return folder if folder.is_dir() else None
    return None


ASK_ABOUT = ("Ask the user now. For those that stay without an answer, register a proposal with the track-decisions skill, one for t"
             "he rules of one topic (kind 'proposal', raised.doc 'rules', the rules with their ids in its text), and list its id under 'decisions' of each rule it covers, so that they stand in the"
             " decision register and can be answered there")


def in_force(item: dict) -> bool:
    agreed = item.get("agreed")
    return isinstance(agreed, dict) and bool(agreed.get("by")) and bool(DATE.match(str(agreed.get("on"))))


def stack_of(data: dict, target: dict) -> list[dict]:
    """The technology of a target: what the architecture design gives its components, then what the target adds."""
    rows = []
    for key in target.get("components") or []:
        component = (data["components"] or {}).get(str(key))
        technology = component.get("technology") if isinstance(component, dict) else None
        if isinstance(technology, dict) and technology.get("product"):
            rows.append({"name": str(component.get("name") or key), "value": str(technology["product"]), "version": str(technology.get("version") or ""), "from": "architecture"})
    rows += [dict(item, version=str(item.get("version") or "")) for item in target.get("stack") or [] if isinstance(item, dict)]
    return rows


def check_decisions(data: dict, holder: dict, where: str, errors: list) -> None:
    for ident in holder.get("decisions") or []:
        if not DEC.match(str(ident)):
            errors.append(f"{where}: decisions: {ident!r} is not an id of the decision register")
        elif data["register"] is not None and ident not in data["register"]:
            errors.append(f"{where}: {ident} is not in the decision register")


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
    for number, entry in enumerate(project.get("history") or [], 1):
        if not isinstance(entry, dict) or not DATE.match(str(entry.get("date"))) or not entry.get("summary") or not entry.get("by"):
            errors.append(f"project.json: history[{number}] needs 'date' (YYYY-MM-DD), 'summary' and 'by'")
        elif not isinstance(entry.get("source"), dict) or entry["source"].get("kind") not in SOURCE_KINDS or not entry["source"].get("label"):
            errors.append(f"project.json: history[{number}].source needs 'kind' (one of {', '.join(SOURCE_KINDS)}) and 'label': where the change came from")
    if not data["targets"]:
        warnings.append("no target yet: source/targets/ is empty")
    keys = [target.get("key") for target in data["targets"]]
    if data["repos"] is not None:
        for key in data["repos"]:
            if key not in keys:
                warnings.append(f"the working rules list the repository '{key}' and it has no coding rules yet (targets/{key}.json)")
    ids: dict[str, str] = {}
    for target in data["targets"]:
        where = f"targets/{target['_file']}.json"
        key = target.get("key")
        if not KEY.match(str(key)) or key != target["_file"] or not target.get("name"):
            errors.append(f"{where}: needs 'key' (lowercase; the file is named after it) and 'name'")
            continue
        if data["repos"] is not None and key not in data["repos"]:
            errors.append(f"{where}: the working rules list the repositories {', '.join(data['repos'])}; a target is one of them, by its key")
        elif data["repos"] is None and len(data["targets"]) > 1:
            errors.append(f"{where}: several targets need the repositories of the working rules (docs/rules, 'repositories'): a target is the code of one repository")
        for name in target.get("components") or []:
            if data["components"] is not None and str(name) not in data["components"]:
                errors.append(f"{where}: component '{name}' is not in the architecture design ({', '.join(sorted(data['components']))})")
        if not target.get("components") and data["components"] is not None:
            warnings.append(f"{where}: no 'components': which components of the architecture design this code is. Their technology and versions are taken from there")
        stack = stack_of(data, target)
        if not stack:
            (errors if confirmed else warnings).append(f"{where}: nothing says what the code is written in. Name the components, or list the language and tools under 'stack'")
        for number, item in enumerate(target.get("stack") or [], 1):
            if not isinstance(item, dict) or not item.get("name") or not item.get("value"):
                errors.append(f"{where} stack[{number}]: needs 'name' (Language, Build tool, Test framework ...) and 'value', and 'version'")
        for item in stack:
            if not item["version"]:
                (errors if confirmed else warnings).append(
                    f"{where}: no version for {item['name']} ({item['value']}). The version decides which code is valid; read it from the manifest of the "
                    "repository or ask the user" + (", and have it written into the architecture design" if item.get("from") == "architecture" else ""))
        folder = target_folder(data, target)
        if folder is None:
            warnings.append(f"{where}: where this repository is checked out is not known ('path' at the repository in the working rules), so the files it names were not looked for")
        check_keys = []
        for number, check in enumerate(target.get("checks") or [], 1):
            place = f"{where} checks[{number}]"
            if not isinstance(check, dict) or not KEY.match(str(check.get("key"))) or not check.get("name") or not check.get("command"):
                errors.append(f"{place}: needs 'key', 'name' and 'command' (exactly as it is run from the top of the repository)")
                continue
            place = f"{where} check {check['key']}"
            if check["key"] in check_keys:
                errors.append(f"{place}: the key is used twice")
            check_keys.append(check["key"])
            if check.get("level", "must") not in LEVELS:
                errors.append(f"{place}: 'level' is must or should")
            if check.get("agreed") is not None and not in_force(check):
                errors.append(f"{place}: 'agreed' is {{ 'by', 'on': YYYY-MM-DD }}, as the user reports it")
            if not check.get("seen_on") or not DATE.match(str(check.get("seen_on"))):
                (errors if confirmed else warnings).append(f"{place}: no 'seen_on' (YYYY-MM-DD): the day the command was run here and did what its name says. A command nobody ran is a guess")
            for name in check.get("config") or []:
                if folder is not None and not (folder / str(name)).exists():
                    errors.append(f"{place}: names the configuration file {name}, which is not in the repository")
        if not target.get("checks"):
            (errors if confirmed else warnings).append(f"{where}: no 'checks': the commands code has to pass (format, lint, types, tests). If the repository has none yet, say so to the user")
        topics = set()
        for number, rule in enumerate(target.get("rules") or [], 1):
            place = f"{where} rules[{number}]"
            if not isinstance(rule, dict) or not RULE_ID.match(str(rule.get("id"))):
                errors.append(f"{place}: needs 'id' as CR-001; a number is never reused, and it is unique over all targets")
                continue
            place = f"{where} {rule['id']}"
            if rule["id"] in ids:
                errors.append(f"{place}: the id is also in {ids[rule['id']]}")
            ids[rule["id"]] = where
            if rule.get("topic") not in TOPICS:
                errors.append(f"{place}: 'topic' must be one of {', '.join(TOPICS)}")
                continue
            topics.add(rule["topic"])
            check_decisions(data, rule, place, errors)
            if rule.get("level", "must") not in LEVELS:
                errors.append(f"{place}: 'level' is must or should")
            if rule.get("undecided"):
                if rule.get("rule") or rule.get("agreed"):
                    errors.append(f"{place}: has 'undecided' and a rule; it is one or the other")
                if not rule.get("decisions"):
                    (errors if confirmed else warnings).append(f"{place}: is open and no question is registered (track-decisions, raised.doc 'rules')")
                elif confirmed:
                    errors.append(f"{place}: is still open ({', '.join(rule['decisions'])}); the rules cannot be confirmed before that")
                continue
            if not rule.get("rule"):
                errors.append(f"{place}: needs 'rule' (one sentence that can be followed and checked in a review), or 'undecided'")
                continue
            if rule.get("agreed") is not None and not in_force(rule):
                errors.append(f"{place}: 'agreed' is {{ 'by', 'on': YYYY-MM-DD }}, as the user reports it")
            if rule.get("checked_by") and rule["checked_by"] not in check_keys:
                errors.append(f"{place}: 'checked_by' names the check '{rule['checked_by']}', which this target does not have")
        proposed = [item for item in (target.get("rules") or []) + (target.get("checks") or [])
                    if isinstance(item, dict) and (item.get("rule") or item.get("command")) and not in_force(item)]
        named = lambda item: str(item.get("id") or f"check {item.get('key')}")
        for item in proposed:
            if item.get("command"):
                check_decisions(data, item, f"{where} {named(item)}", errors)
        unasked = [named(item) for item in proposed if not item.get("decisions")]
        answered = [f"{named(item)} ({ident}: {data['register'][ident].get('status')})" for item in proposed for ident in item.get("decisions") or []
                    if data["register"] and ident in data["register"] and data["register"][ident].get("status") not in (None, "waiting")]
        asked = [named(item) for item in proposed if item.get("decisions")]
        if unasked:
            (errors if confirmed else warnings).append(
                f"{where}: proposals nobody agreed to and nobody is asked about, so they bind nobody and are not given to agents: {', '.join(unasked)}. " + ASK_ABOUT)
        if answered:
            (errors if confirmed else warnings).append(
                f"{where}: the decision register holds the answer and it is not carried here: {', '.join(answered)}. A rule that was approved gets "
                "'agreed': { 'by', 'on' } from the answer; one that was not is taken out, or written as it was decided")
        elif asked and confirmed:
            errors.append(f"{where}: still proposals, waiting in the decision register: {', '.join(asked)}; the rules cannot be confirmed before that")
        for topic in EXPECTED:
            if topic not in topics:
                (errors if confirmed else warnings).append(f"{where}: nothing about '{topic}': a rule, or an entry with 'undecided' that says what is open")
        seen = set()
        for number, term in enumerate(target.get("terms") or [], 1):
            place = f"{where} terms[{number}]"
            if not isinstance(term, dict) or not term.get("term") or not term.get("name"):
                errors.append(f"{place}: needs 'term' (the word of the business) and 'name' (how it is written in code)")
                continue
            if data["glossary"] is not None and term["term"] not in data["glossary"]:
                errors.append(f"{place}: '{term['term']}' is not a term or alias of the glossary of the requirements; add it there first, so that the word has one definition")
            if term["name"] in seen:
                errors.append(f"{place}: the name '{term['name']}' is given to two terms")
            seen.add(term["name"])
    return errors, warnings


def design_rows(data: dict, labels: dict) -> list[tuple[str, str]]:
    """Which names code takes from which document, for the documents this project has."""
    return [(labels["takes_" + name], labels["doc_" + name] + f" (`{folder.relative_to(project_folder(data['root'])).as_posix() if folder.is_relative_to(project_folder(data['root'])) else folder.as_posix()}/`)")
            for name, folder in data["designs"].items()]


def rule_state(rule: dict) -> str:
    return "undecided" if rule.get("undecided") else "agreed" if in_force(rule) else "proposed"


def render_target(data: dict, target: dict, labels: dict) -> str:
    esc = html.escape
    pill = lambda state: f'<span class="pill status-{"agreed" if state == "agreed" else "reviewing"}">{esc(labels["state_" + state])}</span>'
    level = lambda item: labels["level_" + item.get("level", "must")]
    stack = stack_of(data, target)
    parts = [f'<section class="card"><h3>{esc(labels["stack"])}</h3>'
             + (table([labels["part"], labels["technology"], labels["version"]],
                      [f'<tr><td class="name">{inline(item["name"])}</td><td>{inline(item["value"])}'
                       + (f'<span class="sub">{esc(labels["from_architecture"])}</span>' if item.get("from") == "architecture" else "")
                       + f'</td><td class="nowrap">{esc(item["version"]) or "<b>?</b>"}</td></tr>' for item in stack]) if stack else f'<p class="none">{esc(labels["none"])}</p>')
             + "</section>"]
    checks = [check for check in target.get("checks") or [] if isinstance(check, dict)]
    parts.append(f'<section class="card"><h3>{esc(labels["checks"])}</h3><p class="def">{esc(labels["checks_text"])}</p>'
                 + (table([labels["check"], labels["command"], labels["when"], labels["level"], labels["state"]],
                          [f'<tr><td class="name">{inline(check["name"])}' + (f'<span class="sub mono">{esc(", ".join(map(str, check["config"])))}</span>' if check.get("config") else "")
                           + f'</td><td><code>{esc(str(check["command"]))}</code></td><td>{inline(check.get("when") or "")}</td><td class="center">{esc(level(check))}</td>'
                           f'<td class="center">{pill("agreed" if in_force(check) else "proposed")}</td></tr>' for check in checks]) if checks else f'<p class="none">{esc(labels["no_checks"])}</p>')
                 + "</section>")
    for topic in TOPICS:
        rules = [rule for rule in target.get("rules") or [] if isinstance(rule, dict) and rule.get("topic") == topic]
        if not rules:
            continue
        rows = []
        for rule in rules:
            state = rule_state(rule)
            text = inline(rule.get("undecided") or rule.get("rule") or "")
            if rule.get("why"):
                text += f'<span class="sub">{inline(rule["why"])}</span>'
            for kind in ("good", "bad"):
                if rule.get(kind):
                    text += f'<span class="sub">{esc(labels[kind])}: <code>{esc(str(rule[kind]))}</code></span>'
            if rule.get("checked_by"):
                text += f'<span class="sub">{esc(labels["checked_by"])}: {esc(str(rule["checked_by"]))}</span>'
            agreed = rule.get("agreed") or {}
            note = f'{agreed.get("by")}, {agreed.get("on")}' if state == "agreed" else ", ".join(ref(ident) for ident in rule.get("decisions") or [])
            rows.append(f'<tr><td class="nowrap mono">{esc(rule["id"])}</td><td>{text}</td><td class="center">{"" if state == "undecided" else esc(level(rule))}</td>'
                        f'<td class="center">{pill(state)}' + (f'<span class="sub">{esc(note)}</span>' if note else "") + "</td></tr>")
        parts.append(f'<section class="card"><h3>{esc(labels["topic_" + topic])}</h3>' + table([labels["id"], labels["rule"], labels["level"], labels["state"]], rows) + "</section>")
    names = design_rows(data, labels)
    terms = [term for term in target.get("terms") or [] if isinstance(term, dict)]
    block = f'<section class="card"><h3>{esc(labels["names"])}</h3><p class="def">{esc(labels["names_text"])}</p>'
    if names:
        block += table([labels["what"], labels["taken_from"]], [f"<tr><td>{esc(what)}</td><td>{inline(where)}</td></tr>" for what, where in names])
    if terms:
        block += f'<h4>{esc(labels["terms"])}</h4>' + table([labels["term"], labels["name_in_code"], labels["note"]],
                                                            [f'<tr><td class="name">{inline(term["term"])}</td><td><code>{esc(str(term["name"]))}</code></td><td>{inline(term.get("note") or "")}</td></tr>' for term in terms])
    parts.append(block + "</section>")
    return "".join(parts)


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    esc = html.escape
    status = project.get("status", "draft")
    state = labels["status_" + status] + (f' ({project.get("confirmed_by")}, {project.get("confirmed_on")})' if status == "confirmed" else "")
    history = ""
    if project.get("history"):
        history = (f'<details class="fold"><summary>{esc(labels["history"])}<span class="count">{len(project["history"])}</span></summary>'
                   + table([labels["date"], labels["change"], labels["based_on"], labels["by"]],
                           [f'<tr><td class="center nowrap">{esc(entry["date"])}</td><td>{changed(entry["summary"])}</td>'
                            f'<td>{inline(" ".join(part for part in (entry["source"].get("label"), entry["source"].get("ref")) if part))}</td>'
                            f'<td class="center">{inline(entry["by"])}</td></tr>' for entry in project["history"]]) + "</details>")
    tabs = "".join(f'<button data-tab="{esc(target["key"])}">{esc(str(target["name"]))}</button>' for target in data["targets"])
    sections = "".join(f'<section class="tab" id="tab-{esc(target["key"])}"><h2 class="stage-title no-js-only">{esc(str(target["name"]))}</h2>{render_target(data, target, labels)}</section>\n'
                       for target in data["targets"]) or f'<p class="none">{esc(labels["none"])}</p>'
    return (f'<!doctype html>\n<html lang="{esc(str(project.get("lang") or "en"))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{esc(project["title"])}</title>\n<style>{CSS}\n'
            f'.card h4{{margin:16px 0 6px; font-size:13px}}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{esc(labels["document_kind"])}</p>\n<h1>{esc(project["title"])}</h1>\n'
            f'<dl class="meta"><dt>{esc(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>'
            f'<dt>{esc(labels["status"])}</dt><dd class="wide">{esc(state)}</dd>'
            f'<dt>{esc(labels["how_to_read"])}</dt><dd class="wide">{esc(labels["how_to_read_text"])}</dd></dl>\n{history}\n'
            f'<nav class="tabs">{tabs}</nav>\n{sections}'
            f'<p class="note" style="margin-top:28px">{esc(labels["generated"])}</p>\n</main>\n<script>{JS}</script>\n</body>\n</html>\n')


def md_target(data: dict, target: dict, labels: dict) -> list[str]:
    level = lambda item: labels["level_" + item.get("level", "must")]
    lines = [f"## {target['name']} (`{target['key']}`)", "", f"### {labels['stack']}", "", f"| {labels['part']} | {labels['technology']} | {labels['version']} |", "|---|---|---|"]
    lines += [f"| {md_cell(item['name'])} | {md_cell(item['value'])}" + (f" ({labels['from_architecture']})" if item.get("from") == "architecture" else "") + f" | {item['version'] or '?'} |"
              for item in stack_of(data, target)]
    lines += ["", f"### {labels['checks']}", "", labels["checks_text"], "", f"| {labels['check']} | {labels['command']} | {labels['when']} | {labels['level']} | {labels['state']} |", "|---|---|---|---|---|"]
    lines += [f"| {md_cell(check['name'])} | `{check['command']}` | {md_cell(check.get('when') or '')} | {level(check)} | {labels['state_agreed' if in_force(check) else 'state_proposed']} |"
              for check in target.get("checks") or [] if isinstance(check, dict)]
    for topic in TOPICS:
        rules = [rule for rule in target.get("rules") or [] if isinstance(rule, dict) and rule.get("topic") == topic]
        if not rules:
            continue
        lines += ["", f"### {labels['topic_' + topic]}", "", f"| {labels['id']} | {labels['rule']} | {labels['level']} | {labels['state']} |", "|---|---|---|---|"]
        for rule in rules:
            state = rule_state(rule)
            text = md_cell(with_names(rule.get("undecided") or rule.get("rule") or ""))
            if rule.get("why"):
                text += "<br>" + md_cell(with_names(rule["why"]))
            for kind in ("good", "bad"):
                if rule.get(kind):
                    text += f"<br>{labels[kind]}: `{rule[kind]}`"
            agreed = rule.get("agreed") or {}
            note = f" ({agreed.get('by')}, {agreed.get('on')})" if state == "agreed" else (f" ({', '.join(ref(ident) for ident in rule['decisions'])})" if rule.get("decisions") else "")
            lines.append(f"| {rule['id']} | {text} | {'' if state == 'undecided' else level(rule)} | {labels['state_' + state]}{note} |")
    lines += ["", f"### {labels['names']}", "", labels["names_text"], ""]
    lines += [f"- {what}: {where}" for what, where in design_rows(data, labels)]
    terms = [term for term in target.get("terms") or [] if isinstance(term, dict)]
    if terms:
        lines += ["", f"| {labels['term']} | {labels['name_in_code']} | {labels['note']} |", "|---|---|---|"]
        lines += [f"| {md_cell(term['term'])} | `{term['name']}` | {md_cell(term.get('note') or '')} |" for term in terms]
    return lines + [""]


def render_md(data: dict, labels: dict) -> str:
    project = data["project"]
    status = project.get("status", "draft")
    lines = [f"# {project['title']}", "", f"{labels['document_kind']} · [{labels['html_version']}](coding.html)", "", project.get("summary", ""), "",
             f"- {labels['status']}: {labels['status_' + status]}" + (f" ({project.get('confirmed_by')}, {project.get('confirmed_on')})" if status == "confirmed" else ""),
             "", labels["how_to_read_text"], ""]
    for target in data["targets"]:
        lines += md_target(data, target, labels)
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
    parser.add_argument("root", help="the folder of the coding rules, normally docs/rules/coding")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    data, labels, errors, warnings = prepare(root)
    warnings += unread_source(root)
    if not errors:
        import coding as generated      # the other script of this skill: the block it writes must still match the source
        warnings += generated.stale(data, labels, root, NAMES, WIDE[0])
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    if errors:
        fail(errors)
    rules = [rule for target in data["targets"] for rule in target.get("rules") or [] if isinstance(rule, dict)]
    summary = (f"targets: {len(data['targets'])}; checks: {sum(len(target.get('checks') or []) for target in data['targets'])}; rules: {sum(1 for rule in rules if rule_state(rule) == 'agreed')} agreed, "
               f"{sum(1 for rule in rules if rule_state(rule) == 'proposed')} proposed, {sum(1 for rule in rules if rule_state(rule) == 'undecided')} open")
    if args.check:
        print(f"ok: {summary}")
        return
    (root / "coding.html").write_text(render(data, labels), encoding="utf-8")
    print(summary)
    print(f"wrote {root / 'coding.html'}")
    if not args.no_md:
        (root / "coding.md").write_text(render_md(data, labels), encoding="utf-8")
        print(f"wrote {root / 'coding.md'}")


if __name__ == "__main__":
    main()
