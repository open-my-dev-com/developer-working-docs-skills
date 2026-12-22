"""Entity-relationship diagrams as SVG, laid out automatically.

Parents are placed to the left of the entities that refer to them, entities of one layer are
ordered to keep lines from crossing, and lines run at right angles through the gaps between
layers. Relationship ends use crow's foot (IE) notation. Python 3 standard library only.
"""

from __future__ import annotations

import html
from dataclasses import dataclass, field

TITLE_H = 30
ROW_H = 20
PAD_X = 12
MARK_W = 26
GAP_Y = 26
MARGIN = 24
MIN_W = 132
STUB = 26
PALETTE = ["#e3f1ee", "#e6edf8", "#fbefd5", "#f3e8f7", "#fde8e4", "#e8f3df", "#e9eef2", "#f7ecd9"]
CARDS = ("1", "0..1", "0..N", "1..N")


@dataclass
class Row:
    name: str
    kind: str = ""
    mark: str = ""
    key: bool = False


@dataclass
class Node:
    key: str
    title: str
    subtitle: str = ""
    rows: list[Row] = field(default_factory=list)
    group: str = ""
    ghost: bool = False
    href: str = ""
    w: float = 0
    h: float = 0
    mark_w: float = MARK_W
    x: float = 0
    y: float = 0
    rank: int = 0
    dummy: bool = False


@dataclass
class Edge:
    a: str
    b: str
    a_card: str = "1"
    b_card: str = "0..N"
    identifying: bool = False
    label: str = ""
    key: str = ""


def text_width(text: str, size: float = 12) -> float:
    """A rough width of text in pixels: CJK glyphs are square, Latin ones narrower."""
    width = 0.0
    for char in text:
        code = ord(char)
        if code >= 0x2E80:
            width += size
        elif char.isupper() or char in "MW@#%&":
            width += size * 0.68
        elif char in "il.,:;|!'j ":
            width += size * 0.32
        else:
            width += size * 0.56
    return width


def measure(node: Node) -> None:
    title = text_width(node.title, 13) * 1.08 + (len(node.subtitle) * 6.8 + 18 if node.subtitle else 0)
    node.mark_w = max([MARK_W] + [text_width(row.mark, 9) + 12 for row in node.rows])
    rows = [node.mark_w + text_width(row.name) + (text_width(row.kind, 11) + 18 if row.kind else 0) for row in node.rows]
    node.w = max(MIN_W, title + PAD_X * 2, *(width + PAD_X for width in rows)) if rows else max(MIN_W, title + PAD_X * 2)
    node.h = TITLE_H + (len(node.rows) * ROW_H + 8 if node.rows else 18)


def assign_ranks(nodes: dict[str, Node], edges: list[Edge], pins: dict[str, int]) -> list[tuple[str, str, Edge]]:
    """Give every node a layer so that each line runs from a lower layer to a higher one.

    Returns the lines as (from, to, edge) in layout direction; a line that would close a cycle
    is turned round for the layout only.
    """
    out: dict[str, list[tuple[str, Edge]]] = {key: [] for key in nodes}
    for edge in edges:
        if edge.a != edge.b and edge.a in nodes and edge.b in nodes:
            out[edge.a].append((edge.b, edge))
    state: dict[str, int] = {}
    directed: list[tuple[str, str, Edge]] = []

    def visit(key: str) -> None:
        state[key] = 1
        for other, edge in out[key]:
            if state.get(other) == 1:
                directed.append((other, key, edge))
                continue
            directed.append((key, other, edge))
            if other not in state:
                visit(other)
        state[key] = 2

    for key in nodes:
        if key not in state:
            visit(key)
    incoming: dict[str, list[str]] = {key: [] for key in nodes}
    for source, target, _ in directed:
        incoming[target].append(source)
    rank: dict[str, int] = {}

    def depth(key: str, seen: tuple[str, ...] = ()) -> int:
        if key in rank:
            return rank[key]
        if key in pins:
            rank[key] = pins[key]
            return rank[key]
        parents = [parent for parent in incoming[key] if parent not in seen]
        rank[key] = max((depth(parent, seen + (key,)) + 1 for parent in parents), default=0)
        return rank[key]

    for key in nodes:
        nodes[key].rank = depth(key)
    children: dict[str, list[str]] = {key: [] for key in nodes}
    for source, target, _ in directed:
        children[source].append(target)
    for key in sorted(nodes, key=lambda item: -nodes[item].rank):
        if children[key] and key not in pins:
            nodes[key].rank = max(nodes[key].rank, min(nodes[child].rank for child in children[key]) - 1)
    fixed = []
    for source, target, edge in directed:
        if nodes[source].rank > nodes[target].rank:
            source, target = target, source
        fixed.append((source, target, edge))
    return fixed


