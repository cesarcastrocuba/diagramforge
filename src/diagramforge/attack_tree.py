"""Attack trees, as Bruce Schneier described them (Dr. Dobb's Journal, December 1999).

An ``attack-tree`` puts the attacker's goal at the root and refines it, level by level, into the
ways to reach it. A node's children are alternatives (``gate: or``, the default) or steps that
are all needed (``gate: and``); the gate is written under the node. A leaf may carry the
attacker's ``feasibility`` (``low``, ``medium``, ``high``), tinted with the shared security
scale and named in the key, and the ``mitigations`` that block it, drawn under the leaf.

The layout is automatic and top-down: every leaf has its own column, a parent sits centred over
its children, and lines run down from a parent to a bus and from the bus to each child.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge.layout import (
    CAPTION_HEIGHT,
    MARGIN,
    TEXT_PAD,
    Scene,
    SceneBox,
    SceneLabel,
    SceneLine,
    SceneText,
    wrap_text,
)
from diagramforge.model import (
    ELEMENT_ID_PATTERN,
    DiagramError,
    describe_validation_errors,
    diagram_caption,
)
from diagramforge.security_style import (
    BAD,
    GOOD,
    LINE_COLOUR,
    MIDDLE,
    MUTED,
    PLAIN,
    TEXT_COLOUR,
    add_key,
    feasibility_tint,
    problem,
)

NODE_W = 132.0
NODE_H = 52.0
COLUMN_GAP = 16.0
LEVEL_GAP = 40.0
MIT_H = 30.0
MIT_GAP = 6.0
MIT_TOP_GAP = 14.0
LABEL_SIZE = 9.5
SMALL_SIZE = 8.0
GATE_W = 30.0
GATE_H = 14.0
ROOT_TINT = ("#DCE8F7", "#2B6CB0")
MIT_TINT = ("#FFFFFF", "#067647")


class AttackNode(BaseModel):
    """One node: the goal (no parent), a sub-goal or an attack step (a leaf)."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ELEMENT_ID_PATTERN)
    label: str = Field(..., min_length=1)
    parent: Optional[str] = Field(None, pattern=ELEMENT_ID_PATTERN)
    gate: Literal["or", "and"] = "or"
    feasibility: Optional[Literal["low", "medium", "high"]] = None
    mitigations: List[str] = Field(default_factory=list)

    @property
    def at(self) -> None:
        """Nodes are always laid out automatically; there is no grid cell."""
        return None


