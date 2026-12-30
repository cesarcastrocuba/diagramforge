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


ACCENT = ("#E8F1FB", "#0065B3")
PLAIN = ("#FFFFFF", "#9AA5B1")
CRITICAL = ("#FDECEA", "#B42318")
CAUTION = ("#FEF0C7", "#B54708")
GOOD = ("#E3F2EF", "#0F7B6C")
GREY = ("#EEF0F3", "#52606D")
TONES = {"accent": ACCENT, "plain": PLAIN, "critical": CRITICAL, "caution": CAUTION, "good": GOOD, "grey": GREY}


def validate_with(model, models, check, data):
    """Validate ``data`` against ``model``, then run ``check``; errors raise ``DiagramError``."""
    from pydantic import ValidationError

    from diagramforge.model import DiagramError, describe_validation_errors

    try:
        diagram = model.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, models)) from error
    errors = [p.message for p in check(diagram) if p.severity == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def dump(diagram) -> str:
    """A diagram's YAML, ``type`` first, defaults and empty fields left out."""
    from diagramforge.extended5 import dump_extended

    data = diagram.model_dump(exclude_none=True, exclude_defaults=True, by_alias=True)
    return dump_extended({"type": diagram.type, **{key: value for key, value in data.items() if key != "type"}})


def finish(scene, diagram, caption: bool):
    """Add the caption under a scene."""
    from diagramforge.layout import CAPTION_HEIGHT
    from diagramforge.model import diagram_caption

    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def tinted(texts, colour: str):
    """``texts`` with their bold lines in ``colour``."""
    return tuple(SceneText(t.text, t.size, bold=t.bold, color=colour if t.bold else t.color) for t in texts)


def unique_ids(ids, rule: str):
    from diagramforge.security_style import problem

    seen, problems = set(), []
    for value in ids:
        if value in seen:
            problems.append(problem(rule, f"id '{value}' is used twice"))
        seen.add(value)
    return problems


def link_problems(items, rule: str):
    from diagramforge.security_style import problem
    from diagramforge.svg import safe_link

    return [problem(rule, f"'{getattr(item, 'id', None) or item.label}' link must be a #fragment, a relative path "
                          "or an http(s) address")
            for item in items if getattr(item, "link", None) and not safe_link(item.link)]


def dashed(box_id: str, x: float, y: float, w: float, h: float, colours, texts, frames: list, labels: list) -> None:
    """A dashed box: a dashed frame with its words on top (boxes have no dashed outline)."""
    from diagramforge.layout import SceneFrame

    frames.append(SceneFrame(id=box_id, label="", x=x, y=y, w=w, h=h, style="dashed", label_position="none",
                             fill=colours[0], stroke=colours[1]))
    height = len(texts) * LINE_H + 4
    labels.append(label(f"{box_id}-text", x + 4, y + (h - height) / 2, w - 8, texts, align="center"))
