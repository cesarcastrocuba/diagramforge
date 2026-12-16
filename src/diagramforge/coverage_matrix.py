"""Coverage matrices: what a set of controls or detections covers, column by column.

A ``coverage-matrix`` draws one column per group (an ATT&CK tactic, a CSF function, a control
family) with a header and, under it, one cell per item (a technique, an outcome, a control).
Each cell says how well it is covered: ``full``, ``partial``, ``none`` or ``not-applicable``.
The value is tinted with the shared security scale, written under the item (after its short
``ref``, a technique or control identifier, when it has one) and counted in the key.

MITRE ATT&CK Navigator layers and the ATT&CK matrix are the usual source of the columns and
items; the diagram carries only the names the author writes, never a copy of the framework.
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
    COVERAGE_TINTS,
    HEADER,
    MUTED,
    TEXT_COLOUR,
    add_key,
    problem,
)

COLUMN_W = 128.0
COLUMN_GAP = 8.0
HEADER_H = 40.0
CELL_H = 38.0
CELL_GAP = 4.0
HEADER_GAP = 6.0
LABEL_SIZE = 8.5
HEADER_SIZE = 9.5
SMALL_SIZE = 7.5

COVERAGE_NAMES = {
    "full": "Full",
    "partial": "Partial",
    "none": "None",
    "not-applicable": "Not applicable",
}

Coverage = Literal["full", "partial", "none", "not-applicable"]


class CoverageItem(BaseModel):
    """One cell: the item and how well it is covered."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1)
    coverage: Coverage
    ref: Optional[str] = Field(None, min_length=1, max_length=24)


class CoverageColumn(BaseModel):
    """One column: a group header and its items, top to bottom."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ELEMENT_ID_PATTERN)
    label: str = Field(..., min_length=1)
    items: List[CoverageItem] = Field(default_factory=list)

    @property
    def at(self) -> None:
        return None


class CoverageMatrixDiagram(BaseModel):
    """A complete coverage matrix."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["coverage-matrix"] = "coverage-matrix"
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    layout: Optional[Literal["auto"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    columns: List[CoverageColumn] = Field(..., min_length=1)


COVERAGE_MATRIX_MODELS = {"": CoverageMatrixDiagram, "columns": CoverageColumn, "items": CoverageItem}


def validate_coverage_matrix_data(data: Dict[str, object]) -> CoverageMatrixDiagram:
    try:
        return CoverageMatrixDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, COVERAGE_MATRIX_MODELS)) from error


def _cell_text(item: CoverageItem) -> Tuple[SceneText, ...]:
    width = COLUMN_W - 2 * TEXT_PAD
    lines = [SceneText(line, LABEL_SIZE) for line in wrap_text(item.label, width, LABEL_SIZE)[:2]]
    lines.append(SceneText(_status_line(item), SMALL_SIZE, color=MUTED))
    return tuple(lines)


def _status_line(item: CoverageItem) -> str:
    """The coverage in words, so the tint is never the only cue, after the item's reference."""
    name = COVERAGE_NAMES[item.coverage]
    return f"{item.ref} · {name}" if item.ref else name


def counts(diagram: CoverageMatrixDiagram) -> Dict[str, int]:
    """How many cells have each coverage value, in key order."""
    result = {name: 0 for name in COVERAGE_NAMES}
    for column in diagram.columns:
        for item in column.items:
            result[item.coverage] += 1
    return result


