"""Infographics: a few items laid out to be read at a glance (DG-DEC-006).

Six types share one model, a list of ``items`` (each a ``label``, an optional ``text``, an
optional ``value``, and the ``link`` and ``note`` every node may carry):

- ``steps``: numbered steps from left to right, in rows of up to four.
- ``cycle``: items on a circle, each arrow leading to the next and the last back to the first.
- ``compare``: options side by side; ``text`` says when to choose one, ``note`` what follows.
- ``pyramid``: levels from the narrow top to the wide base.
- ``timeline``: moments on a line, labels alternating above and below it.
- ``stats``: key figures as tiles, the ``value`` large over its ``label``.

The layout is automatic and fixed by the order of the items, so the same YAML always gives the
same drawing. Several infographics together make a one-page summary; DocForge's ``infographic``
document composes them from a book's study data, with no AI.
"""

from __future__ import annotations

import math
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
from diagramforge.mindmap import BRANCH_TINTS
from diagramforge.model import DiagramError, describe_validation_errors, diagram_caption
from diagramforge.security_style import LINE_COLOUR, MUTED, TEXT_COLOUR, problem

INFOGRAPHIC_TYPES = ("steps", "cycle", "compare", "pyramid", "timeline", "stats")
LINE_H = 13.0
LABEL_SIZE = 10.0
TEXT_SIZE = 9.0
VALUE_SIZE = 22.0
MAX_ITEMS = {"steps": 8, "cycle": 8, "compare": 4, "pyramid": 6, "timeline": 8, "stats": 6}
MIN_ITEMS = {"steps": 2, "cycle": 3, "compare": 2, "pyramid": 2, "timeline": 2, "stats": 1}


class InfographicItem(BaseModel):
    """One step, stage, option, level, moment or figure."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=300)
    text: Optional[str] = Field(None, min_length=1, max_length=400)
    value: Optional[str] = Field(None, min_length=1, max_length=24)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class InfographicDiagram(BaseModel):
    """An infographic of one of the six types."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["steps", "cycle", "compare", "pyramid", "timeline", "stats"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    items: List[InfographicItem] = Field(..., min_length=1)


MODELS = {"": InfographicDiagram, "items": InfographicItem}


