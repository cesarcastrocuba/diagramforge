"""Small drawing helpers the chart, tree and flow types share (DG-DEC-012).

They build the same scene primitives the other types use (boxes, lines and labels), so every
emitter draws the new types without knowing them. Tints come from the mind map's branch tints at
call time, so a host that changes them changes every new type too.
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

from diagramforge import mindmap
from diagramforge.layout import TEXT_PAD, SceneBox, SceneLabel, SceneLine, SceneText, text_width, wrap_text
from diagramforge.security_style import LINE_COLOUR, MUTED, TEXT_COLOUR

LINE_H = 13.0
LABEL_SIZE = 10.0
TEXT_SIZE = 9.0
GRID = "#E4E7EB"


def tint(index: int) -> Tuple[str, str]:
    """The ``index``-th branch tint, ``(fill, stroke)``."""
    tints = mindmap.BRANCH_TINTS
    return tints[index % len(tints)]


def wrap(text: Optional[str], width: float, size: float, limit: int) -> List[str]:
    """Wrap ``text`` inside ``width``, cutting it to ``limit`` lines with an ellipsis."""
    lines = wrap_text(text, width - 2 * TEXT_PAD, size)
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = lines[-1].rstrip(".,;: ") + "…"
    return lines


def block(label: Optional[str], text: Optional[str], width: float, label_lines: int = 3, text_lines: int = 4,
          label_colour: Optional[str] = None, size: float = LABEL_SIZE) -> Tuple[SceneText, ...]:
    """A bold label over a muted text, wrapped to ``width``."""
    out = [SceneText(line, size, bold=True, color=label_colour) for line in wrap(label, width, size, label_lines)]
    out += [SceneText(line, TEXT_SIZE, color=MUTED) for line in wrap(text, width, TEXT_SIZE, text_lines)]
    return tuple(out)


def block_height(texts: Sequence[SceneText], minimum: float = 34.0) -> float:
    return max(minimum, len(texts) * LINE_H + 2 * TEXT_PAD + 4)


def box(box_id: str, x: float, y: float, w: float, h: float, colours: Tuple[str, str], texts=(), *,
        kind: str = "chart-item", shape: str = "round", stroke_width: float = 1.5, link: Optional[str] = None,
        note: Optional[str] = None, external: bool = False) -> SceneBox:
    return SceneBox(id=box_id, kind=kind, x=x, y=y, w=w, h=h, fill=colours[0], stroke=colours[1], text=tuple(texts),
                    shape=shape, stroke_width=stroke_width, text_color=TEXT_COLOUR, link=link, note=note,
                    external=external)


def line(x1: float, y1: float, x2: float, y2: float, *, arrow: str = "filled", stroke: str = LINE_COLOUR,
         dashed: bool = False, points: Tuple[Tuple[float, float], ...] = (),
         label: Tuple[SceneText, ...] = (), label_x: Optional[float] = None,
         label_y: Optional[float] = None) -> SceneLine:
    return SceneLine(x1=x1, y1=y1, x2=x2, y2=y2, arrow=arrow, points=points, glued=False, stroke=stroke,
                     dashed=dashed, label=label, label_x=label_x, label_y=label_y)


def label(label_id: str, x: float, y: float, w: float, texts: Sequence[SceneText], *, align: str = "left",
          fill: str = "none", h: Optional[float] = None) -> SceneLabel:
    """Free text on top of everything, ``y`` being its top."""
    height = h if h is not None else len(texts) * LINE_H + 4
    return SceneLabel(id=label_id, x=x, y=y, w=w, h=height, text=tuple(texts), fill=fill, text_color=TEXT_COLOUR,
                      align=align)


def text_width_of(text: str, size: float = LABEL_SIZE, bold: bool = True) -> float:
    """The width ``text`` takes at ``size`` (bold by default), plus a little room."""
    return text_width(text, size) * (1.0 if bold else 0.86) + 6


def nice_step(span: float, ticks: int = 6) -> float:
    """A round tick step (1, 2 or 5 times a power of ten) giving about ``ticks`` ticks over ``span``."""
    if span <= 0:
        return 1.0
    raw = span / ticks
    power = 10 ** math.floor(math.log10(raw))
    for factor in (1, 2, 5, 10):
        if raw <= factor * power:
            return factor * power
    return 10 * power


def number(value: float) -> str:
    """A value as the author would write it: no trailing ``.0``."""
    return f"{value:g}"


def edge_point(x: float, y: float, w: float, h: float, tx: float, ty: float, pad: float = 0.0) -> Tuple[float, float]:
    """Where the line from a box's centre towards ``(tx, ty)`` leaves the box."""
    cx, cy = x + w / 2, y + h / 2
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = (w / 2 + pad) / abs(dx) if dx else math.inf
    sy = (h / 2 + pad) / abs(dy) if dy else math.inf
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s
