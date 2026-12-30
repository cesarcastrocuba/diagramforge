"""Unit charts: how many of what at each step, as one block per unit.

A unit chart answers "how many of what at each step" without an axis: one column per step, the
series stacked in it as blocks (one block per unit, the first series at the bottom), the count
of each series beside its blocks and the step's total on top. It reads faster than a grouped
bar chart when the counts are small integers and the point is the handover from one series to
another, such as pods moving from one cloud to the next (redesigned in DG-DEC-012; the YAML is
unchanged).

The layout is automatic and deterministic: no ``at`` coordinates are needed or accepted, and
every block in the chart is the same size, chosen from the tallest column.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge.layout import (
    CAPTION_HEIGHT,
    LEGEND_SWATCH_GAP,
    LEGEND_SWATCH_H,
    LINE_HEIGHT,
    MARGIN,
    Scene,
    SceneBox,
    SceneLabel,
    SceneLegend,
    SceneLegendItem,
    SceneText,
    wrap_text,
)
from diagramforge.model import (
    DiagramError,
    describe_validation_errors,
    diagram_caption,
)
from diagramforge.host import current_tokens

# How many steps and series one chart may hold, and how many units one cell.
MAX_UNITS_STEPS = 8
MAX_UNITS_SERIES = 4
MAX_UNITS_PER_CELL = 12
# Squares never wrap to more than two rows, so one row holds at most six.
MAX_UNITS_PER_ROW = MAX_UNITS_PER_CELL // 2

UNIT_COL_W = 76.0
UNIT_COL_MIN_W = 56.0
UNIT_LABEL_W = 84.0
UNIT_HEADER_SIZE = 8.5
UNIT_LABEL_SIZE = 9.0
UNIT_KEY_SIZE = 9.0
UNIT_SQUARE_MAX = 14.0
UNIT_SQUARE_MIN = 6.0
UNIT_SQUARE_GAP = 3.0
UNIT_CELL_PAD = 6.0
UNIT_HEADER_PAD = 5.0
UNIT_ROW_GAP = 4.0
UNIT_MAX_LABEL_LINES = 2
UNIT_RULE_H = 0.75
# The tone every untoned series takes, in order.
UNIT_SERIES_TONES = ("series1", "series2", "series3", "series4")
# The roles a series may name with ``tone:``; the key square uses ``key``.
UNIT_KEY_ROLE = "key"

UNITS_MODELS = {
    "": None,  # filled below, once the classes exist
    "series": None,
}


class UnitSeries(BaseModel):
    """One row of the chart: a label, one count per step and an optional tone."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1)
    counts: List[int] = Field(..., min_length=1)
    # A named colour role from the ``units`` diagram tokens; without it the
    # series takes the next categorical role in order.
    tone: Optional[str] = None


class UnitsDiagram(BaseModel):
    """A complete unit chart: its steps, its series and its key."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["units"] = "units"
    # The text alternative screen readers announce; generated when omitted.
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline", "cloud"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    # What one square stands for, in words: "one pod", "one engineer".
    unit: str = "one unit"
    # An optional caveat shown in the key, such as "illustrative".
    note: Optional[str] = None
    steps: List[str] = Field(..., min_length=1, max_length=MAX_UNITS_STEPS)
    series: List[UnitSeries] = Field(..., min_length=1, max_length=MAX_UNITS_SERIES)


UNITS_MODELS[""] = UnitsDiagram
UNITS_MODELS["series"] = UnitSeries


def validate_units_data(data: Dict[str, object]) -> UnitsDiagram:
    """Build the model from parsed YAML, with readable field errors."""
    if data.get("type") != "units":
        raise DiagramError("type must be 'units'")
    steps = data.get("steps")
    if isinstance(steps, list) and len(steps) > MAX_UNITS_STEPS:
        raise DiagramError(
            f"a unit chart has at most {MAX_UNITS_STEPS} steps, but this one has "
            f"{len(steps)}; split it or group two steps into one"
        )
    series = data.get("series")
    if isinstance(series, list) and len(series) > MAX_UNITS_SERIES:
        raise DiagramError(
            f"a unit chart has at most {MAX_UNITS_SERIES} series, but this one has "
            f"{len(series)}; fold the rest into a note"
        )
    try:
        return UnitsDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, UNITS_MODELS)) from error


def units_roles() -> Dict[str, Dict[str, str]]:
    """The ``units`` colour roles of the active diagram tokens."""
    return current_tokens().diagram.get("units", {}) or {}


def unit_tone_roles() -> Tuple[str, ...]:
    """Every role a series may name with ``tone:``, in token order."""
    return tuple(
        name for name in units_roles() if name != UNIT_KEY_ROLE
    )


def series_tone(diagram: UnitsDiagram, index: int) -> str:
    """The tone of one series: its own ``tone``, else the next categorical role."""
    series = diagram.series[index]
    if series.tone:
        return series.tone
    return UNIT_SERIES_TONES[index % len(UNIT_SERIES_TONES)]


def series_color(diagram: UnitsDiagram, index: int) -> str:
    """The fill of one series' squares."""
    roles = units_roles()
    tone = series_tone(diagram, index)
    role = roles.get(tone) or roles.get(UNIT_SERIES_TONES[0]) or {}
    return role.get("fill", "#1A365D")