def validate_infographic_data(data: Dict[str, object]) -> InfographicDiagram:
    try:
        diagram = InfographicDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, MODELS)) from error
    errors = [p.message for p in check_infographic(diagram) if p.severity == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def _tint(index: int) -> Tuple[str, str]:
    return BRANCH_TINTS[index % len(BRANCH_TINTS)]


def _wrap(text: Optional[str], width: float, size: float, limit: int) -> List[str]:
    lines = wrap_text(text, width - 2 * TEXT_PAD, size)
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = lines[-1].rstrip(".,;: ") + "…"
    return lines


def _text_block(item: InfographicItem, width: float, label_limit: int = 3, text_limit: int = 5) -> Tuple[SceneText, ...]:
    if not item.text:
        # A label alone may take the lines the text would have used.
        label_limit += text_limit
    out = [SceneText(line, LABEL_SIZE, bold=True) for line in _wrap(item.label, width, LABEL_SIZE, label_limit)]
    out += [SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(item.text, width, TEXT_SIZE, text_limit)]
    return tuple(out)


def _block_height(texts: Tuple[SceneText, ...], minimum: float = 34.0) -> float:
    return max(minimum, len(texts) * LINE_H + 2 * TEXT_PAD + 4)


def _box(box_id: str, x: float, y: float, w: float, h: float, tint: Tuple[str, str], texts, item: InfographicItem,
         shape: str = "round", fill: Optional[str] = None) -> SceneBox:
    return SceneBox(
        id=box_id, kind="infographic-item", x=x, y=y, w=w, h=h, fill=fill or tint[0], stroke=tint[1],
        text=tuple(texts), shape=shape, stroke_width=1.5, text_color=TEXT_COLOUR, link=item.link, note=item.note,
    )


def _badge(box_id: str, cx: float, cy: float, number: int, tint: Tuple[str, str], radius: float = 12.0) -> SceneBox:
    return SceneBox(
        id=box_id, kind="infographic-badge", x=cx - radius, y=cy - radius, w=2 * radius, h=2 * radius,
        fill=tint[1], stroke=tint[1], text=(SceneText(str(number), 10.0, bold=True),), shape="circle",
        text_color="#FFFFFF",
    )


def _line(x1, y1, x2, y2, arrow="filled", stroke=LINE_COLOUR, points=()) -> SceneLine:
    return SceneLine(x1=x1, y1=y1, x2=x2, y2=y2, arrow=arrow, points=points, glued=False, stroke=stroke)


def _per_row(diagram: InfographicDiagram, default: int) -> int:
    """Items per row: ``landscape`` keeps every item on one row (a poster's band)."""
    return len(diagram.items) if diagram.orientation == "landscape" else default


def _steps(diagram: InfographicDiagram):
    width, gap, per_row = 150.0, 34.0, _per_row(diagram, 4)
    if diagram.orientation == "landscape":
        width, gap = 130.0, 24.0  # one row of up to eight prints at text size on a landscape page
    texts = [_text_block(item, width) for item in diagram.items]
    height = max(_block_height(t, 48.0) for t in texts) + 10
    boxes, lines = [], []
    for index, item in enumerate(diagram.items):
        row, col = divmod(index, per_row)
        x = MARGIN + col * (width + gap)
        y = MARGIN + 14 + row * (height + 40)
        tint = _tint(index)
        boxes.append(_box(f"step-{index + 1}", x, y, width, height, tint, texts[index], item))
        boxes.append(_badge(f"step-{index + 1}-n", x + 14, y, index + 1, tint))
        if index + 1 < len(diagram.items):
            nrow, ncol = divmod(index + 1, per_row)
            if nrow == row:
                lines.append(_line(x + width, y + height / 2, x + width + gap, y + height / 2))
            else:
                nx = MARGIN + ncol * (width + gap) + width / 2
                ny = MARGIN + 14 + nrow * (height + 40)
                mid = y + height + 20
                lines.append(_line(x + width / 2, y + height, nx, ny, points=((x + width / 2, mid), (nx, mid))))
    columns = min(per_row, len(diagram.items))
    rows = math.ceil(len(diagram.items) / per_row)
    return boxes, lines, columns * width + (columns - 1) * gap + 2 * MARGIN, rows * height + (rows - 1) * 40 + 2 * MARGIN + 14


def _cycle(diagram: InfographicDiagram):
    count = len(diagram.items)
    width = 160.0
    texts = [_text_block(item, width, 3, 5) for item in diagram.items]
    height = max(_block_height(t, 44.0) for t in texts)
    radius = max(120.0, (width + 30) * count / (2 * math.pi))
    # Place the centres on the circle, then shift them so the drawing hugs its boxes.
    raw = [(radius * math.cos(-math.pi / 2 + 2 * math.pi * i / count),
            radius * math.sin(-math.pi / 2 + 2 * math.pi * i / count)) for i in range(count)]
    left = min(x for x, _ in raw) - width / 2
    top = min(y for _, y in raw) - height / 2
    centres = [(x - left + MARGIN, y - top + MARGIN) for x, y in raw]
    boxes, lines = [], []
    for index, item in enumerate(diagram.items):
        x, y = centres[index]
        boxes.append(_box(f"stage-{index + 1}", x - width / 2, y - height / 2, width, height, _tint(index), texts[index], item))
    for index, (x1, y1) in enumerate(centres):
        x2, y2 = centres[(index + 1) % count]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        # Leave each box at the edge facing the next one.
        def edge(px, py, ux, uy):
            tx = (width / 2) / abs(ux) if ux else math.inf
            ty = (height / 2) / abs(uy) if uy else math.inf
            t = min(tx, ty) + 4
            return px + ux * t, py + uy * t
        ux, uy = dx / length, dy / length
        sx, sy = edge(x1, y1, ux, uy)
        ex, ey = edge(x2, y2, -ux, -uy)
        lines.append(_line(sx, sy, ex, ey, stroke=_tint(index)[1]))
    right = max(x for x, _ in centres) + width / 2 + MARGIN
    bottom = max(y for _, y in centres) + height / 2 + MARGIN
    return boxes, lines, right, bottom


def _compare(diagram: InfographicDiagram):
    width, gap = 190.0, 18.0
    boxes, lines = [], []
    heads = [tuple(SceneText(line, 11.0, bold=True) for line in _wrap(i.label, width, 11.0, 3)) for i in diagram.items]
    bodies = [tuple(SceneText(line, TEXT_SIZE) for line in _wrap(i.text, width, TEXT_SIZE, 6)) for i in diagram.items]
    notes = [tuple(SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(i.note, width, TEXT_SIZE, 6))
             for i in diagram.items]
    head_h = max(_block_height(h, 40.0) for h in heads)
    body_h = max(_block_height(b, 30.0) for b in bodies)
    note_h = max(_block_height(n, 30.0) for n in notes) if any(notes) else 0.0
    for index, item in enumerate(diagram.items):
        x = MARGIN + index * (width + gap)
        tint = _tint(index)
        boxes.append(_box(f"option-{index + 1}", x, MARGIN, width, head_h, tint, heads[index], item,
                          shape="rect", fill=tint[0]))
        boxes.append(SceneBox(id=f"option-{index + 1}-when", kind="infographic-cell", x=x, y=MARGIN + head_h,
                              w=width, h=body_h, fill="#FFFFFF", stroke=tint[1], text=bodies[index], shape="rect",
                              text_color=TEXT_COLOUR))
        if note_h:
            boxes.append(SceneBox(id=f"option-{index + 1}-then", kind="infographic-cell", x=x,
                                  y=MARGIN + head_h + body_h, w=width, h=note_h, fill="#FFFFFF", stroke=tint[1],
                                  text=notes[index], shape="rect", text_color=TEXT_COLOUR))
    count = len(diagram.items)
    return boxes, lines, count * width + (count - 1) * gap + 2 * MARGIN, head_h + body_h + note_h + 2 * MARGIN


def _pyramid(diagram: InfographicDiagram):
    count = len(diagram.items)
    base, top, gap = 460.0, 200.0, 6.0
    step = (base - top) / max(1, count - 1)
    boxes = []
    y = MARGIN
    for index, item in enumerate(diagram.items):
        width = top + step * index
        texts = _text_block(item, width, 2, 3)
        height = _block_height(texts, 42.0)
        x = MARGIN + (base - width) / 2
        boxes.append(_box(f"level-{index + 1}", x, y, width, height, _tint(index), texts, item, shape="rect"))
        y += height + gap
    return boxes, [], base + 2 * MARGIN, y - gap + MARGIN


def _timeline(diagram: InfographicDiagram):
    width, gap = 130.0, 16.0
    count = len(diagram.items)
    texts = [_text_block(item, width, 2, 4) for item in diagram.items]
    height = max(_block_height(t, 40.0) for t in texts)
    axis = MARGIN + height + 30
    boxes, lines = [], []
    span = count * (width + gap) - gap
    lines.append(_line(MARGIN, axis, MARGIN + span, axis, arrow="filled"))
    for index, item in enumerate(diagram.items):
        cx = MARGIN + index * (width + gap) + width / 2
        tint = _tint(index)
        above = index % 2 == 0
        y = MARGIN if above else axis + 30
        boxes.append(_box(f"moment-{index + 1}", cx - width / 2, y, width, height, tint, texts[index], item))
        boxes.append(_badge(f"moment-{index + 1}-dot", cx, axis, index + 1, tint, radius=9.0))
        lines.append(_line(cx, y + height if above else y, cx, axis - 9 if above else axis + 9, arrow="none",
                           stroke=tint[1]))
    return boxes, lines, span + 2 * MARGIN, 2 * height + 60 + 2 * MARGIN


def _stats(diagram: InfographicDiagram):
    width, gap, per_row = 150.0, 14.0, _per_row(diagram, 3)
    if diagram.orientation == "landscape":
        width = 130.0
    boxes = []
    blocks = []
    for item in diagram.items:
        value = (SceneText(item.value or "", VALUE_SIZE, bold=True),) if item.value else ()
        blocks.append(value + _text_block(item, width, 3, 3))
    height = max(_block_height(b, 70.0) + (14 if b and b[0].size == VALUE_SIZE else 0) for b in blocks)
    for index, item in enumerate(diagram.items):
        row, col = divmod(index, per_row)
        tint = _tint(index)
        boxes.append(_box(f"figure-{index + 1}", MARGIN + col * (width + gap), MARGIN + row * (height + gap),
                          width, height, tint, blocks[index], item, shape="rect"))
    columns = min(per_row, len(diagram.items))
    rows = math.ceil(len(diagram.items) / per_row)
    return boxes, [], columns * width + (columns - 1) * gap + 2 * MARGIN, rows * height + (rows - 1) * gap + 2 * MARGIN


LAYOUTS = {"steps": _steps, "cycle": _cycle, "compare": _compare, "pyramid": _pyramid, "timeline": _timeline,
           "stats": _stats}


def build_infographic_scene(diagram: InfographicDiagram, caption: bool = True) -> Scene:
    boxes, lines, width, height = LAYOUTS[diagram.type](diagram)
    scene = Scene(width=width, height=height, boxes=boxes, lines=lines)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def place_infographic(diagram: InfographicDiagram) -> InfographicDiagram:
    """Infographics are always laid out automatically."""
    return diagram


def check_infographic(diagram: InfographicDiagram):
    from diagramforge.svg import safe_link

    problems = []
    count = len(diagram.items)
    low, high = MIN_ITEMS[diagram.type], MAX_ITEMS[diagram.type]
    if count < low:
        problems.append(problem("diagram_infographic_rule", f"a {diagram.type} needs at least {low} items; it has {count}"))
    if count > high:
        problems.append(problem("diagram_infographic_rule",
                                f"a {diagram.type} shows at most {high} items; it has {count}; split it"))
    for index, item in enumerate(diagram.items, start=1):
        if item.link and not safe_link(item.link):
            problems.append(problem("diagram_infographic_rule",
                                    f"item {index} link must be a #fragment, a relative path or an http(s) address"))
        if diagram.type == "stats" and not item.value:
            problems.append(problem("diagram_infographic_rule", f"item {index} of a stats infographic needs a value"))
        if diagram.type == "compare" and not item.text:
            problems.append(problem("diagram_infographic_rule",
                                    f"item {index} of a compare infographic needs text (when to choose it)",
                                    severity="warning"))
        if len(wrap_text(item.text, 140.0 - 2 * TEXT_PAD, TEXT_SIZE)) > 6:
            problems.append(problem("diagram_text_overflow", f"item {index} text is long and will be cut; shorten it",
                                    severity="warning"))
    return problems


def infographic_visible_text(diagram: InfographicDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for item in diagram.items:
        texts.extend(value for value in (item.value, item.label, item.text) if value)
    return texts


def infographic_to_yaml(diagram: InfographicDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": diagram.type}
    for key in ("title", "alt", "legend"):
        if getattr(diagram, key):
            data[key] = getattr(diagram, key)
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    data["items"] = [item.model_dump(exclude_none=True) for item in diagram.items]
    return dump_extended(data)
