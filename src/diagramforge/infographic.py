"""Infographics: a few items laid out to be read at a glance (DG-DEC-006).

Twelve types share one model, a list of ``items`` (each a ``label``, an optional ``text``, an
optional ``value``, and the ``link`` and ``note`` every node may carry):

- ``steps``: numbered steps from left to right, in rows of up to four.
- ``cycle``: items on a circle, each arrow leading to the next and the last back to the first.
- ``compare``: options side by side; ``text`` says when to choose one, ``note`` what follows.
- ``pyramid``: levels of a real triangle, from the narrow top to the wide base, each explained
  on the right (DG-DEC-012).
- ``timeline``: moments on a line, labels alternating above and below it.
- ``stats``: key figures as tiles, the ``value`` large over its ``label``.
- ``funnel``: the inverted pyramid, from the wide top stage to the narrow bottom one.
- ``bands``: layers stacked from top to bottom, with one band ``across`` them all if given.
- ``before-after``: two panels, ``before`` and ``after`` (and a ``transition`` between them),
  each a short list of items; these types take no ``items`` of their own.
- ``quadrant``: a two by two grid on an ``x_axis`` and a ``y_axis``; four items, top left first.
- ``radar``: items are the axes, ``series`` the values drawn on them, out of ``scale``.
- ``rings``: concentric rings, the first item outermost, with optional ``arrows`` between them.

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
    LINE_HEIGHT,
    TEXT_PAD,
    Scene,
    SceneBox,
    SceneFrame,
    SceneLabel,
    SceneLine,
    SceneText,
    text_width,
    wrap_text,
)
from diagramforge.mindmap import BRANCH_TINTS
from diagramforge.model import DiagramError, describe_validation_errors, diagram_caption
from diagramforge.security_style import LINE_COLOUR, MUTED, TEXT_COLOUR, problem

INFOGRAPHIC_TYPES = ("steps", "cycle", "compare", "pyramid", "timeline", "stats", "funnel", "bands", "before-after",
                     "quadrant", "radar", "rings")
LINE_H = 13.0
LABEL_SIZE = 10.0
TEXT_SIZE = 9.0
VALUE_SIZE = 22.0
MAX_ITEMS = {"steps": 8, "cycle": 8, "compare": 4, "pyramid": 6, "timeline": 8, "stats": 6, "funnel": 6, "bands": 7,
             "before-after": 0, "quadrant": 4, "radar": 10, "rings": 5}
MIN_ITEMS = {"steps": 2, "cycle": 3, "compare": 2, "pyramid": 2, "timeline": 2, "stats": 1, "funnel": 2, "bands": 2,
             "before-after": 0, "quadrant": 4, "radar": 3, "rings": 2}
PANEL_ITEMS = 6
RADAR_SERIES = 3


class InfographicItem(BaseModel):
    """One step, stage, option, level, moment or figure."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=300)
    text: Optional[str] = Field(None, min_length=1, max_length=400)
    value: Optional[str] = Field(None, min_length=1, max_length=24)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)
    # The one item the text singles out: drawn in the accent colour with a heavier border.
    highlight: bool = False


class InfographicPanel(BaseModel):
    """One side of a before-and-after: a heading and a short list of items."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=200)
    items: List[InfographicItem] = Field(..., min_length=1)


class RadarSeries(BaseModel):
    """One set of values on a radar, one per axis, in the order of the items."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=80)
    values: List[float] = Field(..., min_length=1)


