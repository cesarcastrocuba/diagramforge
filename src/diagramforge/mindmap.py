"""Mind maps: one central topic and its branches, drawn out to both sides.

A ``mindmap`` puts its topic (the node without ``parent``) in the middle. Its children are the
main branches; every branch has its own colour, and its own sub-branches carry it. Branches go
to the right of the topic and to the left, split so the two sides hold about the same number of
leaves, and read top to bottom on each side, in the order they are written.

The layout is automatic: every leaf has its own row, a parent sits level with the middle of its
children, and each level has its own column, so a map of a chapter keeps the chapter's order.
Straight lines join the topic to its main branches; further out, each branch's lines run along a
bus in the branch's colour. ``layout: right`` puts every branch on the right, like an outline.

``outline_to_mindmap`` builds one from Markdown headings, so a chapter's map comes from its
outline and needs no drawing by hand. It reads any Markdown: no forge's format is assumed.
"""

from __future__ import annotations

import re
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge.layout import (
    CAPTION_HEIGHT,
    MARGIN,
    TEXT_PAD,
    Scene,
    SceneBox,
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
from diagramforge.security_style import LINE_COLOUR, TEXT_COLOUR, problem

ROOT_W = 164.0
BRANCH_W = 176.0
LEAF_W = 156.0
COLUMN_GAP = 44.0
ROW_GAP = 10.0
BRANCH_GAP = 18.0
LINE_H = 13.0
ROOT_SIZE = 11.5
BRANCH_SIZE = 10.0
LEAF_SIZE = 9.0
MAX_LINES = 3
ROOT_TINT = ("#DCE8F7", "#2B6CB0")

# One tint per main branch (fill, stroke), in order; they repeat after the last. Light fills with
# dark strokes and the token's text colour, so text passes contrast on light and dark pages.
BRANCH_TINTS: Tuple[Tuple[str, str], ...] = (
    ("#E6F4F1", "#0F766E"),
    ("#FDF2E9", "#B54708"),
    ("#F4F3FF", "#5925DC"),
    ("#ECFDF3", "#067647"),
    ("#FDF2FA", "#C11574"),
    ("#EFF8FF", "#175CD3"),
)


class MindmapNode(BaseModel):
    """One node: the topic (no parent), a main branch or a sub-branch."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ELEMENT_ID_PATTERN)
    label: str = Field(..., min_length=1)
    parent: Optional[str] = Field(None, pattern=ELEMENT_ID_PATTERN)
    side: Optional[Literal["left", "right"]] = None
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)

    @property
    def at(self) -> None:
        """Nodes are always laid out automatically; there is no grid cell."""
        return None


class MindmapDiagram(BaseModel):
    """A complete mind map: one topic and its branches."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["mindmap"] = "mindmap"
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    layout: Optional[Literal["auto", "right"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    nodes: List[MindmapNode] = Field(..., min_length=1)


MINDMAP_MODELS = {"": MindmapDiagram, "nodes": MindmapNode}


def validate_mindmap_data(data: Dict[str, object]) -> MindmapDiagram:
    try:
        diagram = MindmapDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, MINDMAP_MODELS)) from error
    errors = [p.message for p in _structure_problems(diagram)]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def _structure_problems(diagram: MindmapDiagram):
    """The rules without which there is no map to draw."""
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
                "diagram_mindmap_root",
                f"a mind map has exactly one topic (a node without parent); found {len(roots)}"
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
        cycle = False
        while current is not None and current in parents:
            if current in seen:
                cycle = True
                break
            seen.add(current)
            current = parents[current]
        if cycle:
            problems.append(problem("diagram_mindmap_cycle", f"node '{node.id}' is its own ancestor"))
            break
    return problems


def _children(diagram: MindmapDiagram) -> Dict[Optional[str], List[MindmapNode]]:
    children: Dict[Optional[str], List[MindmapNode]] = {}
    for node in diagram.nodes:
        children.setdefault(node.parent, []).append(node)
    return children


def _shape(depth: int) -> Tuple[float, float]:
    """Width and text size of a node at ``depth`` (0 is the topic)."""
    if depth == 0:
        return ROOT_W, ROOT_SIZE
    if depth == 1:
        return BRANCH_W, BRANCH_SIZE
    return LEAF_W, LEAF_SIZE


def _lines(label: str, depth: int) -> List[str]:
    width, size = _shape(depth)
    return wrap_text(label, width - 2 * TEXT_PAD, size)


def _height(label: str, depth: int) -> float:
    count = min(len(_lines(label, depth)), MAX_LINES)
    return max(30.0, count * LINE_H + 2 * TEXT_PAD + (8.0 if depth == 0 else 0.0))


def _leaves(node: MindmapNode, children: Dict[Optional[str], List[MindmapNode]]) -> int:
    kids = children.get(node.id, [])
    return sum(_leaves(kid, children) for kid in kids) if kids else 1


def _sides(diagram: MindmapDiagram, children) -> Tuple[List[MindmapNode], List[MindmapNode]]:
    """Main branches to the right and to the left, each in written order."""
    root = children[None][0]
    branches = children.get(root.id, [])
    if diagram.layout == "right":
        return list(branches), []
    if any(branch.side for branch in branches):
        right = [b for b in branches if b.side != "left"]
        left = [b for b in branches if b.side == "left"]
        return right, left
    total = sum(_leaves(branch, children) for branch in branches)
    right: List[MindmapNode] = []
    count = 0
    for branch in branches:
        if right and count >= total / 2:
            break
        right.append(branch)
        count += _leaves(branch, children)
    return right, branches[len(right):]


def build_mindmap_scene(diagram: MindmapDiagram, caption: bool = True) -> Scene:
    children = _children(diagram)
    root = children[None][0]
    right, left = _sides(diagram, children)
    tint_of: Dict[str, Tuple[str, str]] = {}
    for index, branch in enumerate(children.get(root.id, [])):
        tint_of[branch.id] = BRANCH_TINTS[index % len(BRANCH_TINTS)]

    # Rows: (node, depth, y-centre) relative to the top of its side; x is set per depth.
    placed: Dict[str, Tuple[float, float, float, float, int, str]] = {}  # id -> x, y, w, h, depth, side

    def span(node: MindmapNode, depth: int) -> float:
        kids = children.get(node.id, [])
        own = _height(node.label, depth)
        if not kids:
            return own
        inner = sum(span(kid, depth + 1) for kid in kids) + ROW_GAP * (len(kids) - 1)
        return max(own, inner)

    def column_x(depth: int, side: str) -> float:
        """Left edge of a node at ``depth`` on ``side``, the topic's centre at x = 0."""
        offset = ROOT_W / 2 + COLUMN_GAP
        for level in range(1, depth):
            offset += _shape(level)[0] + COLUMN_GAP
        width = _shape(depth)[0]
        return offset if side == "right" else -offset - width

    def place(node: MindmapNode, depth: int, top: float, side: str, branch: str) -> None:
        total = span(node, depth)
        own = _height(node.label, depth)
        kids = children.get(node.id, [])
        if kids:
            inner = sum(span(kid, depth + 1) for kid in kids) + ROW_GAP * (len(kids) - 1)
            cursor = top + (total - inner) / 2
            for kid in kids:
                place(kid, depth + 1, cursor, side, branch)
                cursor += span(kid, depth + 1) + ROW_GAP
            first, last = placed[kids[0].id], placed[kids[-1].id]
            centre = (first[1] + first[3] / 2 + last[1] + last[3] / 2) / 2
        else:
            centre = top + total / 2
        width = _shape(depth)[0]
        placed[node.id] = (column_x(depth, side), centre - own / 2, width, own, depth, branch)

    heights = {}
    for side, branches in (("right", right), ("left", left)):
        cursor = 0.0
        for branch in branches:
            place(branch, 1, cursor, side, branch.id)
            cursor += span(branch, 1) + BRANCH_GAP
        heights[side] = max(0.0, cursor - BRANCH_GAP)
    # Centre each side on the topic.
    root_h = _height(root.label, 0)
    tallest = max(heights["right"], heights["left"], root_h)
    for side, branches in (("right", right), ("left", left)):
        shift = (tallest - heights[side]) / 2
        ids = _descendants(branches, children)
        for node_id in ids:
            x, y, w, h, depth, branch = placed[node_id]
            placed[node_id] = (x, y + shift, w, h, depth, branch)
    placed[root.id] = (-ROOT_W / 2, (tallest - root_h) / 2, ROOT_W, root_h, 0, "")

    min_x = min(x for x, *_ in placed.values())
    max_x = max(x + w for x, _y, w, *_ in placed.values())
    dx = MARGIN - min_x
    dy = MARGIN
    boxes: List[SceneBox] = []
    lines: List[SceneLine] = []
    for node in diagram.nodes:
        x, y, w, h, depth, branch = placed[node.id]
        x += dx
        y += dy
        _width, size = _shape(depth)
        fill, stroke = ROOT_TINT if depth == 0 else tint_of[branch]
        if depth >= 2:
            fill = "#FFFFFF"
        text = tuple(
            SceneText(line, size, bold=depth <= 1) for line in _lines(node.label, depth)[:MAX_LINES]
        )
        boxes.append(
            SceneBox(
                id=node.id,
                kind="mindmap-node",
                x=x,
                y=y,
                w=w,
                h=h,
                fill=fill,
                stroke=stroke,
                text=text,
                shape="round",
                stroke_width=1.5 if depth <= 1 else 1.0,
                text_color=TEXT_COLOUR,
                link=node.link,
                note=node.note,
            )
        )
        if node.parent is None:
            continue
        px, py, pw, ph, _pdepth, _pbranch = placed[node.parent]
        px += dx
        py += dy
        to_right = x > px
        x1 = px + pw if to_right else px
        x2 = x if to_right else x + w
        y1 = py + ph / 2
        if depth == 1:
            # Main branches leave the topic at points spread along its side, in order.
            group = right if to_right else left
            index = [b.id for b in group].index(node.id)
            y1 = py + ph * (index + 1) / (len(group) + 1)
        y2 = y + h / 2
        middle = (x1 + x2) / 2
        lines.append(
            SceneLine(
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                arrow="none",
                # From the topic a straight line to each main branch; further out, an elbow
                # along the branch's own bus, in the branch's colour.
                points=((middle, y1), (middle, y2)) if depth >= 2 and abs(y1 - y2) > 0.5 else (),
                source=node.parent,
                target=node.id,
                glued=False,
                stroke=tint_of.get(branch, (LINE_COLOUR, LINE_COLOUR))[1],
            )
        )
    scene = Scene(
        width=max_x - min_x + 2 * MARGIN,
        height=tallest + 2 * MARGIN,
        boxes=boxes,
        lines=lines,
    )
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def _descendants(branches: List[MindmapNode], children) -> List[str]:
    out: List[str] = []
    stack = list(branches)
    while stack:
        node = stack.pop()
        out.append(node.id)
        stack.extend(children.get(node.id, []))
    return out


def place_mindmap(diagram: MindmapDiagram) -> MindmapDiagram:
    """A mind map is always automatic; there is nothing to freeze."""
    return diagram


def check_mindmap(diagram: MindmapDiagram):
    problems = list(_structure_problems(diagram))
    if problems:
        return problems
    children = _children(diagram)
    depth_of: Dict[str, int] = {}

    def walk(node: MindmapNode, depth: int) -> None:
        depth_of[node.id] = depth
        for kid in children.get(node.id, []):
            walk(kid, depth + 1)

    walk(children[None][0], 0)
    from diagramforge.svg import safe_link

    for node in diagram.nodes:
        if node.link and not safe_link(node.link):
            problems.append(
                problem(
                    "diagram_mindmap_rule",
                    f"node '{node.id}' link must be a #fragment, a relative path or an http(s) address",
                )
            )
        if node.side and node.parent is not None and depth_of[node.id] != 1:
            problems.append(
                problem(
                    "diagram_mindmap_rule",
                    f"node '{node.id}' sets side but is not a main branch; only main branches choose a side",
                    severity="warning",
                )
            )
        if len(_lines(node.label, depth_of[node.id])) > MAX_LINES:
            problems.append(
                problem(
                    "diagram_text_overflow",
                    f"node '{node.id}' label needs more than three lines; shorten it",
                    severity="warning",
                )
            )
    deepest = max(depth_of.values())
    if deepest > 4:
        problems.append(
            problem(
                "diagram_mindmap_rule",
                f"the map is {deepest} levels deep; keep it to four and draw a deep branch as its own map",
                severity="warning",
            )
        )
    if len(diagram.nodes) > 60:
        problems.append(
            problem(
                "diagram_mindmap_rule",
                f"the map has {len(diagram.nodes)} nodes; keep one map to sixty or fewer",
                severity="warning",
            )
        )
    return problems


def mindmap_visible_text(diagram: MindmapDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts.extend(node.label for node in diagram.nodes)
    return texts


def mindmap_to_yaml(diagram: MindmapDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": "mindmap"}
    if diagram.title:
        data["title"] = diagram.title
    if diagram.alt:
        data["alt"] = diagram.alt
    if diagram.layout:
        data["layout"] = diagram.layout
    if diagram.legend:
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    nodes: List[Dict[str, object]] = []
    for node in diagram.nodes:
        entry: Dict[str, object] = {"id": node.id, "label": node.label}
        if node.parent:
            entry["parent"] = node.parent
        if node.side:
            entry["side"] = node.side
        if node.link:
            entry["link"] = node.link
        if node.note:
            entry["note"] = node.note
        nodes.append(entry)
    data["nodes"] = nodes
    return dump_extended(data)


def mindmap_to_mermaid(diagram: MindmapDiagram) -> List[str]:
    """Mermaid ``mindmap`` source: indentation carries the tree; colours and sides are Mermaid's."""
    children = _children(diagram)
    lines = ["mindmap"]

    def text(label: str) -> str:
        return re.sub(r"[()\[\]{}]", "", label).replace("\n", " ").strip()

    def walk(node: MindmapNode, depth: int) -> None:
        indent = "  " * (depth + 1)
        if depth == 0:
            lines.append(f"{indent}{node.id}(({text(node.label)}))")
        else:
            lines.append(f"{indent}{node.id}[{text(node.label)}]")
        for kid in children.get(node.id, []):
            walk(kid, depth + 1)

    walk(children[None][0], 0)
    return lines


# Markdown headings -> mind map ------------------------------------------------------------------

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_ATTRS = re.compile(r"\s*\{[^}]*\}\s*$")
_ANCHOR = re.compile(r"#([A-Za-z][\w:.-]*)")
_FENCE = re.compile(r"^(```+|~~~+)")
_DIV = re.compile(r"^(:{3,})\s*(.*)$")


def _plain(text: str) -> str:
    """Heading text without links, emphasis, code marks or footnote marks."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[\^[^\]]+\]", "", text)
    text = re.sub(r"[*_`]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _slug(text: str) -> str:
    text = re.sub(r"^(\d+(\.\d+)*|[A-Z](\.\d+)+)\.?\s+", "", text)  # a heading's own number
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not slug or not slug[0].isalpha():
        slug = f"n-{slug}" if slug else "n"
    return slug


def outline_headings(markdown: str) -> List[Tuple[int, str, Optional[str]]]:
    """``(level, text, anchor)`` of each heading, outside code blocks and fenced divs.

    Headings inside a fenced div (``::: {.callout-note}`` in Quarto or Pandoc) are a box's title,
    not part of the outline, so they are left out.
    """
    return [(level, text, anchor) for level, text, anchor, _note in outline_sections(markdown)]


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'“‘(])")


def _first_sentence(lines: List[str]) -> Optional[str]:
    # A leading bold label ("**Definition.**") names the paragraph's role, not its content.
    text = _plain(re.sub(r"^\*\*[^*]{1,40}[.:]\*\*\s*", "", " ".join(lines)))
    if not text:
        return None
    sentence = _SENTENCE_END.split(text, maxsplit=1)[0].strip()
    return sentence[:600] if sentence else None


def outline_sections(markdown: str) -> List[Tuple[int, str, Optional[str], Optional[str]]]:
    """``(level, text, anchor, note)``: each heading and the first sentence of its first paragraph.

    The note is the section's own words, the first sentence of the first plain paragraph under the
    heading (not a list, table, quote, code block or fenced div), or None when the section opens
    with a subsection.
    """
    headings: List[Tuple[int, str, Optional[str], Optional[str]]] = []
    paragraph: List[str] = []
    waiting = False  # the last heading has no note yet

    def close_paragraph() -> None:
        nonlocal waiting
        if waiting and paragraph and headings:
            level, text, anchor, _none = headings[-1]
            headings[-1] = (level, text, anchor, _first_sentence(paragraph))
            waiting = False
        paragraph.clear()

    fence: Optional[str] = None
    divs = 0
    for raw in markdown.splitlines():
        line = raw.rstrip()
        marker = _FENCE.match(line.lstrip())
        if fence is not None:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            continue
        if marker:
            close_paragraph()
            fence = marker.group(1)
            continue
        div = _DIV.match(line)
        if div:
            close_paragraph()
            divs = divs + 1 if div.group(2) else max(0, divs - 1)
            continue
        if divs:
            continue
        heading = _HEADING.match(line)
        if not heading:
            stripped = line.strip()
            if not stripped:
                close_paragraph()
            elif waiting and (paragraph or not re.match(r"^([-*+]\s|[>|]|\d+[.)]\s|<|!\[|\\)", stripped)):
                paragraph.append(stripped)
            continue
        close_paragraph()
        waiting = False
        text = heading.group(2)
        attrs = _ATTRS.search(text)
        anchor = None
        if attrs:
            found = _ANCHOR.search(attrs.group(0))
            anchor = found.group(1) if found else None
            text = text[: attrs.start()]
        text = _plain(text)
        if text:
            headings.append((len(heading.group(1)), text, anchor, None))
            waiting = True
    close_paragraph()
    return headings


def outline_to_mindmap(
    markdown: str,
    *,
    depth: int = 3,
    title: Optional[str] = None,
    alt: Optional[str] = None,
    link_base: Optional[str] = None,
    notes: bool = True,
) -> MindmapDiagram:
    """A mind map of a Markdown file's headings.

    The topic is the first top-level heading when there is exactly one (a chapter); otherwise
    ``title`` is the topic and the top-level headings are the main branches. ``depth`` is how
    many levels of headings under the topic the map keeps. A node's id comes from the heading's
    anchor (``{#sec-...}``) when it has one, else from its words.

    With ``link_base`` (the page the Markdown becomes, such as ``ch06-identity.html``), a node
    whose heading has an anchor links to ``link_base#anchor``; a heading without one links to the
    closest anchored heading above it. With ``notes``, each node carries the first sentence of its
    section as a note.
    """
    if depth < 1:
        raise DiagramError("depth must be 1 or more")
    sections = outline_sections(markdown)
    headings = [(level, text, anchor) for level, text, anchor, _note in sections]
    note_of = {index: note for index, (*_rest, note) in enumerate(sections)}
    if not headings:
        raise DiagramError("the Markdown has no headings to map")
    top = min(level for level, _text, _anchor in headings)
    tops = [h for h in headings if h[0] == top]
    used: Dict[str, int] = {}

    def unique(base: str) -> str:
        base = base.lower().replace(":", "-").replace(".", "-")
        if not re.match(ELEMENT_ID_PATTERN, base):
            base = _slug(base)
        count = used.get(base, 0)
        used[base] = count + 1
        return base if count == 0 else f"{base}-{count + 1}"

    def extras(index: int, anchor: Optional[str], inherited: Optional[str]) -> Dict[str, str]:
        out: Dict[str, str] = {}
        target = anchor or inherited
        if link_base is not None and target:
            out["link"] = f"{link_base}#{target}"
        if notes and note_of.get(index):
            out["note"] = str(note_of[index])
        return out

    nodes: List[MindmapNode] = []
    if len(tops) == 1:
        level0, text0, anchor0 = tops[0]
        first = headings.index(tops[0])
        root_id = unique(anchor0 or _slug(text0))
        nodes.append(MindmapNode(id=root_id, label=text0, **extras(first, anchor0, None)))
        rest = list(enumerate(headings))[first + 1 :]
        base_level = level0
    else:
        root_label = title or "Outline"
        root_id = unique(_slug(root_label))
        nodes.append(MindmapNode(id=root_id, label=root_label))
        rest = list(enumerate(headings))
        base_level = top - 1
    root_anchor = tops[0][2] if len(tops) == 1 else None
    stack: List[Tuple[int, str, Optional[str]]] = [(base_level, root_id, root_anchor)]
    for index, (level, text, anchor) in rest:
        if level <= base_level:
            continue
        while stack and stack[-1][0] >= level:
            stack.pop()
        inherited = next((a for _l, _i, a in reversed(stack) if a), None)
        if level - base_level > depth:
            continue
        parent = stack[-1][1] if stack else root_id
        node_id = unique(anchor or _slug(text))
        nodes.append(MindmapNode(id=node_id, label=text, parent=parent, **extras(index, anchor, inherited)))
        stack.append((level, node_id, anchor or inherited))
    diagram = MindmapDiagram(
        title=title if len(tops) == 1 and title else None,
        alt=alt or f"Mind map of {nodes[0].label}: its sections and their parts.",
        nodes=nodes,
    )
    return validate_mindmap_data(diagram.model_dump(exclude_none=True))