def layout(nodes: dict[str, Node], edges: list[Edge], pins: dict[str, int] | None = None):
    """Place the nodes and return (layers, chains, loops, width, height).

    A chain is (edge, [node keys from the lower layer to the higher one, dummies included]).
    """
    for node in nodes.values():
        measure(node)
    directed = assign_ranks(nodes, edges, pins or {})
    chains: list[tuple[Edge, list[str]]] = []
    for index, (source, target, edge) in enumerate(directed):
        path = [source]
        if nodes[source].rank == nodes[target].rank:
            nodes[target].rank += 1
        for step in range(nodes[source].rank + 1, nodes[target].rank):
            key = f"\0{index}:{step}"
            nodes[key] = Node(key, "", dummy=True, rank=step, group=nodes[source].group, h=14)
            path.append(key)
        path.append(target)
        chains.append((edge, path))
    loops = [edge for edge in edges if edge.a == edge.b and edge.a in nodes]
    sides: dict[tuple[str, int], int] = {}
    for _, path in chains:
        sides[(path[0], 1)] = sides.get((path[0], 1), 0) + 1
        sides[(path[-1], -1)] = sides.get((path[-1], -1), 0) + 1
    looped = {edge.a for edge in loops}
    for key, node in nodes.items():
        if not node.dummy:
            busiest = max(sides.get((key, 1), 0), sides.get((key, -1), 0))
            node.h = max(node.h, busiest * 22 + 12 + (40 if key in looped else 0))

    depth = max((node.rank for node in nodes.values()), default=0) + 1
    layers: list[list[str]] = [[] for _ in range(depth)]
    for key, node in sorted(nodes.items(), key=lambda item: (item[1].group, item[1].dummy, item[0])):
        layers[node.rank].append(key)
    near: dict[str, dict[int, list[str]]] = {key: {-1: [], 1: []} for key in nodes}
    for _, path in chains:
        for left, right in zip(path, path[1:]):
            near[left][1].append(right)
            near[right][-1].append(left)

    def reorder(index: int, side: int) -> None:
        other = {key: position for position, key in enumerate(layers[index + side])}
        now = {key: position for position, key in enumerate(layers[index])}

        def weight(key: str) -> tuple[float, int]:
            links = [other[n] for n in near[key][side] if n in other]
            return (sum(links) / len(links) if links else now[key], now[key])

        layers[index].sort(key=weight)

    for _ in range(6):
        for index in range(1, depth):
            reorder(index, -1)
        for index in range(depth - 2, -1, -1):
            reorder(index, 1)

    gaps = [0] * depth
    room = [0.0] * depth      # the widest label of a line that crosses this gap: the gap is made wide enough to show it whole
    for edge, path in chains:
        for left in path[:-1]:
            gaps[nodes[left].rank] += 1
            if edge.label:
                room[nodes[left].rank] = max(room[nodes[left].rank], text_width(edge.label, 11) + STUB * 2 + 28)
    x = MARGIN
    for index, layer in enumerate(layers):
        width = max((nodes[key].w for key in layer), default=0)
        for key in layer:
            nodes[key].x = x + (width - nodes[key].w) / 2 if not nodes[key].dummy else x + width / 2
        x += width + max(84, STUB * 2 + 14 + gaps[index] * 9, room[index])
    for layer in layers:
        y = MARGIN
        for key in layer:
            nodes[key].y = y
            y += nodes[key].h + GAP_Y

    def settle(index: int, side: int) -> None:
        bottom = None
        for key in layers[index]:
            node = nodes[key]
            links = [nodes[n].y + nodes[n].h / 2 for n in near[key][side]]
            wanted = sum(links) / len(links) - node.h / 2 if links else node.y
            node.y = wanted if bottom is None else max(wanted, bottom + GAP_Y)
            bottom = node.y + node.h

    for _ in range(4):
        for index in range(1, depth):
            settle(index, -1)
        for index in range(depth - 2, -1, -1):
            settle(index, 1)
    top = min((node.y for node in nodes.values()), default=MARGIN)
    for node in nodes.values():
        node.y += MARGIN - top
    width = max((node.x + node.w for node in nodes.values()), default=0) + MARGIN + (50 if loops else 0)
    height = max((node.y + node.h for node in nodes.values()), default=0) + MARGIN
    return layers, chains, loops, width, height


