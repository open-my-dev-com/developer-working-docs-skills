"""Nested box diagrams for architecture views.

A diagram is a tree of boxes. A group holds other boxes in a row or a column and is drawn as
a titled frame; a leaf is one thing (a person, a component, a service). Lines join any two
boxes. The same engine draws the context, the components and the infrastructure, so the
three read alike.
"""
from __future__ import annotations

import base64
import html
import unicodedata
import re
from dataclasses import dataclass, field

from icons import ICONS

LEAF_W, LEAF_H = 176, 62
PAD, HEAD = 14, 30
GAP_ROW, GAP_COLUMN = 56, 16
GAP_LABEL = 34                 # between two boxes of a column that a labelled line joins: room for the label
ROOM: dict[str, float] = {}     # group key -> width kept free at its right for lines that go round its boxes
WIDE: dict[frozenset, float] = {}  # pair of box keys -> width of the widest label on a line between them, set by render()
JOINED: set[frozenset] = set()  # pairs of box keys with a labelled line between them, set by render()
STYLES = ("plain", "person", "system", "external", "data", "boundary", "network", "zone")


@dataclass
class Box:
    key: str
    name: str
    sub: str = ""
    icon: str = ""
    image: str = ""          # raw SVG text of a vendor icon, shown unchanged
    style: str = "plain"
    layout: str = ""          # for groups: "row" or "column"
    href: str = ""
    proposed: bool = False
    asks: int = 0
    badge: str = ""
    children: list["Box"] = field(default_factory=list)
    x: float = 0
    y: float = 0
    w: float = 0
    h: float = 0


@dataclass
class Line:
    src: str
    dst: str
    label: str = ""
    dashed: bool = False
    both: bool = False


def text_width(text: str, size: float = 12) -> float:
    return sum(size if unicodedata.east_asian_width(char) in "WFA" else size * 0.56 for char in text)


def wrap(text: str, width: float, size: float = 12, lines: int = 2) -> list[str]:
    """Break text to fit a width, on spaces where there are any, otherwise between characters."""
    out, current = [], ""
    tokens = []
    for word in text.split(" "):
        if text_width(word, size) <= width:
            tokens.append(word)
        else:                                         # a long name breaks after a hyphen, an underscore, a slash or a dot where it has one
            for piece in re.split(r"(?<=[-_/.])", word):
                tokens += [piece] if text_width(piece, size) <= width else list(piece)
    for index, token in enumerate(tokens):
        joiner = " " if current and len(token) > 1 or (current and index and len(tokens[index - 1]) > 1) else ""
        if index and tokens[index - 1][-1:] in "-_/." and len(tokens[index - 1]) > 1 and not text.split(" ").count(tokens[index - 1]):
            joiner = ""
        candidate = current + joiner + token
        if current and text_width(candidate, size) > width:
            out.append(current)
            current = token
        else:
            candidate = candidate if current else token
            current = candidate
    if current:
        out.append(current)
    if len(out) > lines:
        out = out[:lines]
        while out[-1] and text_width(out[-1] + "…", size) > width:
            out[-1] = out[-1][:-1]
        out[-1] += "…"
    return out


def is_group(box: Box) -> bool:
    return bool(box.children)


def frame(box: Box) -> tuple[float, float]:
    """Padding and header height of a group; a group without a name only arranges its children."""
    return (PAD, HEAD) if box.name else (0, 0)


def direction(box: Box) -> str:
    if box.layout in ("row", "column"):
        return box.layout
    return "row" if any(is_group(child) for child in box.children) else "column"


def gaps(box: Box) -> list[float]:
    """The space after each child of a column but the last: wider where a labelled line joins the two."""
    kids = box.children
    return [GAP_LABEL if frozenset((kids[index].key, kids[index + 1].key)) in JOINED else GAP_COLUMN for index in range(len(kids) - 1)]


def row_gaps(box: Box) -> list[float]:
    """The space after each child of a row but the last: as wide as the widest label on a line that goes from one
    side of it to the other between neighbours, so that the label stands in the space and not on a box."""
    inside = [{part.key for part in walk(child)} for child in box.children]
    found = []
    for index in range(len(inside) - 1):
        widest = max((width for pair, width in WIDE.items()
                      if len(pair) == 2 and any(key in inside[index] for key in pair) and any(key in inside[index + 1] for key in pair)), default=0)
        found.append(max(GAP_ROW, widest + 36))
    return found