class InfographicDiagram(BaseModel):
    """An infographic of one of the twelve types."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["steps", "cycle", "compare", "pyramid", "timeline", "stats", "funnel", "bands", "before-after",
                  "quadrant", "radar", "rings"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    items: List[InfographicItem] = Field(default_factory=list)
    # bands: one band drawn across every layer (checks in the pipeline, an owner).
    across: Optional[str] = Field(None, min_length=1, max_length=200)
    across_highlight: bool = False
    # before-after: the two panels, and an optional step between them.
    before: Optional[InfographicPanel] = None
    transition: Optional[InfographicPanel] = None
    after: Optional[InfographicPanel] = None
    # quadrant: what grows along each axis, left to right and bottom to top.
    x_axis: Optional[str] = Field(None, min_length=1, max_length=80)
    y_axis: Optional[str] = Field(None, min_length=1, max_length=80)
    # radar: the highest value on every axis, and the sets of values drawn.
    scale: Optional[float] = Field(None, gt=0)
    series: List[RadarSeries] = Field(default_factory=list)
    # rings: arrows between the rings, such as dependencies that point inward.
    arrows: Optional[Literal["inward", "outward"]] = None
    arrows_label: Optional[str] = Field(None, min_length=1, max_length=80)


MODELS = {"": InfographicDiagram, "items": InfographicItem, "before": InfographicPanel, "after": InfographicPanel,
          "transition": InfographicPanel, "series": RadarSeries}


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
    if item.highlight:
        tint, fill = _tint(0), None
    return SceneBox(
        id=box_id, kind="infographic-item", x=x, y=y, w=w, h=h, fill=fill or tint[0], stroke=tint[1],
        text=tuple(texts), shape=shape, stroke_width=2.5 if item.highlight else 1.5, text_color=TEXT_COLOUR,
        link=item.link, note=item.note,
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


# Room between shapes: the arrows of steps and cycles are drawn in it (a host look may widen it).
STEP_GAP = 34.0
STEP_ROW_GAP = 40.0
CYCLE_SPACING = 30.0
STEP_WIDTH = 150.0
CYCLE_WIDTH = 160.0
# Steps share the tallest step's height; a host look may size each step to its own text instead.
STEP_EQUAL_HEIGHT = True
# A host look may fit each box of steps, cycles and bands to its text: as wide as its longest
# line and as tall as its lines, plus these margins (the widths above are then the wrap limits).
FIT_TEXT = False
FIT_PAD_X = 13.0
FIT_PAD_Y = 8.0
# Extra height of a fitted step box, half above its text, so the number badge on its top edge
# never touches the title of a narrow box.
STEP_BADGE_ROOM = 0.0


def _fit_wrap(width: float) -> float:
    """The width to wrap a fitted box's text at, so the text plus its margins stays within ``width``."""
    return width - 2 * (FIT_PAD_X - TEXT_PAD)


def _fit_size(texts) -> Tuple[float, float]:
    width = max((text_width(t.text, t.size) * (1.0 if t.bold else 0.86) for t in texts), default=0.0) + 2 * FIT_PAD_X
    return width, sum(t.size * LINE_HEIGHT for t in texts) + 2 * FIT_PAD_Y


def _steps(diagram: InfographicDiagram):
    width, gap, per_row = STEP_WIDTH, STEP_GAP, _per_row(diagram, 4)
    row_gap = STEP_ROW_GAP
    if diagram.orientation == "landscape":
        width, gap = 130.0, 24.0  # one row of up to eight prints at text size on a landscape page
    texts = [_text_block(item, _fit_wrap(width) if FIT_TEXT else width) for item in diagram.items]
    height = max(_block_height(t, 48.0) for t in texts) + 10
    own = [(_block_height(t, 48.0) + 10) if not STEP_EQUAL_HEIGHT else height for t in texts]
    rows = math.ceil(len(diagram.items) / per_row)
    columns = min(per_row, len(diagram.items))
    col_w = [width] * columns
    if FIT_TEXT:
        fits = [_fit_size(t) for t in texts]
        own = [h + STEP_BADGE_ROOM for _, h in fits]
        col_w = [max(fits[i][0] for i in range(c, len(texts), per_row)) for c in range(columns)]
    col_x = [MARGIN + sum(col_w[:c]) + c * gap for c in range(columns)]
    # Each row is as tall as its tallest step, so a short last row leaves no empty band below.
    row_h = [max(own[r * per_row:(r + 1) * per_row]) for r in range(rows)]
    row_y = [MARGIN + 14 + sum(row_h[:r]) + r * row_gap for r in range(rows)]
    boxes, lines = [], []
    for index, item in enumerate(diagram.items):
        row, col = divmod(index, per_row)
        x, width = col_x[col], col_w[col]
        y, rh = row_y[row], row_h[row]
        tint = _tint(index)
        top = y + (rh - own[index]) / 2
        boxes.append(_box(f"step-{index + 1}", x, top, width, own[index], tint, texts[index], item))
        boxes.append(_badge(f"step-{index + 1}-n", x + 14, top, index + 1, tint))
        if index + 1 < len(diagram.items):
            nrow, ncol = divmod(index + 1, per_row)
            if nrow == row:
                lines.append(_line(x + width, y + rh / 2, x + width + gap, y + rh / 2))
            else:
                nx = col_x[ncol] + col_w[ncol] / 2
                ny = row_y[nrow] + (row_h[nrow] - own[index + 1]) / 2
                mid = y + rh + row_gap / 2
                lines.append(_line(x + width / 2, top + own[index], nx, ny, points=((x + width / 2, mid), (nx, mid))))
    return boxes, lines, sum(col_w) + (columns - 1) * gap + 2 * MARGIN, sum(row_h) + (rows - 1) * row_gap + 2 * MARGIN + 14


