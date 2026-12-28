"""The kit: how each component and frame of a mock-up is drawn.

A part is a small template of HTML. The plugin gives a default for every part; a project may give its own in
`docs/design/ui/source/kit.html`, one `<template data-part="name">` per part it draws differently, so that the
mock-ups of a product that is already built are drawn the way the product draws its components.

What a screen is (its items, actions, messages and blocks) is not decided here. The renderer hands every part the
values of the screen; a part decides only the markup around them.

The components the plugin knows are those a form and a list are made of. A product made of other things lists them
in `components.json` under a kind of its own, and draws each with a part of that name in `kit.html`. Without such a
part the component is drawn as a box that carries its name, so a screen can place it before anybody drew it.

    {{name}}            a value, escaped
    {{{name}}}          markup the renderer made (another part, an icon, the number of an item); a value that is
                        not such markup is escaped all the same, so a part cannot let text of a screen through as HTML
    {{#name}}..{{/name}}  for a list: once per entry, with the entry's values; otherwise: once when the value is set
    {{^name}}..{{/name}}  once when the value is not set or the list is empty

This file is the same in define-ui-design and write-screen-design-html (tools/kit_same.py checks it).
Standard library only.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path


class Safe(str):
    """Markup made by the renderer. Only this passes through {{{ }}} unescaped."""


# Every part, with the values it is given. A project's part may use these names and no others.
PARTS: dict[str, tuple[str, ...]] = {
    "icon": ("name",),
    "button": ("label", "style", "bare", "icon", "mark"),
    "input": ("type", "value", "placeholder", "disabled"),
    "joined": ("lead", "input"),
    "select": ("shown", "empty", "disabled", "open", "options", "label", "selected"),
    "textarea": ("value", "placeholder", "disabled"),
    "checks": ("type", "options", "label", "checked", "disabled"),
    "display": ("value",),
    "badge": ("value", "tone"),
    "link": ("value",),
    "field": ("label", "required", "mark", "control", "help", "error"),
    "field_check": ("mark", "control", "error"),
    "detail": ("label", "mark", "control"),
    "heading": ("text", "level", "note", "buttons"),
    "text": ("text", "muted"),
    "alert": ("text", "tone"),
    "breadcrumb": ("path", "label"),
    "tabs": ("tabs", "label", "current"),
    "toolbar": ("plain", "bare", "text", "parts", "field", "html"),
    "form": ("columns", "fields", "wide", "html"),
    "details": ("columns", "rows", "html"),
    "table": ("head", "label", "num", "mark", "sort", "rows", "cells", "html", "tree", "level", "twist", "actions",
              "actions_first", "actions_last", "actions_label"),
    "empty": ("text",),
    "area": ("name", "note", "height", "body"),
    "stage": ("ratio", "body"),
    "region": ("at", "width", "height", "name", "body"),
    "card": ("title", "ruled", "plain", "body", "fold", "fold_icon"),
    "actions": ("align", "buttons"),
    "pagination": ("arrows",),
    "modal": ("title", "note", "close", "close_icon", "width", "body"),
    "toast": ("text", "tone"),
    "dialog": ("text", "button"),
    "frame_top": ("size", "brand", "nav", "solid", "header", "user", "tabs", "tabs_add", "body", "label", "icon", "current",
                  "sub", "group", "group_icon", "menu", "bare", "down", "closable", "close_icon", "add_icon"),
    "frame_side": ("size", "brand", "logo", "brand_note", "nav", "solid", "header", "user", "user_initial", "user_note", "user_icon",
                   "menu_icon", "tabs", "tabs_add", "body", "label", "icon", "current", "sub", "group", "group_icon", "menu", "bare",
                   "down", "closable", "close_icon", "add_icon"),
    "frame_plain": ("size", "brand", "body"),
    "frame_bare": ("size", "body"),
    "frame_mobile": ("size", "brand", "nav", "body", "label", "icon", "current"),
}
# The components the plugin draws itself. Any other kind in components.json is a component of the project's own.
COMPONENTS = ("button", "link", "field", "input", "select", "textarea", "checkbox", "radio", "table", "card", "tabs",
              "alert", "toast", "badge", "modal", "pagination", "breadcrumb", "toolbar", "empty")
# What a part of the project's own is given whatever the component is: the name of the component, the label and the
# value of the item of the screen, its tone and whether it is read only. The rest is what the component says it takes.
OWN_GIVEN = ("name", "label", "value", "tone", "disabled")
# Drawn where a component of the project's own has no part yet.
OWN_DEFAULT = ('<div class="ui-own{{#tone}} ui-own--{{tone}}{{/tone}}"><span class="ui-own-name">{{name}}</span>'
               '{{#value}}<span class="ui-own-value">{{value}}</span>{{/value}}</div>')
OWN_KIND = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
# What a screen design calls its items and blocks: a kind of the project's own takes none of these names.
TAKEN = ("display", "password", "number", "date", "heading", "text", "form", "details", "actions", "area", "stage", "region")
# What a part of the project must still hold, so that nothing of the screen can be left out by a template.
NEEDS = {"button": ("mark",), "field": ("control", "mark", "label", "error"), "field_check": ("control", "mark"), "detail": ("control", "mark"),
         "joined": ("lead", "input"), "table": ("head", "rows", "cells", "html", "mark", "actions"), "card": ("body",), "modal": ("body",),
         "form": ("fields", "html"), "details": ("rows", "html"), "toolbar": ("parts", "html"), "actions": ("buttons",), "heading": ("text", "buttons"),
         "frame_top": ("body", "nav"), "frame_side": ("body", "nav"), "frame_plain": ("body",), "frame_bare": ("body",), "frame_mobile": ("body",),
         "select": ("shown",), "input": ("value",), "textarea": ("value",), "display": ("value",), "badge": ("value",), "link": ("value",),
         "alert": ("text",), "toast": ("text",), "dialog": ("text",), "text": ("text",), "empty": ("text",), "checks": ("options", "label"),
         "area": ("name", "body"), "stage": ("body",), "region": ("body",)}

_NAV = ('{{#nav}}{{#group}}<span class="ui-nav-group">{{group}}{{{group_icon}}}</span>{{/group}}{{^group}}'
        '<span class="ui-nav-item{{#sub}} is-sub{{/sub}}{{#current}} is-current{{/current}}">{{{icon}}}{{label}}</span>{{/group}}{{/nav}}')
_HEADER = ('{{#header}}{{#menu}}<span class="ui-button">{{{icon}}}{{label}}{{{down}}}</span>{{/menu}}{{^menu}}{{#bare}}'
           '<span class="ui-button ui-button--icon" title="{{label}}">{{{icon}}}</span>{{/bare}}{{^bare}}<span class="ui-muted">{{label}}</span>{{/bare}}{{/menu}}{{/header}}')
_TABS = ('{{#tabs}}<span class="ui-pagetab{{#current}} is-current{{/current}}">{{label}}{{#closable}}{{{close_icon}}}{{/closable}}</span>{{/tabs}}'
         '{{#tabs_add}}<span class="ui-spacer"></span><span class="ui-pagetab">{{{add_icon}}}</span>{{/tabs_add}}')
_TABLE_ACTIONS = '<td><div class="ui-row" style="flex-wrap:nowrap">{{{actions}}}</div></td>'

DEFAULT: dict[str, str] = {
    "icon": '<i class="ui-icon ui-icon--{{name}}"></i>',
    "button": ('<button class="ui-button{{#bare}} ui-button--icon{{/bare}}{{#style}} ui-button--{{style}}{{/style}}" type="button"'
               '{{#bare}} title="{{label}}"{{/bare}}>{{{mark}}}{{{icon}}}{{^bare}}{{label}}{{/bare}}</button>'),
    "input": '<input class="ui-input" type="{{type}}" value="{{value}}" placeholder="{{placeholder}}"{{#disabled}} disabled{{/disabled}}>',
    "joined": '<div class="ui-joined">{{{lead}}}{{{input}}}</div>',
    "select": ('<div class="ui-select-box"><div class="ui-select{{#empty}} is-empty{{/empty}}{{#disabled}} is-disabled{{/disabled}}{{#open}} is-open{{/open}}">'
               '<span class="ui-select-value">{{shown}}</span></div>{{#open}}<div class="ui-options">{{#options}}'
               '<div class="ui-option{{#selected}} is-selected{{/selected}}">{{label}}</div>{{/options}}</div>{{/open}}</div>'),
    "textarea": '<textarea class="ui-textarea" placeholder="{{placeholder}}"{{#disabled}} disabled{{/disabled}}>{{value}}</textarea>',
    "checks": ('<div class="ui-row">{{#options}}<label class="ui-check"><input type="{{type}}"{{#checked}} checked{{/checked}}'
               '{{#disabled}} disabled{{/disabled}}>{{label}}</label>{{/options}}</div>'),
    "display": "<div>{{value}}</div>",
    "badge": '<div><span class="ui-badge ui-badge--{{tone}}">{{value}}</span></div>',
    "link": '<div><a class="ui-link" href="#">{{value}}</a></div>',
    "field": ('<div class="ui-field{{#error}} is-error{{/error}}"><label class="ui-label">{{{mark}}}{{label}}{{#required}}<span class="ui-required">*</span>'
              '{{/required}}</label>{{{control}}}{{#error}}<span class="ui-error">{{error}}</span>{{/error}}{{^error}}{{#help}}'
              '<span class="ui-help">{{help}}</span>{{/help}}{{/error}}</div>'),
    "field_check": ('<div class="ui-field{{#error}} is-error{{/error}}"><div class="ui-row">{{{mark}}}{{{control}}}</div>'
                    '{{#error}}<span class="ui-error">{{error}}</span>{{/error}}</div>'),
    "detail": '<div class="ui-field"><span class="ui-label">{{{mark}}}{{label}}</span>{{{control}}}</div>',
    "heading": ('{{#buttons}}<div class="ui-row ui-row--between">{{/buttons}}{{#note}}<div>{{/note}}<h1 class="ui-h{{level}}">{{text}}</h1>'
                '{{#note}}<p class="ui-muted">{{note}}</p></div>{{/note}}{{#buttons}}<div class="ui-row">{{{buttons}}}</div></div>{{/buttons}}'),
    "text": '<p class="{{#muted}}ui-muted{{/muted}}">{{text}}</p>',
    "alert": '<div class="ui-alert{{#tone}} ui-alert--{{tone}}{{/tone}}">{{text}}</div>',
    "breadcrumb": '<div class="ui-breadcrumb">{{#path}}<span>{{label}}</span>{{/path}}</div>',
    "tabs": '<div class="ui-tabs">{{#tabs}}<span class="ui-tab{{#current}} is-current{{/current}}">{{label}}</span>{{/tabs}}</div>',
    "toolbar": ('<div class="ui-toolbar{{#plain}} ui-toolbar--plain{{/plain}}{{#bare}} ui-toolbar--bare{{/bare}}">{{#text}}<span class="ui-muted">{{text}}</span>'
                '<span class="ui-spacer"></span>{{/text}}{{#parts}}{{#field}}<div{{^bare}} style="flex:1; min-width:160px"{{/bare}}>{{{html}}}</div>{{/field}}'
                '{{^field}}{{{html}}}{{/field}}{{/parts}}</div>'),
    "form": ('<div class="ui-grid" style="--cols:{{columns}}">{{#fields}}{{#wide}}<div class="is-wide">{{/wide}}{{{html}}}{{#wide}}</div>{{/wide}}'
             '{{/fields}}</div>'),
    "details": '<div class="ui-grid" style="--cols:{{columns}}">{{#rows}}{{{html}}}{{/rows}}</div>',
    "table": ('<table class="ui-table"><thead><tr>{{#actions_first}}<th>{{actions_label}}</th>{{/actions_first}}{{#head}}'
              '<th class="{{#num}}is-num{{/num}}">{{{mark}}}{{{sort}}}{{label}}</th>{{/head}}{{#actions_last}}<th>{{actions_label}}</th>{{/actions_last}}'
              '</tr></thead><tbody>{{#rows}}<tr>{{#actions_first}}' + _TABLE_ACTIONS + '{{/actions_first}}{{#cells}}<td class="{{#num}}is-num{{/num}}">'
              '{{#tree}}<span class="ui-indent" style="--ui-level:{{level}}"></span><span class="ui-twist">{{{twist}}}</span>'
              '<span style="display:inline-block">{{/tree}}{{{html}}}{{#tree}}</span>{{/tree}}</td>{{/cells}}{{#actions_last}}' + _TABLE_ACTIONS
              + '{{/actions_last}}</tr>{{/rows}}</tbody></table>'),
    "empty": '<div class="ui-empty">{{text}}</div>',
    "area": ('<div class="ui-area"{{#height}} style="min-height:{{height}}px"{{/height}}><div class="ui-area-name">{{name}}</div>'
             '{{#note}}<div class="ui-area-note">{{note}}</div>{{/note}}{{{body}}}</div>'),
    "stage": '<div class="ui-stage" style="aspect-ratio:{{ratio}}">{{{body}}}</div>',
    "region": ('<div class="ui-region ui-region--{{at}}" style="{{#width}}width:{{width}};{{/width}}{{#height}}height:{{height}};{{/height}}">'
               '{{#name}}<div class="ui-region-name">{{name}}</div>{{/name}}{{{body}}}</div>'),
    "card": ('<div class="ui-card"><div class="ui-stack">{{#title}}<h2 class="ui-h2 ui-card-title{{#ruled}} is-ruled{{/ruled}}{{#plain}} is-plain{{/plain}}">'
             '{{title}}</h2>{{/title}}{{{body}}}{{#fold}}<div class="ui-fold">{{{fold_icon}}}</div>{{/fold}}</div></div>'),
    "actions": '<div class="ui-row{{#align}} ui-row--{{align}}{{/align}}">{{{buttons}}}</div>',
    "pagination": ('<div class="ui-row ui-row--end"><div class="ui-pagination"><span class="ui-page">‹</span>{{^arrows}}<span class="ui-page is-current">1</span>'
                   '<span class="ui-page">2</span><span class="ui-page">3</span>{{/arrows}}<span class="ui-page">›</span></div></div>'),
    "modal": ('<div class="ui-modal-backdrop" style="position:absolute; inset:0; align-items:flex-start"><div class="ui-modal"'
              '{{#width}} style="width:min(100%,{{width}}px)"{{/width}}><div class="ui-stack">{{#title}}{{#note}}<div>{{/note}}<h2 class="ui-h2">{{title}}</h2>'
              '{{#note}}<p class="ui-muted">{{note}}</p></div>{{/note}}{{/title}}{{#close}}<span class="ui-modal-close">{{{close_icon}}}</span>{{/close}}'
              '{{{body}}}</div></div></div>'),
    "toast": ('<div style="position:absolute; top:calc(var(--ui-header, 0px) + 16px); right:16px"><div class="ui-toast{{#tone}} ui-toast--{{tone}}{{/tone}}">'
              '{{text}}</div></div>'),
    "dialog": ('<div class="ui-modal-backdrop" style="position:absolute; inset:0; align-items:flex-start"><div class="ui-modal"><div class="ui-stack">'
               '<p>{{text}}</p><div class="ui-row ui-row--end"><button class="ui-button ui-button--primary" type="button">{{button}}</button></div>'
               '</div></div></div>'),
    "frame_top": ('<div class="ui ui-frame ui-frame--app" style="{{size}}"><div class="ui-header"><span class="ui-brand">{{brand}}</span><span class="ui-spacer"></span>'
                  + _HEADER + '{{#user}}<span class="ui-muted">{{user}}</span>{{/user}}</div><div class="ui-body"><nav class="ui-nav{{#solid}} ui-nav--solid{{/solid}}">'
                  + _NAV + '</nav><div class="ui-col">{{#tabs}}{{/tabs}}{{{body}}}</div></div></div>'),
    "frame_side": ('<div class="ui ui-frame ui-frame--app ui-frame--side" style="{{size}}"><div class="ui-side"><div class="ui-side-top"><span class="ui-logo">{{logo}}</span>'
                   '<span><span class="ui-brand">{{brand}}</span>{{#brand_note}}<span class="ui-brand-note">{{brand_note}}</span>{{/brand_note}}</span></div>'
                   '<nav class="ui-nav{{#solid}} ui-nav--solid{{/solid}}">' + _NAV + '</nav>{{#user}}<div class="ui-side-foot">{{{user_icon}}}<span>{{user}}'
                   '{{#user_note}}<span class="ui-brand-note">{{user_note}}</span>{{/user_note}}</span></div>{{/user}}</div><div class="ui-col"><div class="ui-header">'
                   '{{{menu_icon}}}<span class="ui-brand">{{brand}}</span><span class="ui-spacer"></span>' + _HEADER + '</div>{{{body}}}</div></div>'),
    "frame_plain": ('<div class="ui ui-frame ui-frame--plain" style="{{size}}"><div class="ui-header"><span class="ui-brand">{{brand}}</span></div>'
                    '<div class="ui-body">{{{body}}}</div></div>'),
    "frame_mobile": ('<div class="ui ui-frame ui-frame--mobile" style="{{size}}"><div class="ui-header"><span class="ui-brand">{{brand}}</span></div>'
                     '<div class="ui-body">{{{body}}}</div>{{#nav}}{{/nav}}</div>'),
}
# The open screens as tabs stand above the content in both app frames; the tab bar of a phone below it.
PAGE_TABS = '<div class="ui-pagetabs">' + _TABS + "</div>"
TAB_BAR = '<div class="ui-tabbar">{{#nav}}<span class="{{#current}}is-current{{/current}}">{{{icon}}}{{label}}</span>{{/nav}}</div>'
DEFAULT["frame_bare"] = '<div class="ui ui-frame ui-frame--bare" style="{{size}}">{{{body}}}</div>'
DEFAULT["frame_top"] = DEFAULT["frame_top"].replace("{{#tabs}}{{/tabs}}", "{{{page_tabs}}}")
DEFAULT["frame_side"] = DEFAULT["frame_side"].replace("</div>{{{body}}}</div></div>", "</div>{{{page_tabs}}}{{{body}}}</div></div>")
DEFAULT["frame_mobile"] = DEFAULT["frame_mobile"].replace("{{#nav}}{{/nav}}", "{{{tab_bar}}}")
PARTS["page_tabs"] = ("tabs", "tabs_add", "label", "current", "closable", "close_icon", "add_icon")
PARTS["tab_bar"] = ("nav", "label", "icon", "current")
DEFAULT["page_tabs"], DEFAULT["tab_bar"] = PAGE_TABS, TAB_BAR
for _name in ("frame_top", "frame_side"):
    PARTS[_name] += ("page_tabs",)
PARTS["frame_mobile"] += ("tab_bar",)

TOKEN = re.compile(r"\{\{\{\s*(\w+)\s*\}\}\}|\{\{\s*([#^/]?)\s*(\w+)\s*\}\}")
BANNED = ("<script", "<iframe", "<object", "<embed", "<link", "<style", "<base", "<meta", "javascript:", "@import", "</template")
BANNED_RE = re.compile(r"""\son\w+\s*=|(?:src|href|action|srcset)\s*=\s*["']?\s*(?!#)[a-z]+:|url\(\s*["']?\s*(?!data:image/)""", re.I)


def _parse(template: str) -> list:
    """The template as a tree: text, ('var', name, raw), ('section', name, inverted, children)."""
    root: list = []
    stack: list[tuple[str, list]] = [("", root)]
    at = 0
    for match in TOKEN.finditer(template):
        if match.start() > at:
            stack[-1][1].append(template[at:match.start()])
        at = match.end()
        raw, sign, name = match.group(1), match.group(2), match.group(3)
        if raw:
            stack[-1][1].append(("var", raw, True))
        elif sign in ("#", "^"):
            node = ("section", name, sign == "^", [])
            stack[-1][1].append(node)
            stack.append((name, node[3]))
        elif sign == "/":
            if len(stack) < 2 or stack[-1][0] != name:
                raise ValueError(f"{{{{/{name}}}}} closes nothing that is open")
            stack.pop()
        else:
            stack[-1][1].append(("var", name, False))
    if len(stack) > 1:
        raise ValueError(f"{{{{#{stack[-1][0]}}}}} is never closed")
    if at < len(template):
        root.append(template[at:])
    return root


def _find(scopes: list[dict], name: str):
    for scope in reversed(scopes):
        if name in scope:
            return scope[name]
    return None


def _walk(nodes: list, scopes: list[dict]) -> str:
    out = []
    for node in nodes:
        if isinstance(node, str):
            out.append(node)
        elif node[0] == "var":
            value = _find(scopes, node[1])
            text = "" if value is None or value is False else str(value)
            out.append(text if node[2] and isinstance(value, Safe) else html.escape(text, quote=True))
        else:
            value = _find(scopes, node[1])
            empty = value is None or value is False or value == "" or value == [] or value == 0
            if node[2]:
                out.append(_walk(node[3], scopes) if empty else "")
            elif isinstance(value, list):
                out.append("".join(_walk(node[3], scopes + [entry if isinstance(entry, dict) else {"label": entry}]) for entry in value))
            elif not empty:
                out.append(_walk(node[3], scopes))
    return "".join(out)


_TREES: dict[str, list] = {}


def part(kit: dict, which: str, /, **values) -> Safe:
    """One part, filled with the values of the screen. The result is markup of the renderer."""
    template = (kit or {}).get(which) or DEFAULT.get(which, OWN_DEFAULT)
    tree = _TREES.get(template)
    if tree is None:
        tree = _TREES[template] = _parse(template)
    return Safe(_walk(tree, [values]))


def icon(kit: dict, name) -> Safe:
    return part(kit, "icon", name=name) if name else Safe("")


def names_in(template: str) -> set[str]:
    return {match.group(1) or match.group(3) for match in TOKEN.finditer(template)}


def reserved(kind) -> bool:
    """Whether a kind is a name the plugin uses already, so that a component of the project's own cannot have it."""
    return kind in PARTS or kind in COMPONENTS or kind in TAKEN


def own_components(source: Path) -> dict[str, dict]:
    """The components a project defines itself: each entry of source/components.json whose kind the plugin does not
    draw. Only entries with a usable kind are returned; the common UI design says what is wrong with the others."""
    try:
        listed = json.loads((Path(source) / "components.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    found = {}
    for entry in listed if isinstance(listed, list) else []:
        kind = entry.get("kind") if isinstance(entry, dict) else None
        if isinstance(kind, str) and OWN_KIND.match(kind) and not reserved(kind) and kind not in found:
            found[kind] = entry
    return found


def own_names(entry: dict) -> set[str]:
    """Every name a part of this component may use: what each such part is given, what the component takes, and the
    names inside the lists of its sample (the entries of a list are read by name)."""
    names = set(OWN_GIVEN) | {str(name) for name in (entry.get("takes") if isinstance(entry.get("takes"), dict) else {})}
    for value in (entry.get("sample") if isinstance(entry.get("sample"), dict) else {}).values():
        for inner in value if isinstance(value, list) else []:
            if isinstance(inner, dict):
                names.update(str(name) for name in inner)
    return names


def own_values(entry: dict, given: dict | None) -> dict:
    """What a component of the project's own is handed besides the label and the value: only what it says it takes,
    so that nothing else of a screen reaches a part."""
    takes = entry.get("takes") if isinstance(entry.get("takes"), dict) else {}
    return {str(name): value for name, value in (given or {}).items() if name in takes and name not in OWN_GIVEN}


def read(source: Path) -> tuple[dict, list[str]]:
    """The parts a project gives in source/kit.html, with what is wrong with them. A part that is wrong is left out,
    so the default draws in its place and the error says why."""
    path = Path(source) / "kit.html"
    if not path.is_file():
        return {}, []
    text = path.read_text(encoding="utf-8")
    kit, errors = {}, []
    own = own_components(source)
    found = re.findall(r'<template\s+data-part="([^"]*)"\s*>(.*?)</template>', text, flags=re.S)
    if not found:
        errors.append('kit.html: holds one <template data-part="name">...</template> per part the project draws its own way; none was found')
    for name, body in found:
        body = body.strip()
        where = f"kit.html: part '{name}'"
        if name not in PARTS and name not in own:
            errors.append(f"{where} is not a part. Parts: {', '.join(sorted(PARTS))}. A component of the project's own is listed in "
                          "components.json under that kind first")
            continue
        if name in kit:
            errors.append(f"{where} is given twice")
            continue
        low = body.lower()
        bad = [word for word in BANNED if word in low] + (["an event handler, a link or an address that loads something"] if BANNED_RE.search(body) else [])
        if bad:
            errors.append(f"{where}: {', '.join(bad)} is not allowed. A part is markup and classes; it loads and runs nothing")
            continue
        try:
            _parse(body)
        except ValueError as error:
            errors.append(f"{where}: {error}")
            continue
        used = names_in(body)
        given = PARTS[name] if name in PARTS else tuple(sorted(own_names(own[name])))
        unknown = sorted(used - set(given))
        missing = sorted(set(NEEDS.get(name, ())) - used)
        if unknown:
            errors.append(f"{where} uses {', '.join(unknown)}, which this part is not given. It is given: {', '.join(given)}"
                          + ("" if name in PARTS else ". What else the component takes is named under 'takes' in components.json"))
        elif missing:
            errors.append(f"{where} leaves out {', '.join(missing)}. Without it something of the screen would not be drawn")
        else:
            kit[name] = body
    return kit, errors


def frame_class(spec: dict) -> str:
    """The class around a frame that has type or shape of its own: the style sheet carries the sizes of that surface
    under it. Empty for a frame that is drawn with the sizes of the product."""
    own = any(isinstance(spec.get(name), dict) and spec[name] for name in ("font", "shape"))
    return f"ui-on-{spec.get('key')}" if own and re.match(r"^[a-z][a-z0-9_]*$", str(spec.get("key") or "")) else ""


def nav_entries(frame: dict) -> list[dict]:
    """The menu of a frame, flat: every entry as {'label', 'icon', 'group'}. An entry of the source is a text, an object
    with 'label' and 'icon', or a group ({'group': name, 'items': [entries]})."""
    out = []
    for entry in frame.get("nav") or []:
        if isinstance(entry, dict) and "group" in entry:
            for inner in entry.get("items") or []:
                one = inner if isinstance(inner, dict) else {"label": inner}
                out.append({"label": str(one.get("label") or ""), "icon": one.get("icon"), "group": str(entry["group"])})
        else:
            one = entry if isinstance(entry, dict) else {"label": entry}
            out.append({"label": str(one.get("label") or ""), "icon": one.get("icon"), "group": ""})
    return out


def frame(kit: dict, spec: dict, current: str, body: str, size: str, brand: str = "") -> Safe:
    """A screen inside its frame."""
    kind = spec.get("kind")
    brand = str(brand or spec.get("brand") or spec.get("name") or "")
    entries = nav_entries(spec)
    main = Safe(f'<main class="ui-main">{body}</main>')
    if kind == "plain":
        return part(kit, "frame_plain", size=size, brand=brand, body=main)
    if kind == "bare":     # nothing but the screen: a display, a full-screen surface, a window without the product's menus
        return part(kit, "frame_bare", size=size, body=main)
    if kind == "mobile":
        nav = [{"label": entry["label"], "icon": icon(kit, entry["icon"]), "current": entry["label"] == current} for entry in entries]
        return part(kit, "frame_mobile", size=size, brand=brand, body=main, nav=nav, tab_bar=part(kit, "tab_bar", nav=nav) if nav else Safe(""))
    nav, group = [], None
    for entry in entries:
        if entry["group"] != group:
            group = entry["group"]
            if group:
                nav.append({"group": group, "group_icon": icon(kit, "down")})
        nav.append({"group": "", "label": entry["label"], "icon": icon(kit, entry["icon"]), "current": entry["label"] == current, "sub": bool(group)})
    header = []
    for entry in spec.get("header") or []:
        one = entry if isinstance(entry, dict) else {"label": entry}
        header.append({"label": str(one.get("label") or ""), "icon": icon(kit, one.get("icon")), "menu": bool(one.get("menu")),
                       "bare": bool(one.get("icon")) and not one.get("menu"), "down": icon(kit, "down")})
    tabs = []
    if spec.get("page_tabs"):
        first = entries[0]["label"] if entries else ""
        opened = spec["page_tabs"] if isinstance(spec["page_tabs"], list) else [first]
        tabs = [{"label": name, "current": name == current, "closable": name == current and name != first, "close_icon": icon(kit, "close")}
                for name in dict.fromkeys([*map(str, opened), current]) if name]
    page_tabs = part(kit, "page_tabs", tabs=tabs, tabs_add=bool(spec.get("page_tabs_add")), add_icon=icon(kit, "plus")) if tabs else Safe("")
    user = str(spec.get("user") or "")
    shared = dict(size=size, brand=brand, nav=nav, solid=spec.get("current") == "solid", header=header, user=user, tabs=tabs,
                  tabs_add=bool(spec.get("page_tabs_add")), page_tabs=page_tabs, body=main)
    if spec.get("layout") == "side":
        return part(kit, "frame_side", logo=str(spec.get("logo") or brand[:1]), brand_note=str(spec.get("brand_note") or ""), user_initial=user[:1],
                    user_note=str(spec.get("user_note") or ""), user_icon=icon(kit, "user"), menu_icon=icon(kit, "menu"), **shared)
    return part(kit, "frame_top", **shared)