def measure(box: Box) -> None:
    if not is_group(box):
        box.w, box.h = LEAF_W, LEAF_H
        return
    for child in box.children:
        measure(child)
    title = text_width(box.name, 12) + (26 if box.icon or box.image else 0) + text_width(box.sub, 11) + 40
    if direction(box) == "row":
        inner_w = sum(child.w for child in box.children) + sum(row_gaps(box))
        inner_h = max(child.h for child in box.children)
    else:
        inner_w = max(child.w for child in box.children)
        inner_h = sum(child.h for child in box.children) + sum(gaps(box))
    pad, head = frame(box)
    box.w = max(inner_w + pad * 2 + ROOM.get(box.key, 0), title if box.name else 0)
    box.h = inner_h + pad * 2 + head


def place(box: Box, x: float, y: float) -> None:
    box.x, box.y = x, y
    if not is_group(box):
        return
    pad, head = frame(box)
    inner_x, inner_y = x + pad, y + head + pad
    if direction(box) == "row":
        height = box.h - head - pad * 2
        between = row_gaps(box)
        used = sum(child.w for child in box.children) + sum(between)
        cursor = inner_x + (box.w - pad * 2 - used) / 2
        for child, gap in zip(box.children, between + [0]):
            place(child, cursor, inner_y + (height - child.h) / 2)
            cursor += child.w + gap
    else:
        cursor = inner_y
        for child, gap in zip(box.children, gaps(box) + [0]):
            place(child, inner_x + (box.w - ROOM.get(box.key, 0) - pad * 2 - child.w) / 2, cursor)
            cursor += child.h + gap


def walk(box: Box):
    yield box
    for child in box.children:
        yield from walk(child)


def icon_svg(box: Box, x: float, y: float, size: float) -> str:
    if box.image:
        data = base64.b64encode(box.image.encode("utf-8")).decode("ascii")
        return f'<image x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" href="data:image/svg+xml;base64,{data}"/>'
    body = ICONS.get(box.icon) if box.icon else None
    if not body:
        return ""
    scale = size / 24
    return (f'<g class="ico" transform="translate({x:.1f} {y:.1f}) scale({scale:.3f})" fill="none" '
            f'stroke-width="{2 / scale * 0.8:.2f}" stroke-linecap="round" stroke-linejoin="round">{body}</g>')


def draw_box(box: Box, root: bool) -> str:
    classes = f"bx s-{box.style}" + (" group" if is_group(box) else " leaf") + (" proposed" if box.proposed else "")
    out = [f'<g class="node{" grp" if is_group(box) else ""}" data-key="{html.escape(box.key)}">']
    if is_group(box):
        if not root and box.name:
            out.append(f'<rect class="{classes}" x="{box.x:.1f}" y="{box.y:.1f}" width="{box.w:.1f}" '
                       f'height="{box.h:.1f}" rx="10"/>')
            offset = box.x + PAD
            if box.icon or box.image:
                out.append(icon_svg(box, offset, box.y + 7, 18))
                offset += 24
            out.append(f'<text class="gt" x="{offset:.1f}" y="{box.y + 20:.1f}">{html.escape(box.name)}'
                       + (f'<tspan class="gs" dx="8">{html.escape(box.sub)}</tspan>' if box.sub else "") + "</text>")
        out.append("</g>")
        return "".join(out) + "".join(draw_box(child, False) for child in box.children)
    out.append(f'<rect class="{classes}" x="{box.x:.1f}" y="{box.y:.1f}" width="{box.w:.1f}" height="{box.h:.1f}" rx="8"/>')
    has_icon = bool(box.image or (box.icon and box.icon in ICONS))
    if has_icon:
        out.append(icon_svg(box, box.x + 12, box.y + (box.h - 30) / 2, 30))
    left = box.x + (52 if has_icon else 14)
    room = box.x + box.w - 10 - left
    names = wrap(box.name, room, 12.5, 2)
    subs = wrap(box.sub, room, 11, 1) if box.sub else []
    total = len(names) * 16 + len(subs) * 15
    cursor = box.y + (box.h - total) / 2 + 12
    for line in names:
        out.append(f'<text class="nt" x="{left:.1f}" y="{cursor:.1f}">{html.escape(line)}</text>')
        cursor += 16
    for line in subs:
        out.append(f'<text class="ns" x="{left:.1f}" y="{cursor:.1f}">{html.escape(line)}</text>')
    if box.badge:
        width = text_width(box.badge, 10) + 12
        out.append(f'<rect class="bdg" x="{box.x + box.w - width - 6:.1f}" y="{box.y - 8:.1f}" width="{width:.1f}" '
                   f'height="16" rx="8"/><text class="bdg-t" x="{box.x + box.w - width / 2 - 6:.1f}" '
                   f'y="{box.y + 3.5:.1f}" text-anchor="middle">{html.escape(box.badge)}</text>')
    if box.asks:
        out.append(f'<circle class="ask" cx="{box.x + 2:.1f}" cy="{box.y + 2:.1f}" r="10"/>'
                   f'<text class="ask-t" x="{box.x + 2:.1f}" y="{box.y + 6.5:.1f}" text-anchor="middle">?</text>')
    out.append("</g>")
    block = "".join(out)
    return f'<a href="{html.escape(box.href)}">{block}</a>' if box.href else block