def end_marker(x: float, y: float, d: int, card: str) -> str:
    """Crow's foot symbols at a box edge; d is +1 when the line leaves the box to the right."""
    many = card.endswith("N")
    optional = card.startswith("0")
    parts = []
    if many:
        parts += [f"M{x + d * 12:.1f} {y:.1f}L{x:.1f} {y - 6:.1f}", f"M{x + d * 12:.1f} {y:.1f}L{x:.1f} {y + 6:.1f}"]
        tail = 16
    else:
        parts.append(f"M{x + d * 7:.1f} {y - 6:.1f}v12")
        tail = 12
    lines = f'<path class="mk" d="{"".join(parts)}"/>'
    if optional:
        lines += f'<circle class="mk o" cx="{x + d * (tail + 4):.1f}" cy="{y:.1f}" r="4"/>'
    else:
        lines += f'<path class="mk" d="M{x + d * tail:.1f} {y - 6:.1f}v12"/>'
    return lines


def render(nodes_in: list[Node], edges: list[Edge], pins: dict[str, int] | None = None, title: str = "") -> str:
    """The diagram as an <svg> element."""
    nodes = {node.key: node for node in nodes_in}
    layers, chains, loops, width, height = layout(nodes, edges, pins)
    groups = sorted({node.group for node in nodes.values() if not node.dummy})
    color = {group: PALETTE[index % len(PALETTE)] for index, group in enumerate(groups)}

    ports: dict[tuple[str, int], list[tuple[float, int, int]]] = {}
    for index, (_, path) in enumerate(chains):
        ports.setdefault((path[0], 1), []).append((nodes[path[1]].y + nodes[path[1]].h / 2, index, 0))
        ports.setdefault((path[-1], -1), []).append((nodes[path[-2]].y + nodes[path[-2]].h / 2, index, 1))
    at: dict[tuple[int, int], float] = {}
    looped = {edge.a for edge in loops}
    for key, items in ports.items():
        node = nodes[key[0]]
        items.sort()
        skip = 40 if key[1] == 1 and key[0] in looped else 0
        room = max(node.h - 16 - skip, 0)
        for position, (_, index, end) in enumerate(items):
            at[(index, end)] = node.y + 8 + skip + room * (position + 0.5) / len(items)

    lanes: dict[int, list[tuple[float, int, int]]] = {}
    for index, (_, path) in enumerate(chains):
        for hop in range(len(path) - 1):
            start = at[(index, 0)] if hop == 0 else nodes[path[hop]].y + nodes[path[hop]].h / 2
            lanes.setdefault(nodes[path[hop]].rank, []).append((start, index, hop))
    lane_x: dict[tuple[int, int], float] = {}
    for rank, items in lanes.items():
        left = max(nodes[key].x + (0 if nodes[key].dummy else nodes[key].w) for key in layers[rank])
        right = min(nodes[key].x for key in layers[rank + 1])
        items.sort()
        usable = (right - STUB) - (left + STUB)
        for position, (_, index, hop) in enumerate(items):
            lane_x[(index, hop)] = left + STUB + usable * (position + 1) / (len(items) + 1)

    parts = [f'<svg class="erd" xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
             f'viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{html.escape(title)}">']
    for index, (edge, path) in enumerate(chains):
        first, last = nodes[path[0]], nodes[path[-1]]
        x, y = first.x + first.w, at[(index, 0)]
        d = f"M{x:.1f} {y:.1f}"
        runs = []
        for hop in range(len(path) - 1):
            nxt = nodes[path[hop + 1]]
            target_y = at[(index, 1)] if hop == len(path) - 2 else nxt.y + nxt.h / 2
            lane = lane_x[(index, hop)]
            d += f"H{lane:.1f}V{target_y:.1f}H{nxt.x:.1f}"
            runs += [(lane - x, x, lane, y), (nxt.x - lane, lane, nxt.x, target_y)]
            x, y = nxt.x, target_y
        length, start, stop, level = max(runs)
        inset = STUB if length > STUB * 2 + 20 else 0
        label_at = ((start + stop) / 2 + (inset / 2 if start == first.x + first.w else 0)
                    - (inset / 2 if stop == last.x else 0), level)
        if len(path) == 2 and abs(at[(index, 0)] - at[(index, 1)]) < 0.5:     # a level line: the whole way between the boxes is one run
            start, stop = first.x + first.w, last.x
            label_at = ((start + stop) / 2, level)
        half = text_width(edge.label, 11) / 2      # keep the label clear of the marks at both ends of the line
        low = start + (STUB + 4 if start == first.x + first.w else 4) + half
        high = stop - (STUB + 4 if stop == last.x else 4) - half
        if edge.label and low <= high:
            label_at = (min(max(label_at[0], low), high), level)
        low_card, high_card = (edge.a_card, edge.b_card) if path[0] == edge.a else (edge.b_card, edge.a_card)
        dash = "" if edge.identifying else " dashed"
        parts.append(f'<g class="edge{dash}" data-a="{html.escape(edge.a)}" data-b="{html.escape(edge.b)}">'
                     f'<path class="ln" d="{d}"/>'
                     + end_marker(first.x + first.w, at[(index, 0)], 1, low_card)
                     + end_marker(last.x, at[(index, 1)], -1, high_card))
        if edge.label:
            parts.append(f'<text class="lb" x="{label_at[0]:.1f}" y="{label_at[1] - 5:.1f}" text-anchor="middle">'
                         f"{html.escape(edge.label)}</text>")
        parts.append("</g>")
    for edge in loops:
        node = nodes[edge.a]
        x, top, low = node.x + node.w, node.y + 10, node.y + min(node.h - 8, 36)
        parts.append(f'<g class="edge dashed" data-a="{html.escape(edge.a)}" data-b="{html.escape(edge.b)}">'
                     f'<path class="ln" d="M{x:.1f} {top:.1f}h40V{low:.1f}H{x:.1f}"/>'
                     + end_marker(x, top, 1, edge.a_card) + end_marker(x, low, 1, edge.b_card) + "</g>")
    for node in nodes.values():
        if node.dummy:
            continue
        fill = color.get(node.group, PALETTE[0])
        body = [f'<g class="ent{" ghost" if node.ghost else ""}" data-key="{html.escape(node.key)}">',
                f'<rect class="bx" x="{node.x:.1f}" y="{node.y:.1f}" width="{node.w:.1f}" height="{node.h:.1f}" rx="6"/>',
                (f'<path class="hd" fill="{fill}" d="M{node.x + 0.5:.1f} {node.y + TITLE_H:.1f}v-{TITLE_H - 6.5}'
                 f'a6 6 0 0 1 6-6h{node.w - 13:.1f}a6 6 0 0 1 6 6v{TITLE_H - 6.5}z"/>' if node.rows else
                 f'<rect class="hd" fill="{fill}" x="{node.x + 0.5:.1f}" y="{node.y + 0.5:.1f}" '
                 f'width="{node.w - 1:.1f}" height="{node.h - 1:.1f}" rx="5.5"/>'),
                f'<text class="tt" x="{node.x + PAD_X:.1f}" y="{node.y + (20 if node.rows else node.h / 2 + 5):.1f}">'
                f'{html.escape(node.title)}</text>']
        if node.subtitle:
            body.append(f'<text class="st" x="{node.x + node.w - PAD_X:.1f}" '
                        f'y="{node.y + (20 if node.rows else node.h / 2 + 5):.1f}" '
                        f'text-anchor="end">{html.escape(node.subtitle)}</text>')
        y = node.y + TITLE_H + 4
        keys = sum(1 for row in node.rows if row.key)
        for position, row in enumerate(node.rows):
            if keys and position == keys and keys < len(node.rows):
                body.append(f'<path class="sep" d="M{node.x:.1f} {y:.1f}h{node.w:.1f}"/>')
            if row.mark:
                body.append(f'<text class="km" x="{node.x + PAD_X:.1f}" y="{y + 14:.1f}">{html.escape(row.mark)}</text>')
            body.append(f'<text class="at{" k" if row.key else ""}" x="{node.x + PAD_X + node.mark_w:.1f}" '
                        f'y="{y + 14:.1f}">{html.escape(row.name)}</text>')
            if row.kind:
                body.append(f'<text class="ty" x="{node.x + node.w - PAD_X:.1f}" y="{y + 14:.1f}" '
                            f'text-anchor="end">{html.escape(row.kind)}</text>')
            y += ROW_H
        body.append("</g>")
        block = "".join(body)
        parts.append(f'<a href="{html.escape(node.href)}">{block}</a>' if node.href else block)
    parts.append("</svg>")
    return "".join(parts)


