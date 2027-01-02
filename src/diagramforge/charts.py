"""Charts of the generic pack (DG-DEC-012): bars, durations, a responsibility matrix, a fishbone.

- ``bars``: one horizontal bar per row against a value axis, with ``markers`` such as a
  tolerance or a target. When every bar has a ``target`` the chart becomes a gap chart: a dot for
  the ``value``, a ring for the ``target`` and a line between them.
- ``durations``: tasks as bars on a time axis (a Gantt chart). A task may follow others
  (``after``), be a ``milestone`` and belong to a ``lane`` (a quarter, a team); ``markers`` draw
  an objective or a moment across every row.
- ``responsibility``: who does what, one row per activity and one column per role, each cell a
  short code (R, A, C, I) or a word. RACI codes get their meaning in a key.
- ``fishbone``: the causes of one ``effect``, grouped on bones that alternate above and below a
  spine.

The layout is automatic and fixed by the order of the data, so the same YAML always gives the
same drawing.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional, Tuple, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge import kit
from diagramforge.layout import CAPTION_HEIGHT, MARGIN, Scene, SceneBox, SceneText
from diagramforge.model import DiagramError, describe_validation_errors, diagram_caption
from diagramforge.security_style import BAD, LINE_COLOUR, MUTED, TEXT_COLOUR, add_key, problem

CHART_TYPES = ("bars", "durations", "responsibility", "fishbone")
# (fill, stroke) of a bar chart's key bars and other bars; None keeps the branch tints. A host
# look may set them (diagramforge.bookfigure's web copy does).
KEY_BAR: Optional[Tuple[str, str]] = None
REST_BAR: Optional[Tuple[str, str]] = None
RACI = {"R": "Responsible", "A": "Accountable", "C": "Consulted", "I": "Informed"}
MAX_BARS = 12
MAX_TASKS = 20
MAX_ROLES = 6
MAX_ROWS = 16
MAX_BONES = 6
MAX_CAUSES = 4


class Marker(BaseModel):
    """A vertical line across every row: a tolerance, a target, a moment."""

    model_config = ConfigDict(extra="forbid")

    at: float
    label: str = Field(..., min_length=1, max_length=80)
    tone: Literal["critical", "accent"] = "critical"


class Bar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    text: Optional[str] = Field(None, min_length=1, max_length=160)
    value: float
    target: Optional[float] = None
    highlight: bool = False
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = Field(None, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=120)
    start: float
    end: Optional[float] = None
    lane: Optional[str] = Field(None, min_length=1, max_length=60)
    after: List[str] = Field(default_factory=list)
    milestone: bool = False
    highlight: bool = False
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Activity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    cells: List[str] = Field(..., min_length=1)
    group: Optional[str] = Field(None, min_length=1, max_length=60)


class Cause(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Bone(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    causes: List[Union[str, Cause]] = Field(default_factory=list)


class Effect(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=120)
    text: Optional[str] = Field(None, min_length=1, max_length=200)


class ChartDiagram(BaseModel):
    """A chart of one of the four types; each type reads only its own fields."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["bars", "durations", "responsibility", "fishbone"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    note: Optional[str] = Field(None, min_length=1, max_length=300)
    # bars and durations
    unit: Optional[str] = Field(None, min_length=1, max_length=12)
    scale: Optional[float] = Field(None, gt=0)
    markers: List[Marker] = Field(default_factory=list)
    bars: List[Bar] = Field(default_factory=list)
    value_label: Optional[str] = Field(None, min_length=1, max_length=40)
    target_label: Optional[str] = Field(None, min_length=1, max_length=40)
    # durations
    tasks: List[Task] = Field(default_factory=list)
    start: Optional[float] = None
    end: Optional[float] = None
    # responsibility
    roles: List[str] = Field(default_factory=list)
    rows: List[Activity] = Field(default_factory=list)
    key: Dict[str, str] = Field(default_factory=dict)
    # fishbone
    effect: Optional[Effect] = None
    bones: List[Bone] = Field(default_factory=list)


MODELS = {"": ChartDiagram, "markers": Marker, "bars": Bar, "tasks": Task, "rows": Activity, "bones": Bone,
          "effect": Effect}