def rounded(points: list[tuple[float, float]], radius: float = 7) -> str:
    """A path through the points with the corners rounded off."""
    out = [f"M{points[0][0]:.1f} {points[0][1]:.1f}"]
    for index in range(1, len(points) - 1):
        (px, py), (cx, cy), (nx, ny) = points[index - 1], points[index], points[index + 1]
        before = min(radius, (abs(cx - px) + abs(cy - py)) / 2)
        after = min(radius, (abs(nx - cx) + abs(ny - cy)) / 2)
        sx = cx - before * (1 if cx > px else -1 if cx < px else 0)
        sy = cy - before * (1 if cy > py else -1 if cy < py else 0)
        ex = cx + after * (1 if nx > cx else -1 if nx < cx else 0)
        ey = cy + after * (1 if ny > cy else -1 if ny < cy else 0)
        out.append(f"L{sx:.1f} {sy:.1f} Q{cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}")
    out.append(f"L{points[-1][0]:.1f} {points[-1][1]:.1f}")
    return " ".join(out)


def hits(points: list[tuple[float, float]], obstacles: list[Box]) -> int:
    """How many boxes a chain of straight segments runs through."""
    count = 0
    for box in obstacles:
        left, right, top, bottom = box.x - 9, box.x + box.w + 9, box.y - 9, box.y + box.h + 9
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            if max(x1, x2) > left and min(x1, x2) < right and max(y1, y2) > top and min(y1, y2) < bottom:
                count += 1
                break
    return count


def curve_points(x1: float, y1: float, x2: float, y2: float, bend: float, sign: int) -> list[tuple[float, float]]:
    out = []
    for step in range(13):
        t = step / 12
        u = 1 - t
        cx1, cx2 = x1 + sign * bend, x2 - sign * bend
        out.append((u ** 3 * x1 + 3 * u * u * t * cx1 + 3 * u * t * t * cx2 + t ** 3 * x2,
                    u ** 3 * y1 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y2))
    return out


def covered(cx: float, cy: float, wide: float, tall: float, leaves: list[Box], groups: list[Box]) -> int:
    """How many boxes and titles of groups a label of this size would stand on when centred here."""
    if not wide:
        return 0
    left, right, top, bottom = cx - wide / 2, cx + wide / 2, cy - tall / 2, cy + tall / 2
    count = sum(1 for box in leaves if box.x < right and box.x + box.w > left and box.y < bottom and box.y + box.h > top)
    for group in groups:                              # the title of a group, and the lines of its frame at the top and the bottom
        if group.x < right and group.x + group.w > left and (top < group.y < bottom or top < group.y + group.h < bottom):
            count += 1
        elif group.name and group.x < right and group.x + text_width(group.name, 12) + 44 > left and group.y < bottom and group.y + frame(group)[1] > top:
            count += 1
    return count


