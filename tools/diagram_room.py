#!/usr/bin/env python3
"""A label of a diagram stands on no box, on no title of a group and inside the picture.

Pictures are drawn that used to fail. Architecture: neighbours in a row joined by lines with long labels, and a line
that goes round a group between two boxes of one frame. Business process: labels longer than the space between two
columns. Screens: long labels, ways back, a way past a screen in between, and a long name.

    python3 tools/diagram_room.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
sys.path.insert(0, str(SKILLS / "write-system-architecture-html" / "scripts"))
import diagram as d  # noqa: E402

B, L = d.Box, d.Line


def context() -> tuple:
    people = B("gp", "", children=[B("p1", "Shopper", style="person"), B("p2", "Developer", style="person")], layout="column")
    others = B("go", "", children=[B("e1", "Card company", style="external"), B("e2", "Sign service", style="external")], layout="column")
    root = B("root", "", children=[people, B("system", "project-storefront-web", style="system"), others], layout="row")
    return root, [L("p1", "system", "Orders, pages and sound"), L("p2", "e1", "Upload builds, shop page"),
                  L("e1", "system", "Install, renew, sync of saved files"), L("p2", "e2", "Signing of the build")]


def components() -> tuple:
    client = B("gc", "Client", children=[B("app", "Shop app")], layout="column")
    logic = B("ga", "Application", children=[B("a1", "Drawing"), B("a2", "Input"), B("a3", "Languages")], layout="column")
    data = B("gd", "Data", children=[B("st", "Cloud store", style="data")], layout="column")
    system = B("sys", "project-storefront", children=[client, logic, data], layout="row", style="boundary")
    root = B("root", "", children=[B("p1", "Shopper", style="person"), system], layout="row")
    return root, [L("p1", "app", "Mouse, keyboard, game pad"), L("app", "a1", "In the build"), L("app", "a2", "In the build"),
                  L("app", "a3", "In the build"), L("app", "st", "Saved files, synced by the store client", dashed=True)]


def lanes_page() -> list[str]:
    """A flow of the business process whose labels are longer than the old space between two columns."""
    sys.path.insert(0, str(SKILLS / "write-business-process-html" / "scripts"))
    import swimlane as s
    lanes = [s.Lane("a", "Shopper"), s.Lane("b", "Order service")]
    steps = [s.Step("s1", "a", "Asks for the order"), s.Step("s2", "b", "Checks stock"), s.Step("s3", "b", "In stock?", kind="decision"),
             s.Step("s4", "b", "Takes the payment"), s.Step("s5", "a", "Is told why not")]
    flows = [s.Flow("s1", "s2", "Order with its lines and the address"), s.Flow("s2", "s3"), s.Flow("s3", "s4", "Yes, every line can be delivered"),
             s.Flow("s3", "s5", "No, at least one line is short, and the shopper has to be told which one it is")]
    page = s.render(lanes, steps, flows)
    found = []
    for x, y, anchor, body in re.findall(r'<text class="lb" x="([\d.]+)" y="([\d.]+)" text-anchor="(\w+)">(.*?)</text>', page):
        lines = re.findall(r"<tspan[^>]*>(.*?)</tspan>", body) or [body]
        wide = max(s.text_width(line, 11) for line in lines)
        x, y = float(x) - (wide / 2 if anchor == "middle" else 0), float(y)
        for step in steps:
            if x + 2 < step.x + s.NODE_W and x + wide - 2 > step.x and y - 10 < step.y + s.NODE_H and y + (len(lines) - 1) * 13 > step.y:
                found.append(f"business process: the label '{lines[0]}' stands on '{step.name}'")
    return found


def screens_page() -> list[str]:
    """The ways between screens: long labels, a way past a screen in between, ways back, and a long name."""
    sys.path.insert(0, str(SKILLS / "write-screen-design-html" / "scripts"))
    import render_spec as r

    def screen(ident: str, name: str, ways: list) -> dict:
        return {"id": ident, "name": name, "status": "draft", "actions": [{"key": f"a{n}", "label": label, "to": to} for n, (label, to) in enumerate(ways)]}

    data = {"screens": [
        screen("SCR-ORD-001", "Cart with the products chosen so far", [("Go on to pay for the order", "SCR-ORD-002"), ("Look at the product again", "SCR-PRD-001"),
                                                                        ("Ask about an order already placed", "SCR-ORD-004")]),
        screen("SCR-ORD-002", "Payment", [("Pay", "SCR-ORD-003"), ("Change the cart before paying", "SCR-ORD-001")]),
        screen("SCR-PRD-001", "Product", [("Put in the cart", "SCR-ORD-001")]),
        screen("SCR-ORD-003", "Order placed", [("See the order", "SCR-ORD-004"), ("Back to the cart to order more", "SCR-ORD-001")]),
        screen("SCR-ORD-004", "Order and where the parcel is", [("Cancel the order and ask for the money back", "SCR-ORD-005")]),
        screen("SCR-ORD-005", "Refund", [])]}
    page = r.flow(data, {})
    wide_all = float(re.search(r'viewBox="0 0 ([\d.]+)', page).group(1))
    boxes = [(float(x), float(y), float(w), float(h)) for x, y, w, h in re.findall(r'<rect class="box[^"]*" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', page)]
    found = []
    if "…" in "".join(re.findall(r'<text class="name"[^>]*>(.*?)</text>', page)):
        found.append("screens: a name of a screen is cut off")
    for x, y, anchor, body in re.findall(r'<text class="elabel" x="([\d.]+)" y="([\d.]+)" text-anchor="(\w+)">(.*?)</text>', page):
        lines = re.findall(r"<tspan[^>]*>(.*?)</tspan>", body) or [body]
        wide = max(r.text_wide(line, 11) for line in lines)
        x, y = float(x) - (wide if anchor == "end" else wide / 2 if anchor == "middle" else 0), float(y)
        if x < 0 or x + wide > wide_all:
            found.append(f"screens: the label '{lines[0]}' is outside the picture")
        for bx, by, bw, bh in boxes:
            if x + 2 < bx + bw and x + wide - 2 > bx and y - 10 < by + bh and y + (len(lines) - 1) * 13 > by:
                found.append(f"screens: the label '{lines[0]}' stands on a screen")
    return found


def main() -> int:
    problems = lanes_page() + screens_page()
    for name, (root, lines) in (("context", context()), ("components", components())):
        page = d.render(root, lines, "t")
        left, _, wide, tall = (float(part) for part in re.search(r'viewBox="([^"]+)"', page).group(1).split())
        boxes = list(d.walk(root))
        for x, y, w, h in re.findall(r'<rect class="lb" x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="([\d.]+)"', page):
            x, y, w, h = float(x), float(y), float(w), float(h)
            if x < left or y < 0 or x + w > left + wide or y + h > tall:
                problems.append(f"{name}: a label is outside the picture")
            for box in boxes:
                if d.is_group(box):
                    over = bool(box.name) and box is not root and x < box.x + d.text_width(box.name, 12) + 20 and x + w > box.x and y < box.y + 26 and y + h > box.y + 4
                else:
                    over = x + 2 < box.x + box.w and x + w - 2 > box.x and y + 2 < box.y + box.h and y + h - 2 > box.y
                if over:
                    problems.append(f"{name}: a label stands on '{box.name}'")
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)" if problems else "the labels of a diagram stand clear of the boxes and inside the picture")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