def validate_chart_data(data: Dict[str, object]) -> ChartDiagram:
    try:
        diagram = ChartDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, MODELS)) from error
    errors = [p.message for p in check_chart(diagram) if p.severity == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def _unit(diagram: ChartDiagram, value: float) -> str:
    return f"{kit.number(value)} {diagram.unit}" if diagram.unit else kit.number(value)


def _marker_colour(marker: Marker) -> str:
    return BAD[1] if marker.tone == "critical" else kit.tint(0)[1]


def _axis(diagram, low: float, high: float, left: float, span: float, top: float, bottom: float, lines, labels,
          prefix: str):
    """Grid lines with their values over the plot, from ``low`` to ``high``."""
    step = kit.nice_step(high - low)
    value = low
    count = 0
    while value <= high + 1e-9 and count < 40:
        x = left + (value - low) / (high - low) * span
        lines.append(kit.line(x, top, x, bottom, arrow="none", stroke=kit.GRID))
        labels.append(kit.label(f"{prefix}-{count}", x - 30, top - 18, 60,
                                (SceneText(_unit(diagram, value), kit.TEXT_SIZE, color=MUTED),), align="center"))
        value += step
        count += 1


def _marker_lines(diagram, x_of, top, bottom, right, boxes, labels):
    """Each marker as a thin bar drawn over the plot, its label under the plot, one per line."""
    for index, marker in enumerate(diagram.markers):
        x = x_of(marker.at)
        colour = _marker_colour(marker)
        boxes.append(SceneBox(id=f"marker-{index + 1}", kind="chart-mark", x=x - 1, y=top - 4, w=2,
                              h=bottom - top + 10, fill=colour, stroke=colour, shape="rect", text_color=TEXT_COLOUR))
        width = 220.0
        x0 = min(max(x - width / 2, MARGIN), right - width)
        labels.append(kit.label(f"marker-{index + 1}-label", x0, bottom + 8 + index * 16, width,
                                (SceneText(marker.label, kit.LABEL_SIZE, bold=True, color=colour),), align="center"))


def _bars(diagram: ChartDiagram):
    label_w, span = 210.0, 420.0
    blocks = [kit.block(bar.label, bar.text, label_w, 2, 2) for bar in diagram.bars]
    # A row is as tall as its label needs, so two labels never overlap.
    row_h = max([46.0] + [len(texts) * kit.LINE_H + 10 for texts in blocks])
    gap_chart = all(bar.target is not None for bar in diagram.bars)
    values = [bar.value for bar in diagram.bars] + [bar.target for bar in diagram.bars if bar.target is not None]
    values += [marker.at for marker in diagram.markers]
    high = diagram.scale or max(values)
    low = min(0.0, min(values))
    left = MARGIN + label_w + 12
    top = MARGIN + 24
    bottom = top + row_h * len(diagram.bars)
    boxes, lines, labels = [], [], []
    _axis(diagram, low, high, left, span, top, bottom, lines, labels, "tick")

    def x_of(value: float) -> float:
        return left + (value - low) / (high - low) * span

    for index, bar in enumerate(diagram.bars):
        y = top + index * row_h
        if (bar.highlight or gap_chart) and KEY_BAR:
            colours = KEY_BAR
        elif not (bar.highlight or gap_chart) and REST_BAR:
            colours = REST_BAR
        else:
            colours = kit.tint(0) if (bar.highlight or gap_chart) else (kit.tint(2)[0], "#9AA5B1")
        texts = blocks[index]
        labels.append(kit.label(f"bar-{index + 1}-label", MARGIN, y + (row_h - len(texts) * kit.LINE_H) / 2 - 2,
                                label_w, texts, align="right"))
        if gap_chart:
            cy = y + row_h / 2
            x1, x2 = x_of(bar.value), x_of(bar.target)
            lines.append(kit.line(x1, cy, x2, cy, arrow="none", stroke=BAD[1]))
            boxes.append(kit.box(f"bar-{index + 1}-target", x2 - 7, cy - 7, 14, 14, ("#FFFFFF", MUTED),
                                 shape="circle", stroke_width=2, kind="chart-mark"))
            boxes.append(kit.box(f"bar-{index + 1}", x1 - 7, cy - 7, 14, 14, (kit.tint(0)[1], kit.tint(0)[1]),
                                 shape="circle", link=bar.link, note=bar.note, kind="chart-mark"))
        else:
            x0, x1 = x_of(min(0.0, bar.value)), x_of(max(0.0, bar.value))
            boxes.append(kit.box(f"bar-{index + 1}", x0, y + row_h / 2 - 15, max(2.0, x1 - x0), 30.0, colours, (),
                                 shape="rect", stroke_width=2.0 if bar.highlight else 1.0, link=bar.link,
                                 note=bar.note))
            labels.append(kit.label(f"bar-{index + 1}-value", x1 + 6, y + row_h / 2 - 9, 120,
                                    (SceneText(_unit(diagram, bar.value), kit.LABEL_SIZE, bold=bar.highlight),)))
    _marker_lines(diagram, x_of, top, bottom, left + span + 120, boxes, labels)
    height = bottom + 8 + 16 * len(diagram.markers) + MARGIN
    if gap_chart:
        legend_y = height
        boxes.append(kit.box("key-value", left, legend_y, 12, 12, (kit.tint(0)[1], kit.tint(0)[1]), shape="circle",
                             kind="chart-mark"))
        labels.append(kit.label("key-value-label", left + 16, legend_y - 2, 120,
                                (SceneText(diagram.value_label or "value", kit.TEXT_SIZE + 1),)))
        boxes.append(kit.box("key-target", left + 150, legend_y, 12, 12, ("#FFFFFF", MUTED), shape="circle",
                             stroke_width=2, kind="chart-mark"))
        labels.append(kit.label("key-target-label", left + 166, legend_y - 2, 120,
                                (SceneText(diagram.target_label or "target", kit.TEXT_SIZE + 1),)))
        height += 24
    return boxes, lines, labels, left + span + 130, height


def _task_end(task: Task) -> float:
    return task.start if task.milestone or task.end is None else task.end


def _durations(diagram: ChartDiagram):
    label_w, span, row_h, lane_h = 170.0, 460.0, 34.0, 22.0
    low = diagram.start if diagram.start is not None else min(task.start for task in diagram.tasks)
    ends = [_task_end(task) for task in diagram.tasks] + [marker.at for marker in diagram.markers]
    high = diagram.end if diagram.end is not None else max(ends)
    if high <= low:
        high = low + 1
    left = MARGIN + label_w + 12
    top = MARGIN + 24
    rows = []  # (task index or None for a lane header, y)
    y = top
    lane = None
    lanes = any(task.lane for task in diagram.tasks)
    for index, task in enumerate(diagram.tasks):
        if lanes and task.lane != lane:
            lane = task.lane
            rows.append((None, y, lane))
            y += lane_h
        rows.append((index, y, None))
        y += row_h
    bottom = y
    boxes, lines, labels = [], [], []
    _axis(diagram, low, high, left, span, top, bottom, lines, labels, "tick")

    def x_of(value: float) -> float:
        return left + (value - low) / (high - low) * span

    places = {}
    for row, (index, ry, lane_name) in enumerate(rows):
        if index is None:
            labels.append(kit.label(f"lane-{row}", MARGIN, ry + 3, label_w + span, (
                SceneText(lane_name or "", kit.LABEL_SIZE, bold=True, color=kit.tint(2)[1]),), fill="#F5F7FA",
                h=lane_h - 4))
            continue
        task = diagram.tasks[index]
        labels.append(kit.label(f"task-{index + 1}-label", MARGIN, ry + row_h / 2 - 9, label_w,
                                (SceneText(kit.wrap(task.label, label_w, kit.LABEL_SIZE, 1)[0], kit.LABEL_SIZE),),
                                align="right"))
        colours = kit.tint(1) if task.highlight else kit.tint(0)
        if task.milestone or task.end is None:
            cx = x_of(task.start)
            boxes.append(kit.box(f"task-{index + 1}", cx - 9, ry + row_h / 2 - 9, 18, 18, (colours[1], colours[1]),
                                 shape="diamond", link=task.link, note=task.note, kind="chart-mark"))
            places[task.id or f"#{index}"] = (cx, cx, ry + row_h / 2)
        else:
            x0, x1 = x_of(task.start), x_of(task.end)
            text = (SceneText(_unit(diagram, task.end - task.start), kit.TEXT_SIZE, bold=True),) if x1 - x0 > 36 else ()
            boxes.append(kit.box(f"task-{index + 1}", x0, ry + 5, max(2.0, x1 - x0), row_h - 10, colours, text,
                                 link=task.link, note=task.note))
            places[task.id or f"#{index}"] = (x0, x1, ry + row_h / 2)
    for index, task in enumerate(diagram.tasks):
        here = places[task.id or f"#{index}"]
        for name in task.after:
            if name not in places:
                continue
            fx0, fx1, fy = places[name]
            elbow = fx1 + 6
            lines.append(kit.line(fx1, fy, here[0] - 2, here[2], stroke=LINE_COLOUR,
                                  points=((elbow, fy), (elbow, here[2]))))
    _marker_lines(diagram, x_of, top, bottom, left + span + 40, boxes, labels)
    bottom += 16 * len(diagram.markers) + (6 if diagram.markers else 0)
    height = bottom + MARGIN
    if diagram.note:
        labels.append(kit.label("note", left, bottom + 6, span, (SceneText(diagram.note, kit.TEXT_SIZE, color=MUTED),)))
        height += 20
    return boxes, lines, labels, left + span + MARGIN + 40, height


RACI_TINTS = {"R": 0, "A": 1, "C": 2, "I": 3}


def _responsibility(diagram: ChartDiagram):
    row_h, head_h, group_h = 30.0, 34.0, 22.0
    # Columns widen to their longest name, so a row label or a role is never cut.
    label_w = max([220.0] + [kit.text_width(row.label, kit.LABEL_SIZE) + 2 * kit.TEXT_PAD + 4 for row in diagram.rows])
    cell_w = max([118.0] + [kit.text_width(role, kit.LABEL_SIZE + 1) + 2 * kit.TEXT_PAD + 12 for role in diagram.roles])
    left = MARGIN + label_w + 8
    codes: List[str] = []
    for row in diagram.rows:
        for cell in row.cells:
            if cell and cell not in codes:
                codes.append(cell)
    raci = all(code in RACI for code in codes)
    tone = {code: (RACI_TINTS[code] if raci else index) for index, code in enumerate(codes)}
    boxes, lines, labels = [], [], []
    for column, role in enumerate(diagram.roles):
        boxes.append(kit.box(f"role-{column + 1}", left + column * cell_w, MARGIN, cell_w - 6, head_h - 4,
                             ("#EEF0F3", MUTED), (SceneText(role, kit.LABEL_SIZE + 1, bold=True),), shape="rect",
                             stroke_width=1.0, kind="chart-cell"))
    y = MARGIN + head_h
    group = None
    for index, row in enumerate(diagram.rows):
        if row.group and row.group != group:
            group = row.group
            labels.append(kit.label(f"group-{index}", MARGIN, y + 2, label_w + cell_w * len(diagram.roles),
                                    (SceneText(group, kit.LABEL_SIZE, bold=True, color=kit.tint(2)[1]),),
                                    fill="#F5F7FA", h=group_h - 4))
            y += group_h
        labels.append(kit.label(f"row-{index + 1}", MARGIN, y + row_h / 2 - 9, label_w,
                                (SceneText(kit.wrap(row.label, label_w, kit.LABEL_SIZE, 1)[0], kit.LABEL_SIZE),),
                                align="right"))
        for column, cell in enumerate(row.cells):
            if not cell:
                continue
            fill, stroke = kit.tint(tone[cell])
            boxes.append(kit.box(f"cell-{index + 1}-{column + 1}", left + column * cell_w, y + 2, cell_w - 6,
                                 row_h - 6, (fill, stroke),
                                 (SceneText(cell, kit.LABEL_SIZE, bold=True, color=stroke),), shape="rect",
                                 stroke_width=1.0, kind="chart-cell"))
        y += row_h
    width = left + cell_w * len(diagram.roles) + MARGIN
    meanings = {**(RACI if raci else {}), **diagram.key}
    keyed = [(f"{code} {meanings[code]}", kit.tint(tone[code])) for code in codes if code in meanings]
    return boxes, lines, labels, width, y + MARGIN, keyed


def _cause_label(cause: Union[str, Cause]) -> Cause:
    return cause if isinstance(cause, Cause) else Cause(label=cause)


def _fishbone(diagram: ChartDiagram):
    count = len(diagram.bones)
    per_side = (count + 1) // 2
    slot, head_w, bone_h = 300.0, 190.0, 150.0
    spine_y = MARGIN + 36 + bone_h
    spine_x0 = MARGIN
    spine_x1 = MARGIN + per_side * slot + 20
    boxes, lines, labels = [], [], []
    boxes.append(SceneBox(id="spine", kind="chart-mark", x=spine_x0, y=spine_y - 1.5, w=spine_x1 - spine_x0, h=3,
                          fill=TEXT_COLOUR, stroke=TEXT_COLOUR, shape="rect", text_color=TEXT_COLOUR))
    effect = diagram.effect
    texts = kit.block(effect.label, effect.text, head_w, 3, 3, size=kit.LABEL_SIZE + 2)
    effect_h = kit.block_height(texts, 70.0)
    boxes.append(kit.box("effect", spine_x1, spine_y - effect_h / 2, head_w, effect_h, kit.tint(0), texts,
                         stroke_width=2.0))
    for index, bone in enumerate(diagram.bones):
        above = index % 2 == 0
        slot_index = index // 2
        joint_x = spine_x0 + (slot_index + 1) * slot
        end_x = joint_x - 120
        end_y = spine_y - bone_h if above else spine_y + bone_h
        colours = kit.tint(index)
        lines.append(kit.line(end_x, end_y, joint_x, spine_y, arrow="none", stroke=colours[1]))
        head_y = end_y - 30 if above else end_y
        boxes.append(kit.box(f"bone-{index + 1}", end_x - 70, head_y, 140, 30, colours,
                             (SceneText(bone.label, kit.LABEL_SIZE + 1, bold=True),)))
        for row, raw in enumerate(bone.causes):
            cause = _cause_label(raw)
            fraction = (row + 1) / (len(bone.causes) + 1)
            py = end_y + (spine_y - end_y) * fraction
            px = end_x + (joint_x - end_x) * fraction
            lines.append(kit.line(px - 34, py, px, py, arrow="none", stroke=MUTED))
            labels.append(kit.label(f"bone-{index + 1}-cause-{row + 1}", px - 34 - 230, py - 9, 226,
                                    (SceneText(kit.wrap(cause.label, 226, kit.TEXT_SIZE + 1, 1)[0],
                                               kit.TEXT_SIZE + 1, color=TEXT_COLOUR),), align="right"))
    width = spine_x1 + head_w + MARGIN
    height = spine_y + bone_h + 30 + MARGIN
    if diagram.note:
        labels.append(kit.label("note", MARGIN, height - MARGIN + 4, width - 2 * MARGIN,
                                (SceneText(diagram.note, kit.TEXT_SIZE, color=MUTED),)))
        height += 20
    return boxes, lines, labels, width, height


LAYOUTS = {"bars": _bars, "durations": _durations, "responsibility": _responsibility, "fishbone": _fishbone}


def _shift(scene: Scene, dx: float) -> None:
    """Move everything right by ``dx`` (a label that starts left of the margin)."""
    from dataclasses import replace

    scene.boxes = [replace(b, x=b.x + dx) for b in scene.boxes]
    scene.labels = [replace(item, x=item.x + dx) for item in scene.labels]
    scene.lines = [replace(item, x1=item.x1 + dx, x2=item.x2 + dx,
                           points=tuple((px + dx, py) for px, py in item.points),
                           label_x=None if item.label_x is None else item.label_x + dx) for item in scene.lines]
    scene.width += dx


def build_chart_scene(diagram: ChartDiagram, caption: bool = True) -> Scene:
    out = LAYOUTS[diagram.type](diagram)
    boxes, lines, labels, width, height = out[:5]
    scene = Scene(width=width, height=height, boxes=boxes, lines=lines, labels=labels)
    left = min([b.x for b in boxes] + [item.x for item in labels] + [width])
    if left < 4:
        _shift(scene, 4 - left)
    scene.width = max(scene.width, max([b.x + b.w for b in scene.boxes] + [i.x + i.w for i in scene.labels]) + 4)
    if len(out) > 5 and out[5] and (diagram.legend or "auto") != "none":
        add_key(scene, out[5])
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def place_chart(diagram: ChartDiagram) -> ChartDiagram:
    """Charts are always laid out automatically."""
    return diagram


def check_chart(diagram: ChartDiagram):
    from diagramforge.svg import safe_link

    problems = []
    owners = {"bars": ("bars",), "value_label": ("bars",), "target_label": ("bars",), "tasks": ("durations",),
              "start": ("durations",), "end": ("durations",), "roles": ("responsibility",),
              "rows": ("responsibility",), "key": ("responsibility",), "effect": ("fishbone",),
              "bones": ("fishbone",), "unit": ("bars", "durations"), "scale": ("bars",),
              "markers": ("bars", "durations")}
    for field, types in owners.items():
        value = getattr(diagram, field)
        if value not in (None, [], {}) and diagram.type not in types:
            problems.append(problem("diagram_chart_rule", f"'{field}' belongs to a {' or '.join(types)} chart only"))
    links = []
    if diagram.type == "bars":
        if not 1 <= len(diagram.bars) <= MAX_BARS:
            problems.append(problem("diagram_chart_rule", f"a bars chart needs 1 to {MAX_BARS} bars"))
        targets = [bar.target is not None for bar in diagram.bars]
        if any(targets) and not all(targets):
            problems.append(problem("diagram_chart_rule",
                                    "give every bar a target (a gap chart) or none of them (a bar chart)"))
        if diagram.scale and any(max(bar.value, bar.target or 0) > diagram.scale for bar in diagram.bars):
            problems.append(problem("diagram_chart_rule", "a bar goes beyond the scale"))
        links += [bar.link for bar in diagram.bars]
    if diagram.type == "durations":
        if not 1 <= len(diagram.tasks) <= MAX_TASKS:
            problems.append(problem("diagram_chart_rule", f"a durations chart needs 1 to {MAX_TASKS} tasks"))
        ids = [task.id for task in diagram.tasks if task.id]
        if len(ids) != len(set(ids)):
            problems.append(problem("diagram_chart_rule", "task ids must be unique"))
        for task in diagram.tasks:
            if task.end is not None and task.end < task.start:
                problems.append(problem("diagram_chart_rule", f"task '{task.label}' ends before it starts"))
            if task.end is None and not task.milestone:
                problems.append(problem("diagram_chart_rule", f"task '{task.label}' needs an end or milestone: true"))
            for name in task.after:
                if name not in ids:
                    problems.append(problem("diagram_chart_rule", f"task '{task.label}' follows unknown task '{name}'"))
        if diagram.start is not None and diagram.end is not None and diagram.end <= diagram.start:
            problems.append(problem("diagram_chart_rule", "'end' must be after 'start'"))
        links += [task.link for task in diagram.tasks]
    if diagram.type == "responsibility":
        if not 1 <= len(diagram.roles) <= MAX_ROLES:
            problems.append(problem("diagram_chart_rule", f"a responsibility matrix needs 1 to {MAX_ROLES} roles"))
        if not 1 <= len(diagram.rows) <= MAX_ROWS:
            problems.append(problem("diagram_chart_rule", f"a responsibility matrix needs 1 to {MAX_ROWS} rows"))
        for row in diagram.rows:
            if len(row.cells) != len(diagram.roles):
                problems.append(problem("diagram_chart_rule",
                                        f"row '{row.label}' needs one cell per role ({len(diagram.roles)})"))
            if any(len(cell) > 16 for cell in row.cells):
                problems.append(problem("diagram_chart_rule", f"row '{row.label}' has a cell longer than 16 characters"))
        codes = {cell for row in diagram.rows for cell in row.cells if cell}
        if "A" in codes and all(code in RACI for code in codes):
            for row in diagram.rows:
                if row.cells.count("A") > 1:
                    problems.append(problem("diagram_chart_rule",
                                            f"row '{row.label}' has more than one Accountable", severity="warning"))
    if diagram.type == "fishbone":
        if diagram.effect is None:
            problems.append(problem("diagram_chart_rule", "a fishbone needs an 'effect'"))
        if not 2 <= len(diagram.bones) <= MAX_BONES:
            problems.append(problem("diagram_chart_rule", f"a fishbone needs 2 to {MAX_BONES} bones"))
        for bone in diagram.bones:
            if len(bone.causes) > MAX_CAUSES:
                problems.append(problem("diagram_chart_rule",
                                        f"bone '{bone.label}' shows at most {MAX_CAUSES} causes; it has {len(bone.causes)}"))
            links += [_cause_label(cause).link for cause in bone.causes]
    for link in links:
        if link and not safe_link(link):
            problems.append(problem("diagram_chart_rule", "a link must be a #fragment, a relative path or an http(s) address"))
    return problems


def chart_visible_text(diagram: ChartDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts += [marker.label for marker in diagram.markers]
    for bar in diagram.bars:
        texts += [value for value in (bar.label, bar.text) if value]
    texts += [task.label for task in diagram.tasks]
    texts += [task.lane for task in diagram.tasks if task.lane]
    texts += diagram.roles
    texts += [row.label for row in diagram.rows]
    if diagram.effect:
        texts += [value for value in (diagram.effect.label, diagram.effect.text) if value]
    for bone in diagram.bones:
        texts.append(bone.label)
        texts += [_cause_label(cause).label for cause in bone.causes]
    if diagram.note:
        texts.append(diagram.note)
    return texts


def chart_to_yaml(diagram: ChartDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data = diagram.model_dump(exclude_none=True, exclude_defaults=True)
    data = {"type": diagram.type, **{key: value for key, value in data.items() if key != "type"}}
    return dump_extended(data)
