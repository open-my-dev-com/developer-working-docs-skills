#!/usr/bin/env python3
"""Render a database design from its source folder to HTML, Markdown and DDL.

    render_spec.py <root> [--no-md] [--check]

<root> is the design folder, normally docs/design/database. Its source/ folder is the only place
that is edited; database.html, database.md, database.sql and md/ are generated from it.
Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import erd  # noqa: E402

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STAGES = ("conceptual", "logical", "physical")
STATUSES = ("not_started", "draft", "confirmed")
KINDS = ("master", "transaction", "association", "history", "reference")
FORMS = ("1NF", "2NF", "3NF", "BCNF", "4NF", "5NF")
SOURCE_KINDS = ("requirement", "meeting", "document", "issue", "email", "chat", "web", "interview", "verbal")
ENTITY_KEY = re.compile(r"^[a-z][a-z0-9_]*$")
AREA_FOLDER = re.compile(r"^(.+)\(([A-Z0-9]{2,4})\)$")
REQ_ID = re.compile(r"^REQ-[A-Z0-9]{2,4}-\d{3,}$")
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
COMMENT_ON = ("postgresql", "oracle")
COMMENT_INLINE = ("mysql", "mariadb")


def comment_style(product: str) -> str:
    """How the product takes comments: 'on' (COMMENT ON), 'inline' (in the column definition) or '' (none known).
    Matched by part of the name, so that "Amazon Aurora PostgreSQL" is PostgreSQL."""
    name = str(product or "").lower()
    return "inline" if any(word in name for word in COMMENT_INLINE) else "on" if any(word in name for word in COMMENT_ON) else ""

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
.asking h4.party{margin:12px 0 4px; font-size:13px}
.asking h4.party .count{margin-left:6px; color:var(--muted); font-weight:400}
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


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json")
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "relationships": read_json(source / "relationships.json") or [],
            "entities": [], "problems": []}
    for path in sorted(source.rglob("*.json")):
        relative = path.relative_to(source)
        if len(relative.parts) != 2:
            if len(relative.parts) > 2:
                data["problems"].append(f"{relative.as_posix()}: entity files sit directly in an area folder")
            continue
        folder = AREA_FOLDER.match(relative.parts[0])
        entity = read_json(path)
        if not folder or not isinstance(entity, dict):
            data["problems"].append(f"{relative.as_posix()}: the folder must be named <name>(<CODE>) and the "
                                    "file must hold one entity")
            continue
        entity["_path"], entity["_folder"], entity["_code"] = relative.as_posix(), relative.parts[0], folder.group(2)
        data["entities"].append(entity)
    attach_codes(data)
    attach_register(data)
    attach_architecture(data)
    return data


def attach_codes(data: dict) -> None:
    """Fill the values of every attribute that points to a code set, from the code definitions."""
    sets = data["codes"] = code_sets(data["root"], data["project"])
    data["inline_codes"], data["draft_sets"] = [], set()
    for entity in data["entities"]:
        for attribute in entity.get("attributes") or []:
            if not isinstance(attribute, dict):
                continue
            where = f"{entity.get('key')}.{attribute.get('key')}"
            key = attribute.get("code_set")
            if key is None:
                if attribute.get("values") or attribute.get("type") == "code":
                    data["inline_codes"].append(where)
                continue
            if attribute.get("values"):
                data["problems"].append(f"{where}: lists 'values' and points to the code set '{key}'. The values are written in the code definitions only: remove 'values'")
            found = code_set_of(sets, key, where, data["problems"])
            if found:
                attribute["_set"] = found
                attribute["values"] = [{"value": value.get("stored", value["code"]), "meaning": value.get("name", ""),
                                        "retired": value.get("status") == "retired"} for value in code_values(found, True)]
                if found.get("status", "draft") != "confirmed":
                    data["draft_sets"].add(str(key))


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


def attach_architecture(data: dict) -> None:
    """Read the database components of the system architecture: product, version, and whether
    their technology still waits for a decision."""
    root = data["root"]
    base = str(data["project"].get("architecture_root") or "docs/design/architecture")
    data["arch_databases"], data["arch_found"] = [], False
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        path = candidate / "source" / "components.json"
        if path.is_file():
            data["arch_found"] = True
            content = read_json(path)
            for item in (content.get("components") or []) if isinstance(content, dict) else []:
                if isinstance(item, dict) and item.get("kind") == "database":
                    technology = item.get("technology") if isinstance(item.get("technology"), dict) else {}
                    waiting = [ident for ident in item.get("decisions") or []
                               if (data["register"].get(ident) or {}).get("status") == "waiting"]
                    data["arch_databases"].append({"key": item.get("key"), "name": item.get("name"),
                                                   "product": technology.get("product"),
                                                   "version": technology.get("version"), "waiting": waiting})
            break


def dbms_of(data: dict) -> dict:
    """The DBMS the physical design is written for. It comes from the architecture when there
    is one; only without an architecture is it taken from project.json."""
    own = data["project"].get("dbms") if isinstance(data["project"].get("dbms"), dict) else {}
    found = data.get("arch_databases") or []
    chosen = None
    if own.get("component"):
        chosen = next((item for item in found if item["key"] == own["component"]), None)
    elif len(found) == 1:
        chosen = found[0]
    if chosen:
        return {"product": chosen.get("product"), "version": chosen.get("version"), "component": chosen["key"],
                "waiting": chosen["waiting"], "checked": own.get("checked") or [],
                "source": {"label": f"docs/design/architecture: {chosen.get('name')}"}}
    return {"product": own.get("product"), "version": own.get("version"), "component": None, "waiting": [],
            "checked": own.get("checked") or [], "source": own.get("source")}


def dbms_open(data: dict, labels: dict) -> str:
    """Said beside the DBMS while the architecture still waits for the decision that names it."""
    waiting = [str(item) for item in dbms_of(data).get("waiting") or []]
    return f" ({labels['proposed']}: {', '.join(waiting)})" if waiting else ""


def dbms_text(data: dict) -> str:
    dbms = dbms_of(data)
    return f'{dbms.get("product") or ""} {dbms.get("version") or ""}'.strip()


def magnitude_of(volume) -> int | None:
    """The order of magnitude of a table's rows: n means 10^n or more and fewer than 10^(n+1)."""
    if not isinstance(volume, dict):
        return None
    rows = volume.get("rows")
    if isinstance(rows, (int, float)) and not isinstance(rows, bool) and rows >= 1:
        return len(str(int(rows))) - 1
    value = volume.get("magnitude")
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 12 else None


def human(number: int, lang: str) -> str:
    if lang.split("-")[0] in ("ko", "ja", "zh"):
        big, small = {"ko": ("억", "만"), "ja": ("億", "万"), "zh": ("亿", "万")}[lang.split("-")[0]]
        if number >= 10 ** 8 and number % 10 ** 8 == 0:
            return f"{number // 10 ** 8:,}{big}"
        if number >= 10 ** 4 and number % 10 ** 4 == 0:
            return f"{number // 10 ** 4:,}{small}"
    return f"{number:,}"


def volume_text(volume, labels: dict, lang: str) -> str:
    size = magnitude_of(volume)
    if size is None:
        return ""
    text = labels["volume_range"].format(low=human(10 ** size, lang), high=human(10 ** (size + 1), lang))
    rows = volume.get("rows")
    if isinstance(rows, (int, float)) and not isinstance(rows, bool):
        text = labels["volume_exact"].format(rows=f"{int(rows):,}", range=text)
    return text


def register_holders(data: dict) -> list[tuple[str, dict]]:
    """Everything that can wait on an item of the decision register: (where, item)."""
    found = []
    for entity in data["entities"]:
        found.append((str(entity.get("key")), entity))
        found += [(f"{entity.get('key')}.{attribute.get('key')}", attribute)
                  for attribute in entity.get("attributes") or [] if isinstance(attribute, dict)]
        physical = entity.get("physical") if isinstance(entity.get("physical"), dict) else {}
        found += [(f"{entity.get('key')}.{column.get('name')}", column)
                  for column in physical.get("columns") or [] if isinstance(column, dict)]
    relations = data["relationships"] if isinstance(data["relationships"], list) else []
    found += [(str(relation.get("key")), relation) for relation in relations if isinstance(relation, dict)]
    return found


def attach_register(data: dict) -> None:
    """Mark what points at a waiting item of the decision register.

    Proposals and questions live in the register (the track-decisions skill); an entity, an
    attribute, a column or a relationship only lists their ids under 'decisions'. A waiting
    proposal makes the item proposed, which keeps it out of the diagrams and the DDL; a
    waiting question leaves it in but blocks the confirmation of its stage.
    """
    root, register = data["root"], {}
    base = str(data["project"].get("decisions_root") or "docs/decisions")
    for candidate in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3])):
        if (candidate / "source").is_dir():
            for path in sorted((candidate / "source").rglob("DEC-*.json"), key=lambda path: path.name):
                item = read_json(path)
                if isinstance(item, dict) and item.get("id"):
                    register[item["id"]] = item
            break
    data["register"] = register
    for where, holder in register_holders(data):
        for field in ("proposed", "basis"):
            if field in holder:
                data["problems"].append(
                    f"{where}: '{field}' is not kept here. Register the proposal with the track-decisions skill and "
                    "list its id under 'decisions'")
                holder.pop(field)
        listed = holder.get("decisions") or []
        for ident in listed:
            entry = register.get(ident)
            if entry is None:
                data["problems"].append(f"{where}: {ident} is not in the decision register")
            elif entry.get("status") in ("rejected", "withdrawn"):
                data["problems"].append(f"{where}: {ident} was {entry['status']}; remove what it stood for, or cite "
                                        "what replaced it")
        waiting = [register[ident] for ident in listed if ident in register and register[ident].get("status") == "waiting"]
        proposals_ = [entry for entry in waiting if entry.get("kind") == "proposal"]
        questions = [entry for entry in waiting if entry.get("kind") == "question"]
        if proposals_:
            holder["proposed"] = True
            holder["basis"] = "; ".join(f'{entry["id"]} {entry.get("title", "")}: {entry.get("summary", "")}'
                                        for entry in proposals_)
        holder["_waits"] = waiting     # the items of the register themselves, so that a page can show them by their id
        if questions:
            holder["_asks"] = "; ".join(
                f'{entry["id"]} {entry.get("question", "")} ({", ".join(map(str, entry.get("waiting_on") or []))})'
                for entry in questions)


def stage(data: dict, name: str) -> str:
    return str((data["project"].get("stages") or {}).get(name, {}).get("status") or "not_started")


def started(data: dict, name: str) -> bool:
    return stage(data, name) != "not_started"


def entity_map(data: dict) -> dict[str, dict]:
    return {entity.get("key"): entity for entity in data["entities"]}


def identifiers(entity: dict) -> list[dict]:
    return [attribute for attribute in entity.get("attributes") or [] if attribute.get("identifier")]


