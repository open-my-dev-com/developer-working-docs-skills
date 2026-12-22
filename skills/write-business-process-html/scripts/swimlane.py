"""Swimlane diagrams of a process as SVG, laid out automatically.

Lanes run across the page, one per participant. Steps are placed in columns from left to
right in the order the work flows, lines run at right angles, and a line that goes back to
an earlier step runs under its row. Python 3 standard library only.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field

from icons import ICONS

NODE_W = 164
NODE_H = 62
GAP_X = 48
GAP_Y = 30
HEAD_W = 132
PAD = 16
LABEL_W = 190                   # a label of a flow wraps at this width, on two lines at most
CHANGES = ("same", "changed", "new", "removed")


@dataclass
class Lane:
    key: str
    name: str
    icon: str = "user"


@dataclass
class Step:
    key: str
    lane: str
    name: str
    kind: str = "task"
    icon: str = ""
    change: str = "same"
    number: str = ""
    href: str = ""
    proposed: bool = False
    asks: int = 0
    col: int = 0
    row: int = 0
    x: float = 0
    y: float = 0


@dataclass
class Flow:
    src: str
    dst: str
    label: str = ""
    gone: bool = False
    back: bool = field(default=False)


def text_width(text: str, size: float = 12) -> float:
    width = 0.0
    for char in text:
        if ord(char) >= 0x2E80:
            width += size
        elif char.isupper() or char in "MW@#%&":
            width += size * 0.68
        elif char in "il.,:;|!'j ":
            width += size * 0.32
        else:
            width += size * 0.56
    return width


def wrap(text: str, limit: float, size: float = 12, lines: int = 2) -> list[str]:
    """Break text into at most `lines` lines no wider than `limit` pixels."""
    if "\n" in text:
        head, rest = text.split("\n", 1)
        return (wrap(head, limit, size, 1) + wrap(rest, limit, size, lines - 1))[:lines]
    out, current = [], ""
    tokens: list[str] = []
    for word in text.split(" "):
        piece = ""
        for char in word:
            if ord(char) >= 0x2E80 and not 0xAC00 <= ord(char) <= 0xD7A3:
                if piece:
                    tokens.append(piece)
                    piece = ""
                tokens.append(char)
            else:
                piece += char
        if piece:
            tokens.append(piece)
        tokens.append(" ")
    for token in tokens[:-1]:
        while text_width(token, size) > limit and len(token) > 1:
            head = token
            while len(head) > 1 and text_width(current + head, size) > limit:
                head = head[:-1]
            out.append((current + head).strip())
            current, token = "", token[len(head):]
        if text_width(current + token, size) <= limit or not current:
            current += token
        else:
            out.append(current.strip())
            current = token.lstrip()
    if current.strip():
        out.append(current.strip())
    if len(out) > lines:
        out = out[:lines]
        while out[-1] and text_width(out[-1] + "…", size) > limit:
            out[-1] = out[-1][:-1]
        out[-1] += "…"
    return out or [""]


def icon(name: str, x: float, y: float, size: float = 18, cls: str = "ic") -> str:
    body = ICONS.get(name)
    if not body:
        return ""
    scale = size / 24
    return f'<g class="{cls}" transform="translate({x:.1f} {y:.1f}) scale({scale:.3f})">{body}</g>'


def place(lanes: list[Lane], steps: list[Step], flows: list[Flow]) -> tuple[dict[str, tuple[float, float]], float, float]:
    """Give every step a column, a row inside its lane, and coordinates."""
    by_key = {step.key: step for step in steps}
    out: dict[str, list[Flow]] = {step.key: [] for step in steps}
    for flow in flows:
        if flow.src in by_key and flow.dst in by_key:
            out[flow.src].append(flow)
    state: dict[str, int] = {}

    def visit(key: str) -> None:
        state[key] = 1
        for flow in out[key]:
            if state.get(flow.dst) == 1 or flow.dst == key:
                flow.back = True
            elif flow.dst not in state:
                visit(flow.dst)
        state[key] = 2

    for step in steps:
        if step.key not in state:
            visit(step.key)
    incoming: dict[str, list[str]] = {step.key: [] for step in steps}
    for flow in flows:
        if not flow.back and flow.src in by_key and flow.dst in by_key:
            incoming[flow.dst].append(flow.src)
    column: dict[str, int] = {}

    def depth(key: str) -> int:
        if key not in column:
            column[key] = -1
            column[key] = max((depth(parent) + 1 for parent in incoming[key] if column.get(parent) != -1), default=0)
        return column[key]

    for step in steps:
        step.col = depth(step.key)
    taken: dict[tuple[str, int], set[int]] = {}
    rows_of: dict[str, int] = {lane.key: 1 for lane in lanes}
    for step in sorted(steps, key=lambda item: (item.col, steps.index(item))):
        used = taken.setdefault((step.lane, step.col), set())
        wanted = [by_key[parent].row for parent in incoming[step.key] if by_key[parent].lane == step.lane]
        row = next((r for r in wanted if r not in used), None)
        if row is None:
            row = next(r for r in range(len(used) + 1) if r not in used)
        used.add(row)
        step.row = row
        rows_of[step.lane] = max(rows_of.get(step.lane, 1), row + 1)
    lane_top: dict[str, tuple[float, float]] = {}
    y = 0.0
    for lane in lanes:
        height = rows_of[lane.key] * (NODE_H + GAP_Y) + GAP_Y
        lane_top[lane.key] = (y, height)
        y += height
    # The space after a column is as wide as the widest label that starts in it, so that the label stands in the
    # space and not under the box of the next column.
    last = max((step.col for step in steps), default=0)
    space = [float(GAP_X)] * (last + 1)
    for flow in flows:
        if flow.label and not flow.back and flow.src in by_key and flow.dst in by_key:
            widest = max(text_width(line, 11) for line in wrap(flow.label, LABEL_W, 11, 2))
            space[by_key[flow.src].col] = max(space[by_key[flow.src].col], widest + 46)
    left = [HEAD_W + PAD + GAP_X / 2]
    for index in range(last):
        left.append(left[-1] + NODE_W + space[index])
    for step in steps:
        top, _ = lane_top[step.lane]
        step.x = left[step.col]
        step.y = top + GAP_Y + step.row * (NODE_H + GAP_Y)
    width = left[-1] + NODE_W + GAP_X / 2 + PAD
    return lane_top, width, y


def shape(step: Step) -> str:
    x, y, w, h = step.x, step.y, NODE_W, NODE_H
    cls = f"bx c-{step.change}" + (" proposed" if step.proposed else "")
    if step.kind == "decision":
        cut = 16
        return (f'<path class="{cls}" d="M{x + cut:.1f} {y:.1f}h{w - cut * 2:.1f}l{cut} {h / 2:.1f}l-{cut} {h / 2:.1f}'
                f'h-{w - cut * 2:.1f}l-{cut} -{h / 2:.1f}z"/>')
    if step.kind == "link":
        tip = 14
        return (f'<path class="bx link" d="M{x:.1f} {y + 6:.1f}h{w - tip:.1f}l{tip} {h / 2 - 6:.1f}l-{tip} {h / 2 - 6:.1f}'
                f'h-{w - tip:.1f}z"/>')
    if step.kind in ("start", "end"):
        ring = (f'<rect class="ring" x="{x + 4:.1f}" y="{y + 4:.1f}" width="{w - 8:.1f}" height="{h - 8:.1f}" '
                f'rx="{(h - 8) / 2:.1f}"/>' if step.kind == "end" else "")
        return f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}"/>{ring}'
    return f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8"/>'


def render(lanes: list[Lane], steps: list[Step], flows: list[Flow], title: str = "") -> str:
    """The diagram as an <svg> element."""
    used = {step.lane for step in steps}
    lanes = [lane for lane in lanes if lane.key in used]
    lane_top, width, height = place(lanes, steps, flows)
    by_key = {step.key: step for step in steps}
    parts = [f'<svg class="swim" xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
             f'viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{html.escape(title)}">',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path class="ah" d="M0 0L10 5L0 10z"/></marker>'
             '<marker id="arrow-gone" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto-start-reverse"><path class="ah" style="fill:#c9a3a3" d="M0 0L10 5L0 10z"/></marker></defs>']
    for index, lane in enumerate(lanes):
        top, tall = lane_top[lane.key]
        parts.append(f'<rect class="lane{" alt" if index % 2 else ""}" x="0" y="{top:.1f}" width="{width:.1f}" height="{tall:.1f}"/>'
                     f'<rect class="lane-head" x="0" y="{top:.1f}" width="{HEAD_W}" height="{tall:.1f}"/>')
        lines = wrap(lane.name, HEAD_W - 52, 13, 3)
        start = top + tall / 2 - (len(lines) - 1) * 9 + 4
        parts.append(icon(lane.icon, 14, top + tall / 2 - 11, 22, "ic lane-ic"))
        for number, line in enumerate(lines):
            parts.append(f'<text class="lane-name" x="44" y="{start + number * 18:.1f}">{html.escape(line)}</text>')
    lanes_out: dict[tuple[str, int], int] = {}
    for flow in flows:
        if flow.src not in by_key or flow.dst not in by_key:
            continue
        a, b = by_key[flow.src], by_key[flow.dst]
        ay, by_ = a.y + NODE_H / 2, b.y + NODE_H / 2
        label_at = None
        if flow.back:
            track = a.y + NODE_H + GAP_Y / 2
            ax, bx = a.x + NODE_W / 2, b.x + NODE_W / 2
            arrived = lanes_out.get((flow.dst, 1), 0)
            lanes_out[(flow.dst, 1)] = arrived + 1
            bx += (arrived - 0.5) * 18 if arrived else 0
            track += arrived * 6
            end = b.y + NODE_H if b.y + NODE_H <= track else b.y
            d = f"M{ax:.1f} {a.y + NODE_H:.1f}V{track:.1f}H{bx:.1f}V{end:.1f}"
            label_at = (min(ax, bx) + abs(ax - bx) / 2, track - 5, "middle")
        else:
            slot = lanes_out.get((flow.src, 0), 0)
            lanes_out[(flow.src, 0)] = slot + 1
            lane_x = a.x + NODE_W + 14 + min(slot, 3) * 8
            if abs(ay - by_) < 0.5 and b.col == a.col + 1:
                d = f"M{a.x + NODE_W:.1f} {ay:.1f}H{b.x:.1f}"
                label_at = (a.x + NODE_W + 6, ay - 6, "start")
            elif b.col == a.col + 1:
                d = f"M{a.x + NODE_W:.1f} {ay:.1f}H{lane_x:.1f}V{by_:.1f}H{b.x:.1f}"
                label_at = (lane_x + 5, (ay + by_) / 2 + 4, "start", "down")
            else:
                track = b.y - GAP_Y / 2
                before = b.x - 16
                d = (f"M{a.x + NODE_W:.1f} {ay:.1f}H{lane_x:.1f}V{track:.1f}H{before:.1f}V{by_:.1f}H{b.x:.1f}")
                label_at = (lane_x + 5, track - 5, "start")
        tail = "url(#arrow-gone)" if flow.gone else "url(#arrow)"
        parts.append(f'<g class="flow{" back" if flow.back else ""}{" gone" if flow.gone else ""}" data-a="{html.escape(flow.src)}" '
                     f'data-b="{html.escape(flow.dst)}"><path class="ln" d="{d}" marker-end="{tail}"/>')
        if flow.label and label_at:
            said = wrap(flow.label, LABEL_W, 11, 2)
            # A second line goes below beside a line that turns down or up, and above a line the label sits on.
            first = label_at[1] - (0 if len(label_at) > 3 else (len(said) - 1) * 13)
            parts.append(f'<text class="lb" x="{label_at[0]:.1f}" y="{first:.1f}" text-anchor="{label_at[2]}">'
                         + "".join(f'<tspan x="{label_at[0]:.1f}" dy="{13 if index else 0}">{html.escape(line)}</tspan>'
                                   for index, line in enumerate(said)) + "</text>")
        parts.append("</g>")
    for step in steps:
        symbol = step.icon or {"start": "play", "end": "flag", "decision": "circle-check"}.get(step.kind, "")
        inset = 24 if step.kind in ("decision", "start", "end") else 12
        tone = "link" if step.kind == "link" else f"c-{step.change}"
        body = [f'<g class="step k-{step.kind}" data-key="{html.escape(step.key)}">', shape(step)]
        text_x = step.x + inset
        if symbol:
            body.append(icon(symbol, step.x + inset, step.y + NODE_H / 2 - 9, 18, f"ic {tone}"))
            text_x += 26
        lines = wrap(step.name, step.x + NODE_W - inset - text_x, 12, 3)
        start = step.y + NODE_H / 2 - (len(lines) - 1) * 8 + 4
        for number, line in enumerate(lines):
            body.append(f'<text class="nm {tone}" x="{text_x:.1f}" y="{start + number * 16:.1f}">'
                        f"{html.escape(line)}</text>")
        if step.number:
            body.append(f'<circle class="no" cx="{step.x + 2:.1f}" cy="{step.y + 2:.1f}" r="10"/>'
                        f'<text class="no-t" x="{step.x + 2:.1f}" y="{step.y + 6:.1f}" text-anchor="middle">'
                        f"{html.escape(step.number)}</text>")
        if step.asks:
            body.append(f'<circle class="ask" cx="{step.x + NODE_W - 4:.1f}" cy="{step.y + 2:.1f}" r="10"/>'
                        f'<text class="ask-t" x="{step.x + NODE_W - 4:.1f}" y="{step.y + 6.5:.1f}" text-anchor="middle">?</text>')
        body.append("</g>")
        block = "".join(body)
        parts.append(f'<a href="{html.escape(step.href)}">{block}</a>' if step.href else block)
    parts.append("</svg>")
    return "".join(parts)


def mermaid(lanes: list[Lane], steps: list[Step], flows: list[Flow]) -> str:
    """The same flow as a Mermaid flowchart with one subgraph per lane."""
    lines = ["flowchart LR"]
    for lane in lanes:
        mine = [step for step in steps if step.lane == lane.key]
        if not mine:
            continue
        lines.append(f'    subgraph {lane.key}["{lane.name}"]')
        for step in mine:
            text = f"{step.number}. {step.name}" if step.number else step.name
            text = text.replace('"', "'").replace("\n", " ")
            form = {"decision": f'{{"{text}"}}', "start": f'(["{text}"])', "end": f'(["{text}"])',
                    "link": f'[/"{text}"/]'}.get(
                step.kind, f'["{text}"]')
            lines.append(f"        {step.key}{form}")
        lines.append("    end")
    for flow in flows:
        label = f'|"{flow.label}"|' if flow.label else ""
        lines.append(f"    {flow.src} -->{label} {flow.dst}")
    return "\n".join(lines)
