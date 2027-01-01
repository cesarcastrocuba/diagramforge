"""Trees drawn top-down (DG-DEC-012): a decision tree and a cloud account hierarchy.

Both name their nodes once, each with its ``parent``; the root has none. The layout is a tidy
tree: every subtree takes the width it needs, children sit centred under their parent, and the
links are drawn at right angles.

- ``decision-tree`` (generic pack): steps, ``question`` nodes drawn as diamonds and ``outcome``
  nodes. A child's ``answer`` labels the branch that leads to it; ``tone`` colours an outcome
  (``critical``, ``caution``, ``good``, ``neutral``).
- ``account-hierarchy`` (infrastructure pack): an ``organization`` root, ``group`` nodes
  (organizational units, management groups, folders) whose ``text`` says the policy they apply,
  and ``account`` leaves (accounts, subscriptions, projects) that inherit it.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge import kit
from diagramforge.layout import CAPTION_HEIGHT, LINE_HEIGHT, MARGIN, Scene, SceneText, text_width
from diagramforge.model import DiagramError, describe_validation_errors, diagram_caption
from diagramforge.security_style import BAD, GOOD, MIDDLE, MUTED, NEUTRAL, problem

TREE_TYPES = ("decision-tree", "account-hierarchy")
MAX_NODES = 40
TONES = {"critical": BAD, "caution": MIDDLE, "good": GOOD, "neutral": NEUTRAL}
H_GAP, V_GAP = 18.0, 46.0


class TreeNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=120)
    text: Optional[str] = Field(None, min_length=1, max_length=200)
    parent: Optional[str] = None
    kind: Optional[Literal["step", "question", "outcome", "organization", "group", "account"]] = None
    answer: Optional[str] = Field(None, min_length=1, max_length=40)
    tone: Optional[Literal["critical", "caution", "good", "neutral"]] = None
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class TreeDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["decision-tree", "account-hierarchy"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    note: Optional[str] = Field(None, min_length=1, max_length=300)
    nodes: List[TreeNode] = Field(..., min_length=2)


MODELS = {"": TreeDiagram, "nodes": TreeNode}


def validate_tree_data(data: Dict[str, object]) -> TreeDiagram:
    try:
        diagram = TreeDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, MODELS)) from error
    errors = [p.message for p in check_tree(diagram) if p.severity == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def _kind(diagram: TreeDiagram, node: TreeNode, children: Dict[str, List[TreeNode]]) -> str:
    if node.kind:
        return node.kind
    if diagram.type == "account-hierarchy":
        if node.parent is None:
            return "organization"
        return "group" if children.get(node.id) else "account"
    return "step" if children.get(node.id) else "outcome"


# A host look may fit each box to its text (the widths below are then the wrap limits).
FIT_TEXT = False
FIT_PAD_X, FIT_PAD_Y = 13.0, 8.0


def _size(kind: str) -> tuple:
    return {"question": (170.0, 74.0), "account": (104.0, 34.0)}.get(kind, (180.0, 0.0))


def build_tree_scene(diagram: TreeDiagram, caption: bool = True) -> Scene:
    children: Dict[str, List[TreeNode]] = {}
    for node in diagram.nodes:
        if node.parent:
            children.setdefault(node.parent, []).append(node)
    root = next(node for node in diagram.nodes if node.parent is None)
    kinds = {node.id: _kind(diagram, node, children) for node in diagram.nodes}
    group_index: Dict[str, int] = {}
    texts, sizes = {}, {}
    for node in diagram.nodes:
        kind = kinds[node.id]
        width, fixed = _size(kind)
        if kind == "account":
            texts[node.id] = kit.block(node.label, node.text, width, 2, 1, size=kit.TEXT_SIZE)
        elif kind == "question":
            texts[node.id] = kit.block(node.label, None, width * 0.62, 3, 0)
        else:
            texts[node.id] = kit.block(node.label, node.text, width, 2, 3)
        sizes[node.id] = (width, fixed or kit.block_height(texts[node.id], 44.0))
        if FIT_TEXT and kind != "question":
            lines = texts[node.id]
            sizes[node.id] = (min(width, max(text_width(t.text, t.size) * (1.0 if t.bold else 0.86) for t in lines) + 2 * FIT_PAD_X),
                              sum(t.size * LINE_HEIGHT for t in lines) + 2 * FIT_PAD_Y)

    span: Dict[str, float] = {}

    def measure(node: TreeNode) -> float:
        kids = children.get(node.id, [])
        own = sizes[node.id][0]
        total = sum(measure(kid) for kid in kids) + H_GAP * (len(kids) - 1) if kids else 0.0
        span[node.id] = max(own, total)
        return span[node.id]

    measure(root)
    depth_of: Dict[str, int] = {}

    def depth(node: TreeNode, level: int) -> None:
        depth_of[node.id] = level
        for kid in children.get(node.id, []):
            depth(kid, level + 1)

    depth(root, 0)
    levels = max(depth_of.values()) + 1
    row_h = [max(sizes[n.id][1] for n in diagram.nodes if depth_of[n.id] == level) for level in range(levels)]
    row_y = [MARGIN]
    for level in range(1, levels):
        row_y.append(row_y[-1] + row_h[level - 1] + V_GAP)
    place: Dict[str, tuple] = {}

    def assign(node: TreeNode, left: float) -> None:
        width, height = sizes[node.id]
        level = depth_of[node.id]
        x = left + (span[node.id] - width) / 2
        y = row_y[level] + (row_h[level] - height) / 2
        place[node.id] = (x, y, width, height)
        kids = children.get(node.id, [])
        if kids:
            total = sum(span[kid.id] for kid in kids) + H_GAP * (len(kids) - 1)
            cursor = left + (span[node.id] - total) / 2
            for kid in kids:
                assign(kid, cursor)
                cursor += span[kid.id] + H_GAP

    assign(root, MARGIN)
    boxes, lines, labels = [], [], []
    for node in diagram.nodes:
        x, y, w, h = place[node.id]
        kind = kinds[node.id]
        if kind == "question":
            colours, shape, stroke = ("#FFFFFF", kit.tint(0)[1]), "diamond", 2.0
        elif kind == "outcome":
            colours = TONES[node.tone] if node.tone else kit.tint(len([n for n in place if kinds[n] == "outcome"]) % 4)
            shape, stroke = "round", 1.5
        elif kind == "organization":
            colours, shape, stroke = kit.tint(0), "round", 2.0
        elif kind == "group":
            if node.tone:
                colours = TONES[node.tone]
            else:
                group_index.setdefault(node.id, len(group_index) + 1)
                colours = kit.tint(group_index[node.id])
            shape, stroke = "round", 1.5
        elif kind == "account":
            colours, shape, stroke = ("#FFFFFF", "#9AA5B1"), "round", 1.0
        else:
            colours, shape, stroke = ("#FFFFFF", "#9AA5B1"), "round", 1.5
        if kind == "outcome" and not node.tone:
            colours = kit.tint(sum(1 for n in diagram.nodes[: diagram.nodes.index(node)] if kinds[n.id] == "outcome") + 1)
        node_texts = texts[node.id]
        if kind in ("question", "group") or (kind == "outcome" and node.tone):
            node_texts = tuple(SceneText(t.text, t.size, bold=t.bold, color=colours[1] if t.bold else t.color)
                               for t in node_texts)
        boxes.append(kit.box(node.id, x, y, w, h, colours, node_texts, shape=shape, stroke_width=stroke,
                             link=node.link, note=node.note, kind="tree-node"))
    for node in diagram.nodes:
        kids = children.get(node.id, [])
        if not kids:
            continue
        px, py, pw, ph = place[node.id]
        start = (px + pw / 2, py + ph)
        mid = py + ph + (10 if any(kid.answer for kid in kids) else V_GAP / 2)
        arrow = "filled" if diagram.type == "decision-tree" else "none"
        for kid in kids:
            cx, cy, cw, ch = place[kid.id]
            end = (cx + cw / 2, cy)
            if abs(end[0] - start[0]) < 0.5:
                lines.append(kit.line(start[0], start[1], end[0], end[1], arrow=arrow))
            else:
                lines.append(kit.line(start[0], start[1], end[0], end[1], arrow=arrow,
                                      points=((start[0], mid), (end[0], mid))))
            if kid.answer:
                width = text_width(kid.answer, kit.LABEL_SIZE) + 10
                labels.append(kit.label(f"{kid.id}-answer", end[0] - width / 2, mid + 3, width, (
                    SceneText(kid.answer, kit.LABEL_SIZE, bold=True, color=boxes[[b.id for b in boxes].index(kid.id)].stroke),
                ), align="center", fill="#FFFFFF"))
    width = MARGIN + span[root.id] + MARGIN
    height = row_y[-1] + row_h[-1] + MARGIN
    if diagram.note:
        labels.append(kit.label("note", MARGIN, height - MARGIN + 6, width - 2 * MARGIN,
                                (SceneText(diagram.note, kit.TEXT_SIZE + 1, color=MUTED),), align="center"))
        height += 22
    scene = Scene(width=width, height=height, boxes=boxes, lines=lines, labels=labels)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def place_tree(diagram: TreeDiagram) -> TreeDiagram:
    """Trees are always laid out automatically."""
    return diagram


def check_tree(diagram: TreeDiagram):
    from diagramforge.svg import safe_link

    problems = []
    ids = [node.id for node in diagram.nodes]
    if len(ids) != len(set(ids)):
        problems.append(problem("diagram_tree_rule", "node ids must be unique"))
    if len(ids) > MAX_NODES:
        problems.append(problem("diagram_tree_rule", f"a tree shows at most {MAX_NODES} nodes; split it"))
    roots = [node for node in diagram.nodes if node.parent is None]
    if len(roots) != 1:
        problems.append(problem("diagram_tree_rule", f"a tree needs exactly one node without a parent; it has {len(roots)}"))
    known = set(ids)
    parents = {node.id: node.parent for node in diagram.nodes}
    for node in diagram.nodes:
        if node.parent is not None and node.parent not in known:
            problems.append(problem("diagram_tree_rule", f"node '{node.id}' has unknown parent '{node.parent}'"))
        seen, cursor = set(), node.id
        while cursor is not None and cursor in parents:
            if cursor in seen:
                problems.append(problem("diagram_tree_rule", f"node '{node.id}' is its own ancestor"))
                break
            seen.add(cursor)
            cursor = parents[cursor]
        if node.link and not safe_link(node.link):
            problems.append(problem("diagram_tree_rule",
                                    f"node '{node.id}' link must be a #fragment, a relative path or an http(s) address"))
        decision = ("step", "question", "outcome")
        hierarchy = ("organization", "group", "account")
        allowed = decision if diagram.type == "decision-tree" else hierarchy
        if node.kind and node.kind not in allowed:
            problems.append(problem("diagram_tree_rule", f"node '{node.id}': a {diagram.type} uses kinds {', '.join(allowed)}"))
        if node.answer and diagram.type != "decision-tree":
            problems.append(problem("diagram_tree_rule", f"node '{node.id}': 'answer' belongs to a decision-tree"))
    if diagram.type == "decision-tree" and not problems:
        children: Dict[str, int] = {}
        for node in diagram.nodes:
            if node.parent:
                children[node.parent] = children.get(node.parent, 0) + 1
        for node in diagram.nodes:
            if node.kind == "question" and children.get(node.id, 0) < 2:
                problems.append(problem("diagram_tree_rule", f"question '{node.id}' needs at least two answers"))
    return problems


def tree_visible_text(diagram: TreeDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for node in diagram.nodes:
        texts += [value for value in (node.label, node.text, node.answer) if value]
    if diagram.note:
        texts.append(diagram.note)
    return texts


def tree_to_yaml(diagram: TreeDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data = diagram.model_dump(exclude_none=True, exclude_defaults=True)
    data = {"type": diagram.type, **{key: value for key, value in data.items() if key != "type"}}
    return dump_extended(data)