def square_columns(max_count: int) -> int:
    """How many squares one cell holds per row: all of them, or two even rows."""
    if max_count <= MAX_UNITS_PER_ROW:
        return max(1, max_count)
    return min(MAX_UNITS_PER_ROW, (max_count + 1) // 2)


def _label_lines(text: str, width: float, size: float) -> Tuple[SceneText, ...]:
    return tuple(
        SceneText(line, size) for line in wrap_text(text, max(width, 10.0), size)
    )


def _content_width(region: Optional[Tuple[float, float]], steps: int) -> Tuple[float, float]:
    """The grid's column width and the chart's label column, given a region."""
    label_w = UNIT_LABEL_W
    if region is None or region[0] <= 0:
        return UNIT_COL_W, label_w
    available = region[0] - label_w - 2 * MARGIN
    return max(UNIT_COL_MIN_W, available / max(1, steps)), label_w


UNIT_BLOCK_MAX_H = 12.0
UNIT_BLOCK_MIN_H = 5.0
UNIT_STACK_H = 150.0
UNIT_COUNT_SIZE = 9.5


def build_units_scene(
    diagram: UnitsDiagram,
    caption: bool = True,
    region: Optional[Tuple[float, float]] = None,
) -> Scene:
    """One column per step: the series stacked as blocks (the first at the bottom), the count of
    each series beside its blocks in its colour, the step's total on top and the step under the
    base line, so the handover from one series to the next reads at a glance."""
    tokens = current_tokens()
    steps = diagram.steps
    count = len(steps)
    totals = [sum(series.counts[i] if i < len(series.counts) else 0 for series in diagram.series)
              for i in range(count)]
    max_total = max(totals + [1])
    col_w, _ = _content_width(region, count)
    block_w = min(46.0, col_w * 0.52)
    total_h = UNIT_HEADER_SIZE * LINE_HEIGHT + 4
    header_lines = max(len(_label_lines(step, col_w - 2 * UNIT_CELL_PAD, UNIT_HEADER_SIZE)) for step in steps)
    header_h = max(18.0, header_lines * UNIT_HEADER_SIZE * LINE_HEIGHT + 2 * UNIT_HEADER_PAD)
    stack_h = UNIT_STACK_H
    if region is not None:
        # In a slide or panel the stacks take the height left by the labels and the key.
        fixed = 2 * MARGIN + total_h + UNIT_HEADER_PAD + header_h
        stack_h = max(UNIT_BLOCK_MIN_H * max_total, min(UNIT_STACK_H, region[1] - fixed))
    gap = UNIT_SQUARE_GAP if stack_h / max_total >= 10 else 1.5
    block_h = max(UNIT_BLOCK_MIN_H, min(UNIT_BLOCK_MAX_H, stack_h / max_total - gap))
    top = MARGIN + total_h
    base_y = top + max_total * (block_h + gap)
    width = MARGIN * 2 + count * col_w
    height = base_y + UNIT_HEADER_PAD + header_h + MARGIN

    labels: List[SceneLabel] = []
    boxes: List[SceneBox] = []
    heading, text_colour, rule = (tokens.color_value("heading"), tokens.color_value("text"),
                                  tokens.color_value("rule"))
    boxes.append(SceneBox(id="units-rule", kind="units", x=MARGIN, y=base_y + 1, w=count * col_w, h=UNIT_RULE_H,
                          fill=rule, stroke=rule, shape="rect", text_color=text_colour))
    for column, step in enumerate(steps):
        cell_x = MARGIN + column * col_w
        left = cell_x + (col_w - block_w) / 2 - 6
        labels.append(SceneLabel(id=f"step-{column + 1}", x=cell_x, y=base_y + UNIT_HEADER_PAD, w=col_w, h=header_h,
                                 text=tuple(SceneText(t.text, UNIT_HEADER_SIZE, bold=True) for t in
                                            _label_lines(step, col_w - 2 * UNIT_CELL_PAD, UNIT_HEADER_SIZE)),
                                 fill="none", text_color=heading, align="center"))
        stacked = 0
        for row, series in enumerate(diagram.series):
            units = series.counts[column] if column < len(series.counts) else 0
            colour = series_color(diagram, row)
            for position in range(units):
                y = base_y - (stacked + position + 1) * (block_h + gap) + gap
                boxes.append(SceneBox(id=f"unit-{row + 1}-{column + 1}-{position + 1}", kind="units", x=left, y=y,
                                      w=block_w, h=block_h, fill=colour, stroke=colour, shape="rect",
                                      text_color=heading))
            if units:
                middle = base_y - (stacked + units / 2) * (block_h + gap) + gap / 2
                labels.append(SceneLabel(id=f"count-{row + 1}-{column + 1}", x=left + block_w + 3,
                                         y=middle - UNIT_COUNT_SIZE * LINE_HEIGHT / 2, w=22,
                                         h=UNIT_COUNT_SIZE * LINE_HEIGHT,
                                         text=(SceneText(str(units), UNIT_COUNT_SIZE, bold=True, color=colour),),
                                         fill="none", text_color=colour, align="left"))
            stacked += units
        y_total = base_y - stacked * (block_h + gap) - total_h
        labels.append(SceneLabel(id=f"total-{column + 1}", x=cell_x, y=y_total, w=col_w - 12, h=total_h,
                                 text=(SceneText(str(totals[column]), UNIT_HEADER_SIZE, color=text_colour),),
                                 fill="none", text_color=text_colour, align="center"))

    scene = Scene(width=width, height=height, labels=labels, boxes=boxes)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return _with_key(scene, diagram)


def _with_key(scene: Scene, diagram: UnitsDiagram) -> Scene:
    """The key beside the chart: one swatch per series, then "one block = one unit (note)"."""
    from diagramforge.legend import legend_mode

    if legend_mode(diagram) != "auto":
        return scene
    tokens = current_tokens()
    swatch = min(LEGEND_SWATCH_H, 12.0)
    roles = units_roles()
    key = roles.get(UNIT_KEY_ROLE) or roles.get(UNIT_SERIES_TONES[0]) or {}
    items = []
    entries = [(series.label, series_color(diagram, index), series_color(diagram, index), f"series-{index + 1}")
               for index, series in enumerate(diagram.series)]
    entries.append((f"= {diagram.unit}" + (f" ({diagram.note})" if diagram.note else ""),
                    tokens.color_value("canvas"), key.get("fill", "#4A5568"), "key-unit"))
    # The key stands to the right of the columns, one entry per line, so the chart stays as
    # low as the old rows of squares and keeps its size when a slide panel fits it to a width.
    left = scene.width - MARGIN + 18.0
    top = MARGIN + UNIT_HEADER_SIZE * LINE_HEIGHT + 4
    row_y = top
    right = left
    for text, fill, stroke, box_id in entries:
        text_w = len(text) * UNIT_KEY_SIZE * 0.55
        items.append(SceneLegendItem(
            label=text, text=(SceneText(text, UNIT_KEY_SIZE),), text_x=left + swatch + LEGEND_SWATCH_GAP,
            text_y=row_y + swatch / 2, text_w=text_w,
            swatch=SceneBox(id=box_id, kind="units", x=left, y=row_y, w=swatch, h=swatch, fill=fill, stroke=stroke,
                            stroke_width=1.25, shape="rect", text_color=tokens.color_value("heading"))))
        right = max(right, left + swatch + LEGEND_SWATCH_GAP + text_w)
        row_y += swatch + 7
    key_h = row_y - 7 - top
    scene.legend = SceneLegend(x=left, y=top, w=right - left, h=key_h, items=tuple(items))
    scene.width = right + MARGIN
    chart_bottom = scene.height - (CAPTION_HEIGHT if scene.caption else 0.0)
    scene.height += max(0.0, top + key_h + MARGIN - chart_bottom)
    return scene


def place_units(diagram: UnitsDiagram) -> UnitsDiagram:
    """A unit chart is always automatic; there is nothing to freeze."""
    return diagram


def _problem(rule: str, message: str):
    from diagramforge.validate import DiagramProblem

    return DiagramProblem(rule, message)


def check_units(diagram: UnitsDiagram):
    """The unit-chart rules: one count per step, readable squares, known tones."""
    problems = []
    steps = len(diagram.steps)
    tones = unit_tone_roles()
    for index, series in enumerate(diagram.series):
        if len(series.counts) != steps:
            problems.append(
                _problem(
                    "diagram_units_counts",
                    f"series '{series.label}' has {len(series.counts)} counts but the "
                    f"chart has {steps} steps; give one count per step",
                )
            )
        for position, value in enumerate(series.counts):
            step = diagram.steps[position] if position < steps else f"#{position + 1}"
            if value < 0:
                problems.append(
                    _problem(
                        "diagram_units_count",
                        f"series '{series.label}' has {value} units at step '{step}'; "
                        "a count cannot be negative",
                    )
                )
            elif value > MAX_UNITS_PER_CELL:
                problems.append(
                    _problem(
                        "diagram_units_count",
                        f"series '{series.label}' has {value} units at step '{step}'; "
                        f"a cell holds at most {MAX_UNITS_PER_CELL}",
                    )
                )
        if series.tone and series.tone not in tones:
            available = ", ".join(tones)
            problems.append(
                _problem(
                    "diagram_units_tone",
                    f"series '{series.label}' names unknown tone '{series.tone}'; "
                    f"use one of: {available}",
                )
            )
    problems.extend(_text_problems(diagram))
    return problems


def _text_problems(diagram: UnitsDiagram):
    """A step or series label that cannot be wrapped into its two lines."""
    problems = []
    col_w, label_w = _content_width(None, len(diagram.steps))
    for index, step in enumerate(diagram.steps):
        lines = _label_lines(step, col_w - 2 * UNIT_CELL_PAD, UNIT_HEADER_SIZE)
        if len(lines) > UNIT_MAX_LABEL_LINES:
            problems.append(
                _problem(
                    "diagram_text_overflow",
                    f"step '{step}' needs {len(lines)} lines above its column; "
                    f"at most {UNIT_MAX_LABEL_LINES} fit, so shorten it",
                )
            )
    for series in diagram.series:
        lines = _label_lines(series.label, label_w - 16.0, UNIT_LABEL_SIZE)
        if len(lines) > UNIT_MAX_LABEL_LINES:
            problems.append(
                _problem(
                    "diagram_text_overflow",
                    f"series '{series.label}' needs {len(lines)} lines beside its row; "
                    f"at most {UNIT_MAX_LABEL_LINES} fit, so shorten it",
                )
            )
    return problems


def units_visible_text(diagram: UnitsDiagram) -> List[str]:
    """Everything a reader sees, for the evidence check."""
    texts: List[str] = []
    if diagram.title:
        texts.append(diagram.title)
    texts.extend(diagram.steps)
    for series in diagram.series:
        texts.append(series.label)
    if diagram.unit:
        texts.append(diagram.unit)
    if diagram.note:
        texts.append(diagram.note)
    return texts


def units_to_yaml(diagram: UnitsDiagram) -> str:
    """Serialise a unit chart in a stable key order."""
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": "units"}
    if diagram.title:
        data["title"] = diagram.title
    if diagram.unit and diagram.unit != "one unit":
        data["unit"] = diagram.unit
    if diagram.note:
        data["note"] = diagram.note
    if getattr(diagram, "legend", None):
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    data["steps"] = list(diagram.steps)
    entries: List[Dict[str, object]] = []
    for series in diagram.series:
        entry: Dict[str, object] = {"label": series.label, "counts": list(series.counts)}
        if series.tone:
            entry["tone"] = series.tone
        entries.append(entry)
    data["series"] = entries
    return dump_extended(data)