def _cycle(diagram: InfographicDiagram):
    count = len(diagram.items)
    width = CYCLE_WIDTH
    texts = [_text_block(item, _fit_wrap(width) if FIT_TEXT else width, 3, 5) for item in diagram.items]
    height = max(_block_height(t, 44.0) for t in texts)
    sizes = [_fit_size(t) if FIT_TEXT else (width, height) for t in texts]
    if FIT_TEXT:
        width, height = max(w for w, _ in sizes), max(h for _, h in sizes)
    radius = max(120.0, (width + CYCLE_SPACING) * count / (2 * math.pi))

    # The angle each pair of neighbours spans: even, or (fitted boxes) in proportion to the room
    # the pair needs, so the arrows come out about the same length.
    spans = [2 * math.pi / count] * count

    def around(r):
        angles = [-math.pi / 2 + sum(spans[:i]) for i in range(count)]
        return [(r * math.cos(a), r * math.sin(a)) for a in angles]

    def reach(size, ux, uy):
        tx = (size[0] / 2) / abs(ux) if ux else math.inf
        ty = (size[1] / 2) / abs(uy) if uy else math.inf
        return min(tx, ty)

    def shortest_gap(points):
        gaps = []
        for i, (x1, y1) in enumerate(points):
            x2, y2 = points[(i + 1) % count]
            length = math.hypot(x2 - x1, y2 - y1) or 1.0
            ux, uy = (x2 - x1) / length, (y2 - y1) / length
            gaps.append(length - reach(sizes[i], ux, uy) - reach(sizes[(i + 1) % count], ux, uy))
        return min(gaps)

    if FIT_TEXT:
        for _ in range(8):
            points = around(radius)
            need = []
            for i, (x1, y1) in enumerate(points):
                x2, y2 = points[(i + 1) % count]
                length = math.hypot(x2 - x1, y2 - y1) or 1.0
                ux, uy = (x2 - x1) / length, (y2 - y1) / length
                need.append(reach(sizes[i], ux, uy) + reach(sizes[(i + 1) % count], ux, uy) + CYCLE_SPACING)
            spans = [2 * math.pi * n / sum(need) for n in need]
        # Then widen the circle until every arrow has room (CYCLE_SPACING).
        while shortest_gap(around(radius)) < CYCLE_SPACING:
            radius += 4.0
    # Place the centres on the circle, then shift them so the drawing hugs its boxes.
    raw = around(radius)
    left = min(x - w / 2 for (x, _), (w, _h) in zip(raw, sizes))
    top = min(y - h / 2 for (_, y), (_w, h) in zip(raw, sizes))
    centres = [(x - left + MARGIN, y - top + MARGIN) for x, y in raw]
    boxes, lines = [], []
    for index, item in enumerate(diagram.items):
        x, y = centres[index]
        w, h = sizes[index]
        boxes.append(_box(f"stage-{index + 1}", x - w / 2, y - h / 2, w, h, _tint(index), texts[index], item))
    for index, (x1, y1) in enumerate(centres):
        x2, y2 = centres[(index + 1) % count]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        # Leave each box at the edge facing the next one.
        def edge(px, py, ux, uy, size):
            tx = (size[0] / 2) / abs(ux) if ux else math.inf
            ty = (size[1] / 2) / abs(uy) if uy else math.inf
            t = min(tx, ty) + 4
            return px + ux * t, py + uy * t
        ux, uy = dx / length, dy / length
        sx, sy = edge(x1, y1, ux, uy, sizes[index])
        ex, ey = edge(x2, y2, -ux, -uy, sizes[(index + 1) % count])
        lines.append(_line(sx, sy, ex, ey, stroke=_tint(index)[1]))
    right = max(x + w / 2 for (x, _), (w, _h) in zip(centres, sizes)) + MARGIN
    bottom = max(y + h / 2 for (_, y), (_w, h) in zip(centres, sizes)) + MARGIN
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


def _side_label(label_id: str, x: float, y: float, width: float, item: InfographicItem, colour: str) -> SceneLabel:
    """A level's label and text, left-aligned beside a shape (a pyramid's right-hand column)."""
    lines = [SceneText(line, LABEL_SIZE + 1, bold=True, color=colour) for line in _wrap(item.label, width, LABEL_SIZE + 1, 2)]
    lines += [SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(item.text, width, TEXT_SIZE, 4)]
    height = len(lines) * LINE_H + 2 * TEXT_PAD
    return SceneLabel(id=label_id, x=x, y=y - height / 2, w=width, h=height, text=tuple(lines), fill="#FFFFFF",
                      text_color=TEXT_COLOUR, align="left")


