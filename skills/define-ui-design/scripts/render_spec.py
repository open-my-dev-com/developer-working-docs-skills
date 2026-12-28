#!/usr/bin/env python3
"""Render the common UI design of a project from its JSON source.

    python3 render_spec.py docs/design/ui            # ui.css, ui.html (the guide) and ui.md
    python3 render_spec.py docs/design/ui --check    # validate only

Standard library only. The source is under <root>/source. ui.css is what every mock-up of the
project is drawn with: one set of colours, type and components, so that screens made on
different days by different people look like one product.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True                  # leave no cache files in the plugin's folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402
from kit import nav_entries  # noqa: E402

LABELS_DIR = Path(__file__).resolve().parent.parent / "labels"
STATUSES = ("draft", "confirmed")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEY = re.compile(r"^[a-z][a-z0-9_]*$")
COLORS = ("primary", "on_primary", "background", "surface", "text", "text_muted", "border", "danger", "success",
          "warning", "info")
# Pairs that carry text: foreground, background, and the least contrast WCAG 2 asks of body text.
PAIRS = (("text", "background"), ("text", "surface"), ("text_muted", "background"), ("text_muted", "surface"),
         ("on_primary", "primary"), ("primary", "background"), ("primary", "surface"), ("danger", "background"),
         ("danger", "surface"))
COMPONENTS = kit.COMPONENTS     # the kinds the plugin draws; any other kind is a component of the project's own
FRAMES = ("app", "plain", "bare", "mobile")
# The limits of the numbers are wide on purpose: they catch a slip of the hand (a size in another unit, a digit too
# many), and leave room for a display that is read from across a room and for one that is a few centimetres wide.
LIMITS = {"size": (6, 96), "radius": (0, 999), "space": (1, 48), "nav_width": (40, 1600), "header_height": (12, 480), "control_height": (10, 320)}
SURFACE = (16, 16000)           # the width and the height of a frame, in px
# The words the guide draws its components with. A project gives its own under 'sample' in project.json.
SAMPLE = ("title", "label", "value", "placeholder", "help", "long", "error", "info", "success", "warning", "save", "cancel", "delete", "more",
          "search", "option", "state", "amount", "done", "waiting", "failed", "new", "confirm", "confirm_text", "home", "empty", "brand", "user")
# The words whose built-in text says nothing about a product: without them the guide shows no word of the project.
SAMPLE_FIRST = ("title", "label", "value")


def plain(value) -> bool:
    """Whether a value handed to a part is text, a number or yes/no, or a list of those or of objects holding those."""
    one = lambda inner: isinstance(inner, (str, int, float, bool))
    if isinstance(value, list):
        return all(one(inner) or (isinstance(inner, dict) and all(one(deep) for deep in inner.values())) for inner in value)
    return one(value)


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


def inline(text) -> str:
    out = []
    for index, part in enumerate(str(text if text is not None else "").split("`")):
        out.append(f"<code>{html.escape(part)}</code>" if index % 2 else html.escape(part))
    return "".join(out)


def read_json(path: Path, default):
    _SOURCE_READ.append(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except ValueError as error:
        fail([f"{path}: not valid JSON ({error})"])


def rgb(value: str) -> tuple[int, int, int]:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def luminance(value: str) -> float:
    parts = []
    for channel in rgb(value):
        c = channel / 255
        parts.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a: str, b: str) -> float:
    """The WCAG 2 contrast ratio of two colours, from 1 (none) to 21."""
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def mix(a: str, b: str, share: float) -> str:
    """Colour a with the given share of colour b mixed in."""
    return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(rgb(a), rgb(b)))


def value_of(token) -> str:
    return str(token.get("value") if isinstance(token, dict) else token or "")


def load(root: Path) -> dict:
    source = root / "source"
    project = read_json(source / "project.json", None)
    if not isinstance(project, dict):
        fail([f"{source / 'project.json'} is missing or is not an object"])
    data = {"root": root, "project": project, "tokens": read_json(source / "tokens.json", {}),
            "components": read_json(source / "components.json", []), "frames": read_json(source / "frames.json", []),
            "extra": (source / "extra.css").read_text(encoding="utf-8") if (source / "extra.css").is_file() else "",
            "icons": read_json(source / "icons.json", None) if (source / "icons.json").is_file() else None}
    data["kit"], data["kit_errors"] = kit.read(source)
    # Questions and proposals that still wait are kept in the decision register; the source lists their ids.
    base = str(project.get("decisions_root") or "docs/decisions")
    data["register"] = {}
    for folder in (Path(base), root / base, *(up / base for up in list(root.resolve().parents)[:3]), root.parent / "decisions"):
        if (folder / "source").is_dir():
            for path in sorted((folder / "source").rglob("DEC-*.json")):
                item = read_json(path, None)
                if isinstance(item, dict) and item.get("id"):
                    data["register"][str(item["id"])] = item
            break
    return data


def listed(value, where: str = ""):
    """Every register id the source lists under 'decisions', with the place that lists it."""
    if isinstance(value, dict):
        own = str(value.get("kind") or value.get("key") or where)
        for ident in value.get("decisions") or []:
            yield str(ident), own
        for key, entry in value.items():
            if key != "decisions":
                yield from listed(entry, own if isinstance(entry, (dict, list)) and own else key)
    elif isinstance(value, list):
        for entry in value:
            yield from listed(entry, where)


def waiting(data: dict) -> list[tuple[dict, str]]:
    found = []
    for name in ("project", "tokens", "components", "frames"):
        for ident, where in listed(data[name], name):
            item = data["register"].get(ident)
            if item and item.get("status") == "waiting" and ident not in {entry["id"] for entry, _ in found}:
                found.append((item, where))
    return found


# Icons the mock-ups can draw: plain line drawings made for this skill, 24 by 24, drawn with the colour of the text.
# They stand for "an icon is here, for this"; they are not the icons of any product or library.
ICONS = {
    "menu": "M4 6h16M4 12h16M4 18h16", "home": "M3 11l9-8 9 8M5 10v10h14V10",
    "grid": "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
    "lock": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3", "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z",
    "clock": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 7v5l3 2",
    "user": "M12 11a4 4 0 1 0 0-8a4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0",
    "users": "M9 11a3.5 3.5 0 1 0 0-7a3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14.5a6 6 0 0 1 3.5 5.5",
    "tag": "M3 12V4h8l10 10-8 8zM7 8a1 1 0 1 0 2 0a1 1 0 0 0-2 0", "building": "M3 21V9l9-5 9 5v12zM8 21v-8h8v8M8 16h8",
    "box": "M3 8l9-5 9 5v8l-9 5-9-5zM3 8l9 5 9-5M12 13v8", "truck": "M2 6h11v10H2zM13 9h5l4 4v3h-9zM6 19a2 2 0 1 0 0-4a2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4a2 2 0 0 0 0 4z",
    "search": "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14zM16 16l5 5", "plus": "M12 5v14M5 12h14", "check": "M5 12l5 5 9-10",
    "close": "M6 6l12 12M18 6L6 18", "edit": "M4 20h4L19 9l-4-4L4 16zM13.5 6.5l4 4",
    "trash": "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6",
    "eye": "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6a3 3 0 0 0 0-6z",
    "pause": "M8 5v14M16 5v14", "play": "M7 4l13 8-13 8z", "bell": "M6 17v-6a6 6 0 0 1 12 0v6l2 2H4zM10 21h4",
    "moon": "M20 14A8 8 0 0 1 10 4a8 8 0 1 0 10 10z", "globe": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
    "down": "M6 9l6 6 6-6", "up": "M6 15l6-6 6 6", "left": "M15 6l-6 6 6 6", "right": "M9 6l6 6-6 6",
    "settings": "M12 9a3 3 0 1 0 0 6a3 3 0 0 0 0-6zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2",
    "download": "M12 4v11M7 11l5 5 5-5M4 20h16", "upload": "M12 16V5M7 9l5-5 5 5M4 20h16", "filter": "M3 5h18l-7 8v6l-4 2v-8z",
    "columns": "M4 4h16v16H4zM9 4v16M15 4v16", "calendar": "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4", "file": "M6 3h8l4 4v14H6zM14 3v4h4",
    "list": "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01", "image": "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4",
    "copy": "M8 8h12v12H8zM4 16V4h12", "refresh": "M20 11a8 8 0 0 0-14.5-4M4 4v4h4M4 13a8 8 0 0 0 14.5 4M20 20v-4h-4",
    "sort": "M8 9l4-4 4 4M8 15l4 4 4-4", "help": "M5 5h14v14H5zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 16.5h.01",
    "more": "M5 12h.01M12 12h.01M19 12h.01", "info": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 11v6M12 7.5h.01",
    "chart": "M4 20V4M4 20h16M8 16v-5M12 16V8M16 16v-3", "pin": "M12 21s-6-6-6-11a6 6 0 0 1 12 0c0 5-6 11-6 11zM12 8a2 2 0 1 0 0 4a2 2 0 0 0 0-4z",
}
LAYOUTS, CURRENTS = ("top", "side"), ("soft", "solid")


RULED = ("__WHICH__{margin:calc(var(--ui-space)*-5) calc(var(--ui-space)*-5) 0; padding:calc(var(--ui-space)*3) calc(var(--ui-space)*5); "
         "border-bottom:1px solid var(--ui-border); font-size:var(--ui-size); font-weight:600}\n")
# How a component looks in this product, where products differ. The default needs no entry.
LOOKS = {
    "card": {"ruled": RULED.replace("__WHICH__", ".ui .ui-card-title:not(.is-plain)")},
    "badge": {"solid": ".ui-badge{background:var(--ui-text); border-color:var(--ui-text); color:var(--ui-surface)}\n"
                       + "".join(f".ui-badge--{tone}{{background:var(--ui-{tone}); border-color:var(--ui-{tone}); color:#fff}}\n"
                                 for tone in ("success", "warning", "danger", "info"))},
    "modal": {"centered": ".ui .ui-modal-backdrop{align-items:center !important}\n"},
    "select": {"unfold": ".ui-select{--ui-select-arrow:var(--ui-icon-sort)}\n"},
    "table": {"boxed": ".ui-table{border:1px solid var(--ui-border); border-radius:var(--ui-radius); border-collapse:separate; border-spacing:0; overflow:hidden}\n"
                       ".ui-table th{background:__SHADE__; font-weight:500}\n.ui-table th,.ui-table td{vertical-align:middle}\n"
                       ".ui-table tbody tr:last-child td{border-bottom:0}\n"},
}


def extra_css(data: dict) -> str:
    """source/extra.css: rules of the product that the tokens and looks cannot express, added to the end of the style sheet."""
    text = str(data.get("extra") or "").strip()
    return f"/* source/extra.css */\n{text}\n" if text else ""


SHAPES = {"path": ("d",), "circle": ("cx", "cy", "r"), "ellipse": ("cx", "cy", "rx", "ry"), "rect": ("x", "y", "width", "height", "rx", "ry"),
          "line": ("x1", "y1", "x2", "y2"), "polyline": ("points",), "polygon": ("points",)}
ICON_NAME, SHAPE_VALUE = re.compile(r"^[a-z][a-z0-9-]{0,39}$"), re.compile(r"^[A-Za-z0-9 .,()+\-]*$")


def own_icons(data: dict) -> tuple[dict, list[str]]:
    """source/icons.json: the product's own icons, by name, as the shapes its icon library draws. Returns them as the
    inside of an SVG, with what is wrong. Only shapes and numbers are taken; nothing in the file can carry markup."""
    source, out, errors = data.get("icons"), {}, []
    if source is None:
        return out, errors
    icons = source.get("icons") if isinstance(source, dict) else None
    if not isinstance(icons, dict) or not source.get("from"):
        return out, ["icons.json: holds 'from' (the icon library of the product, with its version and licence) and 'icons' (name: shapes)"]
    box = source.get("view_box", 24)
    if source.get("style", "stroke") not in ("stroke", "fill") or not isinstance(box, (int, float)) or isinstance(box, bool) or not 8 <= box <= 2048:
        errors.append("icons.json: 'style' is stroke (drawn as lines; the default) or fill (drawn as filled shapes), and "
                      "'view_box' is the size of the square the library draws in (24 when left out)")
    for name, shapes in icons.items():
        if not ICON_NAME.match(str(name)) or not isinstance(shapes, list) or not shapes:
            errors.append(f"icons.json: {name}: a name is lowercase letters, digits and hyphens, and has a list of shapes")
            continue
        inside = ""
        for shape in shapes:
            tag, attrs = (shape[0], shape[1]) if isinstance(shape, list) and len(shape) == 2 else (None, None)
            if tag not in SHAPES or not isinstance(attrs, dict):
                errors.append(f"icons.json: {name}: a shape is [tag, attributes] with tag one of {', '.join(SHAPES)}")
                break
            kept = {key: str(value) for key, value in attrs.items() if key in SHAPES[tag] + ("transform", "fill-rule", "clip-rule")}
            if any(not SHAPE_VALUE.match(value) for value in kept.values()):
                errors.append(f"icons.json: {name}: a shape holds numbers and path commands only")
                break
            inside += f"%3C{tag} " + " ".join(f"{key}='{value}'" for key, value in kept.items()) + "/%3E"
        else:
            out[str(name)] = inside
    return out, errors


def icon_css(data: dict | None = None) -> str:
    """One class per icon. The drawing is a mask, so the icon takes the colour of the text around it. The product's own
    icons (source/icons.json) come after the built-in ones and replace those of the same name."""
    out = [".ui-icon{display:inline-block; flex:none; width:1.3em; height:1.3em; background:currentColor; vertical-align:-0.28em; "
           "-webkit-mask:var(--ui-i) center/contain no-repeat; mask:var(--ui-i) center/contain no-repeat}"]
    head = "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='{}' stroke-linecap='round' stroke-linejoin='round'%3E"
    for name, path in ICONS.items():
        out.append(f'.ui-icon--{name}{{--ui-i:url("data:image/svg+xml,{head.format(1.8)}%3Cpath d=\'{path}\'/%3E%3C/svg%3E")}}')
    own, _ = own_icons(data or {})
    settings = (data or {}).get("icons") or {}
    box = settings.get("view_box", 24)
    box = box if isinstance(box, (int, float)) and not isinstance(box, bool) and 8 <= box <= 2048 else 24
    width = settings.get("stroke_width", round(box / 16, 2))
    width = width if isinstance(width, (int, float)) and not isinstance(width, bool) and 0 < width <= box / 4 else round(box / 16, 2)
    paint = "fill='black'" if settings.get("style") == "fill" else f"fill='none' stroke='black' stroke-width='{width}' stroke-linecap='round' stroke-linejoin='round'"
    for name, inside in own.items():
        out.append(f".ui-icon--{name}{{--ui-i:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {box} {box}' {paint}%3E{inside}%3C/svg%3E\")}}")
    names = re.findall(r"^\.ui-icon--([a-z][a-z0-9-]*)\{--ui-i:(url\(.*\))\}$", "\n".join(out), flags=re.M)
    latest = dict(names)     # the product's drawing wins over the built-in one of the same name
    out.append(".ui{" + " ".join(f"--ui-icon-{name}:{value};" for name, value in latest.items()) + "}")
    return "\n".join(out) + "\n"


FRAME_SHAPE = ("radius", "space", "nav_width", "header_height", "control_height")


def frame_tokens_problems(key: str, frame: dict) -> list[str]:
    """What is wrong with the type and shape a frame gives for its own surface."""
    errors = []
    font, shape = frame.get("font"), frame.get("shape")
    number = lambda value, name: isinstance(value, (int, float)) and not isinstance(value, bool) and LIMITS[name][0] <= value <= LIMITS[name][1]
    if font is not None and not (isinstance(font, dict) and list(font) == ["size"] and number(font["size"], "size")):
        errors.append(f"frames.json: {key}: 'font' of a frame gives the size of body text on that surface: {{\"size\": px}}, between "
                      f"{LIMITS['size'][0]} and {LIMITS['size'][1]}. The typeface is the product's and stays in tokens.json")
    if shape is not None and not (isinstance(shape, dict) and shape and all(name in FRAME_SHAPE and number(value, name) for name, value in shape.items())):
        errors.append(f"frames.json: {key}: 'shape' of a frame gives what differs on that surface, in px: {', '.join(FRAME_SHAPE)}, "
                      "within the limits tokens.json has for them")
    return errors


def frame_tokens(tokens: dict, frame: dict) -> tuple[dict, dict] | None:
    """The type and shape one frame is drawn with, when it has its own: (font, shape). A frame that gives its own size
    of type no longer takes the width of the menu and the heights from the product: they follow its type unless it
    gives them too."""
    if not kit.frame_class(frame):
        return None
    own_font = frame.get("font") if isinstance(frame.get("font"), dict) else {}
    own_shape = frame.get("shape") if isinstance(frame.get("shape"), dict) else {}
    font = dict(tokens["font"], **own_font)
    shape = {name: value for name, value in tokens["shape"].items()
             if name in ("radius", "space") or (name in FRAME_SHAPE and "size" not in own_font)}
    shape.update(own_shape)
    return font, shape


RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def with_frames(data: dict, base: str) -> str:
    """The style sheet of the product with the rules of each frame that has type or shape of its own. The sheet is made
    again with the sizes of the frame, and a rule that came out differently is put right after the rule of the product,
    under the class of the frame. It stands where the rule of the product stands and weighs the same (the class is
    inside :where), so a rule further down, such as the one of a primary button, still wins over it."""
    sheets = []
    for frame in data.get("frames") or []:
        own = frame_tokens(data["tokens"], frame) if isinstance(frame, dict) else None
        if own is not None:
            sheets.append((kit.frame_class(frame), RULE.findall(core_css(data, *own))))
    if not sheets:
        return base
    out, last = [], 0
    for index, rule in enumerate(RULE.finditer(base)):
        out.append(base[last:rule.end()])
        last = rule.end()
        selector = re.sub(r"/\*.*?\*/", "", rule.group(1), flags=re.S).strip()
        for under, rules in sheets:
            if index < len(rules) and rules[index][1] != rule.group(2):
                out.append("\n" + ",".join(f":where(.{under}) {part.strip()}" for part in selector.split(",")) + "{" + rules[index][1] + "}")
    return "".join(out) + base[last:]


def own_problems(kind: str, entry: dict) -> list[str]:
    """What is wrong with a component of the project's own: it needs a name, and what it takes and its sample must agree."""
    where, errors = f"components.json: {kind}", []
    if not entry.get("name") or not isinstance(entry["name"], str):
        errors.append(f"{where}: is not a component the plugin draws ({', '.join(COMPONENTS)}), so it is one of the project's own: "
                      "it needs 'name', what people call it")
    takes = entry.get("takes", {})
    if not isinstance(takes, dict) or any(not KEY.match(str(name)) or name in kit.OWN_GIVEN or not isinstance(text, str) or not text
                                           for name, text in takes.items()):
        errors.append(f"{where}: 'takes' names what a screen gives this component besides its label and value: a lowercase name with a "
                      f"text saying what it is. {', '.join(kit.OWN_GIVEN)} are given to every component and are not listed")
        takes = {}
    sample = entry.get("sample", {})
    if not isinstance(sample, dict) or any(name not in takes and name not in ("label", "value", "tone", "disabled") for name in sample):
        errors.append(f"{where}: 'sample' is what the guide draws the component with: 'label', 'value', 'tone', 'disabled' and what it "
                      "names under 'takes'")
    elif any(not plain(value) for value in sample.values()):
        errors.append(f"{where}: a value of 'sample' is a text, a number, true or false, or a list of those or of objects that hold those")
    if entry.get("look") is not None:
        errors.append(f"{where}: 'look' is for a component the plugin draws; this one is drawn by its part in kit.html")
    return errors