def route(a: Box, b: Box, shift: float, leaves: list[Box], used: dict, groups: list[Box] = (), wide: float = 0, tall: float = 0) -> tuple[str, float, float, int]:
    """A line from a to b that leaves and enters on facing sides and goes round the boxes in
    between; returns the path, where its label goes, and on which side of that point the label
    stands (0: centred on it, 1: to the right, -1: to the left)."""
    ax, ay, bx, by = a.x + a.w / 2, a.y + a.h / 2, b.x + b.w / 2, b.y + b.h / 2
    others = [box for box in leaves if box is not a and box is not b]
    if a.x + a.w <= b.x or b.x + b.w <= a.x:
        forward = a.x + a.w <= b.x
        x1, x2 = (a.x + a.w, b.x) if forward else (a.x, b.x + b.w)
        y1, y2 = ay + shift, by + shift
        bend = max(24.0, abs(x2 - x1) / 2)
        sign = 1 if forward else -1
        if not hits(curve_points(x1, y1, x2, y2, bend, sign), others):
            path = f"M{x1:.1f} {y1:.1f} C{x1 + sign * bend:.1f} {y1:.1f} {x2 - sign * bend:.1f} {y2:.1f} {x2:.1f} {y2:.1f}"
            return path, x1 + (x2 - x1) * 0.5, (y1 + y2) / 2, 0
        low, high = min(x1, x2), max(x1, x2)
        between = [box for box in others if box.x < high and box.x + box.w > low]
        candidates = {y1, y2}
        for box in between:
            candidates.update((box.y - 14, box.y + box.h + 14))
        if wide:                                      # levels where the label has room: clear of the boxes and of the frames round them
            def holds(group: Box, box: Box) -> bool:
                return group.x <= box.x and box.x + box.w <= group.x + group.w and group.y <= box.y and box.y + box.h <= group.y + group.h

            # Not a frame both ends stand in: a line between two boxes of a group stays inside that group.
            apart = [group for group in groups if group.x < high and group.x + group.w > low and not (holds(group, a) and holds(group, b))]
            for box in between + apart:
                candidates.update((box.y - 8 - tall / 2, box.y + box.h + 8 + tall / 2))
        best = None
        for level in sorted(candidates):
            out_x = x1 + sign * (18 + 5 * used.get(("x", round(x1)), 0))
            in_x = x2 - sign * (18 + 5 * used.get(("x", round(x2)), 0))
            level += 7 * used.get(("y", round(level)), 0)
            points = [(x1, y1), (out_x, y1), (out_x, level), (in_x, level), (in_x, y2), (x2, y2)]
            score = (hits(points, others), covered((out_x + in_x) / 2, level, wide, tall, leaves, groups), abs(level - y1) + abs(level - y2))
            if best is None or score < best[0]:
                best = (score, points, level)
        _, points, level = best
        used[("y", round(level))] = used.get(("y", round(level)), 0) + 1
        used[("x", round(x1))] = used.get(("x", round(x1)), 0) + 1
        used[("x", round(x2))] = used.get(("x", round(x2)), 0) + 1
        clean = [points[0]] + [point for index, point in enumerate(points[1:-1], 1)
                               if not (points[index - 1][1] == point[1] == points[index + 1][1])
                               and point != points[index - 1]] + [points[-1]]
        return rounded(clean), (points[2][0] + points[3][0]) / 2, level, 0
    if a.y + a.h <= b.y or b.y + b.h <= a.y:
        down = a.y + a.h <= b.y
        y1, y2 = (a.y + a.h, b.y) if down else (a.y, b.y + b.h)
        x1, x2 = ax + shift, bx + shift
        bend = max(16.0, abs(y2 - y1) / 2)
        sign = 1 if down else -1
        if not hits([(x1, y1), (x2, y2)], others):
            path = f"M{x1:.1f} {y1:.1f} C{x1:.1f} {y1 + sign * bend:.1f} {x2:.1f} {y2 - sign * bend:.1f} {x2:.1f} {y2:.1f}"
            return path, (x1 + x2) / 2, (y1 + y2) / 2, 0
        # Boxes stand between the two: go out by the side, past them, and back in. Straight down would run
        # through them and put the label on top of one.
        top, bottom = min(ay, by), max(ay, by)
        left, right = min(a.x, b.x), max(a.x + a.w, b.x + b.w)
        column = [a, b] + [box for box in others if box.y < bottom and box.y + box.h > top and box.x < right and box.x + box.w > left]
        best = None
        for side in (1, -1):                          # the right is where a column keeps room for this
            edge = max(box.x + box.w for box in column) if side == 1 else min(box.x for box in column)
            lane = edge + side * (20 + 12 * used.get(("lane", side, round(edge)), 0))
            nth = used.get(("lane", side, round(edge)), 0)
            start, end = ay + shift + min(8 * nth, a.h / 2 - 10), by + shift
            points = [(a.x + a.w if side == 1 else a.x, start), (lane, start), (lane, end), (b.x + b.w if side == 1 else b.x, end)]
            score = hits(points, others)
            if best is None or score < best[0]:
                best = (score, points, lane, side, edge)
        _, points, lane, side, edge = best
        used[("lane", side, round(edge))] = used.get(("lane", side, round(edge)), 0) + 1
        return rounded(points), lane, (ay + by) / 2, side
    return f"M{ax:.1f} {ay:.1f} L{bx:.1f} {by:.1f}", (ax + bx) / 2, (ay + by) / 2, 0