def _side_height(item: InfographicItem, width: float) -> float:
    lines = len(_wrap(item.label, width, LABEL_SIZE + 1, 2)) + len(_wrap(item.text, width, TEXT_SIZE, 4))
    return lines * LINE_H + 2 * TEXT_PAD


# A pyramid's proportions (a host look may make it more compact).
PYRAMID_SIDE_W = 250.0
PYRAMID_MIN_LEVEL = 66.0
PYRAMID_BASE_RATIO = 1.2
PYRAMID_MIN_BASE = 300.0
PYRAMID_SIDE_GAP = 50.0
# The apex as a share of the base: 0 is a real point; a host look may cut the top flat.
PYRAMID_APEX = 0.0


def _pyramid(diagram: InfographicDiagram):
    """Levels of one real triangle: the shape on the left, each level explained on the right."""
    count = len(diagram.items)
    side_w, gap = PYRAMID_SIDE_W, 6.0
    heights = [max(PYRAMID_MIN_LEVEL, _side_height(item, side_w) + 12) for item in diagram.items]
    total = sum(heights) + gap * (count - 1)
    base = min(520.0, max(PYRAMID_MIN_BASE, total * PYRAMID_BASE_RATIO))
    centre = MARGIN + base / 2
    boxes, lines, labels = [], [], []
    y = MARGIN
    side_x = MARGIN + base + PYRAMID_SIDE_GAP
    for index, item in enumerate(diagram.items):
        apex = base * PYRAMID_APEX
        top_w = apex + (base - apex) * (y - MARGIN) / total
        bottom_w = apex + (base - apex) * (y + heights[index] - MARGIN) / total
        mid_w = (top_w + bottom_w) / 2
        tint = _tint(index)
        # Every level follows one rule: its name and text sit on the right, joined by a line; inside it
        # holds only its number, which fits even at the apex.
        inner = [SceneText(str(index + 1), LABEL_SIZE + 2, bold=True, color=tint[1])]
        boxes.append(SceneBox(
            id=f"level-{index + 1}", kind="infographic-item", x=centre - bottom_w / 2, y=y, w=bottom_w,
            h=heights[index], fill=tint[0], stroke=tint[1], text=tuple(inner), shape="trapezoid",
            stroke_width=1.5, text_color=TEXT_COLOUR, link=item.link, note=item.note,
            taper=(bottom_w - top_w) / (2 * bottom_w) if bottom_w else 0.5,
        ))
        mid_y = y + heights[index] / 2
        lines.append(SceneLine(x1=centre + mid_w / 2, y1=mid_y, x2=side_x - 6, y2=mid_y, arrow="none",
                               dashed=True, glued=False, stroke=tint[1]))
        labels.append(_side_label(f"level-{index + 1}-text", side_x, mid_y, side_w, item, tint[1]))
        y += heights[index] + gap
    return boxes, lines, side_x + side_w + MARGIN, y - gap + MARGIN, labels


def _funnel(diagram: InfographicDiagram):
    """Stages that narrow downwards, each holding its label, value and text."""
    count = len(diagram.items)
    top, bottom, gap = 540.0, 220.0, 8.0
    step = (top - bottom) / count
    boxes = []
    y = MARGIN
    for index, item in enumerate(diagram.items):
        upper = top - step * index
        lower = upper - step
        usable = lower - 2 * TEXT_PAD
        head = f"{item.label}: {item.value}" if item.value else item.label
        texts = [SceneText(line, LABEL_SIZE + 1, bold=True) for line in _wrap(head, usable, LABEL_SIZE + 1, 2)]
        texts += [SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(item.text, usable, TEXT_SIZE, 3)]
        height = _block_height(tuple(texts), 56.0) + 6
        tint = _tint(index)
        boxes.append(SceneBox(
            id=f"stage-{index + 1}", kind="infographic-item", x=MARGIN + (top - upper) / 2, y=y, w=upper, h=height,
            fill=tint[0], stroke=tint[1], text=tuple(texts), shape="trapezoid", stroke_width=1.5,
            text_color=TEXT_COLOUR, link=item.link, note=item.note, taper=-(upper - lower) / (2 * upper),
        ))
        y += height + gap
    return boxes, [], top + 2 * MARGIN, y - gap + MARGIN