def validate(data: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    project, tokens = data["project"], data["tokens"]
    for name in ("title", "lang", "summary"):
        if not project.get(name):
            errors.append(f"project.json: '{name}' is required")
    if project.get("status") not in STATUSES:
        errors.append(f"project.json: 'status' must be one of {', '.join(STATUSES)}")
    if project.get("status") == "confirmed" and not (project.get("confirmed_by") and DATE.match(str(project.get("confirmed_on", "")))):
        errors.append("project.json: a confirmed design needs 'confirmed_by' and 'confirmed_on'")
    for number, entry in enumerate(project["basis"] if isinstance(project.get("basis"), list) else [], 1):
        if not isinstance(entry, dict) or not entry.get("what"):
            errors.append(f"project.json basis[{number}]: an object with 'what' and, when there is one, 'ref'")
    if not isinstance(project.get("basis"), list) or not project["basis"]:
        errors.append("project.json: 'basis' lists what the design rests on (a brand guide, a Figma file, an existing "
                      "product, or 'nothing given: proposed by ...'), each with 'what' and, when there is one, 'ref'")
    shown_on = project.get("shown_on")
    if shown_on is None:
        warnings.append("project.json: 'shown_on' says what the product is shown on and how it is operated, one entry per surface: 'what' "
                        "(the surface, its size, from how far it is read) and 'operated_by'. The sizes of type and controls and the "
                        "frames follow from it. Ask the user; do not take a desk and a pointer for granted")
    elif not isinstance(shown_on, list) or not shown_on or any(
            not isinstance(entry, dict) or not entry.get("what") or not isinstance(entry.get("operated_by", ""), str) for entry in shown_on):
        errors.append("project.json: 'shown_on' lists each surface the product is shown on: an object with 'what' (the surface, its size, "
                      "from how far it is read) and 'operated_by' (how a person operates it, or that nobody does)")
    sample = project.get("sample")
    if sample is None:
        warnings.append("project.json: 'sample' is missing, so the guide draws its components with words that belong to no product. "
                        f"Take words from the requirements and screens of this project ({', '.join(SAMPLE_FIRST)} first), show them to "
                        "the user, and write them there")
    elif not isinstance(sample, dict) or any(name not in SAMPLE or not isinstance(text, str) or not text.strip() for name, text in sample.items()):
        errors.append(f"project.json: 'sample' gives the words the guide draws its components with, a text for each of: {', '.join(SAMPLE)}")
    elif not all(name in sample for name in SAMPLE_FIRST):
        warnings.append(f"project.json: 'sample' leaves out {', '.join(name for name in SAMPLE_FIRST if name not in sample)}, so the guide "
                        "shows a word of no product in its place")
    if not isinstance(tokens, dict):
        return errors + ["tokens.json: must hold an object"], warnings
    colors = tokens.get("color") if isinstance(tokens.get("color"), dict) else {}
    for name in COLORS:
        if not HEX.match(value_of(colors.get(name))):
            errors.append(f"tokens.json: color.{name} is a colour as #rrggbb"
                          + (", with 'from' saying where it is taken from" if name in ("primary", "text") else ""))
    for name, token in colors.items():
        if name not in COLORS and not (KEY.match(name) and HEX.match(value_of(token))):
            errors.append(f"tokens.json: color.{name}: an extra colour has a lowercase name and a #rrggbb value")
    font = tokens.get("font") if isinstance(tokens.get("font"), dict) else {}
    if not font.get("family"):
        errors.append("tokens.json: font.family is required: the font stack, as it would be written in CSS")
    size = font.get("size")
    if not isinstance(size, (int, float)) or isinstance(size, bool) or not LIMITS["size"][0] <= size <= LIMITS["size"][1]:
        errors.append(f"tokens.json: font.size is the size of body text in px, between {LIMITS['size'][0]} and {LIMITS['size'][1]}: "
                      "what is read at the distance the product is read from")
    shape = tokens.get("shape") if isinstance(tokens.get("shape"), dict) else {}
    for name in ("radius", "space"):
        number, (low, high) = shape.get(name), LIMITS[name]
        if not isinstance(number, (int, float)) or isinstance(number, bool) or not low <= number <= high:
            errors.append(f"tokens.json: shape.{name} is a number of px between {low} and {high}"
                          + (" (the step every gap and padding is a multiple of)" if name == "space" else ""))
    for name in ("nav_width", "header_height", "control_height"):
        number, (low, high) = shape.get(name), LIMITS[name]
        if number is not None and (not isinstance(number, (int, float)) or isinstance(number, bool) or not low <= number <= high):
            errors.append(f"tokens.json: shape.{name}, when given, is a number of px between {low} and {high}; leave it out "
                          "and it is derived from font.size")
    for part, names in (("font", ("family", "size")), ("shape", ("radius", "space", "nav_width", "header_height", "control_height"))):
        source = tokens[part].get("from") if isinstance(tokens.get(part), dict) else None
        if source is None or (part == "font" and isinstance(source, str)):
            continue
        if not isinstance(source, dict) or any(name not in names or not isinstance(text, str) for name, text in source.items()):
            errors.append(f"tokens.json: {part}.from says where each value was taken from: an object with a text per value "
                          f"({', '.join(names)})" + ("; a plain text is about font.family" if part == "font" else ""))
    if not errors:
        for front, back in PAIRS:
            ratio = contrast(value_of(colors[front]), value_of(colors[back]))
            if ratio < 4.5:
                warnings.append(f"tokens.json: {front} on {back} has a contrast of {ratio:.2f}:1; WCAG 2 asks 4.5:1 of "
                                "body text. Tell the user; it is theirs to accept or change")
    components = data["components"]
    if not isinstance(components, list) or not components:
        errors.append("components.json: lists the components the screens of this project use")
    seen = set()
    for entry in components if isinstance(components, list) else []:
        kind = entry.get("kind") if isinstance(entry, dict) else None
        own = isinstance(kind, str) and kind not in COMPONENTS
        if kind in seen or not isinstance(kind, str) or (own and (not kit.OWN_KIND.match(kind) or kit.reserved(kind))):
            errors.append(f"components.json: {kind}: 'kind' is one of {', '.join(COMPONENTS)}, or the name of a component of the project's "
                          "own (lowercase letters, digits and _; not a name a screen design uses already, such as "
                          f"{', '.join(kit.TAKEN[:4])}), each once")
            continue
        seen.add(kind)
        if not entry.get("use"):
            errors.append(f"components.json: {kind}: 'use' says when this component is used in this product")
        if own:
            errors += own_problems(kind, entry)
            continue
        if any(name in entry for name in ("takes", "sample")):
            errors.append(f"components.json: {kind}: 'takes' and 'sample' belong to a component of the project's own; this one is drawn "
                          "by the plugin, with the words of 'sample' in project.json")
        if entry.get("look") is not None and entry["look"] not in LOOKS.get(kind, {}):
            errors.append(f"components.json: {kind}: 'look' is " + (" or ".join(LOOKS[kind]) if kind in LOOKS else "not known for this component")
                          + "; only " + ", ".join(f"{name} ({', '.join(LOOKS[name])})" for name in LOOKS) + " have one")
    errors += own_icons(data)[1] + list(data.get("kit_errors") or [])
    extra = str(data.get("extra") or "")
    for bad in ("@import", "url(", "</", "expression(", "javascript:"):
        if bad in extra.lower():
            errors.append(f"extra.css: '{bad}' is not allowed: the style sheet loads nothing and holds only rules for the .ui classes")
    for selector in re.findall(r"(?:^|\})\s*([^{}@]+)\{", re.sub(r"/\*.*?\*/", "", extra, flags=re.S)):
        if not all(part.strip().startswith(".ui") for part in selector.split(",")):
            errors.append(f"extra.css: '{selector.strip()}': every selector starts with a .ui class, so that the rule cannot "
                          "reach the document around the mock-up")
    frames = data["frames"]
    if not isinstance(frames, list) or not frames:
        errors.append("frames.json: lists the page frames the screens are placed in")
    keys = set()
    for frame in frames if isinstance(frames, list) else []:
        key = frame.get("key") if isinstance(frame, dict) else None
        if not KEY.match(str(key or "")) or key in keys:
            errors.append(f"frames.json: {key}: 'key' is lowercase and used once")
            continue
        keys.add(key)
        if frame.get("kind") not in FRAMES or not frame.get("name") or not frame.get("use"):
            errors.append(f"frames.json: {key}: needs 'kind' ({', '.join(FRAMES)}), 'name' and 'use'")
        if frame.get("kind") == "app" and not isinstance(frame.get("nav"), list):
            errors.append(f"frames.json: {key}: an app frame lists its menu in 'nav'")
        size = [frame.get(name) for name in ("width", "height")]
        if size != [None, None] and any(not isinstance(number, int) or isinstance(number, bool) or not SURFACE[0] <= number <= SURFACE[1]
                                        for number in size):
            errors.append(f"frames.json: {key}: 'width' and 'height' are the size of the surface in px, whole numbers between {SURFACE[0]} "
                          f"and {SURFACE[1]}, given together; leave both out and the size follows from the kind of frame")
        errors += frame_tokens_problems(str(key), frame)
        if frame.get("scroll") not in (None, True, False) or (frame.get("scroll") is False and size == [None, None]):
            errors.append(f"frames.json: {key}: 'scroll' is false for a surface that shows only what fits (it does not scroll), and such a "
                          "frame gives its 'width' and 'height'")
        shows = frame.get("sample")
        if shows is not None and not (isinstance(shows, dict) and all(name in ("title", "components") for name in shows)
                                      and isinstance(shows.get("title", ""), str) and isinstance(shows.get("components", []), list)
                                      and all(isinstance(kind, str) and kind in seen for kind in shows.get("components", []))):
            errors.append(f"frames.json: {key}: 'sample' says what the picture of this frame shows: 'title', and 'components', a list of "
                          "kinds that components.json lists")
        if not isinstance(frame.get("nav") or [], list):
            continue
        flat = []
        for entry in frame.get("nav") or []:
            inner = entry.get("items") if isinstance(entry, dict) and "group" in entry else [entry]
            if not isinstance(inner, list) or not inner or (isinstance(entry, dict) and "group" in entry and not entry.get("group")):
                errors.append(f"frames.json: {key}: a menu group has a name in 'group' and its entries in 'items'")
                continue
            flat += inner
        for entry in flat:
            if not (isinstance(entry, str) and entry) and not (isinstance(entry, dict) and entry.get("label") and "group" not in entry):
                errors.append(f"frames.json: {key}: a menu entry is a text, or an object with 'label' and, when it has one, 'icon'; "
                              "a group holds entries, not groups")
        labels_seen = [entry["label"] for entry in nav_entries(frame)]
        if len(labels_seen) != len(set(labels_seen)):
            errors.append(f"frames.json: {key}: a menu entry is named once; screens name the current entry by its label")
        used = [entry["icon"] for entry in nav_entries(frame)] + [entry.get("icon") for entry in frame.get("header") or [] if isinstance(entry, dict)]
        for name in used:
            if name is not None and name not in ICONS and name not in own_icons(data)[0]:
                errors.append(f"frames.json: {key}: icon '{name}' is not one of {', '.join(sorted(set(ICONS) | set(own_icons(data)[0])))}")
        if frame.get("layout", "top") not in LAYOUTS or frame.get("current", "soft") not in CURRENTS:
            errors.append(f"frames.json: {key}: 'layout' is {' or '.join(LAYOUTS)} (side: the menu runs from the top of the page with "
                          f"the brand above it), 'current' is {' or '.join(CURRENTS)} (how the current menu entry is marked)")
        tabs = frame.get("page_tabs")
        if tabs is not None and not isinstance(tabs, bool) and not (isinstance(tabs, list) and all(isinstance(name, str) and name for name in tabs)):
            errors.append(f"frames.json: {key}: 'page_tabs' is true, or the list of screens shown as open besides the current one")
        if not isinstance(frame.get("header") or [], list) or any(
                not (isinstance(entry, str) and entry) and not (isinstance(entry, dict) and entry.get("label")) for entry in frame.get("header") or []):
            errors.append(f"frames.json: {key}: 'header' lists what stands at the right of the header: a text, or an object with "
                          "'label' and 'icon'")
    for name in ("project", "tokens", "components", "frames"):
        for ident, where in listed(data[name], name):
            item = data["register"].get(ident)
            if item is None:
                errors.append(f"{name}.json: {where}: {ident} is not in the decision register")
            elif item.get("status") in ("rejected", "withdrawn"):
                errors.append(f"{name}.json: {where}: {ident} was {item['status']}; take out what it proposed")
    if project.get("status") == "confirmed" and waiting(data):
        errors.append("project.json: confirmed, but these still wait in the decision register: "
                      + ", ".join(item["id"] for item, _ in waiting(data)))
    return errors, warnings


def in_style(css: str) -> str:
    """CSS as it may stand inside a style element: a value from the source cannot close the element."""
    return css.replace("</", "<\\/")


def build_css(data: dict) -> str:
    """The style sheet every mock-up of the project uses. Class names are a fixed contract. After the rules of the
    product come those of each frame that has type or shape of its own, then the rules the project wrote itself."""
    tokens = data["tokens"]
    return with_frames(data, core_css(data, tokens["font"], tokens["shape"])) + icon_css(data) + extra_css(data)


def core_css(data: dict, font: dict, shape: dict) -> str:
    """The rules that follow from the colours and from one size of type and one shape."""
    tokens = data["tokens"]
    color = {name: value_of(token) for name, token in tokens["color"].items()}
    size, space, radius = font["size"], shape["space"], shape["radius"]
    header, nav = round(shape.get("header_height") or size * 3.6), round(shape.get("nav_width") or size * 14)
    control = round(shape.get("control_height") or size * 2.5)
    looks = {entry.get("kind"): entry.get("look") for entry in data.get("components") or [] if isinstance(entry, dict)}
    shade = mix(color["surface"], color["text"], 0.04)
    extra = "".join(f" --ui-{name.replace('_', '-')}:{value};" for name, value in color.items() if name not in COLORS)
    return f"""/* Generated from docs/design/ui/source by define-ui-design. Do not edit: change the source and render again. */
.ui{{--ui-primary:{color['primary']}; --ui-primary-hover:{mix(color['primary'], '#000000', 0.14)};
  --ui-primary-soft:{mix(color['background'], color['primary'], 0.10)}; --ui-on-primary:{color['on_primary']};
  --ui-bg:{color['background']}; --ui-surface:{color['surface']}; --ui-text:{color['text']}; --ui-muted:{color['text_muted']};
  --ui-border:{color['border']}; --ui-danger:{color['danger']}; --ui-success:{color['success']}; --ui-warning:{color['warning']};
  --ui-info:{color['info']}; --ui-danger-soft:{mix(color['background'], color['danger'], 0.10)};
  --ui-success-soft:{mix(color['background'], color['success'], 0.12)}; --ui-warning-soft:{mix(color['background'], color['warning'], 0.16)};
  --ui-info-soft:{mix(color['background'], color['info'], 0.10)};{extra}
  --ui-size:{size}px; --ui-space:{space}px; --ui-radius:{radius}px; --ui-header:{header}px;
  font-family:{font['family']}; font-size:var(--ui-size); line-height:1.5; color:var(--ui-text); background:var(--ui-bg)}}
.ui *,.ui *::before,.ui *::after{{box-sizing:border-box}}
.ui h1,.ui h2,.ui h3,.ui p{{margin:0}}
.ui-h1{{font-size:{round(size * 1.6)}px; line-height:1.3; font-weight:700}}
.ui-h2{{font-size:{round(size * 1.25)}px; line-height:1.35; font-weight:700}}
.ui-muted{{color:var(--ui-muted)}} .ui-small{{font-size:{round(size * 0.86)}px}}
.ui-stack{{display:flex; flex-direction:column; gap:calc(var(--ui-space)*4)}}
.ui-row{{display:flex; flex-wrap:wrap; align-items:center; gap:calc(var(--ui-space)*2)}}
.ui-row--end{{justify-content:flex-end}} .ui-row--between{{justify-content:space-between}}
.ui-grid{{display:grid; gap:calc(var(--ui-space)*4); grid-template-columns:repeat(var(--cols,2),minmax(0,1fr))}}
.ui-button{{display:inline-flex; align-items:center; justify-content:center; gap:var(--ui-space); min-height:{control}px;
  padding:0 calc(var(--ui-space)*4); border:1px solid var(--ui-border); border-radius:var(--ui-radius); background:var(--ui-surface);
  color:var(--ui-text); font:inherit; font-weight:600; cursor:pointer; white-space:nowrap}}
.ui-button--primary{{background:var(--ui-primary); border-color:var(--ui-primary); color:var(--ui-on-primary)}}
.ui-button--primary:hover{{background:var(--ui-primary-hover)}}
.ui-button--danger{{background:var(--ui-danger); border-color:var(--ui-danger); color:#fff}}
.ui-button--quiet{{border-color:transparent; background:transparent; color:var(--ui-primary)}}
.ui-button[disabled],.ui-button.is-disabled{{opacity:.45; cursor:not-allowed}}
.ui-link{{color:var(--ui-primary); text-decoration:underline; text-underline-offset:2px}}
.ui-field{{display:flex; flex-direction:column; gap:var(--ui-space)}}
.ui-label{{font-weight:600}} .ui-label:empty{{display:none}} .ui-label .ui-required{{color:var(--ui-danger); margin-left:2px}}
.ui-help{{color:var(--ui-muted); font-size:{round(size * 0.86)}px}}
.ui-error{{color:var(--ui-danger); font-size:{round(size * 0.86)}px}}
.ui-input,.ui-select,.ui-textarea{{width:100%; min-height:{control}px; padding:0 calc(var(--ui-space)*3);
  border:1px solid var(--ui-border); border-radius:var(--ui-radius); background:var(--ui-surface); color:var(--ui-text); font:inherit}}
.ui-textarea{{padding:calc(var(--ui-space)*2) calc(var(--ui-space)*3); min-height:{round(size * 6)}px; resize:vertical}}
.ui-input::placeholder,.ui-textarea::placeholder{{color:var(--ui-muted); opacity:.8}}
.ui-input:focus,.ui-select:focus,.ui-textarea:focus{{outline:2px solid var(--ui-primary); outline-offset:1px}}
.ui-field.is-error .ui-input,.ui-field.is-error .ui-select,.ui-field.is-error .ui-textarea{{border-color:var(--ui-danger)}}
.ui-input[disabled],.ui-select[disabled],.ui-textarea[disabled],.ui-input[readonly]{{background:var(--ui-bg); color:var(--ui-muted)}}
.ui-check{{display:inline-flex; align-items:center; gap:calc(var(--ui-space)*2)}}
.ui-check input{{width:{round(size * 1.15)}px; height:{round(size * 1.15)}px; accent-color:var(--ui-primary)}}
.ui-table{{width:100%; border-collapse:collapse; background:var(--ui-surface)}}
.ui-table th,.ui-table td{{padding:calc(var(--ui-space)*2.5) calc(var(--ui-space)*3); border-bottom:1px solid var(--ui-border); text-align:left; vertical-align:top}}
.ui-table th{{font-weight:700; color:var(--ui-muted); font-size:{round(size * 0.86)}px; background:var(--ui-bg)}}
.ui-table td.is-num,.ui-table th.is-num{{text-align:right; font-variant-numeric:tabular-nums}}
.ui-card{{padding:calc(var(--ui-space)*5); border:1px solid var(--ui-border); border-radius:calc(var(--ui-radius)*1.5); background:var(--ui-surface)}}
.ui-tabs{{display:flex; gap:calc(var(--ui-space)*5); border-bottom:1px solid var(--ui-border)}}
.ui-tab{{padding:calc(var(--ui-space)*2.5) 0; border-bottom:3px solid transparent; color:var(--ui-muted); font-weight:600}}
.ui-tab.is-current{{border-bottom-color:var(--ui-primary); color:var(--ui-text)}}
.ui-alert{{padding:calc(var(--ui-space)*3) calc(var(--ui-space)*4); border-radius:var(--ui-radius); border:1px solid var(--ui-info);
  background:var(--ui-info-soft)}}
.ui-alert--danger{{border-color:var(--ui-danger); background:var(--ui-danger-soft)}}
.ui-alert--success{{border-color:var(--ui-success); background:var(--ui-success-soft)}}
.ui-alert--warning{{border-color:var(--ui-warning); background:var(--ui-warning-soft)}}
.ui-toast{{display:inline-block; max-width:{max(360, round(size * 24))}px; padding:calc(var(--ui-space)*3) calc(var(--ui-space)*4); border-radius:var(--ui-radius);
  border-left:4px solid var(--ui-info); background:var(--ui-surface); box-shadow:0 6px 24px rgba(0,0,0,.2)}}
.ui-toast--danger{{border-left-color:var(--ui-danger)}}
.ui-toast--success{{border-left-color:var(--ui-success)}}
.ui-toast--warning{{border-left-color:var(--ui-warning)}}
.ui-badge{{display:inline-block; padding:1px calc(var(--ui-space)*2.5); border-radius:999px; background:var(--ui-bg); border:1px solid var(--ui-border);
  font-size:{round(size * 0.8)}px; font-weight:700; white-space:nowrap}}
.ui-badge--success{{background:var(--ui-success-soft); border-color:var(--ui-success)}}
.ui-badge--warning{{background:var(--ui-warning-soft); border-color:var(--ui-warning)}}
.ui-badge--danger{{background:var(--ui-danger-soft); border-color:var(--ui-danger)}}
.ui-badge--info{{background:var(--ui-info-soft); border-color:var(--ui-info)}}
.ui-modal-backdrop{{display:flex; align-items:center; justify-content:center; padding:calc(var(--ui-space)*8); background:rgba(0,0,0,.45)}}
.ui-modal{{width:min(100%,{max(480, round(size * 32))}px); padding:calc(var(--ui-space)*6); border-radius:calc(var(--ui-radius)*2); background:var(--ui-surface);
  box-shadow:0 12px 40px rgba(0,0,0,.25)}}
.ui-pagination{{display:inline-flex; gap:var(--ui-space)}}
.ui-page{{min-width:{round(size * 2.2)}px; height:{round(size * 2.2)}px; display:inline-flex; align-items:center; justify-content:center;
  border:1px solid var(--ui-border); border-radius:var(--ui-radius); background:var(--ui-surface)}}
.ui-page.is-current{{background:var(--ui-primary); border-color:var(--ui-primary); color:var(--ui-on-primary); font-weight:700}}
.ui-breadcrumb{{display:flex; gap:calc(var(--ui-space)*2); color:var(--ui-muted); font-size:{round(size * 0.86)}px}}
.ui-breadcrumb span+span::before{{content:"/"; margin-right:calc(var(--ui-space)*2)}}
.ui-toolbar{{display:flex; flex-wrap:wrap; align-items:flex-end; gap:calc(var(--ui-space)*3); padding:calc(var(--ui-space)*4);
  border:1px solid var(--ui-border); border-radius:var(--ui-radius); background:var(--ui-surface)}}
.ui-empty{{padding:calc(var(--ui-space)*12) calc(var(--ui-space)*4); text-align:center; color:var(--ui-muted); border:1px dashed var(--ui-border);
  border-radius:var(--ui-radius)}}
.ui-frame{{display:flex; flex-direction:column; min-height:100%; background:var(--ui-bg)}}
.ui-header{{display:flex; align-items:center; gap:calc(var(--ui-space)*4); height:{header}px; padding:0 calc(var(--ui-space)*6);
  background:var(--ui-surface); border-bottom:1px solid var(--ui-border)}}
.ui-brand{{font-weight:800; font-size:{round(size * 1.15)}px; color:var(--ui-primary)}}
.ui-header .ui-spacer{{flex:1}}
.ui-body{{flex:1; display:flex; min-height:0}}
.ui-nav{{flex:none; width:{nav}px; padding:calc(var(--ui-space)*4) calc(var(--ui-space)*3); background:var(--ui-surface);
  border-right:1px solid var(--ui-border); display:flex; flex-direction:column; gap:var(--ui-space)}}
.ui-nav-item{{display:flex; align-items:center; gap:calc(var(--ui-space)*2); padding:calc(var(--ui-space)*2) calc(var(--ui-space)*3);
  border-radius:var(--ui-radius); color:var(--ui-text)}}
.ui-nav-item.is-sub{{margin-left:calc(var(--ui-space)*2)}}
.ui-nav-item.is-current{{background:var(--ui-primary-soft); color:var(--ui-primary); font-weight:700}}
.ui-nav--solid .ui-nav-item.is-current{{background:var(--ui-primary); color:var(--ui-on-primary)}}
.ui-nav-group{{display:flex; align-items:center; justify-content:space-between; padding:calc(var(--ui-space)*3) calc(var(--ui-space)*3) var(--ui-space);
  color:var(--ui-muted); font-size:{round(size * 0.86)}px}}
.ui-col{{flex:1; min-width:0; display:flex; flex-direction:column}}
.ui-frame--side{{flex-direction:row}}
.ui-side{{flex:none; width:{nav}px; display:flex; flex-direction:column; background:var(--ui-surface); border-right:1px solid var(--ui-border)}}
.ui-side .ui-nav{{flex:1; width:auto; border-right:0}}
.ui-side-top{{display:flex; align-items:center; gap:calc(var(--ui-space)*3); height:{header}px; padding:0 calc(var(--ui-space)*4);
  border-bottom:1px solid var(--ui-border)}}
.ui-side-top .ui-brand{{color:var(--ui-text)}}
.ui-logo{{flex:none; width:{round(size * 2.4)}px; height:{round(size * 2.4)}px; display:inline-flex; align-items:center; justify-content:center;
  border-radius:var(--ui-radius); background:var(--ui-primary); color:var(--ui-on-primary); font-weight:800}}
.ui-brand-note{{display:block; color:var(--ui-muted); font-size:{round(size * 0.8)}px; line-height:1.2}}
.ui-side-foot{{display:flex; align-items:center; gap:calc(var(--ui-space)*2); padding:calc(var(--ui-space)*4); border-top:1px solid var(--ui-border)}}
.ui-frame--side .ui-header .ui-brand{{color:var(--ui-text)}}
.ui-pagetabs{{display:flex; gap:var(--ui-space); padding:calc(var(--ui-space)*2) calc(var(--ui-space)*4) 0; background:var(--ui-surface);
  border-bottom:1px solid var(--ui-border)}}
.ui-pagetab{{display:inline-flex; align-items:center; gap:calc(var(--ui-space)*2); padding:calc(var(--ui-space)*1.5) calc(var(--ui-space)*3);
  border-radius:var(--ui-radius) var(--ui-radius) 0 0; color:var(--ui-muted)}}
.ui-pagetab.is-current{{background:var(--ui-bg); color:var(--ui-text); font-weight:600}}
.ui-button--icon{{min-height:0; width:{min(control, round(size * 2.3))}px; height:{min(control, round(size * 2.3))}px; padding:0; border-color:transparent; background:transparent;
  color:var(--ui-text)}}
.ui-button--icon.ui-button--danger{{color:var(--ui-danger)}}
.ui-select-box{{position:relative; width:100%}}
.ui-select{{display:flex; align-items:center; justify-content:space-between; gap:calc(var(--ui-space)*2); cursor:default}}
.ui-select::after{{content:""; flex:none; width:1.1em; height:1.1em; background:var(--ui-muted); -webkit-mask:var(--ui-select-arrow, var(--ui-icon-down)) center/contain no-repeat;
  mask:var(--ui-select-arrow, var(--ui-icon-down)) center/contain no-repeat}}
.ui-select.is-empty .ui-select-value{{color:var(--ui-muted)}}
.ui-select.is-disabled{{opacity:.6}}
.ui-select-value{{overflow:hidden; text-overflow:ellipsis; white-space:nowrap}}
.ui-options{{position:absolute; z-index:5; left:0; right:0; top:calc(100% + var(--ui-space)); padding:var(--ui-space); border:1px solid var(--ui-border);
  border-radius:var(--ui-radius); background:var(--ui-surface); box-shadow:0 6px 20px rgba(0,0,0,.12)}}
.ui-option{{padding:calc(var(--ui-space)*1.5) calc(var(--ui-space)*2); border-radius:calc(var(--ui-radius)*.6)}}
.ui-option.is-selected{{background:var(--ui-bg); font-weight:600}}
.ui-joined>.ui-select-box{{flex:none; width:auto}}
.ui-joined>.ui-select-box>.ui-select{{border-right:0; border-top-right-radius:0; border-bottom-right-radius:0}}
.ui-toolbar--bare .ui-select-box{{width:auto}}
.ui-joined{{display:flex}}
.ui-joined>.ui-select{{flex:none; width:auto; border-right:0; border-top-right-radius:0; border-bottom-right-radius:0}}
.ui-joined>.ui-input{{border-top-left-radius:0; border-bottom-left-radius:0}}
.ui-main{{flex:1; min-width:0; padding:calc(var(--ui-space)*6); display:flex; flex-direction:column; gap:calc(var(--ui-space)*5)}}
.ui-frame--plain .ui-main{{align-items:center; justify-content:center}}
.ui-frame--plain .ui-main>.ui-card{{width:min(100%,{round(size * 28)}px)}}
.ui-frame--mobile .ui-header{{padding:0 calc(var(--ui-space)*4)}}
.ui-frame--mobile .ui-main{{padding:calc(var(--ui-space)*4)}}
.ui-tabbar{{display:flex; border-top:1px solid var(--ui-border); background:var(--ui-surface)}}
.ui-tabbar span{{flex:1; padding:calc(var(--ui-space)*3) 0; text-align:center; color:var(--ui-muted); font-size:{round(size * 0.8)}px}}
.ui-tabbar span.is-current{{color:var(--ui-primary); font-weight:700}}
.ui-modal{{position:relative}}
.ui-modal-close{{position:absolute; top:calc(var(--ui-space)*4); right:calc(var(--ui-space)*4); color:var(--ui-muted)}}
.ui-grid>.is-wide{{grid-column:1 / -1}}
.ui-toolbar .ui-spacer{{flex:1}}
.ui-toolbar--plain{{padding:0; border:0; background:transparent; align-items:center}}
.ui-toolbar--bare .ui-label{{display:none}}
.ui-toolbar--bare .ui-select,.ui-toolbar--bare .ui-input{{width:auto}}
.ui-fold{{display:flex; justify-content:center; color:var(--ui-muted); margin-bottom:calc(var(--ui-space)*-3)}}
.ui-table th .ui-icon{{width:1em; height:1em; margin-right:var(--ui-space); opacity:.6}}
.ui-indent{{display:inline-block; width:calc(var(--ui-space)*5*var(--ui-level,0))}}
.ui-twist{{display:inline-block; width:calc(var(--ui-space)*5); color:var(--ui-muted)}}
.ui-own{{display:flex; flex-wrap:wrap; align-items:baseline; gap:calc(var(--ui-space)*2); padding:calc(var(--ui-space)*3) calc(var(--ui-space)*4);
  border:1px dashed var(--ui-border); border-radius:var(--ui-radius); background:var(--ui-surface)}}
.ui-own-name{{color:var(--ui-muted); font-size:{round(size * 0.86)}px; font-weight:600}}
.ui-own--danger{{border-color:var(--ui-danger)}} .ui-own--success{{border-color:var(--ui-success)}}
.ui-own--warning{{border-color:var(--ui-warning)}} .ui-own--info{{border-color:var(--ui-info)}}
""" + RULED.replace("__WHICH__", ".ui .ui-card-title.is-ruled") + LOOKS["card"].get(looks.get("card"), "") + LOOKS["badge"].get(looks.get("badge"), "") \
        + LOOKS["table"].get(looks.get("table"), "").replace("__SHADE__", shade) + LOOKS["modal"].get(looks.get("modal"), "") \
        + LOOKS["select"].get(looks.get("select"), "")


PAGE_CSS = """
body{margin:0; background:#f3f5f7; color:#18222d; font-family:system-ui,-apple-system,"Segoe UI","Noto Sans KR","Noto Sans JP",sans-serif; font-size:14px; line-height:1.6}
.sheet{max-width:1180px; margin:24px auto; padding:32px 40px; background:#fff; border:1px solid #d5dde3; border-radius:10px}
.kind{margin:0; color:#0b6b5d; font-size:12px; font-weight:800; letter-spacing:.06em}
h1{margin:4px 0 12px; font-size:26px} h2{margin:34px 0 10px; font-size:18px; padding-bottom:6px; border-bottom:1px solid #d5dde3}
h3{margin:22px 0 8px; font-size:15px}
.note{color:#5d6b78; font-size:13px} code{font-family:ui-monospace,Menlo,Consolas,monospace; font-size:12px; background:#f3f5f7; padding:1px 5px; border-radius:4px}
dl.meta{display:grid; grid-template-columns:max-content 1fr; gap:6px 20px; margin:0} dl.meta dt{color:#5d6b78; font-weight:700; font-size:12px}
dl.meta dd{margin:0}
.swatches{display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:12px}
.swatch{border:1px solid #d5dde3; border-radius:8px; overflow:hidden; font-size:12px}
.swatch i{display:block; height:56px} .swatch div{padding:8px 10px} .swatch b{display:block; font-size:13px}
table.plain{width:100%; border-collapse:collapse; font-size:13px} table.plain th,table.plain td{padding:7px 9px; border:1px solid #d5dde3; text-align:left; vertical-align:top}
table.plain th{background:#f3f5f7}
.ok{color:#1c6b3c; font-weight:700} .low{color:#b42318; font-weight:700}
.demo{padding:20px; border:1px solid #d5dde3; border-radius:8px; margin:8px 0 4px}
.stage{border:1px solid #d5dde3; border-radius:8px; overflow:auto; margin:8px 0}
.pill{display:inline-block; padding:0 9px; border-radius:999px; border:1px solid #d5dde3; background:#f3f5f7; font-size:12px; font-weight:700}
.pill.draft{background:#fdf3e0; border-color:#f0d39a} .pill.confirmed{background:#e9f6ee; border-color:#b9dfc6}
"""


KIT: dict = {}     # the parts of the project, set once the source is read
OWN: dict = {}     # the components of the project's own, by kind


def own_demo(entry: dict) -> str:
    """A component of the project's own, drawn by its part with the sample the project gives for it."""
    sample = entry.get("sample") if isinstance(entry.get("sample"), dict) else {}
    return kit.part(KIT, entry["kind"], name=str(entry.get("name") or ""), label=str(sample.get("label") or entry.get("name") or ""),
                    value=sample.get("value", ""), tone=str(sample.get("tone") or ""), disabled=bool(sample.get("disabled")),
                    **kit.own_values(entry, sample))


def demo(kind: str, t: dict) -> str:
    """One component in the states it has, drawn with the kit of the project: the same parts the mock-ups are drawn with."""
    if kind in OWN:
        return own_demo(OWN[kind])
    u = {key: html.unescape(str(value)) for key, value in t.items()}
    p = lambda name, **values: kit.part(KIT, name, **values)
    button = lambda label, style="", **more: p("button", label=label, style=style, mark=kit.Safe(""), icon=kit.Safe(""), **more)
    text = lambda value="", **more: p("input", type="text", value=value, placeholder=more.pop("placeholder", ""), **more)
    select = lambda shown, **more: p("select", shown=shown, options=[{"label": f'{u["d_option"]} {n}', "selected": n == 1} for n in (1, 2, 3)], **more)
    field = lambda control, **more: p("field", label=u["d_label"], required=True, mark=kit.Safe(""), control=control, **more)
    badge = lambda value, tone: kit.Safe(str(p("badge", value=value, tone=tone)).replace("<div>", "").replace("</div>", ""))
    row = lambda *parts: kit.Safe('<div class="ui-row">' + "".join(parts) + "</div>")
    if kind == "button":
        return row(button(u["d_save"], "primary"), button(u["d_cancel"]), button(u["d_more"], "quiet"), button(u["d_delete"], "danger"),
                   kit.Safe(str(button(u["d_save"], "primary")).replace('type="button"', 'type="button" disabled', 1)))
    if kind == "link":
        return kit.Safe(f'<a class="ui-link" href="#">{t["d_more"]}</a>')
    if kind == "field":
        return kit.Safe('<div class="ui-grid">' + field(text(u["d_value"]), help=u["d_help"]) + field(text(u["d_value"]), error=u["d_error"]) + "</div>")
    if kind == "input":
        return kit.Safe('<div class="ui-grid" style="--cols:3">' + text(placeholder=u["d_placeholder"]) + text(u["d_value"])
                        + text(u["d_value"], disabled=True) + "</div>")
    if kind == "select":
        return kit.Safe('<div class="ui-grid" style="--cols:3; min-height:150px; align-items:start">' + select(f'{u["d_option"]} 1')
                        + select(u["d_placeholder"], empty=True) + select(f'{u["d_option"]} 1', open=True) + "</div>")
    if kind == "textarea":
        return p("textarea", value="", placeholder=u["d_long"])
    if kind in ("checkbox", "radio"):
        return p("checks", type=kind, options=[{"label": f'{u["d_option"]} 1', "checked": True}, {"label": f'{u["d_option"]} 2'}])
    if kind == "table":
        cell = lambda value, **more: dict(html=kit.Safe(html.escape(value)), **more)
        rows = [{"cells": [cell(f'{u["d_value"]} {n}'), {"html": badge(state, tone)}, cell(amount, num=True)],
                 "actions": kit.Safe("")} for n, state, tone, amount in ((1, u["d_done"], "success", "12,000"), (2, u["d_waiting"], "warning", "8,500"))]
        head = [{"label": u["d_label"], "mark": kit.Safe(""), "sort": kit.Safe("")}, {"label": u["d_state"], "mark": kit.Safe(""), "sort": kit.Safe("")},
                {"label": u["d_amount"], "num": True, "mark": kit.Safe(""), "sort": kit.Safe("")}]
        return p("table", head=head, rows=rows)
    if kind == "card":
        return p("card", title=u["d_title"], body=kit.Safe(f'<p class="ui-muted">{t["d_help"]}</p>'))
    if kind == "tabs":
        return p("tabs", tabs=[{"label": f'{u["d_option"]} {n}', "current": n == 1} for n in (1, 2, 3)])
    if kind == "alert":
        return kit.Safe('<div class="ui-stack">' + "".join(p("alert", text=u[key], tone=tone) for key, tone in (
            ("d_info", ""), ("d_success", "success"), ("d_warning", "warning"), ("d_error", "danger"))) + "</div>")
    if kind == "toast":
        return row(*(kit.Safe(f'<div class="ui-toast ui-toast--{tone}">{t[key]}</div>') for key, tone in (("d_success", "success"), ("d_error", "danger"))))
    if kind == "badge":
        return row(badge(u["d_state"], "plain"), badge(u["d_done"], "success"), badge(u["d_waiting"], "warning"), badge(u["d_failed"], "danger"),
                   badge(u["d_new"], "info"))
    if kind == "modal":
        inner = kit.Safe(f'<p>{t["d_confirm_text"]}</p>' + p("actions", align="end", buttons=kit.Safe(button(u["d_cancel"]) + button(u["d_delete"], "danger"))))
        return kit.Safe(str(p("modal", title=u["d_confirm"], body=inner)).replace(' style="position:absolute; inset:0; align-items:flex-start"', "", 1))
    if kind == "pagination":
        return kit.Safe(str(p("pagination")).replace(' ui-row--end', "", 1))
    if kind == "breadcrumb":
        return p("breadcrumb", path=[{"label": u["d_home"]}, {"label": u["d_title"]}, {"label": u["d_value"]}])
    if kind == "toolbar":
        one = p("field", label=u["d_label"], mark=kit.Safe(""), control=text(placeholder=u["d_placeholder"]))
        return p("toolbar", parts=[{"field": True, "html": one}, {"html": button(u["d_search"], "primary")}])
    return p("empty", text=u["d_empty"])


# What the picture of a frame shows when the frame does not say: the first of these the project lists, and nothing
# the project does not list. A product that has no table is not shown one.
FRAME_SHOWS = {"app": ("table", "card"), "plain": ("field", "card"), "bare": ("card",), "mobile": ("card", "button")}
SHOWN_WIDE, SHOWN_HIGH = 1096, 640     # the room the guide has for the picture of a frame


def frame_size(frame: dict) -> str:
    """The size a frame is drawn at in the guide: its own when it gives one, else a piece of the usual size."""
    if frame.get("width") and frame.get("height"):
        return f'width:{frame["width"]}px; height:{frame["height"]}px' + ("; overflow:hidden" if frame.get("scroll") is False else "")
    edge = "border-left:1px solid #d5dde3; border-right:1px solid #d5dde3"
    return f"width:375px; height:560px; margin:0 auto; {edge}" if frame["kind"] == "mobile" else "height:420px"


def frame_picture(frame: dict, t: dict, listed: tuple = ()) -> str:
    """The picture of a frame as the guide shows it. A frame with a size is drawn whole at that size and made smaller to
    fit the page, so that the proportions of the surface are seen; one with type or shape of its own is drawn with them."""
    drawn, under = str(frame_demo(frame, t, listed)), kit.frame_class(frame)
    if frame.get("width") and frame.get("height"):
        wide, high = frame["width"], frame["height"]
        scale = min(1, SHOWN_WIDE / wide, SHOWN_HIGH / high)
        return (f'<div style="width:{round(wide * scale)}px; height:{round(high * scale)}px; overflow:hidden; margin:0 auto; outline:1px solid #d5dde3">'
                f'<div class="{under}" style="width:{wide}px; height:{high}px; transform:scale({scale:.4f}); transform-origin:0 0">{drawn}</div></div>')
    return f'<div class="{under}">{drawn}</div>' if under else drawn


def frame_facts(frame: dict) -> str:
    """What a frame has of its own, beside its name: the size of its surface, whether it scrolls, its type and shape."""
    facts = [f'{frame["width"]} × {frame["height"]} px'] if frame.get("width") and frame.get("height") else []
    own = dict(frame.get("font") if isinstance(frame.get("font"), dict) else {}, **(frame.get("shape") if isinstance(frame.get("shape"), dict) else {}))
    names = {"size": "font.size"}
    facts += [f"{names.get(name, 'shape.' + name)} {value}px" for name, value in own.items()]
    return " · ".join(facts)


def frame_demo(frame: dict, t: dict, listed: tuple = ()) -> str:
    """A frame with a little of the product in it: the title and the components the frame names under 'sample', else
    the title of the project's sample and the components a frame of its kind usually holds, of those the project lists."""
    kind = frame["kind"]
    entries = nav_entries(frame)
    current = entries[0]["label"] if entries else ""
    brand = str(frame.get("brand") or html.unescape(t["d_brand"]))
    shown = dict(frame, user=frame.get("user") or html.unescape(t["d_user"])) if kind == "app" else frame
    given = frame.get("sample") if isinstance(frame.get("sample"), dict) else {}
    named = isinstance(given.get("components"), list)
    if named:
        shows = [name for name in given["components"] if name in listed]
    else:
        shows = [name for name in FRAME_SHOWS[kind] if name in listed][:2 if kind == "mobile" else 1]
    title = f'<h1 class="ui-h1">{html.escape(given["title"]) if given.get("title") else t["d_title"]}</h1>'
    inner = "".join(str(demo(name, t)) for name in shows)
    save = f'<button class="ui-button ui-button--primary">{t["d_save"]}</button>' if "button" in listed and not named else ""
    if kind == "app" and save:
        title = f'<div class="ui-row ui-row--between">{title}{save}</div>'
    if kind == "plain":     # one block in the middle of the surface
        body = f'<div class="ui-card"><div class="ui-stack">{title}{inner}{save if "field" in shows else ""}</div></div>'
        return kit.frame(KIT, shown, current, body, frame_size(frame), brand)
    return kit.frame(KIT, shown, current, title + inner, frame_size(frame), brand)


def component_name(entry: dict, labels: dict) -> str:
    """What a component is called: the plugin's word for one it draws, the project's for one of its own."""
    return str(labels.get("c_" + entry["kind"]) or entry.get("name") or entry["kind"])


def taken_from(part: dict, name: str) -> str:
    """Where one value of font or shape was taken from. 'from' holds a text per value; a plain text is about font.family."""
    source = part.get("from")
    if isinstance(source, dict):
        return str(source.get(name) or "")
    return str(source or "") if name == "family" else ""


def shape_rows(tokens: dict, labels: dict) -> list[tuple[str, str, str]]:
    """The values of type and shape as (name, value, source); the frame sizes only when the source gives them."""
    font, shape = tokens["font"], tokens["shape"]
    rows = [("font.family", str(font["family"]), taken_from(font, "family")), ("font.size", f'{font["size"]}px', taken_from(font, "size")),
            ("shape.radius", f'{shape["radius"]}px', taken_from(shape, "radius")), ("shape.space", f'{shape["space"]}px', taken_from(shape, "space"))]
    rows += [(f"shape.{name}", f"{shape[name]}px", taken_from(shape, name)) for name in ("nav_width", "header_height", "control_height") if shape.get(name)]
    return [(name, value, source or labels["proposed"]) for name, value, source in rows]


def render(data: dict, labels: dict, css: str) -> str:
    KIT.clear()
    KIT.update(data.get("kit") or {})
    OWN.clear()
    OWN.update({entry["kind"]: entry for entry in data["components"] if entry["kind"] not in COMPONENTS})
    listed = tuple(entry["kind"] for entry in data["components"])
    project, tokens = data["project"], data["tokens"]
    status = project.get("status", "draft")
    state = f'<span class="pill {status}">{html.escape(labels["status_" + status])}</span>'
    if status == "confirmed":
        state += f' {inline(project.get("confirmed_by", ""))} {html.escape(str(project.get("confirmed_on", "")))}'
    basis = "".join(f'<li>{inline(entry.get("what", ""))}' + (f' <code>{html.escape(str(entry["ref"]))}</code>' if entry.get("ref") else "")
                    + "</li>" for entry in project["basis"] if isinstance(entry, dict))
    swatches = []
    for name, token in tokens["color"].items():
        value = value_of(token)
        source = token.get("from") if isinstance(token, dict) else ""
        swatches.append(f'<div class="swatch"><i style="background:{value}"></i><div><b>{html.escape(name)}</b><code>{value}</code>'
                        f'<br><span class="note">{inline(source) if source else html.escape(labels["proposed"])}</span></div></div>')
    rows = []
    for front, back in PAIRS:
        ratio = contrast(value_of(tokens["color"][front]), value_of(tokens["color"][back]))
        rows.append(f'<tr><td><code>{front}</code> / <code>{back}</code></td><td><span style="padding:3px 10px; border-radius:4px; '
                    f'color:{value_of(tokens["color"][front])}; background:{value_of(tokens["color"][back])}">{html.escape(labels["sample_text"])}</span></td>'
                    f'<td class="{"ok" if ratio >= 4.5 else "low"}">{ratio:.2f}:1</td></tr>')
    takes = lambda entry: ('<table class="plain"><tbody>' + "".join(
        f"<tr><td><code>{html.escape(str(name))}</code></td><td>{inline(text)}</td></tr>" for name, text in entry["takes"].items())
                           + "</tbody></table>") if entry.get("takes") else ""
    comps = "".join(f'<h3>{html.escape(component_name(entry, labels))} <code>{entry["kind"]}</code></h3>'
                    f'<p class="note">{inline(entry["use"])}</p>{takes(entry)}<div class="demo ui">{demo(entry["kind"], labels)}</div>'
                    for entry in data["components"])
    surface = lambda frame: f' <span class="note">{html.escape(frame_facts(frame))}</span>' if frame_facts(frame) else ""
    frames = "".join(f'<h3>{inline(frame["name"])} <code>{frame["key"]}</code>{surface(frame)}</h3><p class="note">{inline(frame["use"])}</p>'
                     f'<div class="stage">{frame_picture(frame, labels, listed)}</div>' for frame in data["frames"])
    shown_on = "".join(f'<li>{inline(entry.get("what", ""))}' + (f'<br><span class="note">{inline(entry["operated_by"])}</span>' if entry.get("operated_by") else "")
                       + "</li>" for entry in project.get("shown_on") or [])
    return (f'<!doctype html>\n<html lang="{html.escape(str(project["lang"]))}">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{html.escape(project["title"])}</title>\n'
            f'<style>{PAGE_CSS}</style>\n<style>{in_style(css)}</style>\n</head>\n<body>\n<main class="sheet">\n'
            f'<p class="kind">{html.escape(labels["document"])}</p><h1>{html.escape(project["title"])}</h1>\n'
            f'<dl class="meta"><dt>{html.escape(labels["summary"])}</dt><dd>{inline(project["summary"])}</dd>'
            f'<dt>{html.escape(labels["status"])}</dt><dd>{state}</dd>'
            + (f'<dt>{html.escape(labels["shown_on"])}</dt><dd><ul style="margin:0; padding-left:18px">{shown_on}</ul></dd>' if shown_on else "")
            + f'<dt>{html.escape(labels["basis"])}</dt><dd><ul style="margin:0; padding-left:18px">{basis}</ul></dd></dl>\n'
            + (f'<h2>{html.escape(labels["open_title"])} <span class="pill draft">{len(waiting(data))}</span></h2>'
               f'<p class="note">{html.escape(labels["open_note"])}</p><table class="plain"><tbody>'
               + "".join(f'<tr><td><code>{html.escape(item["id"])}</code></td><td><b>{inline(item.get("title", ""))}</b><br>'
                         f'{inline(item.get("question") or item.get("summary") or "")}</td><td><code>{html.escape(where)}</code></td>'
                         f'<td>{inline(", ".join(map(str, item.get("waiting_on") or [])))}</td></tr>' for item, where in waiting(data))
               + "</tbody></table>\n" if waiting(data) else "")
            + f'<h2>{html.escape(labels["colors"])}</h2><div class="swatches">{"".join(swatches)}</div>\n'
            f'<h3>{html.escape(labels["contrast"])}</h3><p class="note">{html.escape(labels["contrast_note"])}</p>'
            f'<table class="plain"><tbody>{"".join(rows)}</tbody></table>\n'
            f'<h2>{html.escape(labels["type_and_shape"])}</h2><div class="demo ui"><div class="ui-stack"><div class="ui-h1">{labels["d_title"]} (h1)</div>'
            f'<div class="ui-h2">{labels["d_title"]} (h2)</div><div>{labels["d_help"]}</div>'
            f'<div class="ui-small ui-muted">{labels["d_help"]}</div></div></div>'
            '<table class="plain"><tbody>'
            + "".join(f'<tr><td><code>{name}</code></td><td><code>{html.escape(value)}</code></td><td>{inline(source)}</td></tr>'
                      for name, value, source in shape_rows(tokens, labels)) + "</tbody></table>\n"
            f'<h2>{html.escape(labels["components"])}</h2><p class="note">{html.escape(labels["components_note"])}</p>{comps}\n'
            f'<h2>{html.escape(labels["frames"])}</h2>{frames}\n'
            f'<p class="note" style="margin-top:28px">{html.escape(labels["generated"])}</p>\n</main>\n</body>\n</html>\n')


def render_md(data: dict, labels: dict) -> str:
    project, tokens = data["project"], data["tokens"]
    out = [f"# {project['title']}", "", f"<!-- {labels['generated']} -->", "", str(project["summary"]), "",
           f"- {labels['status']}: {labels['status_' + project.get('status', 'draft')]}", ""]
    if project.get("shown_on"):
        out += [f"## {labels['shown_on']}", ""]
        for entry in project["shown_on"]:
            out += [f"- {entry.get('what', '')}"] + ([f"  - {entry['operated_by']}"] if entry.get("operated_by") else [])
        out.append("")
    out += [f"## {labels['basis']}", ""]
    out += [f"- {entry.get('what', '')}" + (f" (`{entry['ref']}`)" if entry.get("ref") else "") for entry in project["basis"]]
    out += ["", f"## {labels['colors']}", "", f"| {labels['h_token']} | {labels['h_value']} | {labels['h_source']} |", "|---|---|---|"]
    for name, token in tokens["color"].items():
        out.append(f"| `{name}` | `{value_of(token)}` | {(token.get('from') if isinstance(token, dict) else '') or labels['proposed']} |")
    out += ["", f"## {labels['contrast']}", "", labels["contrast_note"], "", f"| {labels['h_pair']} | {labels['h_ratio']} |", "|---|---|"]
    out += [f"| `{front}` / `{back}` | {contrast(value_of(tokens['color'][front]), value_of(tokens['color'][back])):.2f}:1 |" for front, back in PAIRS]
    out += ["", f"## {labels['type_and_shape']}", "", f"| {labels['h_token']} | {labels['h_value']} | {labels['h_source']} |", "|---|---|---|"]
    out += [f"| `{name}` | `{value}` | {source} |" for name, value, source in shape_rows(tokens, labels)]
    out += ["", f"## {labels['components']}", ""]
    for entry in data["components"]:
        out.append(f"- `{entry['kind']}` {component_name(entry, labels)}: {entry['use']}")
        out += [f"  - `{name}`: {text}" for name, text in (entry.get("takes") or {}).items()]
    out += ["", f"## {labels['frames']}", ""]
    out += [f"- `{frame['key']}` {frame['name']}" + (f" ({frame_facts(frame).replace(' × ', ' x ').replace(' · ', ', ')})" if frame_facts(frame) else "")
            + f": {frame['use']}" for frame in data["frames"]]
    if waiting(data):
        out += ["", f"## {labels['open_title']}", ""]
        out += [f"- `{item['id']}` {item.get('title', '')} ({', '.join(map(str, item.get('waiting_on') or []))})" for item, _ in waiting(data)]
    return "\n".join(out) + "\n"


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
        if path.name == "icons.json":     # drawings, not text
            continue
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
        if path.name == "icons.json":     # drawings, not text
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
        if path.name == "icons.json":     # drawings, not text
            continue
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
UNREAD_MAPS = ("color", "takes")
UNREAD_FREE = ("labels", "icons", "sample")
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
    parser.add_argument("root", help="the UI design folder, normally docs/design/ui")
    parser.add_argument("--check", action="store_true", help="validate the source and write nothing")
    parser.add_argument("--kit", nargs="*", metavar="PART", help="print the default of the named parts (all when none is named), "
                        "as they would stand in source/kit.html, and stop: the starting point for a part the project draws its own way")
    args = parser.parse_args()
    if args.kit is not None:
        unknown = [name for name in args.kit if name not in kit.PARTS]
        if unknown:
            sys.exit(f"not a part: {', '.join(unknown)}. Parts: {', '.join(sorted(kit.PARTS))}")
        for name in args.kit or sorted(kit.PARTS):
            print(f'<!-- {name}: is given {", ".join(kit.PARTS[name])}'
                  + (f'; must keep {", ".join(kit.NEEDS[name])}' if name in kit.NEEDS else "") + " -->")
            print(f'<template data-part="{name}">\n{kit.DEFAULT[name]}\n</template>\n')
        return 0
    set_up_or_stop(args)
    root = Path(args.root)
    data = load(root)
    lang = str(data["project"].get("lang") or "en")
    labels = load_labels(lang) or {}
    labels.update(data["project"].get("labels") or {})
    for name in ("shown_on",):      # a label a project with labels of its own may not have yet: the English word until it does
        labels.setdefault(name, (load_labels("en") or {}).get(name, name))
    sample = data["project"].get("sample")
    # The words of the project take the place of the built-in ones. They stand escaped, as every word the guide draws.
    labels.update({"d_" + name: html.escape(text, quote=False) for name, text in (sample if isinstance(sample, dict) else {}).items()
                   if name in SAMPLE and isinstance(text, str)})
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
    print(f"colours: {len(data['tokens']['color'])}, components: {len(data['components'])}, frames: {len(data['frames'])}"
          + (f", waiting in the register: {len(waiting(data))}" if waiting(data) else ""))
    if args.check:
        return
    css = build_css(data)
    for name, text in (("ui.css", css), ("ui.html", render(data, labels, css)), ("ui.md", render_md(data, labels))):
        (root / name).write_text(text, encoding="utf-8")
        print(f"wrote {root / name}")


if __name__ == "__main__":
    main()