def render(root: Box, lines: list[Line], ident: str = "d") -> str:
    JOINED.clear()
    JOINED.update(frozenset((line.src, line.dst)) for line in lines if line.label)
    WIDE.clear()
    for line in lines:
        if line.label:
            pair = frozenset((line.src, line.dst))
            WIDE[pair] = max(WIDE.get(pair, 0), max(text_width(part, 10.5) for part in wrap(line.label, 150, 10.5, 2)) + 10)
    ROOM.clear()
    for group in walk(root):                          # a column whose lines skip a box: they pass at its right, inside the frame
        if not is_group(group) or direction(group) != "column":
            continue
        order = {child.key: index for index, child in enumerate(group.children)}
        round_about = [line for line in lines if line.src in order and line.dst in order and abs(order[line.src] - order[line.dst]) > 1]
        if round_about:
            widest = max((max(text_width(part, 10.5) for part in wrap(line.label, 150, 10.5, 2)) + 14) if line.label else 0
                         for line in round_about)
            ROOM[group.key] = 20 + 12 * len(round_about) + widest
    measure(root)
    place(root, 12, 12)
    boxes = {box.key: box for box in walk(root)}
    width, height = root.w + 24, root.h + 24
    out = ["",
           f'<defs><marker id="{ident}-end" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           f'orient="auto-start-reverse"><path class="head" d="M0 0L10 5L0 10z"/></marker></defs>',
           draw_box(root, True)]
    seen: dict[tuple[str, str], int] = {}
    leaves = [box for box in boxes.values() if not is_group(box)]
    groups = [box for box in boxes.values() if is_group(box) and box is not root]
    used: dict = {}
    labels = []
    far_left, far_right = 0.0, width
    for line in lines:
        a, b = boxes.get(line.src), boxes.get(line.dst)
        if not a or not b:
            continue
        pair = tuple(sorted((line.src, line.dst)))
        count = seen.get(pair, 0)
        seen[pair] = count + 1
        shift = ((count + 1) // 2) * 12 * (1 if count % 2 else -1) if count else 0
        said = wrap(line.label, 150, 10.5, 2) if line.label else []
        path, lx, ly, side = route(a, b, shift, leaves, used, groups,
                                   max(text_width(part, 10.5) for part in said) + 10 if said else 0, len(said) * 13 + 4)
        if side:                                      # a line that went round by the side needs the page to reach it
            far_left, far_right = min(far_left, lx - 8), max(far_right, lx + 8)
        start = f' marker-start="url(#{ident}-end)"' if line.both else ""
        out.append(f'<path class="ln{" dashed" if line.dashed else ""}" d="{path}" marker-end="url(#{ident}-end)"{start} '
                   f'data-a="{html.escape(line.src)}" data-b="{html.escape(line.dst)}"/>')
        if line.label:
            text = wrap(line.label, 150, 10.5, 2)
            widest = max(text_width(part, 10.5) for part in text) + 10
            top = ly - len(text) * 6.5 - 2
            if side:                                  # beside the line, on the outer side, clear of the boxes
                lx += side * (widest / 2 + 5)
                far_left, far_right = min(far_left, lx - widest / 2 - 4), max(far_right, lx + widest / 2 + 4)
            labels.append(f'<rect class="lb" x="{lx - widest / 2:.1f}" y="{top:.1f}" width="{widest:.1f}" '
                          f'height="{len(text) * 13 + 4}" rx="3"/>'
                          + "".join(f'<text class="lt" x="{lx:.1f}" y="{top + 12 + index * 13:.1f}" '
                                    f'text-anchor="middle">{html.escape(part)}</text>' for index, part in enumerate(text)))
    out += labels
    out.append("</svg>")
    out[0] = (f'<svg class="arch" viewBox="{far_left:.0f} 0 {far_right - far_left:.0f} {height:.0f}" width="{far_right - far_left:.0f}" '
              f'height="{height:.0f}" xmlns="http://www.w3.org/2000/svg" role="img">')
    return "".join(out)


def mermaid(root: Box, lines: list[Line]) -> str:
    def name(box: Box) -> str:
        text = box.name + (f"<br/>{box.sub}" if box.sub else "")
        return text.replace('"', "'")

    def block(box: Box, depth: int) -> list[str]:
        pad = "  " * depth
        if not is_group(box):
            return [f'{pad}{box.key}["{name(box)}"]']
        if not box.name:
            return [line for child in box.children for line in block(child, depth)]
        out = [f'{pad}subgraph {box.key}["{name(box)}"]']
        for child in box.children:
            out += block(child, depth + 1)
        return out + [f"{pad}end"]

    out = ["flowchart LR"]
    for child in (root.children if is_group(root) else [root]):
        out += block(child, 1)
    for line in lines:
        arrow = "<-->" if line.both else "-.->" if line.dashed else "-->"
        label = line.label.replace('"', "'").replace("|", "/")
        out.append(f"  {line.src} {arrow}" + (f'|"{label}"|' if line.label else "") + f" {line.dst}")
    return "\n".join(out)