def _bands(diagram: InfographicDiagram):
    """Layers stacked top to bottom; ``across`` draws one band beside them all."""
    width, gap = 460.0, 8.0
    boxes = []
    y = MARGIN
    blocks = [_text_block(item, _fit_wrap(width) if FIT_TEXT else width, 2, 3) for item in diagram.items]
    if FIT_TEXT:
        width = max(_fit_size(t)[0] for t in blocks)
    for index, item in enumerate(diagram.items):
        texts = blocks[index]
        height = _fit_size(texts)[1] if FIT_TEXT else _block_height(texts, 40.0) + 4
        boxes.append(_box(f"band-{index + 1}", MARGIN, y, width, height, _tint(index), texts, item))
        y += height + gap
    bottom = y - gap
    right = MARGIN + width
    if diagram.across:
        across_w = 150.0
        tint = _tint(len(diagram.items))
        texts = tuple(SceneText(line, LABEL_SIZE + 1, bold=True, color=tint[1])
                      for line in _wrap(diagram.across, _fit_wrap(across_w) if FIT_TEXT else across_w, LABEL_SIZE + 1, 6))
        if FIT_TEXT:
            across_w = _fit_size(texts)[0]
        boxes.append(SceneBox(id="across", kind="infographic-item", x=right + 18, y=MARGIN, w=across_w,
                              h=bottom - MARGIN, fill=_tint(0)[0] if diagram.across_highlight else "#FFFFFF",
                              stroke=_tint(0)[1] if diagram.across_highlight else tint[1], text=texts, shape="round",
                              stroke_width=2.5 if diagram.across_highlight else 1.5, text_color=TEXT_COLOUR))
        right += 18 + across_w
    return boxes, [], right + MARGIN, bottom + MARGIN


def _before_after(diagram: InfographicDiagram):
    """Two panels side by side (three with a transition), an arrow leading from one to the next."""
    panels = [(key, panel) for key, panel in (("before", diagram.before), ("transition", diagram.transition),
                                              ("after", diagram.after)) if panel is not None]
    width, gap, item_w = 240.0, 50.0, 208.0
    tints = {"before": _tint(1), "transition": _tint(2), "after": _tint(0)}
    heads, bodies = [], []
    for _, panel in panels:
        heads.append(tuple(SceneText(line, LABEL_SIZE + 2, bold=True) for line in _wrap(panel.label, width, LABEL_SIZE + 2, 3)))
        bodies.append([_text_block(item, item_w, 2, 3) for item in panel.items])
    head_h = max(len(h) for h in heads) * (LINE_H + 2) + 2 * TEXT_PAD
    if FIT_TEXT:  # a host look with larger text keeps the heading off the first item
        head_h += 6
    item_h = max(_block_height(t, 36.0) for body in bodies for t in body)
    rows = max(len(body) for body in bodies)
    panel_h = head_h + rows * (item_h + 10) + 14
    boxes, lines = [], []
    for index, (key, panel) in enumerate(panels):
        x = MARGIN + index * (width + gap)
        tint = tints[key]
        boxes.append(SceneBox(id=f"{key}", kind="infographic-panel", x=x, y=MARGIN, w=width, h=panel_h,
                              fill="#FAFBFC", stroke=tint[1], text=(), shape="round", stroke_width=1.0,
                              text_color=TEXT_COLOUR))
        boxes.append(SceneBox(id=f"{key}-label", kind="infographic-cell", x=x + 4, y=MARGIN + 4, w=width - 8,
                              h=head_h - 4, fill="#FAFBFC", stroke="none",
                              text=tuple(SceneText(t.text, t.size, bold=True, color=tint[1]) for t in heads[index]),
                              shape="rect", text_color=tint[1]))
        for row, (item, texts) in enumerate(zip(panel.items, bodies[index])):
            boxes.append(_box(f"{key}-{row + 1}", x + (width - item_w) / 2, MARGIN + head_h + row * (item_h + 10),
                              item_w, item_h, tint, texts, item, fill="#FFFFFF"))
        if index + 1 < len(panels):
            mid = MARGIN + panel_h / 2
            lines.append(_line(x + width + 8, mid, x + width + gap - 8, mid))
    count = len(panels)
    return boxes, lines, count * width + (count - 1) * gap + 2 * MARGIN, panel_h + 2 * MARGIN