class AttackTreeDiagram(BaseModel):
    """A complete attack tree: one goal and its refinements."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["attack-tree"] = "attack-tree"
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    layout: Optional[Literal["auto"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    nodes: List[AttackNode] = Field(..., min_length=1)


ATTACK_TREE_MODELS = {"": AttackTreeDiagram, "nodes": AttackNode}


def validate_attack_tree_data(data: Dict[str, object]) -> AttackTreeDiagram:
    try:
        diagram = AttackTreeDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, ATTACK_TREE_MODELS)) from error
    errors = [p.message for p in _structure_problems(diagram)]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def _structure_problems(diagram: AttackTreeDiagram):
    """The rules without which there is no tree to draw."""
    problems = []
    ids: Dict[str, int] = {}
    for node in diagram.nodes:
        ids[node.id] = ids.get(node.id, 0) + 1
    for identifier, count in ids.items():
        if count > 1:
            problems.append(problem("diagram_duplicate_id", f"node '{identifier}' is declared {count} times"))
    roots = [node.id for node in diagram.nodes if node.parent is None]
    if len(roots) != 1:
        problems.append(
            problem(
                "diagram_attack_tree_root",
                f"an attack tree has exactly one goal (a node without parent); found {len(roots)}"
                + (f": {', '.join(roots)}" if roots else ""),
            )
        )
    for node in diagram.nodes:
        if node.parent is not None and node.parent not in ids:
            problems.append(
                problem("diagram_unknown_id", f"node '{node.id}' names parent '{node.parent}', which is not a node")
            )
    parents = {node.id: node.parent for node in diagram.nodes}
    for node in diagram.nodes:
        seen = {node.id}
        current = parents.get(node.id)
        while current is not None and current in parents:
            if current in seen:
                problems.append(problem("diagram_attack_tree_cycle", f"node '{node.id}' is its own ancestor"))
                break
            seen.add(current)
            current = parents[current]
        else:
            continue
        break
    return problems


def _children(diagram: AttackTreeDiagram) -> Dict[Optional[str], List[AttackNode]]:
    children: Dict[Optional[str], List[AttackNode]] = {}
    for node in diagram.nodes:
        children.setdefault(node.parent, []).append(node)
    return children


def _node_text(node: AttackNode) -> Tuple[SceneText, ...]:
    width = NODE_W - 2 * TEXT_PAD
    lines = [SceneText(line, LABEL_SIZE, bold=node.parent is None) for line in wrap_text(node.label, width, LABEL_SIZE)[:3]]
    if node.feasibility:
        lines.append(SceneText(f"Feasibility: {node.feasibility}", SMALL_SIZE, color=MUTED))
    return tuple(lines)


def build_attack_tree_scene(diagram: AttackTreeDiagram, caption: bool = True) -> Scene:
    children = _children(diagram)
    root = children[None][0]
    boxes: List[SceneBox] = []
    lines: List[SceneLine] = []
    labels: List[SceneLabel] = []
    centres: Dict[str, float] = {}
    depth_of: Dict[str, int] = {}
    next_column = [MARGIN]
    deepest = [MARGIN + NODE_H]

    def place(node: AttackNode, depth: int) -> None:
        depth_of[node.id] = depth
        kids = children.get(node.id, [])
        if not kids:
            centres[node.id] = next_column[0] + NODE_W / 2
            next_column[0] += NODE_W + COLUMN_GAP
            return
        for kid in kids:
            place(kid, depth + 1)
        centres[node.id] = (centres[kids[0].id] + centres[kids[-1].id]) / 2

    place(root, 0)

    def top_of(node_id: str) -> float:
        return MARGIN + depth_of[node_id] * (NODE_H + LEVEL_GAP)

    for node in diagram.nodes:
        x = centres[node.id] - NODE_W / 2
        y = top_of(node.id)
        if node.parent is None:
            fill, stroke = ROOT_TINT
        else:
            fill, stroke = feasibility_tint(node.feasibility)
        boxes.append(
            SceneBox(
                id=node.id,
                kind="attack-node",
                x=x,
                y=y,
                w=NODE_W,
                h=NODE_H,
                fill=fill,
                stroke=stroke,
                text=_node_text(node),
                shape="rect" if children.get(node.id) else "round",
                stroke_width=1.5 if node.parent is None else 1.0,
                text_color=TEXT_COLOUR,
            )
        )
        deepest[0] = max(deepest[0], y + NODE_H)
        mit_y = y + NODE_H + MIT_TOP_GAP
        for index, mitigation in enumerate(node.mitigations):
            box_id = f"{node.id}-mitigation-{index + 1}"
            boxes.append(
                SceneBox(
                    id=box_id,
                    kind="attack-mitigation",
                    x=x + 8,
                    y=mit_y,
                    w=NODE_W - 16,
                    h=MIT_H,
                    fill=MIT_TINT[0],
                    stroke=MIT_TINT[1],
                    text=tuple(
                        SceneText(line, SMALL_SIZE)
                        for line in wrap_text(mitigation, NODE_W - 16 - 2 * TEXT_PAD, SMALL_SIZE)[:2]
                    ),
                    shape="rect",
                    text_color=TEXT_COLOUR,
                )
            )
            mit_y += MIT_H + MIT_GAP
        if node.mitigations:
            lines.append(
                SceneLine(
                    x1=centres[node.id],
                    y1=y + NODE_H,
                    x2=centres[node.id],
                    y2=y + NODE_H + MIT_TOP_GAP,
                    arrow="none",
                    dashed=True,
                    source=node.id,
                    target=f"{node.id}-mitigation-1",
                    glued=False,
                    stroke=MIT_TINT[1],
                )
            )
            deepest[0] = max(deepest[0], mit_y - MIT_GAP)
        kids = children.get(node.id, [])
        if not kids:
            continue
        bottom = y + NODE_H
        bus = bottom + LEVEL_GAP / 2
        for kid in kids:
            lines.append(
                SceneLine(
                    x1=centres[node.id],
                    y1=bottom,
                    x2=centres[kid.id],
                    y2=top_of(kid.id),
                    arrow="none",
                    points=((centres[node.id], bus), (centres[kid.id], bus)),
                    source=node.id,
                    target=kid.id,
                    glued=False,
                    stroke=LINE_COLOUR,
                )
            )
        if len(kids) > 1:
            labels.append(
                SceneLabel(
                    id=f"{node.id}-gate",
                    x=centres[node.id] - GATE_W / 2,
                    y=bottom + (LEVEL_GAP / 2 - GATE_H) / 2,
                    w=GATE_W,
                    h=GATE_H,
                    text=(SceneText(node.gate.upper(), SMALL_SIZE, bold=True),),
                    stroke=LINE_COLOUR,
                    text_color=TEXT_COLOUR,
                )
            )
    width = next_column[0] - COLUMN_GAP + MARGIN
    scene = Scene(width=max(width, NODE_W + 2 * MARGIN), height=deepest[0] + MARGIN, boxes=boxes, lines=lines, labels=labels)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    from diagramforge.legend import legend_mode

    if legend_mode(diagram) != "none":
        used = {node.feasibility for node in diagram.nodes if node.feasibility}
        entries = [
            (f"Feasibility {name}", tint)
            for name, tint in (("high", BAD), ("medium", MIDDLE), ("low", GOOD))
            if name in used
        ]
        if any(node.mitigations for node in diagram.nodes):
            entries.append(("Mitigation", MIT_TINT))
        if any(not children.get(node.id) and not node.feasibility for node in diagram.nodes):
            entries.append(("Attack step, not rated", PLAIN))
        add_key(scene, entries)
    return scene


def place_attack_tree(diagram: AttackTreeDiagram) -> AttackTreeDiagram:
    """An attack tree is always automatic; there is nothing to freeze."""
    return diagram


def check_attack_tree(diagram: AttackTreeDiagram):
    problems = list(_structure_problems(diagram))
    children = _children(diagram)
    leaves = [node for node in diagram.nodes if not children.get(node.id)]
    for node in diagram.nodes:
        if node.mitigations and children.get(node.id):
            problems.append(
                problem(
                    "diagram_attack_tree_rule",
                    f"node '{node.id}' has children; put its mitigations on the attack steps (leaves) they block",
                )
            )
        kids = children.get(node.id, [])
        if node.gate == "and" and len(kids) < 2:
            problems.append(
                problem(
                    "diagram_attack_tree_rule",
                    f"node '{node.id}' is an AND with {len(kids)} child; an AND needs two or more steps",
                    severity="warning",
                )
            )
        if len(wrap_text(node.label, NODE_W - 2 * TEXT_PAD, LABEL_SIZE)) > 3:
            problems.append(
                problem(
                    "diagram_text_overflow",
                    f"node '{node.id}' label needs more than three lines; shorten it",
                    severity="warning",
                )
            )
    if len(leaves) > 14:
        problems.append(
            problem(
                "diagram_attack_tree_rule",
                f"the tree has {len(leaves)} attack steps; keep one tree to fourteen or fewer and "
                "draw a sub-goal as its own tree",
                severity="warning",
            )
        )
    return problems


def attack_tree_visible_text(diagram: AttackTreeDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    children = _children(diagram)
    for node in diagram.nodes:
        texts.append(node.label)
        if node.feasibility:
            texts.append(f"Feasibility: {node.feasibility}")
        texts.extend(node.mitigations)
        if len(children.get(node.id, [])) > 1:
            texts.append(node.gate.upper())
    return texts


def attack_tree_to_yaml(diagram: AttackTreeDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": "attack-tree"}
    if diagram.title:
        data["title"] = diagram.title
    if diagram.alt:
        data["alt"] = diagram.alt
    if diagram.legend:
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    nodes: List[Dict[str, object]] = []
    for node in diagram.nodes:
        entry: Dict[str, object] = {"id": node.id, "label": node.label}
        if node.parent:
            entry["parent"] = node.parent
        if node.gate != "or":
            entry["gate"] = node.gate
        if node.feasibility:
            entry["feasibility"] = node.feasibility
        if node.mitigations:
            entry["mitigations"] = list(node.mitigations)
        nodes.append(entry)
    data["nodes"] = nodes
    return dump_extended(data)