def build_coverage_matrix_scene(diagram: CoverageMatrixDiagram, caption: bool = True) -> Scene:
    boxes: List[SceneBox] = []
    x = MARGIN
    deepest = MARGIN + HEADER_H
    for column in diagram.columns:
        boxes.append(
            SceneBox(
                id=column.id,
                kind="coverage-column",
                x=x,
                y=MARGIN,
                w=COLUMN_W,
                h=HEADER_H,
                fill=HEADER[0],
                stroke=HEADER[1],
                text=tuple(
                    SceneText(line, HEADER_SIZE, bold=True)
                    for line in wrap_text(column.label, COLUMN_W - 2 * TEXT_PAD, HEADER_SIZE)[:2]
                ),
                shape="rect",
                stroke_width=1.5,
                text_color=TEXT_COLOUR,
            )
        )
        y = MARGIN + HEADER_H + HEADER_GAP
        for index, item in enumerate(column.items):
            fill, stroke = COVERAGE_TINTS[item.coverage]
            boxes.append(
                SceneBox(
                    id=f"{column.id}-{index + 1}",
                    kind=f"coverage-{item.coverage}",
                    x=x,
                    y=y,
                    w=COLUMN_W,
                    h=CELL_H,
                    fill=fill,
                    stroke=stroke,
                    text=_cell_text(item),
                    shape="rect",
                    text_color=TEXT_COLOUR,
                )
            )
            y += CELL_H + CELL_GAP
        deepest = max(deepest, y - CELL_GAP)
        x += COLUMN_W + COLUMN_GAP
    scene = Scene(width=x - COLUMN_GAP + MARGIN, height=deepest + MARGIN, boxes=boxes)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    from diagramforge.legend import legend_mode

    if legend_mode(diagram) != "none":
        tally = counts(diagram)
        add_key(
            scene,
            [
                (f"{COVERAGE_NAMES[name]} ({tally[name]})", COVERAGE_TINTS[name])
                for name in COVERAGE_NAMES
                if tally[name] or name != "not-applicable"
            ],
        )
    return scene


def place_coverage_matrix(diagram: CoverageMatrixDiagram) -> CoverageMatrixDiagram:
    """A coverage matrix is always automatic; there is nothing to freeze."""
    return diagram


def check_coverage_matrix(diagram: CoverageMatrixDiagram):
    problems = []
    seen: Dict[str, int] = {}
    for column in diagram.columns:
        seen[column.id] = seen.get(column.id, 0) + 1
    for identifier, count in seen.items():
        if count > 1:
            problems.append(problem("diagram_duplicate_id", f"column '{identifier}' is declared {count} times"))
    for column in diagram.columns:
        if not column.items:
            problems.append(
                problem(
                    "diagram_coverage_rule",
                    f"column '{column.id}' has no items; add them or leave the column out",
                    severity="warning",
                )
            )
        if len(column.items) > 15:
            problems.append(
                problem(
                    "diagram_coverage_rule",
                    f"column '{column.id}' has {len(column.items)} items; keep a column to fifteen or "
                    "fewer and split the matrix",
                    severity="warning",
                )
            )
        for index, item in enumerate(column.items):
            if len(wrap_text(item.label, COLUMN_W - 2 * TEXT_PAD, LABEL_SIZE)) > 2:
                problems.append(
                    problem(
                        "diagram_text_overflow",
                        f"item {index + 1} of column '{column.id}' needs more than two lines; shorten it",
                        severity="warning",
                    )
                )
    if len(diagram.columns) > 12:
        problems.append(
            problem(
                "diagram_coverage_rule",
                f"the matrix has {len(diagram.columns)} columns; keep it to twelve or fewer",
                severity="warning",
            )
        )
    return problems


def coverage_matrix_visible_text(diagram: CoverageMatrixDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for column in diagram.columns:
        texts.append(column.label)
        for item in column.items:
            texts.extend([item.label, _status_line(item)])
    return texts


def coverage_matrix_to_yaml(diagram: CoverageMatrixDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": "coverage-matrix"}
    if diagram.title:
        data["title"] = diagram.title
    if diagram.alt:
        data["alt"] = diagram.alt
    if diagram.legend:
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    columns: List[Dict[str, object]] = []
    for column in diagram.columns:
        items: List[Dict[str, object]] = []
        for item in column.items:
            entry: Dict[str, object] = {"label": item.label, "coverage": item.coverage}
            if item.ref:
                entry["ref"] = item.ref
            items.append(entry)
        columns.append({"id": column.id, "label": column.label, "items": items})
    data["columns"] = columns
    return dump_extended(data)