def _quadrant(diagram: InfographicDiagram):
    """Four cells on two axes: top left, top right, bottom left, bottom right."""
    cell_w, cell_h, gap, axis_gap = 230.0, 140.0, 8.0, 34.0
    left = MARGIN + axis_gap
    top = MARGIN + (22 if diagram.y_axis else 0)
    order = (1, 3, 0, 2)  # tints so that the diagonal cells differ
    boxes, lines, labels = [], [], []
    for index, item in enumerate(diagram.items):
        row, col = divmod(index, 2)
        texts = (tuple(SceneText(line, LABEL_SIZE + 4, bold=True, color=_tint(order[index])[1])
                       for line in _wrap(item.label, cell_w, LABEL_SIZE + 4, 2))
                 + tuple(SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(item.text, cell_w, TEXT_SIZE, 4)))
        boxes.append(_box(f"cell-{index + 1}", left + col * (cell_w + gap), top + row * (cell_h + gap), cell_w,
                          cell_h, _tint(order[index]), texts, item, shape="rect"))
    grid_w, grid_h = 2 * cell_w + gap, 2 * cell_h + gap
    x_axis_y = top + grid_h + 12
    lines.append(_line(left - 12, x_axis_y, left + grid_w + 10, x_axis_y, stroke=TEXT_COLOUR))
    lines.append(_line(left - 12, x_axis_y, left - 12, top - (16 if diagram.y_axis else 0), stroke=TEXT_COLOUR))
    bottom = x_axis_y
    if diagram.x_axis:
        labels.append(SceneLabel(id="x-axis", x=left, y=x_axis_y + 6, w=grid_w, h=20,
                                 text=(SceneText(f"{diagram.x_axis} →", LABEL_SIZE, bold=True),), fill="#FFFFFF",
                                 text_color=TEXT_COLOUR))
        bottom += 28
    if diagram.y_axis:
        labels.append(SceneLabel(id="y-axis", x=left - 16, y=MARGIN - 6, w=grid_w, h=20,
                                 text=(SceneText(f"↑ {diagram.y_axis}", LABEL_SIZE, bold=True),), fill="#FFFFFF",
                                 text_color=TEXT_COLOUR, align="left"))
    return boxes, lines, left + grid_w + 10 + MARGIN, bottom + MARGIN, labels


def _radar(diagram: InfographicDiagram):
    """Axes from one centre; each series joins its values with a closed line, dots on the axes."""
    count = len(diagram.items)
    radius, label_w = 150.0, 130.0
    centre_x = MARGIN + label_w + radius
    centre_y = MARGIN + 30 + radius
    scale = diagram.scale or max((v for series in diagram.series for v in series.values), default=1.0) or 1.0

    def point(axis: int, fraction: float) -> Tuple[float, float]:
        angle = -math.pi / 2 + 2 * math.pi * axis / count
        return centre_x + radius * fraction * math.cos(angle), centre_y + radius * fraction * math.sin(angle)

    boxes, lines, labels = [], [], []
    for ring in range(1, 5):
        for axis in range(count):
            x1, y1 = point(axis, ring / 4)
            x2, y2 = point((axis + 1) % count, ring / 4)
            lines.append(SceneLine(x1=x1, y1=y1, x2=x2, y2=y2, arrow="none", glued=False, stroke="#D0D5DD"))
    for axis, item in enumerate(diagram.items):
        x, y = point(axis, 1.0)
        lines.append(SceneLine(x1=centre_x, y1=centre_y, x2=x, y2=y, arrow="none", glued=False, stroke="#D0D5DD"))
        lx, ly = point(axis, 1.12)
        texts = tuple(SceneText(line, LABEL_SIZE, bold=True) for line in _wrap(item.label, label_w, LABEL_SIZE, 2))
        height = len(texts) * LINE_H + 4
        if abs(lx - centre_x) < 1:
            x0, align = lx - label_w / 2, "center"
        elif lx > centre_x:
            x0, align = lx, "left"
        else:
            x0, align = lx - label_w, "right"
        labels.append(SceneLabel(id=f"axis-{axis + 1}", x=x0, y=ly - height / 2, w=label_w, h=height, text=texts,
                                 fill="#FFFFFF", text_color=TEXT_COLOUR, align=align))
    legend_y = centre_y + radius + 40
    for index, series in enumerate(diagram.series):
        tint = _tint(index)
        dashed = index == 0 and len(diagram.series) > 1
        points = [point(axis, min(1.0, max(0.0, value / scale))) for axis, value in enumerate(series.values)]
        for axis, (x1, y1) in enumerate(points):
            x2, y2 = points[(axis + 1) % len(points)]
            lines.append(SceneLine(x1=x1, y1=y1, x2=x2, y2=y2, arrow="none", glued=False, dashed=dashed,
                                   stroke=tint[1]))
        for axis, (x, y) in enumerate(points):
            boxes.append(SceneBox(id=f"series-{index + 1}-{axis + 1}", kind="infographic-badge", x=x - 4, y=y - 4,
                                  w=8, h=8, fill="#FFFFFF" if dashed else tint[1], stroke=tint[1], shape="circle",
                                  stroke_width=1.5, text_color=TEXT_COLOUR))
        lx = MARGIN + index * 170
        lines.append(SceneLine(x1=lx, y1=legend_y, x2=lx + 28, y2=legend_y, arrow="none", glued=False,
                               dashed=dashed, stroke=tint[1]))
        labels.append(SceneLabel(id=f"series-{index + 1}", x=lx + 32, y=legend_y - 9, w=130, h=18,
                                 text=(SceneText(series.label, TEXT_SIZE + 1),), fill="#FFFFFF",
                                 text_color=TEXT_COLOUR, align="left"))
    width = max(centre_x + radius + label_w + MARGIN, MARGIN + 170 * len(diagram.series) + MARGIN)
    return boxes, lines, width, legend_y + 14 + MARGIN, labels


