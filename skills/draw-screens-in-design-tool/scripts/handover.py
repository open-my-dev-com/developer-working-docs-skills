#!/usr/bin/env python3
"""What to draw in a design tool from the screen design, and the record that the look of a screen now lives there.

    handover.py brief docs/design/screens [SCR-ID ...]     what to draw: tokens, components, every screen in each state
    handover.py status docs/design/screens                 where the look of each screen lives
    handover.py record docs/design/screens SCR-ID --tool Figma --ref LINK --files PICTURE... --by NAME --note TEXT
                       [--node STATE=ID ...]               the look of this screen was drawn in the tool and lives there from now on
    handover.py tool docs/design/screens --tool Figma [--file KEY] [--id NAME=ID ...]
                                                           where the project's drawings are in the tool: the file, the page,
                                                           the ids of shared things (variables, components), kept so that
                                                           nobody has to search the file for them again

Python 3.9 or later, standard library only. It reads the source of the screen design and of the common UI design and
writes nothing but the `design` entry and one history line of the screens named with `record`.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")


def menu_labels(nav: list) -> list:
    """The labels of a menu whose entries are texts, objects with 'label', or groups with 'items'."""
    out = []
    for entry in nav or []:
        if isinstance(entry, dict) and "group" in entry:
            out += [f"{entry['group']} > {label}" for label in menu_labels(entry.get("items") or [])]
        else:
            out.append(str(entry.get("label") if isinstance(entry, dict) else entry))
    return out


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def load(root: Path) -> dict:
    source = root / "source"
    if not source.is_dir():
        sys.exit(f"{root}: no screen design here (no source folder). Write the screens with write-screen-design-html first")
    project = read_json(source / "project.json", {}) or {}
    screens = []
    for path in sorted(source.glob("*/SCR-*.json")):
        screen = read_json(path)
        if isinstance(screen, dict) and screen.get("id"):
            screen["_path"] = path
            screens.append(screen)
    ui = None
    base = str(project.get("ui_root") or "docs/design/ui")
    for candidate in (Path(base), root / base, root.parent / "ui", *(up / base for up in list(root.resolve().parents)[:4])):
        if (candidate / "source").is_dir():
            ui = candidate / "source"
            break
    return {"project": project, "screens": screens,
            "tokens": read_json(ui / "tokens.json", {}) if ui else {}, "components": read_json(ui / "components.json", []) if ui else [],
            "frames": read_json(ui / "frames.json", []) if ui else [], "ui": ui}


def pick(data: dict, idents: list[str]) -> list[dict]:
    if not idents:
        return data["screens"]
    known = {str(screen["id"]): screen for screen in data["screens"]}
    missing = [ident for ident in idents if ident not in known]
    if missing:
        sys.exit("not a screen of this design: " + ", ".join(missing))
    return [known[ident] for ident in idents]


def where_look_is(screen: dict) -> str:
    design = screen.get("design") if isinstance(screen.get("design"), dict) else None
    if not design:
        return "mock-up of this design"
    said = str(design.get("tool") or design.get("source") or "design tool")
    handed = design.get("handed_over") if isinstance(design.get("handed_over"), dict) else {}
    return said + (f", since {handed.get('on')}" if handed.get("on") else "") + (f"  {design.get('ref')}" if design.get("ref") else "")


def pairs(values, what: str) -> dict:
    found = {}
    for value in values or []:
        name, mark, ident = str(value).partition("=")
        if not mark or not name.strip() or not ident.strip():
            sys.exit(f"{value}: write {what} as NAME=ID")
        found[name.strip()] = ident.strip()
    return found


def flat(blocks, depth=0):
    for block in blocks or []:
        if isinstance(block, dict):
            yield depth, block
            yield from flat(block.get("blocks"), depth + 1)
            for name, inner in (block.get("panels") or {}).items() if isinstance(block.get("panels"), dict) else []:
                yield depth + 1, {"type": "panel", "title": name}
                yield from flat(inner, depth + 2)


def brief_screen(screen: dict, shared: dict) -> list[str]:
    items = {str(item.get("key")): item for item in screen.get("items") or [] if isinstance(item, dict)}
    actions = {str(action.get("key")): action for action in screen.get("actions") or [] if isinstance(action, dict)}
    messages = {**shared, **{str(entry.get("key")): entry for entry in screen.get("messages") or [] if isinstance(entry, dict)}}
    out = [f"## {screen['id']} {screen.get('name') or ''}".rstrip(), "",
           f"- look now: {where_look_is(screen)}", f"- frame: {screen.get('frame') or '(none)'}" + (f", current menu entry: {screen['nav']}" if screen.get("nav") else ""),
           f"- purpose: {screen.get('purpose') or ''}"]
    nodes = (screen.get("design") or {}).get("nodes") if isinstance(screen.get("design"), dict) else None
    if isinstance(nodes, dict) and nodes:
        out.append("- already in the tool, by state: " + ", ".join(f"{state} = {ident}" for state, ident in nodes.items()) + " (go to these ids; do not search the file)")
    out += ["", "### Blocks, top to bottom", ""]

    def item_line(key: str) -> str:
        item = items.get(key) or {}
        sample = item.get("sample") if item.get("sample") is not None else ", ".join(map(str, item.get("samples") or []))
        parts = [f"`{key}`", str(item.get("label") or ""), str(item.get("kind") or "")]
        if item.get("required"):
            parts.append("required")
        if item.get("options"):
            parts.append("options: " + ", ".join(map(str, item["options"])))
        if sample not in (None, ""):
            parts.append(f"shows: {sample}")
        return " | ".join(part for part in parts if part)

    def action_line(key: str) -> str:
        action = actions.get(key) or {}
        return f"`{key}` | {action.get('label') or ''} | button, {action.get('style') or 'default'}"

    for depth, block in flat(screen.get("layout")):
        pad = "  " * depth
        kind = str(block.get("type"))
        title = block.get("title") or block.get("text") or ""
        extra = f" (only in the states: {', '.join(map(str, block['in_states']))})" if block.get("in_states") else ""
        out.append(f"{pad}- {kind}" + (f": {title}" if title else "") + extra)
        for name in ("path", "tabs"):
            if block.get(name):
                out.append(f"{pad}  - {name}: {' > '.join(map(str, block[name]))}")
        for key in list(block.get("fields") or []) + list(block.get("items") or []) + list(block.get("columns") or []):
            out.append(f"{pad}  - item {item_line(str(key))}")
        for key in block.get("actions") or []:
            out.append(f"{pad}  - action {action_line(str(key))}")
        if block.get("message"):
            message = messages.get(str(block["message"])) or {}
            out.append(f"{pad}  - message `{block['message']}` ({message.get('tone') or 'info'}): {message.get('text') or ''}")
        if kind == "table":
            out.append(f"{pad}  - rows drawn: {block.get('rows') or 3}" + (f"; when empty: {block['empty_text']}" if block.get("empty_text") else ""))
    if not screen.get("layout"):
        out.append("- (no layout in the source: the look is not described here)")
    out += ["", "### States to draw", "", "- default: the blocks above, no message"]
    for state in screen.get("states") or []:
        if not isinstance(state, dict):
            continue
        parts = []
        for key in state.get("show") or []:
            message = messages.get(str(key)) or {}
            parts.append(f"message `{key}` shown as {message.get('where') or 'top'} ({message.get('tone') or 'info'}): {message.get('text') or ''}")
        for item, key in (state.get("errors") or {}).items():
            parts.append(f"error under item `{item}`: {(messages.get(str(key)) or {}).get('text') or key}")
        if state.get("empty"):
            parts.append("tables without rows")
        if state.get("tab"):
            parts.append(f"tab open: {state['tab']}")
        out.append(f"- `{state.get('key')}` {state.get('name') or ''}: " + ("; ".join(parts) if parts else "as the blocks marked for this state"))
    return out + [""]


def cmd_brief(args) -> int:
    data = load(Path(args.root))
    chosen = pick(data, args.screens)
    out = [f"# What to draw: {data['project'].get('title') or args.root}", "",
           "Taken from the source of the screen design and of the common UI design. Draw what is listed and nothing else; "
           "what is missing here is missing in the design and is asked, not invented.", ""]
    kept = data["project"].get("design_tool") if isinstance(data["project"].get("design_tool"), dict) else None
    if kept:
        out += ["## Where it is in the tool", "", f"- tool: {kept.get('tool')}" + (f", file: {kept['file']}" if kept.get("file") else "")]
        out += [f"- {name}: {ident}" for name, ident in (kept.get("ids") or {}).items()]
        out += ["", "Use these ids as they are. An id the tool no longer knows is reported to the user and corrected with `handover.py tool`; do not guess another.", ""]
    tokens = data["tokens"] if isinstance(data["tokens"], dict) else {}
    if tokens:
        out += ["## Tokens (common UI design)", ""]
        for name, value in (tokens.get("color") or {}).items():
            given = value if isinstance(value, dict) else {"value": value}
            out.append(f"- colour `{name}`: {given.get('value')}" + (f" (from: {given['from']})" if given.get("from") else " (proposed)"))
        font, shape = tokens.get("font") or {}, tokens.get("shape") or {}
        out += [f"- font: {font.get('family')}, body {font.get('size')} px", f"- corner radius {shape.get('radius')} px, spacing step {shape.get('space')} px", ""]
    else:
        out += ["## Tokens", "", "- no common UI design found: ask where colours and type come from before drawing", ""]
    if data["components"]:
        # A component of the project's own carries its name and what a screen gives it: the tool has no component of that kind yet.
        out += ["## Components in use, with the rule for each", ""] + [
            f"- {entry.get('kind')}" + (f" ({entry['name']})" if entry.get("name") else "") + f": {entry.get('use')}"
            + ("; takes " + ", ".join(f"{name} ({text})" for name, text in entry["takes"].items()) if isinstance(entry.get("takes"), dict) and entry["takes"] else "")
            for entry in data["components"] if isinstance(entry, dict)] + [""]
    if data["frames"]:
        out += ["## Frames", ""] + [f"- `{frame.get('key')}` ({frame.get('kind')}" + (f", {frame['width']} x {frame['height']} px" if frame.get("width") and frame.get("height") else "")
                                    + (", does not scroll" if frame.get("scroll") is False else "")
                                    + "".join(f", {part}.{name} {value} px" for part in ("font", "shape") if isinstance(frame.get(part), dict)
                                              for name, value in frame[part].items())
                                    + f"): {frame.get('name')}"
                                    + (f"; menu: {', '.join(menu_labels(frame['nav']))}" if frame.get("nav") else "") for frame in data["frames"] if isinstance(frame, dict)] + [""]
    shared = {str(entry.get("key")): entry for entry in data["project"].get("messages") or [] if isinstance(entry, dict)}
    for screen in chosen:
        out += brief_screen(screen, shared)
    print("\n".join(out))
    return 0


def cmd_status(args) -> int:
    data = load(Path(args.root))
    kept = data["project"].get("design_tool") if isinstance(data["project"].get("design_tool"), dict) else None
    if kept:
        print(f"tool: {kept.get('tool')}" + (f", file: {kept['file']}" if kept.get("file") else "") + f", ids kept: {len(kept.get('ids') or {})}")
    for screen in data["screens"]:
        nodes = (screen.get("design") or {}).get("nodes") if isinstance(screen.get("design"), dict) else None
        print(f"{screen['id']:<14} {str(screen.get('status') or 'draft'):<10} {where_look_is(screen)}" + (f"  [{len(nodes)} state id(s)]" if nodes else ""))
    return 0


def cmd_tool(args) -> int:
    root = Path(args.root)
    load(root)
    path = root / "source" / "project.json"
    project = read_json(path, {}) or {}
    kept = project.get("design_tool") if isinstance(project.get("design_tool"), dict) else {}
    kept["tool"] = args.tool.strip()
    if args.file:
        kept["file"] = args.file
    ids = dict(kept.get("ids") or {})
    ids.update(pairs(args.id, "an id"))
    for name in args.forget or []:
        ids.pop(name, None)
    if ids:
        kept["ids"] = ids
    else:
        kept.pop("ids", None)
    kept["checked"] = date.today().isoformat()
    project["design_tool"] = kept
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{kept['tool']}" + (f", file {kept['file']}" if kept.get("file") else "") + f": {len(ids)} id(s) kept in {path}")
    return 0


def cmd_record(args) -> int:
    data = load(Path(args.root))
    screen = pick(data, [args.screen])[0]
    path: Path = screen.pop("_path")
    if not args.ref and not args.files and not args.node:
        sys.exit("give --ref (the link to the frame or file in the tool), --files (pictures exported from it), or both")
    names = []
    for given in args.files or []:
        picture = Path(given)
        if not picture.is_file() or picture.suffix.lower() not in IMAGES:
            sys.exit(f"{given}: not a picture file ({', '.join(IMAGES)}). Export the frame from the tool; do not redraw it")
        target = path.parent / picture.name
        if picture.resolve() != target.resolve():
            if target.exists() and target.read_bytes() != picture.read_bytes() and not args.replace:
                sys.exit(f"{target} exists and differs. Give the new picture another name, or pass --replace when this one replaces it")
            shutil.copy2(picture, target)
        names.append(picture.name)
    old = screen.get("design") if isinstance(screen.get("design"), dict) else {}
    design = {"source": "figma" if args.tool.strip().lower() == "figma" else "image", "tool": args.tool.strip()}
    if args.ref:
        design["ref"] = args.ref
    if names:
        design["files"] = names
    elif old.get("files") and not args.files:
        design["files"] = old["files"]
    nodes = {**(old.get("nodes") or {}), **pairs(args.node, "the id of a state")}
    known = {"default"} | {str(state.get("key")) for state in screen.get("states") or [] if isinstance(state, dict)}
    unknown = [name for name in nodes if name not in known]
    if unknown:
        sys.exit(f"{screen['id']} has no state {', '.join(unknown)} (its states: {', '.join(sorted(known))})")
    if nodes:
        design["nodes"] = nodes
    design["handed_over"] = old.get("handed_over") or {"on": date.today().isoformat(), "by": args.by}
    if old.get("handed_over"):
        design["updated"] = {"on": date.today().isoformat(), "by": args.by}
    screen["design"] = design
    history = screen.setdefault("history", [])
    history.append({"date": date.today().isoformat(), "by": args.by, "kind": "change" if history else "new", "changes": [args.note]})
    path.write_text(json.dumps(screen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{screen['id']}: the look now lives in {design['tool']}" + (f" ({design['ref']})" if design.get("ref") else "")
          + (f"; pictures: {', '.join(names)}" if names else "; no picture: the document will show the link only"))
    print("  render the screen design again: the document shows the pictures of the tool in place of the mock-up")
    if screen.get("status") == "confirmed":
        print("  NOTE: this screen was confirmed with the mock-up. Tell the user; whether it is confirmed again with the new picture is theirs to say")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    brief = sub.add_parser("brief")
    brief.add_argument("root")
    brief.add_argument("screens", nargs="*")
    brief.set_defaults(run=cmd_brief)
    status = sub.add_parser("status")
    status.add_argument("root")
    status.set_defaults(run=cmd_status)
    record = sub.add_parser("record")
    record.add_argument("root")
    record.add_argument("screen")
    record.add_argument("--tool", required=True, help="the name of the design tool, for example Figma")
    record.add_argument("--ref", help="the link to the frame or file in the tool")
    record.add_argument("--files", nargs="*", help="pictures exported from the tool; copied beside the screen file")
    record.add_argument("--by", required=True, help="who handed the look over")
    record.add_argument("--note", required=True, help="the history line, in the language of the document")
    record.add_argument("--replace", action="store_true", help="a picture of the same name is replaced")
    record.add_argument("--node", action="append", help="STATE=ID: the id in the tool of the drawing of one state (default, or a state key); may be repeated")
    record.set_defaults(run=cmd_record)
    tool = sub.add_parser("tool")
    tool.add_argument("root")
    tool.add_argument("--tool", required=True)
    tool.add_argument("--file", help="the key or address of the file in the tool")
    tool.add_argument("--id", action="append", help="NAME=ID: something shared that will be needed again (the page, a variable collection, a component); may be repeated")
    tool.add_argument("--forget", action="append", help="NAME: an id that is no longer right")
    tool.set_defaults(run=cmd_tool)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
