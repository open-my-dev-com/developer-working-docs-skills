#!/usr/bin/env python3
"""The common UI design is the project's: its words, its components, its surface.

The guide drew every component with words of the plugin, took components from a closed list, sized a frame by its
kind and refused a size of type outside what a desk screen has. A product that is not a form on a desk screen could
not be written down. This check renders the design of a display above a counter that nobody operates: its words come
from the project, its components are its own, one of them is drawn by a part of the project and one has no part yet,
its frame has the size of the display and its type is read from across a room. Then a screen places those components.

    python3 tools/ui_of_the_project.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKILLS = REPO / "skills"
problems: list[str] = []
# Words the guide showed in every project, whatever the project was.
OF_THE_PLUGIN = ("Order list", "Order number", "A-2026-0012", "receipt", "Stock is running low", "Sign in")
OWN = [{"kind": "order_call", "name": "Order call", "use": "The number of the order that is called to the counter, one at a time.",
        "takes": {"counter": "The counter the order is handed over at."}, "sample": {"label": "Counter", "value": "A-102", "counter": "2"}},
       {"kind": "wait_bar", "name": "Waiting bar", "use": "How many orders wait, under the number that is called.", "sample": {"value": "3 orders"}}]
PART = ('<template data-part="order_call">\n<div class="ui-call"><span class="ui-call-number">{{value}}</span>'
        '<span class="ui-call-counter">{{label}} {{counter}}</span></div>\n</template>\n')


def render(root: Path, skill: str, folder: str, *more: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "-B", str(SKILLS / skill / "scripts" / "render_spec.py"), folder, *more], cwd=root,
                          capture_output=True, text=True, env={**os.environ, "DEVDOCS_NO_INDEX": "1"})
    return done.returncode, done.stdout + done.stderr


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def project(root: Path) -> Path:
    docs = root / "docs"
    docs.mkdir(parents=True)
    (docs / "devdocs.json").write_text(json.dumps({"lang": "en", "initialized": {"on": "x", "by": "k"}}), encoding="utf-8")
    return docs


def display(root: Path) -> Path:
    """The design of a display that only shows: nothing in it is a form, a table or a menu."""
    source = project(root) / "design" / "ui" / "source"
    example = SKILLS / "define-ui-design" / "assets" / "example" / "source"
    tokens = load(example / "tokens.json")
    tokens["font"]["size"] = 40
    tokens["shape"].update(radius=0, space=8, control_height=120)
    save(source / "tokens.json", tokens)
    save(source / "project.json", {
        "title": "Online shop: common UI design of the counter display", "lang": "en", "status": "draft",
        "summary": "What the display above the pick-up counter is drawn with.",
        "shown_on": [{"what": "A display above the counter, 1920 by 1080 px, read from five metres.", "operated_by": "Nobody: it only shows."}],
        "sample": {"title": "Orders ready", "label": "Order", "value": "A-102"},
        "basis": [{"what": "Nothing given: proposed by the project team."}]})
    save(source / "components.json", OWN)
    save(source / "frames.json", [{"key": "display", "kind": "bare", "name": "Counter display", "use": "The whole display.",
                                   "width": 1920, "height": 1080, "sample": {"components": ["order_call", "wait_bar"]}}])
    (source / "kit.html").write_text(PART, encoding="utf-8")
    return source


def refused(root: Path, source: Path, name: str, change, said: str, what: str) -> None:
    """A source with one thing wrong is refused, and the message names it."""
    kept = (source / name).read_text(encoding="utf-8")
    if name.endswith(".json"):
        value = load(source / name)
        change(value)
        save(source / name, value)
    else:
        (source / name).write_text(change(kept), encoding="utf-8")
    code, out = render(root, "define-ui-design", "docs/design/ui", "--check")
    (source / name).write_text(kept, encoding="utf-8")
    if not code or said not in out:
        problems.append(f"common UI design: {what} is not refused")


def guide() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = display(root)
        code, out = render(root, "define-ui-design", "docs/design/ui")
        page = root / "docs" / "design" / "ui" / "ui.html"
        if code or not page.is_file():
            problems.append("common UI design: a display with components of its own does not render: "
                            + " ".join(line for line in out.splitlines() if line.startswith("ERROR"))[:500])
            return
        if "WARNING" in out:
            problems.append(f"common UI design: a design that says its surface and its words is warned about: {out[:300]}")
        text = page.read_text(encoding="utf-8")
        css = (page.parent / "ui.css").read_text(encoding="utf-8")
        for needed, what in (("Orders ready", "the title the project gives as its sample"), ('ui-call-number">A-102<', "the part of the project's own component"),
                             ("Counter 2", "what the component takes"), ('ui-own-name">Waiting bar<', "the box of a component that has no part yet"),
                             ("1920 × 1080 px", "the size of the frame"), ("read from five metres", "what the product is shown on"),
                             ("The counter the order is handed over at.", "what a component of the project's own takes")):
            if needed not in text:
                problems.append(f"common UI design: the guide does not show {what}")
        for word in OF_THE_PLUGIN:
            if word in text:
                problems.append(f"common UI design: the guide of a counter display shows '{word}', a word of the plugin")
        frames = text.split('<div class="stage">', 1)[-1]
        for part in ("ui-table", "ui-card", "ui-button", "ui-field"):
            if part in frames:
                problems.append(f"common UI design: the picture of the frame shows {part}, which this product does not list")
        if "--ui-size:40px" not in css or "min-height:120px" not in css:
            problems.append("common UI design: the style sheet does not carry type and controls sized for a display read from far")
        said = (page.parent / "ui.md").read_text(encoding="utf-8")
        if "`order_call` Order call" not in said or "(1920 x 1080 px)" not in said or "Nobody: it only shows." not in said:
            problems.append("common UI design: ui.md leaves out a component of the project's own, the size of the frame or the surface")

        for name in ("sample", "shown_on"):
            kept = (source / "project.json").read_text(encoding="utf-8")
            value = load(source / "project.json")
            value.pop(name)
            save(source / "project.json", value)
            code, out = render(root, "define-ui-design", "docs/design/ui")
            (source / "project.json").write_text(kept, encoding="utf-8")
            if code or f"'{name}'" not in out or "WARNING" not in out:
                problems.append(f"common UI design: a design without '{name}' renders without being told to ask the user")
            shown = page.read_text(encoding="utf-8")
            if name == "sample" and any(word in shown for word in OF_THE_PLUGIN):
                problems.append("common UI design: without a sample of the project the guide shows the words of a shop")
        render(root, "define-ui-design", "docs/design/ui")

        refused(root, source, "components.json", lambda value: value[0].pop("name"), "it needs 'name'", "a component of the project's own without a name")
        refused(root, source, "components.json", lambda value: value[0].update(kind="display"), "'kind' is one of",
                "a component of the project's own under a name a screen design uses")
        refused(root, source, "components.json", lambda value: value[0]["takes"].update(label="x"), "'takes' names", "a component that takes what every part is given")
        refused(root, source, "components.json", lambda value: value[0]["sample"].update(colour="red"), "'sample' is what the guide draws",
                "a sample value the component does not take")
        refused(root, source, "components.json", lambda value: value.append({"kind": "button", "use": "x", "takes": {"a": "b"}}),
                "belong to a component of the project's own", "'takes' on a component the plugin draws")
        refused(root, source, "kit.html", lambda text: text.replace("{{counter}}", "{{queue}}"), "uses queue", "a part that uses a value its component does not take")
        refused(root, source, "kit.html", lambda text: text.replace('data-part="order_call"', 'data-part="order_board"'), "is not a part",
                "a part for a component that components.json does not list")
        refused(root, source, "kit.html", lambda text: text.replace("<div", '<div onclick="x()"', 1), "is not allowed", "a part of the project's own that runs something")
        refused(root, source, "frames.json", lambda value: value[0]["sample"].update(components=["table"]), "'sample' says what the picture",
                "a frame whose picture names a component the project does not list")
        refused(root, source, "frames.json", lambda value: value[0].pop("height"), "'width' and 'height'", "a frame with a width and no height")
        refused(root, source, "tokens.json", lambda value: value["font"].update(size=400), "font.size", "a size of type that is a slip of the hand")
        refused(root, source, "project.json", lambda value: value["sample"].update(heading="x"), "'sample' gives the words", "a sample word the guide does not draw")
        refused(root, source, "project.json", lambda value: value.update(shown_on=[{"operated_by": "x"}]), "'shown_on' lists", "a surface that is not described")


def words_of_no_business() -> None:
    """The built-in words of the guide say nothing about a product, in every language."""
    named = {"en": ("order", "receipt", "stock"), "ko": ("주문", "영수증", "재고"), "ja": ("注文", "領収", "在庫"), "zh": ("订单", "收据", "库存"),
             "zh-TW": ("訂單", "收據", "庫存"), "de": ("bestell", "beleg", "bestand"), "fr": ("commande", "reçu", "stock"),
             "es": ("pedido", "recibo", "existencias"), "it": ("ordine", "ricevuta", "scorte"), "pt": ("pedido", "recibo", "estoque"),
             "ru": ("заказ", "чек", "запас"), "id": ("pesanan", "struk", "stok"), "vi": ("đơn hàng", "biên lai", "tồn kho")}
    for path in sorted((SKILLS / "define-ui-design" / "labels").glob("*.json")):
        labels = load(path)
        for key, text in labels.items():
            if key.startswith("d_") and any(word in str(text).lower() for word in named.get(path.stem, ())):
                problems.append(f"labels/{path.name}: {key} ('{text}') names a business; the built-in words of the guide name none")
        if path.stem not in named:
            problems.append(f"labels/{path.name}: this check does not know the words of a shop in this language yet")


def placed() -> None:
    """A screen places the components of the project's own, on a frame that has the size of the display."""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        docs = project(root)
        example = SKILLS / "write-screen-design-html" / "assets" / "example"
        for name in ("requirements", "decisions"):
            shutil.copytree(example / name, docs / name)
        for name in ("api", "codes", "screens", "ui"):
            shutil.copytree(example / name, docs / "design" / name)
        source = docs / "design" / "ui" / "source"
        save(source / "components.json", load(source / "components.json") + OWN)
        save(source / "frames.json", load(source / "frames.json") + [
            {"key": "display", "kind": "bare", "name": "Counter display", "use": "The whole display.", "width": 1920, "height": 1080}])
        (source / "kit.html").write_text(PART, encoding="utf-8")
        code, out = render(root, "define-ui-design", "docs/design/ui")
        if code:
            problems.append("common UI design: the design of the shop with components of its own does not render: " + out[:400])
            return
        area = docs / "design" / "screens" / "source" / "order(ORD)"
        screen = {
            "id": "SCR-ORD-090", "name": "Pick-up counter display", "status": "draft", "frame": "display",
            "purpose": "People waiting at the counter see which order is called.", "actors": ["Member"],
            "requirements": [load(area / "SCR-ORD-010.json")["requirements"][0]],
            "items": [{"key": "called", "label": "Counter", "kind": "order_call", "io": "out", "sample": "A-102", "with": {"counter": "2"}},
                      {"key": "waiting", "label": "Waiting", "kind": "wait_bar", "io": "out", "sample": "3 orders"}],
            "actions": [{"key": "refresh", "label": "Refresh", "does": "Reads the orders again.", "trigger": "Every ten seconds."}], "messages": [],
            "layout": [{"type": "stage", "ratio": "16:9", "regions": [{"at": "center", "width": "70%", "blocks": [{"type": "details", "items": ["called", "waiting"]}]}]}],
            "states": [{"key": "default", "name": "Default"}], "path": ["Counter"],
            "history": [{"date": "2026-12-16", "by": "Kim", "kind": "new", "changes": ["First version."]}]}
        save(area / "SCR-ORD-090.json", screen)
        code, out = render(root, "write-screen-design-html", "docs/design/screens", "--no-images")
        folder = docs / "design" / "screens" / "screen" / "SCR-ORD-090"
        mock = folder / "mock" / "SCR-ORD-090.html"
        if code or not mock.is_file():
            problems.append("screen design: a screen that places components of the project's own does not render: "
                            + " ".join(line for line in out.splitlines() if line.startswith("ERROR"))[:500])
            return
        if "is not read by this render" in out:
            problems.append("screen design: what an item gives a component of the project's own is reported as a field nobody reads")
        text = mock.read_text(encoding="utf-8")
        for needed, what in (('ui-call-number">A-102<', "the part of the project's own component"), ("Counter 2", "what the item gives the component"),
                             ('ui-own-name">Waiting bar<', "the box of a component that has no part yet"), ("width:1920px; min-height:1080px", "the size of its frame")):
            if needed not in text:
                problems.append(f"screen design: the mock-up is drawn without {needed.split('>')[0]}: {what}")
        page = (folder / "SCR-ORD-090.html").read_text(encoding="utf-8")
        if "Order call" not in page or "Waiting bar" not in page:
            problems.append("screen design: the page of the screen does not call an item by the name of its component")

        def wrong(change, said: str, what: str) -> None:
            bad = json.loads(json.dumps(screen))
            change(bad)
            save(area / "SCR-ORD-090.json", bad)
            code, out = render(root, "write-screen-design-html", "docs/design/screens", "--check")
            if not code or said not in out:
                problems.append(f"screen design: {what} is not refused")

        wrong(lambda bad: bad["items"][0]["with"].update(queue="x"), "'with' gives the component", "a value the component does not take")
        wrong(lambda bad: bad["items"][0].pop("io"), "says in 'io'", "an item of the project's own kind that does not say whether it is given or read")
        wrong(lambda bad: bad["items"][1].update(kind="order_board"), "a component of this project's own: order_call", "an item whose kind no component has")
        wrong(lambda bad: bad["items"][1].update(kind="display", **{"with": {"a": "b"}}), "'with' is for an item", "'with' on an item the plugin draws")


def main() -> int:
    words_of_no_business()
    guide()
    placed()
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else
          "the guide shows the project's words, components and surface, and a screen places the components of the project's own")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