def _rings(diagram: InfographicDiagram):
    """Concentric rings, the first item outermost; each ring's words sit in its own band, at the top.

    The rings are frames (drawn first), so the dependency arrows and the words lie on top of them.
    """
    count = len(diagram.items)
    band, core = 62.0, 64.0
    outer = core + band * (count - 1)
    centre = MARGIN + outer
    frames, lines, labels = [], [], []
    for index, item in enumerate(diagram.items):
        radius = outer - band * index
        tint = _tint(count - 1 - index)
        frames.append(SceneFrame(id=f"ring-{index + 1}", label="", x=centre - radius, y=centre - radius,
                                 w=2 * radius, h=2 * radius, style="solid", label_position="none", fill=tint[0],
                                 stroke=tint[1], stroke_width=1.5, radius=radius))
        inner_most = index == count - 1
        if inner_most:
            width = 1.5 * radius
        else:
            # The chord of the ring halfway down its band, so the words stay inside the ring.
            depth = band * 0.62
            width = 2 * math.sqrt(max(0.0, radius ** 2 - (radius - depth) ** 2)) - 2 * TEXT_PAD
        texts = [SceneText(line, LABEL_SIZE + 1, bold=True, color=tint[1]) for line in _wrap(item.label, width, LABEL_SIZE + 1, 2)]
        texts += [SceneText(line, TEXT_SIZE, color=MUTED) for line in _wrap(item.text, width, TEXT_SIZE, 3 if inner_most else 2)]
        height = len(texts) * LINE_H + 4
        y = centre - height / 2 if inner_most else centre - radius + (band - height) / 2 + 2
        labels.append(SceneLabel(id=f"ring-{index + 1}-text", x=centre - width / 2, y=y, w=width, h=height,
                                 text=tuple(texts), fill="none", text_color=TEXT_COLOUR))
    if diagram.arrows:
        for angle in (205.0, 335.0, 90.0):
            rad = math.radians(angle)
            far = (centre + (outer - 8) * math.cos(rad), centre + (outer - 8) * math.sin(rad))
            near = (centre + (core + 4) * math.cos(rad), centre + (core + 4) * math.sin(rad))
            start, end = (far, near) if diagram.arrows == "inward" else (near, far)
            lines.append(SceneLine(x1=start[0], y1=start[1], x2=end[0], y2=end[1], arrow="filled", glued=False,
                                   stroke=TEXT_COLOUR))
    height = 2 * outer + 2 * MARGIN
    if diagram.arrows_label:
        labels.append(SceneLabel(id="arrows", x=MARGIN, y=height - MARGIN + 6, w=2 * outer, h=18,
                                 text=(SceneText(diagram.arrows_label, LABEL_SIZE, bold=True),), fill="#FFFFFF",
                                 text_color=TEXT_COLOUR))
        height += 24
    return [], lines, 2 * outer + 2 * MARGIN, height, labels, frames

LAYOUTS = {"steps": _steps, "cycle": _cycle, "compare": _compare, "pyramid": _pyramid, "timeline": _timeline,
           "stats": _stats, "funnel": _funnel, "bands": _bands, "before-after": _before_after, "quadrant": _quadrant,
           "radar": _radar, "rings": _rings}


def build_infographic_scene(diagram: InfographicDiagram, caption: bool = True) -> Scene:
    boxes, lines, width, height, *rest = LAYOUTS[diagram.type](diagram)
    scene = Scene(width=width, height=height, boxes=boxes, lines=lines, labels=list(rest[0]) if rest else [],
                  frames=list(rest[1]) if len(rest) > 1 else [])
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def place_infographic(diagram: InfographicDiagram) -> InfographicDiagram:
    """Infographics are always laid out automatically."""
    return diagram


