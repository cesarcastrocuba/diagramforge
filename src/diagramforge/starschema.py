"""Star schemas (DG-DEC-012, data pack): measures in the centre, their context around them.

A ``star-schema`` draws one ``fact`` table in the centre, with its ``measures`` and its
``grain`` (what one row is), and its ``dimensions`` around it, each with an optional list of
``attributes``, joined to the fact. Up to eight dimensions are placed above and below the fact
in the order written; the layout is automatic.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene, SceneLine, SceneText
from diagramforge.security_style import MUTED, problem

FACT_W, DIM_W, GAP_X, GAP_Y = 232.0, 156.0, 28.0, 60.0


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    measures: List[str] = Field(..., min_length=1)
    grain: Optional[str] = Field(None, min_length=1, max_length=80)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Dimension(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=40)
    attributes: List[str] = Field(default_factory=list)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class StarSchemaDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["star-schema"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    fact: Fact
    dimensions: List[Dimension] = Field(..., min_length=2)


MODELS = {"": StarSchemaDiagram, "fact": Fact, "dimensions": Dimension}


def validate_starschema_data(data: Dict[str, object]) -> StarSchemaDiagram:
    return kit.validate_with(StarSchemaDiagram, MODELS, check_starschema, data)


def build_starschema_scene(diagram: StarSchemaDiagram, caption: bool = True) -> Scene:
    boxes, lines, labels = [], [], []
    dims = diagram.dimensions
    top_row = dims[: (len(dims) + 1) // 2]
    bottom_row = dims[(len(dims) + 1) // 2:]
    tint = kit.tint(0)

    def dim_texts(dim):
        texts = [SceneText("Dimension", kit.TEXT_SIZE - 0.5, color=MUTED),
                 SceneText(dim.label, kit.LABEL_SIZE + 1, bold=True, color=tint[1])]
        texts += [SceneText(line, kit.TEXT_SIZE, color=MUTED)
                  for line in kit.wrap(", ".join(dim.attributes), DIM_W - 14, kit.TEXT_SIZE, 3)] if dim.attributes else []
        return tuple(texts)

    row_w = max(len(top_row), len(bottom_row)) * (DIM_W + GAP_X) - GAP_X
    width = max(row_w, FACT_W) + 2 * MARGIN
    top_h = max(kit.block_height(dim_texts(d), 46.0) for d in top_row)
    fact_texts = [SceneText(f"Fact: {diagram.fact.label}", kit.LABEL_SIZE + 2, bold=True)]
    fact_texts += [SceneText(line, kit.TEXT_SIZE + 0.5, color=MUTED)
                   for line in kit.wrap(" · ".join(diagram.fact.measures), FACT_W - 16, kit.TEXT_SIZE + 0.5, 3)]
    if diagram.fact.grain:
        fact_texts += [SceneText(line, kit.TEXT_SIZE, color=MUTED)
                       for line in kit.wrap(diagram.fact.grain, FACT_W - 16, kit.TEXT_SIZE, 2)]
    fact_h = kit.block_height(fact_texts, 80.0)
    fact_x = (width - FACT_W) / 2
    fact_y = MARGIN + top_h + GAP_Y
    centre = (fact_x + FACT_W / 2, fact_y + fact_h / 2)
    lowest = fact_y + fact_h
    placed = []
    for row, members, y in ((0, top_row, MARGIN), (1, bottom_row, fact_y + fact_h + GAP_Y)):
        if not members:
            continue
        span = len(members) * (DIM_W + GAP_X) - GAP_X
        x0 = (width - span) / 2
        for index, dim in enumerate(members):
            texts = dim_texts(dim)
            h = kit.block_height(texts, 46.0)
            x = x0 + index * (DIM_W + GAP_X)
            by = y if row == 0 else y
            placed.append((dim, x, by, h, texts))
            lowest = max(lowest, by + h)
    for number, (dim, x, y, h, texts) in enumerate(placed):
        cx, cy = x + DIM_W / 2, y + h / 2
        lines.append(SceneLine(x1=cx, y1=cy, x2=centre[0], y2=centre[1], arrow="none", glued=False,
                               stroke=kit.LINE_COLOUR, stroke_width=1.5))
        boxes.append(kit.box(f"dimension-{number + 1}", x, y, DIM_W, h, ("#FFFFFF", tint[1]), texts, link=dim.link,
                             note=dim.note, kind="star-dimension"))
    boxes.append(kit.box("fact", fact_x, fact_y, FACT_W, fact_h, kit.ACCENT, tuple(fact_texts), stroke_width=2.0,
                         link=diagram.fact.link, note=diagram.fact.note, kind="star-fact"))
    scene = Scene(width=width, height=lowest + MARGIN, boxes=boxes, lines=lines, labels=labels)
    return kit.finish(scene, diagram, caption)


def place_starschema(diagram: StarSchemaDiagram) -> StarSchemaDiagram:
    return diagram


def check_starschema(diagram: StarSchemaDiagram):
    rule = "diagram_star_schema_rule"
    problems = []
    if len(diagram.dimensions) > 8:
        problems.append(problem(rule, "a star schema shows at most 8 dimensions; split it or use an er-diagram"))
    labels = [dim.label for dim in diagram.dimensions]
    if len(labels) != len(set(labels)):
        problems.append(problem(rule, "dimension labels must be unique"))
    if not diagram.fact.grain:
        problems.append(problem(rule, "say what one row of the fact is with 'grain'", "warning"))
    problems += kit.link_problems([diagram.fact, *diagram.dimensions], rule)
    return problems


def starschema_visible_text(diagram: StarSchemaDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts += [f"Fact: {diagram.fact.label}", *diagram.fact.measures]
    if diagram.fact.grain:
        texts.append(diagram.fact.grain)
    for dim in diagram.dimensions:
        texts += ["Dimension", dim.label, *dim.attributes]
    return texts


def starschema_to_yaml(diagram: StarSchemaDiagram) -> str:
    return kit.dump(diagram)
