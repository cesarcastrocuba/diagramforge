"""Lineage (DG-DEC-012, data pack): where a datum comes from, step by step.

``nodes`` are data sets, files, reports or transformations; ``edges`` say which feeds which.
Columns come from the longest path from the sources, so the reading runs left to right from
origin to use. ``gap: true`` on a node or an edge marks a step automated lineage does not
cover (a spreadsheet, a manual copy): it is drawn red and dashed, and the key explains it.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene
from diagramforge.security_style import add_key, problem

MAX_NODES = 24
NODE_W, COLUMN_GAP, ROW_GAP = 184.0, 54.0, 22.0


class LineageNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=120)
    gap: bool = False
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class LineageEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(..., alias="from")
    to: str
    label: Optional[str] = Field(None, min_length=1, max_length=40)
    gap: bool = False


class LineageDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["lineage"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    covered_label: str = Field("covered by automated lineage", min_length=1, max_length=60)
    gap_label: str = Field("not covered by automated lineage", min_length=1, max_length=60)
    nodes: List[LineageNode] = Field(..., min_length=2)
    edges: List[LineageEdge] = Field(..., min_length=1)


MODELS = {"": LineageDiagram, "nodes": LineageNode, "edges": LineageEdge}


def validate_lineage_data(data: Dict[str, object]) -> LineageDiagram:
    return kit.validate_with(LineageDiagram, MODELS, check_lineage, data)


def _columns(diagram: LineageDiagram) -> Dict[str, int]:
    column = {node.id: 0 for node in diagram.nodes}
    for _ in range(len(diagram.nodes)):
        changed = False
        for edge in diagram.edges:
            if column[edge.to] < column[edge.from_] + 1:
                column[edge.to] = column[edge.from_] + 1
                changed = True
        if not changed:
            break
    # Pull each node right, next to the first node it feeds, so short paths do not run long.
    for _ in range(len(diagram.nodes)):
        changed = False
        for node in diagram.nodes:
            targets = [column[edge.to] for edge in diagram.edges if edge.from_ == node.id]
            if targets and min(targets) - 1 > column[node.id]:
                column[node.id] = min(targets) - 1
                changed = True
        if not changed:
            break
    return column


def build_lineage_scene(diagram: LineageDiagram, caption: bool = True) -> Scene:
    column = _columns(diagram)
    texts = {node.id: kit.block(node.label, node.text, NODE_W - 14, 2, 2) for node in diagram.nodes}
    heights = {node.id: kit.block_height(texts[node.id], 46.0) for node in diagram.nodes}
    groups: Dict[int, List[LineageNode]] = {}
    for node in diagram.nodes:
        groups.setdefault(column[node.id], []).append(node)
    totals = {c: sum(heights[n.id] for n in members) + ROW_GAP * (len(members) - 1) for c, members in groups.items()}
    tallest = max(totals.values())
    place: Dict[str, tuple] = {}
    for c, members in groups.items():
        y = MARGIN + (tallest - totals[c]) / 2
        x = MARGIN + c * (NODE_W + COLUMN_GAP)
        for node in members:
            place[node.id] = (x, y, NODE_W, heights[node.id])
            y += heights[node.id] + ROW_GAP
    boxes, lines, labels, frames = [], [], [], []
    for node in diagram.nodes:
        x, y, w, h = place[node.id]
        if node.gap:
            kit.dashed(node.id, x, y, w, h, kit.CRITICAL, texts[node.id], frames, labels)
        else:
            boxes.append(kit.box(node.id, x, y, w, h, kit.ACCENT, texts[node.id], link=node.link, note=node.note,
                                 kind="lineage-node"))
    for index, edge in enumerate(diagram.edges):
        sx, sy, sw, sh = place[edge.from_]
        tx, ty, tw, th = place[edge.to]
        start = (sx + sw, sy + sh / 2)
        # Several edges into one node enter it spread down its side, in the order of their sources.
        incoming = sorted((e for e in diagram.edges if e.to == edge.to), key=lambda e: place[e.from_][1])
        rank = incoming.index(edge)
        end = (tx, ty + th * (rank + 1) / (len(incoming) + 1))
        gap = edge.gap
        stroke = kit.CRITICAL[1] if gap else kit.LINE_COLOUR
        if column[edge.to] == column[edge.from_] + 1 or abs(start[1] - end[1]) < 0.5:
            points = () if abs(start[1] - end[1]) < 0.5 else ((start[0] + COLUMN_GAP / 2, start[1]),
                                                              (start[0] + COLUMN_GAP / 2, end[1]))
        else:
            # A long edge runs above the boxes in between, then drops into its target.
            over = MARGIN - 8 - 6 * index
            points = ((start[0] + 10, start[1]), (start[0] + 10, over), (end[0] - 12, over), (end[0] - 12, end[1]))
        lines.append(kit.line(start[0], start[1], end[0], end[1], stroke=stroke, dashed=bool(gap), points=points))
        if edge.label:
            labels.append(kit.label(f"edge-{index + 1}", start[0] + 4, start[1] - kit.LINE_H - 4, COLUMN_GAP + 40,
                                    (kit.SceneText(edge.label, kit.TEXT_SIZE, color=kit.MUTED),)))
    width = MARGIN + (max(column.values()) + 1) * (NODE_W + COLUMN_GAP) - COLUMN_GAP + MARGIN
    height = MARGIN + tallest + MARGIN
    top = min([MARGIN] + [p[1] for line in lines for p in line.points]) - 4
    scene = Scene(width=width, height=height, frames=frames, boxes=boxes, lines=lines, labels=labels)
    if top < MARGIN - 4:
        _shift_down(scene, MARGIN - top)
    if any(node.gap for node in diagram.nodes) or any(edge.gap for edge in diagram.edges):
        add_key(scene, [(diagram.covered_label, kit.ACCENT), (diagram.gap_label, kit.CRITICAL)])
    return kit.finish(scene, diagram, caption)


def _shift_down(scene: Scene, dy: float) -> None:
    from dataclasses import replace

    scene.boxes = [replace(b, y=b.y + dy) for b in scene.boxes]
    scene.frames = [replace(f, y=f.y + dy) for f in scene.frames]
    scene.labels = [replace(label, y=label.y + dy) for label in scene.labels]
    scene.lines = [replace(line, y1=line.y1 + dy, y2=line.y2 + dy, points=tuple((x, y + dy) for x, y in line.points))
                   for line in scene.lines]
    scene.height += dy


def place_lineage(diagram: LineageDiagram) -> LineageDiagram:
    return diagram


def check_lineage(diagram: LineageDiagram):
    rule = "diagram_lineage_rule"
    problems = kit.unique_ids([node.id for node in diagram.nodes], rule)
    if len(diagram.nodes) > MAX_NODES:
        problems.append(problem(rule, f"a lineage shows at most {MAX_NODES} nodes; split it"))
    known = {node.id for node in diagram.nodes}
    for edge in diagram.edges:
        for end in (edge.from_, edge.to):
            if end not in known:
                problems.append(problem(rule, f"edge names unknown node '{end}'"))
        if edge.from_ == edge.to:
            problems.append(problem(rule, f"node '{edge.from_}' cannot feed itself"))
    if not problems:
        # A cycle has no first column: lineage runs one way.
        column = _columns(diagram)
        if any(column[edge.to] <= column[edge.from_] for edge in diagram.edges):
            problems.append(problem(rule, "lineage runs one way; remove the edge that closes a cycle"))
    linked = {edge.from_ for edge in diagram.edges} | {edge.to for edge in diagram.edges}
    for node in diagram.nodes:
        if node.id not in linked:
            problems.append(problem(rule, f"node '{node.id}' has no edge", "warning"))
    problems += kit.link_problems(diagram.nodes, rule)
    return problems


def lineage_visible_text(diagram: LineageDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for node in diagram.nodes:
        texts += [value for value in (node.label, node.text) if value]
    texts += [edge.label for edge in diagram.edges if edge.label]
    if any(node.gap for node in diagram.nodes) or any(edge.gap for edge in diagram.edges):
        texts += [diagram.covered_label, diagram.gap_label]
    return texts


def lineage_to_yaml(diagram: LineageDiagram) -> str:
    return kit.dump(diagram)