def _all_items(diagram: InfographicDiagram) -> List[InfographicItem]:
    """The items of the diagram and of its before-after panels, in reading order."""
    panels = [panel for panel in (diagram.before, diagram.transition, diagram.after) if panel is not None]
    return list(diagram.items) + [item for panel in panels for item in panel.items]


def check_infographic(diagram: InfographicDiagram):
    from diagramforge.svg import safe_link

    problems = []
    count = len(diagram.items)
    low, high = MIN_ITEMS[diagram.type], MAX_ITEMS[diagram.type]
    if count < low and diagram.type != "before-after":
        problems.append(problem("diagram_infographic_rule", f"a {diagram.type} needs at least {low} items; it has {count}"))
    if count > high and diagram.type != "before-after":
        problems.append(problem("diagram_infographic_rule",
                                f"a {diagram.type} shows at most {high} items; it has {count}; split it"))
    owners = {"across": ("bands",), "across_highlight": ("bands",), "before": ("before-after",), "after": ("before-after",),
              "transition": ("before-after",), "x_axis": ("quadrant",), "y_axis": ("quadrant",), "scale": ("radar",),
              "series": ("radar",), "arrows": ("rings",), "arrows_label": ("rings",)}
    for field, types in owners.items():
        if getattr(diagram, field) and diagram.type not in types:
            problems.append(problem("diagram_infographic_rule", f"'{field}' belongs to a {types[0]} infographic only"))
    if diagram.type == "before-after":
        if diagram.items:
            problems.append(problem("diagram_infographic_rule",
                                    "a before-after puts its items in 'before' and 'after', not in 'items'"))
        if diagram.before is None or diagram.after is None:
            problems.append(problem("diagram_infographic_rule", "a before-after needs both 'before' and 'after'"))
        for key in ("before", "transition", "after"):
            panel = getattr(diagram, key)
            if panel is not None and len(panel.items) > PANEL_ITEMS:
                problems.append(problem("diagram_infographic_rule",
                                        f"'{key}' shows at most {PANEL_ITEMS} items; it has {len(panel.items)}"))
    if diagram.type == "radar":
        if not 1 <= len(diagram.series) <= RADAR_SERIES:
            problems.append(problem("diagram_infographic_rule",
                                    f"a radar needs 1 to {RADAR_SERIES} series; it has {len(diagram.series)}"))
        for series in diagram.series:
            if len(series.values) != count:
                problems.append(problem("diagram_infographic_rule",
                                        f"series '{series.label}' needs one value per item ({count}); it has "
                                        f"{len(series.values)}"))
            if any(value < 0 or (diagram.scale and value > diagram.scale) for value in series.values):
                problems.append(problem("diagram_infographic_rule",
                                        f"series '{series.label}' has a value below 0 or above the scale"))
    if diagram.type == "rings" and diagram.arrows_label and not diagram.arrows:
        problems.append(problem("diagram_infographic_rule", "'arrows_label' needs 'arrows'", severity="warning"))
    for index, item in enumerate(_all_items(diagram), start=1):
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
    texts.extend(value for value in (diagram.across, diagram.y_axis, diagram.x_axis) if value)
    for item in diagram.items:
        texts.extend(value for value in (item.value, item.label, item.text) if value)
    for panel in (diagram.before, diagram.transition, diagram.after):
        if panel is not None:
            texts.append(panel.label)
            for item in panel.items:
                texts.extend(value for value in (item.value, item.label, item.text) if value)
    texts.extend(series.label for series in diagram.series)
    if diagram.arrows_label:
        texts.append(diagram.arrows_label)
    return texts


def infographic_to_yaml(diagram: InfographicDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": diagram.type}
    for key in ("title", "alt", "legend"):
        if getattr(diagram, key):
            data[key] = getattr(diagram, key)
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    for key in ("across", "x_axis", "y_axis", "scale", "arrows", "arrows_label"):
        if getattr(diagram, key) is not None:
            data[key] = getattr(diagram, key)
    if diagram.items:
        data["items"] = [item.model_dump(exclude_none=True) for item in diagram.items]
    for key in ("before", "transition", "after"):
        panel = getattr(diagram, key)
        if panel is not None:
            data[key] = panel.model_dump(exclude_none=True)
    if diagram.series:
        data["series"] = [series.model_dump() for series in diagram.series]
    return dump_extended(data)