def mermaid(nodes: list[Node], edges: list[Edge]) -> str:
    """The same model as a Mermaid erDiagram, which GitHub renders inside Markdown."""
    ends = {"1": ("||", "||"), "0..1": ("|o", "o|"), "0..N": ("}o", "o{"), "1..N": ("}|", "|{")}
    lines = ["erDiagram"]
    alias = {node.key: node.key.replace("-", "_") for node in nodes}
    for node in nodes:
        label = f'{alias[node.key]}["{node.title}"]'
        if node.rows:
            lines.append(f"    {label} {{")
            for row in node.rows:
                kind = (row.kind or "attr").split("(")[0].replace(" ", "_") or "attr"
                name = row.name.replace(" ", "_").replace('"', "")
                mark = f" {row.mark.replace('/', ',').replace(' ', '')}" if row.mark else ""
                lines.append(f"        {kind} {name}{mark}")
            lines.append("    }")
        else:
            lines.append(f"    {label}")
    for edge in edges:
        if edge.a in alias and edge.b in alias:
            left, right = ends[edge.a_card][0], ends[edge.b_card][1]
            line = "--" if edge.identifying else ".."
            lines.append(f'    {alias[edge.a]} {left}{line}{right} {alias[edge.b]} : "{edge.label or " "}"')
    return "\n".join(lines)
