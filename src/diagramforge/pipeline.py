"""Pipelines of stages (DG-DEC-012, generic pack): data zones, delivery pipelines, any stages.

A ``pipeline`` reads left to right: an optional ``source`` box, then one column per stage with
its heading, its text and up to six items (data sets, jobs, checks), joined by arrows. A stage's
``gate`` names the control a hand-off must pass (``tests pass``, ``schema checked``) and is
written on the arrow into the stage. ``side`` boxes sit under a stage, such as a sandbox or an
archive, with an optional arrow from the stage (``arrow: age``) and a dashed outline for
anything temporary (``dashed: true``).
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene, SceneText
from diagramforge.security_style import MUTED, problem

MAX_STAGES, MAX_ITEMS, MAX_SIDE = 6, 6, 6
STAGE_W, ITEM_H = 196.0, 26.0
SOURCE_W = 128.0


class Box(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=120)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Stage(Box):
    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    items: List[str] = Field(default_factory=list)
    gate: Optional[str] = Field(None, min_length=1, max_length=40)


class SideBox(Box):
    under: str
    arrow: Optional[str] = Field(None, max_length=30)
    dashed: bool = False


class PipelineDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["pipeline"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    source: Optional[Box] = None
    stages: List[Stage] = Field(..., min_length=2)
    side: List[SideBox] = Field(default_factory=list)


MODELS = {"": PipelineDiagram, "stages": Stage, "side": SideBox, "source": Box}


def validate_pipeline_data(data: Dict[str, object]) -> PipelineDiagram:
    return kit.validate_with(PipelineDiagram, MODELS, check_pipeline, data)


def build_pipeline_scene(diagram: PipelineDiagram, caption: bool = True) -> Scene:
    gap = 84.0 if any(stage.gate for stage in diagram.stages) else 46.0
    boxes, lines, labels, frames = [], [], [], []
    heads = [kit.block(stage.label, stage.text, STAGE_W - 16, 2, 2, size=kit.LABEL_SIZE + 2) for stage in diagram.stages]
    head_h = max(len(head) for head in heads) * kit.LINE_H + 16
    most = max([len(stage.items) for stage in diagram.stages] + [0])
    stage_h = head_h + most * (ITEM_H + 8) + (12 if most else 4)
    top = MARGIN
    x = MARGIN
    if diagram.source:
        texts = kit.block(diagram.source.label, diagram.source.text, SOURCE_W - 12, 2, 3)
        boxes.append(kit.box("source", x, top, SOURCE_W, stage_h, kit.PLAIN, texts, link=diagram.source.link,
                             note=diagram.source.note, kind="pipeline-source"))
        x += SOURCE_W + gap
    xs: Dict[str, float] = {}
    for index, stage in enumerate(diagram.stages):
        fill, stroke = kit.tint(index)
        xs[stage.id] = x
        boxes.append(kit.box(stage.id, x, top, STAGE_W, stage_h, (fill, stroke), (), link=stage.link, note=stage.note,
                             kind="pipeline-stage"))
        labels.append(kit.label(f"{stage.id}-head", x, top + 8, STAGE_W, kit.tinted(heads[index], stroke),
                                align="center"))
        for row, item in enumerate(stage.items):
            y = top + head_h + row * (ITEM_H + 8)
            texts = tuple(SceneText(line, kit.TEXT_SIZE) for line in kit.wrap(item, STAGE_W - 40, kit.TEXT_SIZE, 1))
            boxes.append(kit.box(f"{stage.id}-item-{row + 1}", x + 16, y, STAGE_W - 32, ITEM_H, ("#FFFFFF", stroke),
                                 texts, stroke_width=1.0, kind="pipeline-item"))
        x += STAGE_W + gap
    # Arrows between the columns, the gate written above the arrow into a stage.
    arrow_y = top + stage_h / 2
    starts = ([MARGIN + SOURCE_W] if diagram.source else []) + [xs[s.id] + STAGE_W for s in diagram.stages[:-1]]
    targets = diagram.stages if diagram.source else diagram.stages[1:]
    for start, stage in zip(starts, targets):
        lines.append(kit.line(start, arrow_y, xs[stage.id], arrow_y))
        if stage.gate:
            words = tuple(SceneText(line, kit.TEXT_SIZE - 0.5, bold=True, color=MUTED)
                          for line in kit.wrap(stage.gate, gap - 8, kit.TEXT_SIZE - 0.5, 3))
            labels.append(kit.label(f"{stage.id}-gate", start + 4, arrow_y - 6 - len(words) * kit.LINE_H, gap - 8,
                                    words, align="center"))
    width = x - gap + MARGIN
    height = top + stage_h + MARGIN
    # Side boxes under their stage, one row.
    if diagram.side:
        row_y = top + stage_h + 40
        taken: Dict[str, int] = {}
        for index, side in enumerate(diagram.side):
            slot = taken.get(side.under, 0)
            taken[side.under] = slot + 1
            texts = kit.block(side.label, side.text, STAGE_W - 16, 2, 2)
            h = kit.block_height(texts, 40.0)
            y = row_y + slot * (h + 14)
            sx = xs[side.under]
            if side.dashed:
                kit.dashed(f"side-{index + 1}", sx, y, STAGE_W, h, ("#FFFFFF", kit.CAUTION[1]), texts, frames, labels)
            else:
                boxes.append(kit.box(f"side-{index + 1}", sx, y, STAGE_W, h, kit.PLAIN, texts, link=side.link,
                                     note=side.note, kind="pipeline-side"))
            if side.arrow is not None:
                lines.append(kit.line(sx + STAGE_W / 2, top + stage_h, sx + STAGE_W / 2, y, dashed=True))
                if side.arrow:
                    labels.append(kit.label(f"side-{index + 1}-arrow", sx + STAGE_W / 2 + 6, top + stage_h + 10, 90,
                                            (SceneText(side.arrow, kit.TEXT_SIZE, color=MUTED),)))
            height = max(height, y + h + MARGIN)
    scene = Scene(width=width, height=height, frames=frames, boxes=boxes, lines=lines, labels=labels)
    return kit.finish(scene, diagram, caption)


def place_pipeline(diagram: PipelineDiagram) -> PipelineDiagram:
    return diagram


def check_pipeline(diagram: PipelineDiagram):
    rule = "diagram_pipeline_rule"
    problems = kit.unique_ids([stage.id for stage in diagram.stages], rule)
    if len(diagram.stages) > MAX_STAGES:
        problems.append(problem(rule, f"a pipeline shows at most {MAX_STAGES} stages; group some"))
    for stage in diagram.stages:
        if len(stage.items) > MAX_ITEMS:
            problems.append(problem(rule, f"stage '{stage.id}' shows at most {MAX_ITEMS} items"))
    known = {stage.id for stage in diagram.stages}
    for side in diagram.side:
        if side.under not in known:
            problems.append(problem(rule, f"side box '{side.label}' is under unknown stage '{side.under}'"))
    if len(diagram.side) > MAX_SIDE:
        problems.append(problem(rule, f"a pipeline shows at most {MAX_SIDE} side boxes"))
    problems += kit.link_problems([*diagram.stages, *diagram.side, *([diagram.source] if diagram.source else [])], rule)
    return problems


def pipeline_visible_text(diagram: PipelineDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for box in [*([diagram.source] if diagram.source else []), *diagram.stages, *diagram.side]:
        texts += [value for value in (box.label, box.text) if value]
    for stage in diagram.stages:
        texts += stage.items + ([stage.gate] if stage.gate else [])
    texts += [side.arrow for side in diagram.side if side.arrow]
    return texts


def pipeline_to_yaml(diagram: PipelineDiagram) -> str:
    return kit.dump(diagram)