def fk_groups(entity: dict) -> dict[tuple[str, str], list[dict]]:
    """Foreign keys of an entity: attributes that share a target and an fk label form one key."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for attribute in entity.get("attributes") or []:
        reference = attribute.get("references")
        if isinstance(reference, dict) and reference.get("entity"):
            groups.setdefault((reference["entity"], str(reference.get("fk") or attribute.get("fk") or attribute.get("key"))), []).append(attribute)
    return groups


def structural(attribute: dict) -> bool:
    """Identifiers and foreign keys follow from the model itself and need no requirement."""
    return bool(attribute.get("identifier") or attribute.get("references"))


def proposals(data: dict) -> list[tuple[str, str, str, str]]:
    """Everything the designer proposed that no requirement asks for yet: (stage, where, name, reason)."""
    found = []
    for entity in data["entities"]:
        if entity.get("proposed"):
            found.append(("conceptual", entity.get("key", ""), str(entity.get("name")), str(entity.get("basis") or "")))
        for attribute in entity.get("attributes") or []:
            if attribute.get("proposed"):
                found.append(("logical", str(entity.get("name")), str(attribute.get("name")), str(attribute.get("basis") or "")))
        for column in (entity.get("physical") or {}).get("columns") or []:
            if column.get("proposed"):
                found.append(("physical", str(entity.get("name")), f"{(entity.get('physical') or {}).get('table')}.{column.get('name')}",
                              str(column.get("basis") or "")))
    for relation in data["relationships"]:
        if relation.get("proposed"):
            found.append(("conceptual", str(relation.get("key")), str(relation.get("verb")), str(relation.get("basis") or "")))
    for entity in data["entities"]:
        if entity.get("_asks"):
            found.append(("conceptual", entity.get("key", ""), str(entity.get("name")), entity["_asks"]))
        for attribute in entity.get("attributes") or []:
            if attribute.get("_asks"):
                found.append(("logical", f"{entity.get('key')}.{attribute.get('key')}",
                              f"{entity.get('name')} / {attribute.get('name')}", attribute["_asks"]))
        for column in (entity.get("physical") or {}).get("columns") or []:
            if column.get("_asks"):
                found.append(("physical", f"{entity.get('key')}.{column.get('name')}",
                              f"{(entity.get('physical') or {}).get('table')}.{column.get('name')}", column["_asks"]))
    for relation in data["relationships"]:
        if relation.get("_asks"):
            found.append(("conceptual", str(relation.get("key")), str(relation.get("verb")), relation["_asks"]))
    return found


def register_waits(data: dict, level: str | None = None) -> tuple[list, list]:
    """The waiting items of the register that this design rests on, each once and under its own id:
    (questions, proposals), each a list of (item of the register, the names of what waits on it).

    A question and a proposal are different things to the reader: a question needs an answer, a proposal needs to be
    accepted or refused. They are never shown in one list, and never without the id the user answers under."""
    found: dict[str, tuple[dict, list[str]]] = {}

    def note(stage_: str, name: str, holder: dict) -> None:
        if level not in (None, stage_):
            return
        for entry in holder.get("_waits") or []:
            places = found.setdefault(str(entry["id"]), (entry, []))[1]
            if name not in places:
                places.append(name)

    for entity in data["entities"]:
        note("conceptual", str(entity.get("name")), entity)
        for attribute in entity.get("attributes") or []:
            note("logical", f"{entity.get('name')} / {attribute.get('name')}", attribute)
        physical = entity.get("physical") or {}
        for column in physical.get("columns") or []:
            note("physical", f"{physical.get('table')}.{column.get('name')}", column)
    named = {entity.get("key"): str(entity.get("name")) for entity in data["entities"]}
    for relation in data["relationships"]:     # by the two things it joins: a verb alone does not say which relationship
        note("conceptual", f"{named.get(relation.get('a'), relation.get('a'))} / {named.get(relation.get('b'), relation.get('b'))}: "
                           f"{relation.get('verb')}", relation)
    items = [found[key] for key in sorted(found)]
    return ([pair for pair in items if pair[0].get("kind") == "question"],
            [pair for pair in items if pair[0].get("kind") == "proposal"])


def waiting_on(entry: dict) -> list[str]:
    value = entry.get("waiting_on")
    return [str(name) for name in value] if isinstance(value, list) and value else ["?"]


def association_keys(data: dict) -> set[str]:
    return {relation.get("resolved_by") for relation in data["relationships"] if relation.get("resolved_by")}


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = list(data["problems"]), []
    if data.get("inline_codes"):
        firm = data.get("codes") is not None or stage(data, "logical") == "confirmed"
        (errors if firm else warnings).append(
            "these attributes hold a code and do not point to a code set: " + ", ".join(data["inline_codes"]) + ". A closed list of values is "
            "written once, in the code definitions (the write-code-definitions-html skill); give the attribute 'code_set' with the key of the set and no 'values'")
    if data.get("draft_sets") and stage(data, "logical") == "confirmed":
        warnings.append("the logical design is confirmed and rests on code sets that are still drafts: " + ", ".join(sorted(data["draft_sets"])))
    project = data["project"]
    if not project.get("title"):
        errors.append("project.json: 'title' is required")
    stages = project.get("stages") or {}
    for name in STAGES:
        if stage(data, name) not in STATUSES:
            errors.append(f"project.json: stages.{name}.status must be one of {', '.join(STATUSES)}")
        if stage(data, name) == "confirmed" and not (stages.get(name) or {}).get("confirmed_by"):
            errors.append(f"project.json: stages.{name} is confirmed but has no 'confirmed_by'")
    # A stage starts only after the one before it is confirmed. A confirmed stage that a changed requirement sent back
    # to draft says so with 'reopened' (the date); the stages after it are then drafts too, never confirmed.
    for later, earlier in (("logical", "conceptual"), ("physical", "logical")):
        before = STAGES[:STAGES.index(earlier) + 1]      # a reopened stage takes the drafts after it with it
        reopened = stage(data, earlier) == "draft" and any((stages.get(name) or {}).get("reopened") and stage(data, name) == "draft" for name in before)
        if started(data, later) and stage(data, earlier) != "confirmed" and not reopened:
            errors.append(f"the {later} stage has started but the {earlier} stage is not confirmed")
        if reopened and stage(data, later) == "confirmed":
            errors.append(f"the {earlier} stage was reopened, so the {later} stage cannot stay confirmed: set it back to draft")
    dbms = dbms_of(data)
    own = project.get("dbms") if isinstance(project.get("dbms"), dict) else {}
    found = data.get("arch_databases") or []
    if data.get("arch_found") and found:
        if len(found) > 1 and not dbms.get("component"):
            errors.append("project.json: the architecture has several databases ("
                          + ", ".join(str(item["key"]) for item in found)
                          + "); say which one this design is for in dbms.component")
        for name in ("product", "version"):
            if own.get(name) and str(own[name]) != str(dbms.get(name)):
                errors.append(f"project.json: dbms.{name} is '{own[name]}' but the architecture says "
                              f"'{dbms.get(name)}'. The DBMS comes from the architecture; remove it here")
            elif own.get(name):
                warnings.append(f"project.json: dbms.{name} repeats the architecture; remove it, it is read from there")
    if started(data, "physical"):
        if dbms.get("waiting"):
            errors.append("the DBMS still waits for a decision in the architecture (" + ", ".join(dbms["waiting"])
                          + "); the physical stage cannot start before it is settled")
        elif not (dbms.get("product") and dbms.get("version")):
            errors.append("the physical stage needs a DBMS and its version: the database component of "
                          "docs/design/architecture, or, when there is no architecture design, dbms.product, dbms.version "
                          "and dbms.source in project.json")
        elif not data.get("arch_found") and not isinstance(own.get("source"), dict):
            errors.append("project.json: without an architecture design, dbms.source says where the product and "
                          "version were decided")
        checked = dbms.get("checked")
        if not checked:
            errors.append("project.json: dbms.checked is required: what you looked up in the documentation of this "
                          "version before choosing types and syntax, with 'what', 'ref' and 'on'")
        for entry in checked or []:
            if not isinstance(entry, dict) or not entry.get("what") or not entry.get("ref") \
                    or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(entry.get("on", ""))):
                errors.append("project.json: every dbms.checked entry needs 'what', 'ref' and 'on' (YYYY-MM-DD)")
        confirmed_for = (project.get("stages") or {}).get("physical", {}).get("dbms")
        if stage(data, "physical") == "confirmed":
            if not confirmed_for:
                errors.append("project.json: stages.physical.dbms records the product and version the physical "
                              f"stage was confirmed for (now '{dbms_text(data)}')")
            elif str(confirmed_for) != dbms_text(data):
                errors.append(f"the physical stage was confirmed for {confirmed_for} but the DBMS is now "
                              f"{dbms_text(data)}. Set the stage back to draft and review types and syntax")
        run = project.get("ddl_run")
        if run is None:
            warnings.append("the DDL has not been run against a database; run database.sql on an empty database of "
                            "this product and record it in project.json under ddl_run, or leave it and the "
                            "document says so")
        elif not isinstance(run, dict) or run.get("result") not in ("passed", "failed") or not run.get("against") \
                or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(run.get("on", ""))):
            errors.append("project.json: ddl_run needs 'on' (YYYY-MM-DD), 'against' (product and exact version) and "
                          "'result' (passed or failed)")
        elif run["result"] == "failed" and stage(data, "physical") == "confirmed":
            errors.append("project.json: the DDL failed when it was run; the physical stage cannot be confirmed")
    areas = {area.get("code"): area for area in project.get("areas") or [] if isinstance(area, dict)}
    entities = entity_map(data)
    if len(entities) != len(data["entities"]):
        errors.append("two entity files share the same 'key'")
    tables: dict[str, str] = {}
    resolved = association_keys(data)
    conventions = {item.get("key"): item for item in project.get("conventions") or [] if isinstance(item, dict)}
    for name, item in conventions.items():
        if not name or not item.get("requirements"):
            errors.append("project.json: every convention needs 'key' and the 'requirements' that ask for it")
    for entity in data["entities"]:
        where = entity["_path"]
        key = entity.get("key")
        if not isinstance(key, str) or not ENTITY_KEY.match(key):
            errors.append(f"{where}: 'key' must be lowercase letters, digits and underscores")
            continue
        if Path(where).stem != key:
            errors.append(f"{where}: the file name must be the entity key, {key}.json")
        if entity["_code"] not in areas:
            errors.append(f"{where}: area {entity['_code']} is not listed in project.json 'areas'")
        elif entity["_folder"] != f"{areas[entity['_code']].get('folder')}({entity['_code']})":
            errors.append(f"{where}: the folder does not match the area's 'folder' in project.json")
        for name in ("name", "definition"):
            if not entity.get(name):
                errors.append(f"{where}: '{name}' is required")
        if entity.get("kind") and entity["kind"] not in KINDS:
            errors.append(f"{where}: 'kind' must be one of {', '.join(KINDS)}")
        if entity.get("proposed") and not entity.get("basis"):
            errors.append(f"{key}: a proposed entity needs 'basis', the reason for proposing it")
        elif not entity.get("requirements") and not entity.get("proposed") and key not in resolved:
            errors.append(f"{key}: no requirement asks for this entity. Get the requirement first (hold a "
                          "requirements discussion and reflect it), or register a proposal with the "
                          "track-decisions skill and list its id under 'decisions'")
        for ident in entity.get("requirements") or []:
            if not REQ_ID.match(str(ident)):
                errors.append(f"{where}: '{ident}' is not a requirement id")
        attributes = entity.get("attributes") or []
        names = [attribute.get("key") for attribute in attributes]
        if started(data, "logical"):
            if not attributes:
                errors.append(f"{key}: the logical stage needs its attributes")
            elif not identifiers(entity):
                errors.append(f"{key}: no attribute is marked 'identifier'")
            if len(set(names)) != len(names):
                errors.append(f"{key}: two attributes share the same 'key'")
            for attribute in attributes:
                label = f"{key}.{attribute.get('key')}"
                if not isinstance(attribute.get("key"), str) or not ENTITY_KEY.match(attribute["key"]):
                    errors.append(f"{where}: attribute 'key' must be lowercase letters, digits and underscores")
                for name in ("name", "type"):
                    if not attribute.get(name):
                        errors.append(f"{label}: '{name}' is required")
                for ident in attribute.get("requirements") or []:
                    if not REQ_ID.match(str(ident)):
                        errors.append(f"{label}: '{ident}' is not a requirement id")
                if not structural(attribute):
                    if not attribute.get("definition"):
                        errors.append(f"{label}: 'definition' is required: say what the value is")
                    if attribute.get("proposed") and not attribute.get("basis"):
                        errors.append(f"{label}: a proposed attribute needs 'basis', the reason for proposing it")
                    elif not attribute.get("requirements") and not attribute.get("proposed"):
                        errors.append(f"{label}: no requirement asks for this attribute. Get the requirement "
                                      "first, or register a proposal (track-decisions) and list its id under 'decisions' until the user has "
                                      "decided")
                reference = attribute.get("references")
                if reference is not None:
                    target = entities.get(reference.get("entity")) if isinstance(reference, dict) else None
                    if not target:
                        errors.append(f"{label}: 'references.entity' does not name an entity")
                    elif reference.get("attribute") not in [a.get("key") for a in target.get("attributes") or []]:
                        errors.append(f"{label}: 'references.attribute' is not an attribute of {target.get('key')}")
            for group in entity.get("alternate_keys") or []:
                if not isinstance(group, list) or not all(name in names for name in group):
                    errors.append(f"{key}: 'alternate_keys' lists attribute keys of this entity")
            normal = entity.get("normalization") or {}
            if attributes and normal.get("form") not in FORMS:
                errors.append(f"{key}: normalization.form must be one of {', '.join(FORMS)}")
            elif attributes and FORMS.index(normal["form"]) < FORMS.index("3NF") and not normal.get("exception"):
                errors.append(f"{key}: below 3NF; normalize it, or give the reason in normalization.exception")
            for dependency in normal.get("dependencies") or []:
                for name in list(dependency.get("determinant") or []) + list(dependency.get("dependents") or []):
                    if name not in names:
                        errors.append(f"{key}: normalization dependency names '{name}', not an attribute")
        physical = entity.get("physical")
        if started(data, "physical"):
            if not isinstance(physical, dict) or not physical.get("table") or not physical.get("columns"):
                errors.append(f"{key}: the physical stage needs physical.table and physical.columns")
                continue
            if not IDENTIFIER.match(str(physical["table"])):
                errors.append(f"{key}: table name '{physical['table']}' is not a plain identifier")
            if physical["table"] in tables:
                errors.append(f"{key}: table name '{physical['table']}' is also used by {tables[physical['table']]}")
            tables[physical["table"]] = key
            limit = (project.get("naming") or {}).get("max_length")
            for name in [physical["table"]] + [str(index.get("name")) for index in physical.get("indexes") or []]:
                if isinstance(limit, int) and len(name) > limit:
                    errors.append(f"{key}: name '{name}' is longer than naming.max_length ({limit})")
            seen, mapped = set(), set()
            for column in physical["columns"]:
                name = str(column.get("name") or "")
                if not IDENTIFIER.match(name):
                    errors.append(f"{key}: column name '{name}' is not a plain identifier")
                if name in seen:
                    errors.append(f"{key}: column '{name}' appears twice")
                seen.add(name)
                if not column.get("type"):
                    errors.append(f"{key}.{name}: 'type' is required")
                if column.get("attribute"):
                    if column["attribute"] not in names:
                        errors.append(f"{key}.{name}: 'attribute' is not an attribute of this entity")
                    mapped.add(column["attribute"])
                else:
                    if not column.get("comment"):
                        errors.append(f"{key}.{name}: a column with no logical attribute must say in 'comment' "
                                      "what it is for")
                    if column.get("convention") and column["convention"] not in conventions:
                        errors.append(f"{key}.{name}: 'convention' is not a key in project.json 'conventions'")
                    elif column.get("proposed") and not column.get("basis"):
                        errors.append(f"{key}.{name}: a proposed column needs 'basis'")
                    elif not (column.get("convention") or column.get("requirements") or column.get("proposed")):
                        errors.append(f"{key}.{name}: no requirement asks for this column. Name the 'convention' "
                                      "or 'requirements' behind it, or register a proposal "
                                      "(track-decisions) and list its id under 'decisions'")
                if isinstance(limit, int) and len(name) > limit:
                    errors.append(f"{key}.{name}: longer than naming.max_length ({limit})")
            if physical.get("omitted") is not None and not isinstance(physical["omitted"], dict):
                errors.append(f"{key}: physical.omitted is an object: the attribute key and the reason it has no column, such as {{\"age\": \"Derived from birth_date.\"}}")
                continue
            for name in names:
                if name not in mapped and name not in (physical.get("omitted") or {}):
                    errors.append(f"{key}: attribute '{name}' has no column; map it, or explain in physical.omitted")
            volume = physical.get("volume")
            size = magnitude_of(volume)
            waits = [ident for ident in (volume or {}).get("decisions") or []
                     if (data["register"].get(ident) or {}).get("status") == "waiting"] if isinstance(volume, dict) else []
            if size is None and not waits:
                message = (f"{key}: physical.volume is missing: about how many rows the table holds, as 'rows' when "
                           "it is known or 'magnitude' (5 means 100 thousand or more and fewer than a million) "
                           "when only the size is, with 'basis'")
                (errors if stage(data, "physical") == "confirmed" else warnings).append(message)
            elif size is not None and not volume.get("basis"):
                errors.append(f"{key}: physical.volume needs 'basis': who said so, or how it follows from the "
                              "expected use")
            if waits and stage(data, "physical") == "confirmed":
                errors.append(f"{key}: the volume still waits for an answer ({', '.join(waits)})")
            if size is not None and size <= 2 and physical.get("indexes"):
                warnings.append(f"{key}: has indexes but holds fewer than {10 ** (size + 1):,} rows; check that each "
                                "is needed")
            for field, needed, hint in (("options", ("clause", "reason"), "a clause added after the table definition"),
                                        ("statements", ("sql", "reason"), "a statement run after the table"),
                                        ("checks", ("name", "expression"), "a check constraint")):
                entries = physical.get(field) or []
                if not isinstance(entries, list):
                    errors.append(f"{key}: physical.{field} must be a list")
                    continue
                for entry in entries:
                    if not isinstance(entry, dict) or not all(entry.get(name) for name in needed):
                        errors.append(f"{key}: every entry of physical.{field} ({hint}) needs "
                                      + " and ".join(f"'{name}'" for name in needed))
                    elif field == "checks" and not (entry.get("requirements") or entry.get("reason")):
                        errors.append(f"{key}: check {entry['name']} needs the 'requirements' whose rule it enforces, "
                                      "or a 'reason'")
            for index in physical.get("indexes") or []:
                if (index.get("definition") or index.get("kind")) and not index.get("checked"):
                    errors.append(f"{key}: index {index.get('name')} uses product-specific syntax ('definition' or "
                                  "'kind'); say in 'checked' where in the documentation of this version you read it")
                if not index.get("name") or not index.get("columns") or not index.get("reason"):
                    errors.append(f"{key}: every index needs 'name', 'columns' and 'reason'")
                for name in index.get("columns") or []:
                    if name not in seen:
                        errors.append(f"{key}: index {index.get('name')} names '{name}', not a column")
            for item in physical.get("denormalization") or []:
                if not (item.get("what") and item.get("reason") and item.get("cost")):
                    errors.append(f"{key}: every denormalization needs 'what', 'reason' and 'cost'")
    keys = set()
    for relation in data["relationships"]:
        key = relation.get("key")
        label = f"relationships.json {key}"
        if not key or key in keys:
            errors.append(f"{label}: 'key' is required and must be unique")
        keys.add(key)
        for end in ("a", "b"):
            if relation.get(end) not in entities:
                errors.append(f"{label}: '{end}' does not name an entity")
            if relation.get(f"{end}_card") not in erd.CARDS:
                errors.append(f"{label}: '{end}_card' must be one of {', '.join(erd.CARDS)}")
        if not relation.get("verb"):
            errors.append(f"{label}: 'verb' is required, the phrase that reads a -> b")
        if errors and errors[-1].startswith(label):
            continue
        many_to_many = relation["a_card"].endswith("N") and relation["b_card"].endswith("N")
        if relation.get("proposed") and not relation.get("basis"):
            errors.append(f"{label}: a proposed relationship needs 'basis'")
        elif not (relation.get("requirements") or relation.get("proposed")
                  or relation["a"] in resolved or relation["b"] in resolved):
            errors.append(f"{label}: no requirement asks for this relationship. Get the requirement first, or "
                          "register a proposal (track-decisions) and list its id under 'decisions'")
        if relation.get("resolved_by") and relation["resolved_by"] not in entities:
            errors.append(f"{label}: 'resolved_by' does not name an entity")
        if started(data, "logical"):
            if many_to_many and not relation.get("resolved_by"):
                errors.append(f"{label}: a many-to-many relationship must be resolved by an association entity "
                              "at the logical stage ('resolved_by')")
            elif not many_to_many and relation["a"] in entities and relation["b"] in entities:
                child, parent = (relation["b"], relation["a"]) if not relation["a_card"].endswith("N") else (
                    relation["a"], relation["b"])
                if not any(target == parent for target, _ in fk_groups(entities[child])):
                    warnings.append(f"{label}: {child} has no attribute that references {parent}")
    order = {name: index for index, name in enumerate(STAGES)}
    for name in STAGES:
        if stage(data, name) == "confirmed":
            waiting = [where for level, where, _, _ in proposals(data) if order[level] <= order[name]]
            if waiting:
                errors.append(f"the {name} stage is confirmed but these still wait on the decision register: "
                              f"{', '.join(waiting)}. A stage is confirmed when nothing in it waits for a decision")
    for entry in project.get("history") or []:
        if not (entry.get("date") and entry.get("summary") and isinstance(entry.get("source"), dict)):
            errors.append("project.json: every history entry needs 'date', 'summary' and 'source'")
        elif entry["source"].get("kind") not in SOURCE_KINDS:
            errors.append(f"project.json: history source.kind must be one of {', '.join(SOURCE_KINDS)}")
    return errors, warnings


def requirement_titles(data: dict) -> dict[str, dict]:
    """Requirements of the project, when the requirements specification is there to read."""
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


LABELS_NOW: list = [None]      # the labels of the document being written, for the few names that are made outside a render function


def trace(data: dict) -> tuple[dict[str, list[str]], list[str], list[str]]:
    """Requirement id -> things that rest on it; agreed requirements nothing rests on; and
    requirements not agreed yet that nothing rests on."""
    used: dict[str, list[str]] = {}
    names = {entity.get("key"): str(entity.get("name") or entity.get("key")) for entity in data["entities"]}
    word = (LABELS_NOW[0] or {}).get("convention", "convention")
    for entity in data["entities"]:      # by the names the reader knows; a column by its real name in the database
        for ident in entity.get("requirements") or []:
            used.setdefault(ident, []).append(names[entity["key"]])
        for attribute in entity.get("attributes") or []:
            for ident in attribute.get("requirements") or []:
                used.setdefault(ident, []).append(f"{names[entity['key']]}: {attribute.get('name') or attribute['key']}")
        table_name = (entity.get("physical") or {}).get("table") or entity["key"]
        for column in (entity.get("physical") or {}).get("columns") or []:
            for ident in column.get("requirements") or []:
                used.setdefault(ident, []).append(f"{table_name}.{column['name']}")
    for relation in data["relationships"]:
        for ident in relation.get("requirements") or []:
            used.setdefault(ident, []).append(f"{names.get(relation.get('a'), relation.get('a'))} / {relation.get('verb', '')} / {names.get(relation.get('b'), relation.get('b'))}")
    for item in data["project"].get("conventions") or []:
        for ident in item.get("requirements") or []:
            used.setdefault(ident, []).append(f"{word}: {item.get('key')}")
    known = requirement_titles(data)
    excused = {entry.get("id") for entry in data["project"].get("no_data") or []}
    loose = [ident for ident in sorted(known) if ident not in used and ident not in excused]
    uncovered = [ident for ident in loose if known[ident].get("status") == "agreed"]
    pending = [ident for ident in loose if known[ident].get("status") in ("unreviewed", "reviewing", "on_hold")]
    return used, uncovered, pending


def type_text(attribute: dict, labels: dict) -> str:
    base = labels.get(f"type_{attribute.get('type')}", str(attribute.get("type") or ""))
    return f"{base}({attribute['length']})" if attribute.get("length") else base


def key_mark(entity: dict, attribute: dict) -> str:
    marks = []
    if attribute.get("identifier"):
        marks.append("PK")
    if attribute.get("references"):
        marks.append("FK")
    if any(attribute.get("key") in group for group in entity.get("alternate_keys") or []):
        marks.append("AK")
    return "/".join(marks)


def card_phrase(card: str, labels: dict) -> str:
    return labels[{"1": "card_one", "0..1": "card_zero_one", "0..N": "card_zero_many", "1..N": "card_one_many"}[card]]


def diagram(data: dict, level: str, labels: dict, codes: set[str] | None = None) -> tuple[list, list]:
    """Nodes and edges of one diagram. With codes, only those areas plus their neighbours."""
    entities = entity_map(data)
    hidden = association_keys(data) if level == "conceptual" else set()
    hidden |= {key for key, entity in entities.items() if entity.get("proposed")}    # a waiting proposal is not part of the design yet
    inside = {key for key, entity in entities.items() if key not in hidden and (not codes or entity["_code"] in codes)}
    edges = []
    for relation in data["relationships"]:
        if relation["a"] in hidden or relation["b"] in hidden or relation.get("proposed"):
            continue
        if level != "conceptual" and relation.get("resolved_by"):
            continue
        if relation["a"] not in inside and relation["b"] not in inside:
            continue
        identifying = bool(relation.get("identifying"))
        edges.append(erd.Edge(relation["a"], relation["b"], relation["a_card"], relation["b_card"], identifying,
                              relation.get("verb", "") if level == "conceptual" else "", relation["key"]))
    shown = inside | {edge.a for edge in edges} | {edge.b for edge in edges}
    prefix = {"conceptual": "c", "logical": "l", "physical": "p"}[level]
    nodes = []
    for key in sorted(shown):
        entity = entities[key]
        ghost = key not in inside
        rows = []
        physical = entity.get("physical") or {}
        if level == "logical" and not ghost:
            ordered = sorted((a for a in entity.get("attributes") or [] if not a.get("proposed")),
                             key=lambda a: not a.get("identifier"))
            rows = [erd.Row(a["name"], type_text(a, labels), key_mark(entity, a), bool(a.get("identifier")))
                    for a in ordered]
        elif level == "physical" and not ghost:
            by_key = {a["key"]: a for a in entity.get("attributes") or []}
            columns = sorted((c for c in physical.get("columns") or [] if not c.get("proposed")),
                             key=lambda c: not by_key.get(c.get("attribute"), {}).get("identifier"))
            rows = [erd.Row(c["name"], str(c.get("type")), key_mark(entity, by_key.get(c.get("attribute"), {})),
                            bool(by_key.get(c.get("attribute"), {}).get("identifier"))) for c in columns]
        title = physical.get("table", entity["name"]) if level == "physical" else entity["name"]
        subtitle = entity["name"] if level == "physical" and physical.get("table") else ""
        nodes.append(erd.Node(key, title, subtitle, rows, entity["_code"], ghost, f"#{prefix}-{key}"))
    return nodes, edges


def diagrams_html(data: dict, level: str, labels: dict) -> str:
    pins = (data["project"].get("layout") or {}).get("pins") or {}
    nodes, edges = diagram(data, level, labels)
    parts = [f'<div class="diagram-bar"><button class="copy zoom" data-full="{html.escape(labels["zoom_full"])}" '
             f'data-fit="{html.escape(labels["zoom_fit"])}">{html.escape(labels["zoom_full"])}</button></div>'
             f'<div class="diagram">{erd.render(nodes, edges, pins, labels[level])}</div>',
             f'<p class="note">{html.escape(labels["erd_note"])}</p>']
    areas = [area for area in data["project"].get("areas") or []
             if any(entity["_code"] == area["code"] for entity in data["entities"])]
    if level != "conceptual" and len(nodes) > 12 and len(areas) > 1:
        for area in areas:
            nodes, edges = diagram(data, level, labels, {area["code"]})
            parts.append(f'<p class="diagram-title">{inline(area["name"])} <code>{html.escape(area["code"])}</code></p>'
                         f'<div class="diagram">{erd.render(nodes, edges, pins, area["name"])}</div>')
    return "".join(parts)


def quote(text) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def ddl_table(data: dict, entity: dict) -> tuple[str, list[str]]:
    """CREATE TABLE and its indexes and comments; foreign keys separately, to add after all tables exist."""
    entities = entity_map(data)
    product = str(dbms_of(data).get("product") or "").lower()
    physical = entity["physical"]
    table = physical["table"]
    by_key = {attribute["key"]: attribute for attribute in entity.get("attributes") or []}
    column_of = {column.get("attribute"): column["name"] for column in physical["columns"] if column.get("attribute")}
    lines = []
    for column in physical["columns"]:
        if column.get("proposed"):
            continue
        text = f"    {column['name']} {column['type']}"
        if column.get("default") not in (None, ""):
            text += f" DEFAULT {column['default']}"
        text += " NULL" if column.get("nullable") else " NOT NULL"
        if column.get("options"):
            text += f" {column['options']}"
        if comment_style(product) == "inline" and column.get("comment"):
            text += f" COMMENT {quote(column['comment'])}"
        lines.append(text)
    primary = [column_of[a["key"]] for a in identifiers(entity) if a["key"] in column_of]
    if primary:
        lines.append(f"    CONSTRAINT {physical.get('primary_key') or 'pk_' + table} PRIMARY KEY ({', '.join(primary)})")
    for number, group in enumerate(entity.get("alternate_keys") or [], 1):
        columns = [column_of[name] for name in group if name in column_of]
        if columns:
            lines.append(f"    CONSTRAINT uk_{table}_{number} UNIQUE ({', '.join(columns)})")
    for check in physical.get("checks") or []:
        lines.append(f"    CONSTRAINT {check['name']} CHECK ({check['expression']})")
    foreign = []
    for (target_key, label), attributes in fk_groups(entity).items():
        target = entities.get(target_key) or {}
        target_physical = target.get("physical") or {}
        target_columns = {c.get("attribute"): c["name"] for c in target_physical.get("columns") or []}
        local = [column_of.get(a["key"]) for a in attributes]
        remote = [target_columns.get(a["references"].get("attribute")) for a in attributes]
        if not target_physical.get("table") or None in local or None in remote:
            continue
        name = f"fk_{table}_{label}" if label not in by_key else f"fk_{table}_{column_of[label]}"
        clause = (f"CONSTRAINT {name} FOREIGN KEY ({', '.join(local)}) "
                  f"REFERENCES {target_physical['table']} ({', '.join(remote)})")
        rule = attributes[0]["references"].get("on_delete")
        if rule:
            clause += f" ON DELETE {str(rule).upper()}"
        if product == "sqlite":
            lines.append(f"    {clause}")
        else:
            foreign.append(f"ALTER TABLE {table} ADD {clause};")
    comment = physical.get("comment") or entity.get("name")
    head = f"CREATE TABLE {table} (\n" + ",\n".join(lines) + "\n)"
    if comment_style(product) == "inline" and comment:
        head += f" COMMENT={quote(comment)}"
    for option in physical.get("options") or []:
        head += f"\n{option['clause']}"
    out = [head + ";"]
    if not comment_style(product) and comment:
        out.insert(0, f"-- {comment}")
    for index in physical.get("indexes") or []:
        unique = "UNIQUE " if index.get("unique") else ""
        kind = f"{index['kind']} " if index.get("kind") else ""
        body = index.get("definition") or f"({', '.join(index['columns'])})"
        out.append(f"CREATE {unique}{kind}INDEX {index['name']} ON {table} {body};")
    if comment_style(product) == "on":
        if comment:
            out.append(f"COMMENT ON TABLE {table} IS {quote(comment)};")
        for column in physical["columns"]:
            text = column.get("comment") or by_key.get(column.get("attribute"), {}).get("name")
            if text and not column.get("proposed"):
                out.append(f"COMMENT ON COLUMN {table}.{column['name']} IS {quote(text)};")
    for statement in physical.get("statements") or []:
        out.append(str(statement["sql"]).rstrip().rstrip(";") + ";")
    return "\n".join(out), foreign


def ddl_order(data: dict) -> list[dict]:
    """Entities with the referenced ones first, so that inline foreign keys find their targets."""
    entities = entity_map(data)
    done: list[dict] = []
    seen: set[str] = set()

    def visit(key: str, trail: tuple[str, ...] = ()) -> None:
        if key in seen or key in trail or key not in entities:
            return
        for target, _ in fk_groups(entities[key]):
            if target != key:
                visit(target, trail + (key,))
        seen.add(key)
        done.append(entities[key])

    for key in sorted(entities):
        visit(key)
    return done


def ddl_all(data: dict) -> str:
    dbms = dbms_of(data)
    parts = [f"-- {data['project']['title']}", f"-- {dbms.get('product')} {dbms.get('version')}",
             "-- Generated from docs/design/database/source. Do not edit; change the source and render again.", ""]
    foreign: list[str] = []
    for entity in ddl_order(data):
        if entity.get("proposed"):
            continue
        text, keys = ddl_table(data, entity)
        parts += [text, ""]
        foreign += keys
    return "\n".join(parts + foreign) + "\n"


def table(headers: list[str], rows: list[str], cls: str = "") -> str:
    head = "".join(f"<th>{html.escape(text)}</th>" for text in headers)
    return (f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def own_basis(entity: dict, item: dict) -> bool:
    """Whether a row rests on something else than its entity does: only then is the basis said again on the row."""
    return bool(item.get("requirements")) and list(item.get("requirements") or []) != list(entity.get("requirements") or [])


def refs(idents: list[str]) -> str:
    return "<br>".join(html.escape(ref(ident)) for ident in idents or [])


def source_text(source: dict) -> str:
    return " ".join(part for part in (source.get("label"), source.get("ref")) if part)


def browse_html(data: dict, prefix: str, labels: dict, cards: dict[str, str], info: dict[str, dict]) -> str:
    """A searchable list of entities on the left and the chosen one on the right."""
    items, order = [], []
    areas = [area for area in data["project"].get("areas") or []
             if any(entity["_code"] == area["code"] for entity in data["entities"])]
    for area in areas:
        items.append(f'<li class="group">{inline(area["name"])} {html.escape(area["code"])}</li>')
        for entity in data["entities"]:
            if entity["_code"] != area["code"] or entity["key"] not in cards:
                continue
            meta = info[entity["key"]]
            parts = "|".join(meta["parts"])
            own = " ".join(meta["own"]).lower()
            items.append(
                f'<li><a class="pick" href="#{prefix}-{entity["key"]}" data-area="{html.escape(area["code"])}" '
                f'data-own="{html.escape(own)}" data-search="{html.escape((own + " " + parts).lower())}" '
                f'data-parts="{html.escape(parts)}"><b>{meta["title"]}</b>'
                f'<span class="pmeta">{meta["line"]}</span><span class="hitline"></span></a></li>')
            order.append(entity["key"])
    options = "".join(f'<option value="{html.escape(area["code"])}">{inline(area["name"])}</option>' for area in areas)
    picker = (f'<aside class="picker"><div class="tools"><input class="filter" type="search" '
              f'placeholder="{html.escape(labels["filter"])}">'
              + (f'<select class="area"><option value="">{html.escape(labels["area"])}: {html.escape(labels["all"])}'
                 f'</option>{options}</select>' if len(areas) > 1 else "")
              + f'</div><div class="shown"><b>{len(order)}</b> / {len(order)}</div>'
              f'<ul class="picks">{"".join(items)}<li class="nothing">{html.escape(labels["no_match"])}</li></ul></aside>')
    return f'<div class="browse">{picker}<div class="detail">{"".join(cards[key] for key in order)}</div></div>'


def relation_sentence(data: dict, relation: dict, labels: dict) -> tuple[str, str, str]:
    entities = entity_map(data)
    return (f'{inline(entities[relation["a"]]["name"])} <span class="sub">{html.escape(card_phrase(relation["a_card"], labels))}</span>',
            f'{inline(relation["verb"])}',
            f'{inline(entities[relation["b"]]["name"])} <span class="sub">{html.escape(card_phrase(relation["b_card"], labels))}</span>')


def proposals_html(data: dict, labels: dict, level: str | None = None) -> str:
    """What waits in the decision register, for one stage or for all: the questions by who must answer, then the
    proposals. Each row starts with the id the user answers under."""
    asked, proposed = register_waits(data, level)
    out = ""
    if asked:
        parties: list[str] = []
        for entry, _ in asked:
            parties += [name for name in waiting_on(entry) if name not in parties]
        blocks = []
        for party in parties:
            rows = [f'<tr><td class="code nowrap">{html.escape(str(entry["id"]))}</td><td class="name">{inline(str(entry.get("title", "")))}</td>'
                    f'<td>{inline(str(entry.get("question", "")))}</td><td>{"<br>".join(html.escape(place) for place in places)}</td></tr>'
                    for entry, places in asked if party in waiting_on(entry)]
            blocks.append(f'<h4 class="party">{inline(party)}<span class="count">{len(rows)}</span></h4>'
                          + table([labels["id"], labels["item"], labels["question"], labels["where"]], rows))
        out += (f'<div class="proposed asking"><h2>{html.escape(labels["open_title"])} '
                f'<span class="pill stage-draft">{len(asked)}</span></h2>'
                f'<p class="note">{html.escape(labels["open_note"])}</p>{"".join(blocks)}</div>')
    if proposed:
        rows = [f'<tr><td class="code nowrap">{html.escape(str(entry["id"]))}</td><td class="name">{inline(str(entry.get("title", "")))}</td>'
                f'<td>{inline(str(entry.get("summary", "")))}</td><td>{"<br>".join(html.escape(place) for place in places)}</td></tr>'
                for entry, places in proposed]
        out += (f'<div class="proposed"><h2>{html.escape(labels["proposed_title"])} '
                f'<span class="pill stage-draft">{len(proposed)}</span></h2>'
                f'<p class="note">{html.escape(labels["proposed_note"])}</p>'
                + table([labels["id"], labels["item"], labels["why"], labels["where"]], rows) + "</div>")
    return out


def proposed_pill(item: dict, labels: dict) -> str:
    return ((f' <span class="pill stage-draft">{html.escape(labels["proposed"])}</span>' if item.get("proposed") else "")
            + (f' <span class="pill stage-draft" title="{html.escape(item["_asks"])}">?</span>' if item.get("_asks") else ""))


def render_conceptual(data: dict, labels: dict) -> str:
    hidden = association_keys(data)
    rows = []
    for entity in data["entities"]:
        if entity["key"] in hidden:
            continue
        kind = labels.get(f"kind_{entity.get('kind')}", "") if entity.get("kind") else ""
        rows.append(f'<tr id="c-{entity["key"]}"><td class="name">{inline(entity["name"])}{proposed_pill(entity, labels)}'
                    f'<span class="sub mono">{html.escape(entity["key"])}</span></td>'
                    f'<td class="center">{html.escape(entity["_code"])}</td><td class="center">{html.escape(kind)}</td>'
                    f'<td>{inline(entity["definition"])}</td><td>{refs(entity.get("requirements"))}</td></tr>')
    relations = []
    for relation in data["relationships"]:
        if relation["a"] in hidden or relation["b"] in hidden:
            continue
        a, verb, b = relation_sentence(data, relation, labels)
        note = f'<span class="sub">{inline(relation["definition"])}</span>' if relation.get("definition") else ""
        relations.append(f"<tr><td>{a}</td><td class='center'>{verb}{proposed_pill(relation, labels)}{note}</td><td>{b}</td>"
                         f"<td>{refs(relation.get('requirements'))}</td></tr>")
    return (proposals_html(data, labels, "conceptual") + diagrams_html(data, "conceptual", labels)
            + f'<div class="bar"><h2>{html.escape(labels["entities"])}</h2></div>'
            + table([labels["entity"], labels["area"], labels["kind"], labels["definition"], labels["requirements"]],
                    rows, "card")
            + f'<div class="bar"><h2>{html.escape(labels["relationships"])}</h2></div>'
            + table([labels["entity"], labels["verb"], labels["entity"], labels["requirements"]], relations, "card"))


def normalization_html(entity: dict, labels: dict) -> str:
    normal = entity.get("normalization") or {}
    by_key = {attribute["key"]: attribute["name"] for attribute in entity.get("attributes") or []}
    parts = [f'<h4>{html.escape(labels["normalization"])} <span class="pill stage-confirmed">'
             f'{html.escape(str(normal.get("form")))}</span></h4>']
    if normal.get("dependencies"):
        items = "".join(
            f'<li>{inline(", ".join(by_key.get(n, n) for n in dependency.get("determinant") or []))}'
            f'<span class="arrow">&rarr;</span>'
            f'{inline(", ".join(by_key.get(n, n) for n in dependency.get("dependents") or []))}'
            + (f' <span class="sub">{inline(dependency["note"])}</span>' if dependency.get("note") else "") + "</li>"
            for dependency in normal["dependencies"])
        parts.append(f'<ul class="dep">{items}</ul>')
    if normal.get("steps"):
        rows = [f'<tr><td class="center">{html.escape(str(step.get("violated")))}</td>'
                f'<td>{inline(step.get("problem"))}</td><td>{inline(step.get("change"))}</td></tr>'
                for step in normal["steps"]]
        parts.append(table([labels["violated"], labels["problem"], labels["change"]], rows))
    if normal.get("exception"):
        parts.append(f'<p class="note warn">{html.escape(labels["exception"])}: {inline(normal["exception"])}</p>')
    return "".join(parts)


def render_logical(data: dict, labels: dict) -> str:
    entities = entity_map(data)
    cards, info = {}, {}
    for entity in data["entities"]:
        rows = []
        for number, attribute in enumerate(entity.get("attributes") or [], 1):
            reference = attribute.get("references")
            target = ""
            if reference:
                other = entities[reference["entity"]]
                name = next(a["name"] for a in other["attributes"] if a["key"] == reference["attribute"])
                target = f'<a class="ref" href="#l-{other["key"]}">{inline(other["name"])}</a>.{inline(name)}'
            detail = inline(attribute.get("definition", ""))
            if attribute.get("rule"):
                detail += f'<span class="sub">{inline(attribute["rule"])}</span>'
            if attribute.get("values"):
                values = ", ".join(f"<code>{html.escape(str(v.get('value')))}</code> {inline(v.get('meaning', ''))}"
                                   + (f" ({html.escape(labels['retired'])})" if v.get("retired") else "") for v in attribute["values"])
                named = f'{html.escape(set_name(attribute["_set"]))}: ' if attribute.get("_set") else ""
                detail += f'<span class="sub">{named}{values}</span>'
            part = html.escape(f'{attribute["key"]} {attribute["name"]}'.lower())
            rows.append(f'<tr data-part="{part}"><td class="n">{number}</td><td class="name">{inline(attribute["name"])}'
                        f'{proposed_pill(attribute, labels)}'
                        f'<span class="sub mono">{html.escape(attribute["key"])}</span></td>'
                        f'<td class="k">{key_mark(entity, attribute)}</td>'
                        f'<td class="nowrap">{html.escape(type_text(attribute, labels))}</td>'
                        f'<td class="center">{"●" if attribute.get("required") or attribute.get("identifier") else ""}</td>'
                        f'<td>{target}</td><td>{detail}'
                        + (f'<span class="sub">{refs(attribute.get("requirements"))}</span>' if own_basis(entity, attribute) else "") + "</td></tr>")
        alternates = ""
        if entity.get("alternate_keys"):
            by_key = {a["key"]: a["name"] for a in entity["attributes"]}
            groups = "; ".join(", ".join(by_key[name] for name in group) for group in entity["alternate_keys"])
            alternates = f'<p class="note">{html.escape(labels["alternate_keys"])} (AK): {inline(groups)}</p>'
        attributes = entity.get("attributes") or []
        info[entity["key"]] = {
            "title": inline(entity["name"]), "own": [entity["key"], entity["name"]],
            "parts": [f'{a["name"]} {a["key"]}' for a in attributes],
            "line": f'<span class="mono">{html.escape(entity["key"])}</span><span>{len(attributes)} '
                    f'{html.escape(labels["attributes_short"])}</span>'
                    f'<span>{html.escape(str((entity.get("normalization") or {}).get("form") or ""))}</span>'}
        cards[entity["key"]] = (
            f'<section class="card" id="l-{entity["key"]}">'
            f'<h3>{inline(entity["name"])}<span class="cc">{html.escape(entity["key"])}</span>'
            f'<span class="right"><span class="pill">{html.escape(entity["_code"])}</span></span></h3>'
            f'<p class="def">{inline(entity["definition"])}' + (f'<span class="sub">{refs(entity.get("requirements"))}</span>' if entity.get("requirements") else "") + "</p>"
            + table(["#", labels["attribute"], labels["key"], labels["type"], labels["required"],
                     labels["refers_to"], labels["definition"]], rows)
            + alternates + normalization_html(entity, labels) + "</section>")
    return (proposals_html(data, labels, "logical") + diagrams_html(data, "logical", labels)
            + browse_html(data, "l", labels, cards, info))


def render_physical(data: dict, labels: dict) -> str:
    cards, info, foreign_all = {}, {}, []
    for entity in ddl_order(data):
        physical = entity["physical"]
        by_key = {attribute["key"]: attribute for attribute in entity.get("attributes") or []}
        rows = []
        for number, column in enumerate(physical["columns"], 1):
            attribute = by_key.get(column.get("attribute"), {})
            default = "" if column.get("default") in (None, "") else str(column["default"])
            origin = refs(column.get("requirements"))
            if column.get("convention"):
                origin += f' <span class="pill">{html.escape(str(column["convention"]))}</span>'
            part = html.escape(f'{column["name"]} {attribute.get("name", "")}'.lower())
            rows.append(f'<tr data-part="{part}"><td class="n">{number}</td><td class="mono name">{html.escape(column["name"])}'
                        f'{proposed_pill(column, labels)}</td>'
                        f'<td>{inline(attribute.get("name", ""))}</td>'
                        f'<td class="mono nowrap">{html.escape(str(column["type"]))}'
                        + (f'<span class="sub mono">{html.escape(str(column["options"]))}</span>' if column.get("options") else "")
                        + "</td>"
                        f'<td class="center">{"" if column.get("nullable") else "NOT NULL"}</td>'
                        f'<td class="mono">{html.escape(default)}</td>'
                        f'<td class="k">{key_mark(entity, attribute) if attribute else ""}</td>'
                        f'<td>{inline(column.get("comment", ""))} {origin}</td></tr>')
        extra = ""
        if physical.get("indexes"):
            index_rows = [f'<tr><td class="mono name">{html.escape(index["name"])}</td>'
                          f'<td class="mono">{"" if index.get("definition") else html.escape(", ".join(index["columns"]))}'
                          + (f'<span class="sub mono">{html.escape(" ".join(str(part) for part in (index.get("kind"), index.get("definition")) if part))}</span>'
                             if index.get("kind") or index.get("definition") else "") + "</td>"
                          f'<td class="center">{"●" if index.get("unique") else ""}</td>'
                          f'<td>{inline(index["reason"])}</td></tr>' for index in physical["indexes"]]
            extra += f'<h4>{html.escape(labels["indexes"])}</h4>' + table(
                [labels["index"], labels["columns"], labels["unique"], labels["reason"]], index_rows)
        if physical.get("checks"):
            check_rows = [f'<tr><td class="mono name">{html.escape(str(check["name"]))}</td>'
                          f'<td class="mono">{html.escape(str(check["expression"]))}</td>'
                          f'<td>{refs(check.get("requirements"))} {inline(check.get("reason", ""))}</td></tr>'
                          for check in physical["checks"]]
            extra += f'<h4>{html.escape(labels["checks"])}</h4>' + table(
                [labels["constraint"], labels["expression"], labels["reason"]], check_rows)
        specific = ([(labels["table_option"], option["clause"], option) for option in physical.get("options") or []]
                    + [(labels["statement"], statement["sql"], statement) for statement in physical.get("statements") or []])
        if specific:
            rows_ = [f'<tr><td class="center nowrap">{html.escape(kind)}</td><td class="mono">{html.escape(str(text))}</td>'
                     f'<td>{inline(entry.get("reason", ""))}'
                     + (f'<span class="sub">{inline(entry["checked"])}</span>' if entry.get("checked") else "") + "</td></tr>"
                     for kind, text, entry in specific]
            extra += (f'<h4>{html.escape(labels["product_specific"])}</h4>'
                      + table([labels["kind"], labels["syntax"], labels["reason"]], rows_))
        if physical.get("denormalization"):
            den_rows = [f'<tr><td>{inline(item["what"])}</td><td>{inline(item["reason"])}</td>'
                        f'<td>{inline(item["cost"])}</td></tr>' for item in physical["denormalization"]]
            extra += f'<h4>{html.escape(labels["denormalization"])}</h4>' + table(
                [labels["what"], labels["reason"], labels["cost"]], den_rows)
        if physical.get("omitted"):
            items = "".join(f"<li>{inline(by_key[name]['name'])}: {inline(reason)}</li>"
                            for name, reason in physical["omitted"].items() if name in by_key)
            extra += f'<h4>{html.escape(labels["omitted"])}</h4><ul class="dep">{items}</ul>'
        text, foreign = ddl_table(data, entity)
        foreign_all += foreign
        own = "\n".join([text] + foreign)
        info[entity["key"]] = {
            "title": f'<span class="mono">{html.escape(physical["table"])}</span>',
            "own": [physical["table"], entity["name"], entity["key"]],
            "parts": [f'{column["name"]} {by_key.get(column.get("attribute"), {}).get("name", "")}'.strip()
                      for column in physical["columns"]],
            "line": f'<span>{inline(entity["name"])}</span><span>{len(physical["columns"])} '
                    f'{html.escape(labels["columns_short"])}</span>'}
        cards[entity["key"]] = (
            f'<section class="card" id="p-{entity["key"]}">'
            f'<h3><span class="mono">{html.escape(physical["table"])}</span>'
            f'<span class="cc">{inline(entity["name"])}</span>'
            f'<span class="right"><span class="pill">{html.escape(entity["_code"])}</span></span></h3>'
            + table(["#", labels["column"], labels["logical_name"], labels["type"], labels["null"],
                     labels["default"], labels["key"], labels["comment"]], rows)
            + extra
            + f'<h4>DDL <button class="copy" data-copy="ddl-{entity["key"]}" data-done="{html.escape(labels["copied"])}">'
              f'{html.escape(labels["copy"])}</button></h4>'
              f'<pre class="ddl" id="ddl-{entity["key"]}">{html.escape(own)}</pre></section>')
    dbms = dbms_of(data)
    head = (f'<p class="note">{html.escape(labels["dbms"])}: <b>{inline(dbms.get("product"))} '
            f'{inline(dbms.get("version"))}</b>{html.escape(dbms_open(data, labels))}'
            + (f' ({inline(source_text(dbms["source"]))})' if isinstance(dbms.get("source"), dict) else "")
            + f' &middot; <button class="copy" data-copy="ddl-all" data-done="{html.escape(labels["copied"])}">'
              f'{html.escape(labels["copy_all"])}</button></p>'
              f'<pre class="ddl" id="ddl-all" hidden>{html.escape(ddl_all(data))}</pre>')
    run = data["project"].get("ddl_run")
    if isinstance(run, dict):
        result = str(run.get("result"))
        head += (f'<p class="note">{html.escape(labels["ddl_run"])}: <span class="pill '
                 f'{"stage-confirmed" if result == "passed" else "stage-draft"}">{html.escape(labels["ddl_" + result])}</span> '
                 f'{inline(run.get("against", ""))}, {html.escape(str(run.get("on", "")))}'
                 + (f'. {inline(run["note"])}' if run.get("note") else "") + "</p>")
    else:
        head += (f'<p class="note">{html.escape(labels["ddl_run"])}: <span class="pill stage-draft">'
                 f'{html.escape(labels["ddl_not_run"])}</span></p>')
    looked = [f'<tr><td>{inline(entry.get("what", ""))}</td><td>{inline(entry.get("ref", ""))}</td>'
              f'<td class="center nowrap">{html.escape(str(entry.get("on", "")))}</td></tr>'
              for entry in dbms.get("checked") or [] if isinstance(entry, dict)]
    if looked:
        head += (f'<details class="fold"><summary>{html.escape(labels["dbms_checked"])}'
                 f'<span class="count">{len(looked)}</span></summary>'
                 + table([labels["checked_what"], labels["checked_ref"], labels["checked_on"]], looked) + "</details>")
    sized = []
    lang = str(data["project"].get("lang") or "en")
    for entity in data["entities"]:
        volume = (entity.get("physical") or {}).get("volume")
        if isinstance(volume, dict):
            sized.append((magnitude_of(volume) if magnitude_of(volume) is not None else -1, entity, volume))
    if sized:
        rows = [f'<tr><td class="mono name"><a class="plainlink" href="#p-{entity["key"]}">'
                f'{html.escape(str((entity.get("physical") or {}).get("table", "")))}</a></td>'
                f'<td>{inline(entity.get("name", ""))}</td>'
                f'<td class="nowrap">{html.escape(volume_text(volume, labels, lang)) or html.escape(labels["volume_unknown"])}</td>'
                f'<td>{inline(volume.get("growth", ""))}</td><td>{inline(volume.get("basis", ""))}'
                + "".join(f' {html.escape(ref(ident))}' for ident in volume.get("decisions") or []) + "</td></tr>"
                for _, entity, volume in sorted(sized, key=lambda item: -item[0])]
        head += (f'<details class="fold" open><summary>{html.escape(labels["volume"])}'
                 f'<span class="count">{len(rows)}</span></summary><p class="note">{html.escape(labels["volume_note"])}</p>'
                 + table([labels["table"], labels["entity"], labels["volume_rows"], labels["volume_growth"],
                          labels["volume_basis"]], rows) + "</details>")
    conventions = data["project"].get("conventions") or []
    if conventions:
        rows = [f'<tr><td class="mono name">{html.escape(str(item.get("key")))}</td><td>{inline(item.get("rule", ""))}</td>'
                f'<td>{refs(item.get("requirements"))}</td></tr>' for item in conventions]
        head += (f'<details class="fold" open><summary>{html.escape(labels["conventions"])}'
                 f'<span class="count">{len(rows)}</span></summary>'
                 + table([labels["convention"], labels["rule"], labels["requirements"]], rows) + "</details>")
    return (proposals_html(data, labels, "physical") + head + diagrams_html(data, "physical", labels)
            + browse_html(data, "p", labels, cards, info))


def render_trace(data: dict, labels: dict) -> str:
    used, uncovered, pending = trace(data)
    known = requirement_titles(data)

    def state(ident: str) -> str:
        status = known.get(ident, {}).get("status")
        return f' <span class="pill stage-draft">{html.escape(labels.get("req_" + str(status), str(status)))}</span>' if status and status != "agreed" else ""

    rows = [f'<tr><td class="code">{html.escape(ident)}{state(ident)}</td><td>{inline(known.get(ident, {}).get("title", ""))}</td>'
            f'<td>{"<br>".join(html.escape(thing) for thing in things)}</td></tr>' for ident, things in sorted(used.items())]
    parts = [f'<div class="bar"><h2>{html.escape(labels["trace_used"])}</h2></div>',
             table([labels["requirement"], labels["title"], labels["rests_on"]], rows) if rows
             else f'<p class="none">{html.escape(labels["none"])}</p>']
    if known:
        parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_uncovered"])}</h2></div>')
        if uncovered:
            rows = [f'<tr><td class="code">{html.escape(ident)}</td><td>{inline(known[ident].get("title", ""))}</td></tr>'
                    for ident in uncovered]
            parts.append(f'<p class="note warn">{html.escape(labels["uncovered_note"])}</p>'
                         + table([labels["requirement"], labels["title"]], rows))
        else:
            parts.append(f'<p class="none">{html.escape(labels["none"])}</p>')
    if pending:
        rows = [f'<tr><td class="code">{html.escape(ident)}{state(ident)}</td>'
                f'<td>{inline(known[ident].get("title", ""))}</td></tr>' for ident in pending]
        parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_pending"])}</h2></div>'
                     f'<p class="note">{html.escape(labels["pending_note"])}</p>'
                     + table([labels["requirement"], labels["title"]], rows))
    excused = data["project"].get("no_data") or []
    if excused:
        rows = [f'<tr><td class="code">{html.escape(str(entry.get("id")))}</td><td>{inline(entry.get("reason"))}</td></tr>'
                for entry in excused]
        parts.append(f'<div class="bar"><h2>{html.escape(labels["trace_no_data"])}</h2></div>'
                     + table([labels["requirement"], labels["reason"]], rows))
    return "".join(parts)      # what waits is shown on the tab of its own stage, not a second time here


def stage_pill(data: dict, name: str, labels: dict) -> str:
    status = stage(data, name)
    return f'<span class="pill stage-{status}">{html.escape(labels[name])}: {html.escape(labels["status_" + status])}</span>'


def render(data: dict, labels: dict) -> str:
    project = data["project"]
    dbms = dbms_of(data)
    meta = [f'<dt>{html.escape(labels["summary"])}</dt><dd class="wide">{inline(project.get("summary", ""))}</dd>',
            f'<dt>{html.escape(labels["stages"])}</dt><dd class="wide"><span class="stages">'
            + "".join(stage_pill(data, name, labels) for name in STAGES) + "</span></dd>"]
    if dbms.get("product"):
        meta.append(f'<dt>{html.escape(labels["dbms"])}</dt><dd class="wide">{inline(dbms["product"])} '
                    f'{inline(dbms.get("version", ""))}{html.escape(dbms_open(data, labels))}</dd>')
    if (project.get("naming") or {}).get("rule"):
        meta.append(f'<dt>{html.escape(labels["naming"])}</dt><dd class="wide">{inline(project["naming"]["rule"])}</dd>')
    history = ""
    if project.get("history"):
        rows = [f'<tr><td class="center nowrap">{html.escape(entry["date"])}</td>'
                f'<td class="center">{html.escape(labels.get(entry.get("stage"), entry.get("stage") or ""))}</td>'
                f'<td>{changed(entry["summary"])}</td><td>{inline(source_text(entry["source"]))}</td>'
                f'<td class="center">{inline(entry.get("by", ""))}</td></tr>' for entry in project["history"]]
        history = (f'<details class="fold"><summary>{html.escape(labels["history"])}'
                   f'<span class="count">{len(rows)}</span></summary>'
                   + table([labels["date"], labels["stage"], labels["change"], labels["based_on"], labels["by"]], rows)
                   + "</details>")
    renderers = {"conceptual": render_conceptual, "logical": render_logical, "physical": render_physical}
    buttons, tabs = [], []
    for name in STAGES:
        status = stage(data, name)
        buttons.append(f'<button data-tab="{name}">{html.escape(labels[name])}'
                       f'<span class="pill stage-{status}">{html.escape(labels["status_" + status])}</span></button>')
        body = renderers[name](data, labels) if status != "not_started" else (
            f'<p class="none">{html.escape(labels["not_started_note"])}</p>')
        tabs.append(f'<section class="tab" id="tab-{name}"><h2 class="stage-title no-js-only">'
                    f'{html.escape(labels[name])}</h2>{body}</section>')
    buttons.append(f'<button data-tab="trace">{html.escape(labels["trace"])}</button>')
    tabs.append(f'<section class="tab" id="tab-trace"><h2 class="stage-title no-js-only">'
                f'{html.escape(labels["trace"])}</h2>{render_trace(data, labels)}</section>')
    return (f'<!doctype html>\n<html lang="{html.escape(str(project.get("lang") or "en"))}">\n<head>\n'
            f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{html.escape(project["title"])}</title>\n<style>{CSS}</style>\n</head>\n<body>\n'
            f'<main class="sheet">\n<p class="kind">{html.escape(labels["document"])}</p>\n'
            f'<h1>{html.escape(project["title"])}</h1>\n<dl class="meta">{"".join(meta)}</dl>\n{history}\n'
            f'<nav class="tabs">{"".join(buttons)}</nav>\n{"".join(tabs)}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n'
            f'<script>{JS}</script>\n</body>\n</html>\n')


def md_entity(data: dict, entity: dict, labels: dict) -> str:
    entities = entity_map(data)
    mark = lambda item: f" ({labels['proposed']})" if item.get("proposed") else ""
    kind = labels.get(f"kind_{entity.get('kind')}", "") if entity.get("kind") else ""
    lines = [f"# {entity['name']}{mark(entity)}", "",
             f"`{entity['key']}` · {entity['_code']}" + (f" · {kind}" if kind else "") + f" · [{labels['document']}](../../database.md)",
             "", entity["definition"]]
    if entity.get("requirements"):
        lines += ["", f"{labels['requirements']}: " + ", ".join(ref(i) for i in entity["requirements"])]
    if started(data, "logical") and entity.get("attributes"):
        lines += ["", f"## {labels['logical']}", "",
                  f"| # | {labels['attribute']} | {labels['key']} | {labels['type']} | {labels['required']} | "
                  f"{labels['refers_to']} | {labels['definition']} |", "|---|---|---|---|---|---|---|"]
        for number, attribute in enumerate(entity["attributes"], 1):
            reference = attribute.get("references")
            target = f"{entities[reference['entity']]['name']} (`{reference['entity']}.{reference['attribute']}`)" if reference else ""
            detail = " ".join(part for part in (attribute.get("definition"), attribute.get("rule")) if part)
            if attribute.get("values"):
                detail += "<br>" + (f"{set_name(attribute['_set'])}: " if attribute.get("_set") else "") + ", ".join(
                    f"`{value.get('value')}` {value.get('meaning', '')}" + (f" ({labels['retired']})" if value.get("retired") else "") for value in attribute["values"])
            if own_basis(entity, attribute):
                detail += "<br>" + ", ".join(ref(ident) for ident in attribute["requirements"])
            required = "●" if attribute.get("required") or attribute.get("identifier") else ""
            lines.append(f"| {number} | {md_cell(attribute['name'])}{mark(attribute)} `{attribute['key']}` | {key_mark(entity, attribute)} | "
                         f"{md_cell(type_text(attribute, labels))} | {required} | {md_cell(target)} | {md_cell(detail)} |")
        normal = entity.get("normalization") or {}
        by_key = {a["key"]: a["name"] for a in entity["attributes"]}
        if entity.get("alternate_keys"):
            lines += ["", f"{labels['alternate_keys']} (AK): " + "; ".join(", ".join(by_key.get(name, name) for name in group) for group in entity["alternate_keys"])]
        lines += ["", f"### {labels['normalization']}: {normal.get('form')}", ""]
        for dependency in normal.get("dependencies") or []:
            lines.append(f"- {', '.join(by_key.get(n, n) for n in dependency.get('determinant') or [])} → "
                         f"{', '.join(by_key.get(n, n) for n in dependency.get('dependents') or [])}")
        for step in normal.get("steps") or []:
            lines.append(f"- {step.get('violated')}: {step.get('problem')} → {step.get('change')}")
        if normal.get("exception"):
            lines.append(f"- {labels['exception']}: {normal['exception']}")
    if started(data, "physical") and entity.get("physical"):
        physical = entity["physical"]
        by_key = {a["key"]: a for a in entity.get("attributes") or []}
        lines += ["", f"## {labels['physical']}: `{physical['table']}`", "",
                  f"| # | {labels['column']} | {labels['logical_name']} | {labels['type']} | {labels['null']} | "
                  f"{labels['default']} | {labels['key']} | {labels['comment']} |", "|---|---|---|---|---|---|---|---|"]
        for number, column in enumerate(physical["columns"], 1):
            attribute = by_key.get(column.get("attribute"), {})
            default = "" if column.get("default") in (None, "") else f"`{column['default']}`"
            kind = f"`{column['type']}`" + (f" {column['options']}" if column.get("options") else "")
            origin = f" ({column['convention']})" if column.get("convention") else ""
            lines.append(f"| {number} | `{column['name']}`{mark(column)} | {md_cell(attribute.get('name', ''))}{origin} | {kind} | "
                         f"{'' if column.get('nullable') else 'NOT NULL'} | {default} | "
                         f"{key_mark(entity, attribute) if attribute else ''} | {md_cell(column.get('comment', ''))} |")
        if any(column.get("proposed") for column in physical["columns"]):
            lines += ["", labels["proposed_mark_note"]]
        for check in physical.get("checks") or []:
            lines.append("")
            lines.append(f"- {labels['checks']} `{check['name']}` `{check['expression']}`: "
                         + " ".join(part for part in (", ".join(ref(ident) for ident in check.get("requirements") or []), str(check.get("reason", ""))) if part))
        for kind_, text_, entry in ([(labels["table_option"], option["clause"], option) for option in physical.get("options") or []]
                                    + [(labels["statement"], statement["sql"], statement) for statement in physical.get("statements") or []]):
            lines.append(f"- {kind_} `{text_}`: {entry.get('reason', '')}" + (f" ({entry['checked']})" if entry.get("checked") else ""))
        for index in physical.get("indexes") or []:
            lines.append("")
            lines.append(f"- {labels['index']} `{index['name']}` ({', '.join(index['columns'])})"
                         f"{' UNIQUE' if index.get('unique') else ''}: {index['reason']}")
        for item in physical.get("denormalization") or []:
            lines.append(f"- {labels['denormalization']}: {item['what']}. {item['reason']} ({labels['cost']}: {item['cost']})")
        text, foreign = ddl_table(data, entity)
        lines += ["", "```sql", "\n".join([text] + foreign), "```"]
    return "\n".join(lines) + "\n"


def md_index(data: dict, labels: dict) -> str:
    project = data["project"]
    entities = entity_map(data)
    lines = [f"# {project['title']}", "", f"{labels['document']} · [HTML](database.html)", "",
             project.get("summary", ""), "", f"## {labels['stages']}", ""]
    for name in STAGES:
        info = (project.get("stages") or {}).get(name) or {}
        who = f" ({info.get('confirmed_by')}, {info.get('confirmed_on')})" if stage(data, name) == "confirmed" else ""
        lines.append(f"- {labels[name]}: {labels['status_' + stage(data, name)]}{who}")
    dbms = dbms_of(data)
    if dbms.get("product"):
        lines.append(f"- {labels['dbms']}: {dbms['product']} {dbms.get('version', '')}{dbms_open(data, labels)}")
    if (project.get("naming") or {}).get("rule"):
        lines.append(f"- {labels['naming']}: {project['naming']['rule']}")
    if started(data, "physical"):
        run = project.get("ddl_run")
        lines.append(f"- {labels['ddl_run']}: " + (f"{labels['ddl_' + str(run.get('result'))]} {run.get('against', '')}, {run.get('on', '')}"
                                                   + (f". {run['note']}" if run.get("note") else "") if isinstance(run, dict) else labels["ddl_not_run"]))
    asked, proposed = register_waits(data)
    if asked:
        lines += ["", f"## {labels['open_title']}", "", labels["open_note"], "",
                  f"| {labels['id']} | {labels['item']} | {labels['question']} | {labels['where']} | {labels['waiting_on']} |", "|---|---|---|---|---|"]
        lines += [f"| {entry['id']} | {md_cell(str(entry.get('title', '')))} | {md_cell(str(entry.get('question', '')))} | "
                  f"{md_cell(', '.join(places))} | {md_cell(', '.join(waiting_on(entry)))} |" for entry, places in asked]
    if proposed:
        lines += ["", f"## {labels['proposed_title']}", "", labels["proposed_note"], "",
                  f"| {labels['id']} | {labels['item']} | {labels['why']} | {labels['where']} |", "|---|---|---|---|"]
        lines += [f"| {entry['id']} | {md_cell(str(entry.get('title', '')))} | {md_cell(str(entry.get('summary', '')))} | "
                  f"{md_cell(', '.join(places))} |" for entry, places in proposed]
    conventions = project.get("conventions") or []
    if conventions and started(data, "physical"):
        lines += ["", f"## {labels['conventions']}", "", f"| {labels['convention']} | {labels['rule']} | {labels['requirements']} |", "|---|---|---|"]
        lines += [f"| `{item.get('key')}` | {md_cell(item.get('rule', ''))} | {', '.join(ref(ident) for ident in item.get('requirements') or [])} |" for item in conventions]
    looked = [entry for entry in dbms.get("checked") or [] if isinstance(entry, dict)]
    if looked and started(data, "physical"):
        lines += ["", f"## {labels['dbms_checked']}", ""] + [f"- {entry.get('what', '')}: {entry.get('ref', '')} ({entry.get('on', '')})" for entry in looked]
    sized = [(entity, (entity.get("physical") or {}).get("volume")) for entity in data["entities"]
             if isinstance((entity.get("physical") or {}).get("volume"), dict)]
    if sized:
        lang = str(project.get("lang") or "en")
        lines += ["", f"## {labels['volume']}", "", f"| {labels['table']} | {labels['volume_rows']} | {labels['volume_growth']} | {labels['volume_basis']} |",
                  "| --- | --- | --- | --- |"]
        lines += [f"| `{(entity.get('physical') or {}).get('table', '')}` | "
                  f"{volume_text(volume, labels, lang) or labels['volume_unknown']} | {volume.get('growth', '')} | "
                  f"{str(volume.get('basis', '')).replace('|', '/')} |" for entity, volume in sized]
        lines.append("")
    level = "physical" if started(data, "physical") else "logical" if started(data, "logical") else "conceptual"
    for name in (("conceptual", level) if level != "conceptual" else ("conceptual",)):
        nodes, edges = diagram(data, name, labels)
        lines += ["", f"## {labels[name]}", "", "```mermaid", erd.mermaid(nodes, edges), "```"]
    lines += ["", f"## {labels['entities']}", "",
              f"| {labels['entity']} | {labels['area']} | {labels['table']} | {labels['definition']} |", "|---|---|---|---|"]
    for entity in data["entities"]:
        table_name = f"`{entity['physical']['table']}`" if (entity.get("physical") or {}).get("table") else ""
        lines.append(f"| [{md_cell(entity['name'])}](md/{entity['_folder']}/{entity['key']}.md) | {entity['_code']} | "
                     f"{table_name} | {md_cell(entity['definition'])} |")
    lines += ["", f"## {labels['relationships']}", "", f"| {labels['entity']} | {labels['verb']} | {labels['entity']} | {labels['requirements']} |", "|---|---|---|---|"]
    for relation in data["relationships"]:
        if relation.get("proposed"):
            continue
        lines.append(f"| {md_cell(entities[relation['a']]['name'])} ({card_phrase(relation['a_card'], labels)}) | "
                     f"{md_cell(relation['verb'])}" + (f"<br>{md_cell(relation['definition'])}" if relation.get("definition") else "")
                     + f" | {md_cell(entities[relation['b']]['name'])} ({card_phrase(relation['b_card'], labels)}) | "
                     f"{', '.join(ref(ident) for ident in relation.get('requirements') or [])} |")
    used, uncovered, pending = trace(data)
    known = requirement_titles(data)
    if used:
        lines += ["", f"## {labels['trace_used']}", "", f"| {labels['requirement']} | {labels['title']} | {labels['rests_on']} |", "|---|---|---|"]
        lines += [f"| `{ident}` | {md_cell(known.get(ident, {}).get('title', ''))} | {'<br>'.join(md_cell(thing) for thing in things)} |" for ident, things in sorted(used.items())]
    if uncovered:
        lines += ["", f"## {labels['trace_uncovered']}", "", labels["uncovered_note"], ""]
        lines += [f"- `{ident}` {known.get(ident, {}).get('title', '')}" for ident in uncovered]
    if project.get("no_data"):
        lines += ["", f"## {labels['trace_no_data']}", ""] + [f"- `{entry.get('id')}` {entry.get('reason', '')}" for entry in project["no_data"]]
    if project.get("history"):
        lines += ["", f"## {labels['history']}", ""]
        for entry in project["history"]:
            lines.append(f"- {entry['date']} [{labels.get(entry.get('stage'), entry.get('stage') or '')}] "
                         f"{entry['summary']} ({source_text(entry['source'])})")
    lines += ["", f"_{labels['generated']}_"]
    return "\n".join(lines) + "\n"


def write_outputs(root: Path, data: dict, labels: dict, with_md: bool) -> list[Path]:
    written = [root / "database.html"]
    written[0].write_text(render(data, labels), encoding="utf-8")
    sql = root / "database.sql"
    if started(data, "physical"):
        sql.write_text(ddl_all(data), encoding="utf-8")
        written.append(sql)
    elif sql.exists():
        sql.unlink()
    folder = root / "md"
    if folder.exists():
        shutil.rmtree(folder)
    index = root / "database.md"
    if with_md:
        index.write_text(md_index(data, labels), encoding="utf-8")
        written.append(index)
        for entity in data["entities"]:
            path = folder / entity["_folder"] / f"{entity['key']}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(md_entity(data, entity, labels), encoding="utf-8")
            written.append(path)
    elif index.exists():
        index.unlink()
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


def brief(root: Path, keys: list[str]) -> int:
    """What the design holds, so that a change to one part does not start with reading every file.

    Without a key: every entity with its attributes by name, and every relationship, one line each. Nothing is left
    out of that list, so a name that exists already is seen. With keys: those entities exactly as their files hold
    them, and every relationship that touches them."""
    source = root / "source"
    project = read_json(source / "project.json")
    relations = read_json(source / "relationships.json")
    relations = relations if isinstance(relations, list) else []
    entities = {}
    for path in sorted(source.rglob("*.json")):
        item = read_json(path)
        if path.parent != source and isinstance(item, dict) and item.get("key"):
            entities[str(item["key"])] = (path.relative_to(root).as_posix(), item)
    if keys:
        unknown = [key for key in keys if key not in entities]
        if unknown:
            print(f"no entity with this key: {', '.join(unknown)}. Keys: {', '.join(sorted(entities))}", file=sys.stderr)
            return 1
        out = {"entities": [{"file": entities[key][0], **entities[key][1]} for key in keys],
               "relationships": [relation for relation in relations if relation.get("a") in keys or relation.get("b") in keys]}
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    stages = (project.get("stages") or {}) if isinstance(project, dict) else {}
    print("stages: " + ", ".join(f"{name} {(stages.get(name) or {}).get('status', 'not started') if isinstance(stages.get(name), dict) else stages.get(name) or 'not started'}"
                                 for name in STAGES))
    print(f"{len(entities)} entities, {len(relations)} relationships. An entity in full: --brief KEY ...")
    for key, (where, entity) in entities.items():
        physical = entity.get("physical") if isinstance(entity.get("physical"), dict) else {}
        cites = ", ".join(map(str, (entity.get("requirements") or []) + (entity.get("decisions") or [])))
        print(f"\n{key}  {entity.get('name')}  [{entity.get('kind', '')}]" + (f"  table {physical.get('table')}" if physical.get("table") else "")
              + (f"  ({cites})" if cites else "") + f"  {where}")
        if entity.get("definition"):
            print(f"  {' '.join(str(entity['definition']).split())}")
        names = [f"{attribute.get('key')}{'*' if attribute.get('identifier') else ''}:{attribute.get('type', '')}"
                 + (("->" + (".".join(str(part) for part in attribute["references"].values()) if isinstance(attribute["references"], dict)
                              else str(attribute["references"]))) if attribute.get("references") else "")
                 for attribute in entity.get("attributes") or [] if isinstance(attribute, dict)]
        print("  attributes: " + ", ".join(names))
        columns = [str(column.get("name")) for column in physical.get("columns") or [] if isinstance(column, dict)]
        if columns:
            print("  columns: " + ", ".join(columns))
    print("\nrelationships:")
    for relation in relations:
        cites = ", ".join(map(str, (relation.get("requirements") or []) + (relation.get("decisions") or [])))
        print(f"  {relation.get('key')}: {relation.get('a')} {relation.get('a_card')} {relation.get('verb')} {relation.get('b_card')} {relation.get('b')}"
              + (f"  resolved by {relation['resolved_by']}" if relation.get("resolved_by") else "") + (f"  ({cites})" if cites else ""))
    return 0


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
UNREAD_FREE = ("labels", "omitted")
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
    parser.add_argument("root", help="the design folder, normally docs/design/database")
    parser.add_argument("--no-md", action="store_true", help="write only the HTML (and DDL)")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--brief", nargs="*", metavar="KEY", default=None,
                        help="print what the design holds and write nothing: every entity and relationship in a line; "
                             "with keys, those entities in full and the relationships that touch them")
    args = parser.parse_args()
    set_up_or_stop(args)
    root = Path(args.root)
    if args.brief is not None:
        sys.exit(brief(root, args.brief))
    data = load(root)
    name_ids(data, requirement_titles(data), data.get("register"))
    lang = str(data["project"].get("lang") or "en")
    labels = load_labels(lang) or {}
    LABELS_NOW[0] = labels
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
    if errors:
        fail(errors)
    used, uncovered, pending = trace(data)
    known = requirement_titles(data)
    for ident in uncovered:
        print(f"WARNING: {ident} is agreed but not reflected in the design and not listed in project.json "
              "'no_data'", file=sys.stderr)
    for ident, things in sorted(used.items()):
        status = known.get(ident, {}).get("status")
        if known and ident not in known:
            print(f"WARNING: {ident} ({', '.join(things)}) is not in the requirements specification", file=sys.stderr)
        elif status and status != "agreed":
            print(f"WARNING: {ident} is {status}, not agreed; {', '.join(things)} rests on it", file=sys.stderr)
    waiting = proposals(data)
    if waiting:
        asked, proposed = register_waits(data)
        print(f"WARNING: {len(waiting)} item(s) of this design wait on the decision register ("
              + ", ".join(str(entry["id"]) for entry, _ in asked + proposed) + "): "
              + ", ".join(where for _, where, _, _ in waiting), file=sys.stderr)
    if args.check:
        print(f"ok: {len(data['entities'])} entities, {len(data['relationships'])} relationships")
        return
    written = write_outputs(root, data, labels, not args.no_md)
    print(f"entities: {len(data['entities'])}, relationships: {len(data['relationships'])}, "
          f"stages: " + ", ".join(f"{name} {stage(data, name)}" for name in STAGES))
    for path in written[:3]:
        print(f"wrote {path}")
    if len(written) > 3:
        print(f"wrote {len(written) - 3} files under {root / 'md'}")


if __name__ == "__main__":
    main()
