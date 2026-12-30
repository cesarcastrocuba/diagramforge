"""IAM access maps (DG-DEC-012, security pack): how an identity reaches a resource.

An ``iam-access`` diagram is a chain of ``steps`` read left to right, such as a workload, the
platform identity that signs its token, the trust policy that exchanges it and the resource
it reaches. Each step names its ``kind``: ``identity`` (a person or a workload), ``issuer``,
``policy`` (drawn emphasised, its ``who`` and ``may`` lines spelled out), ``resource`` or
``step``. ``via`` labels the arrow into a step (``attested``, ``short-lived credential``);
``denied`` on a step adds a red branch below it with what is refused. A ``note`` closes the
drawing in a dashed band, such as the principle the chain applies.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene, SceneFrame, SceneText
from diagramforge.security_style import MUTED, problem

STEP_W, GAP = 168.0, 70.0


class AccessStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=100)
    kind: Literal["identity", "issuer", "policy", "resource", "step"] = "step"
    who: Optional[str] = Field(None, min_length=1, max_length=60)
    may: Optional[str] = Field(None, min_length=1, max_length=60)
    via: Optional[str] = Field(None, min_length=1, max_length=40)
    denied: Optional[str] = Field(None, min_length=1, max_length=80)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class IamAccessDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["iam-access"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    steps: List[AccessStep] = Field(..., min_length=2)
    note: Optional[str] = Field(None, min_length=1, max_length=200)


MODELS = {"": IamAccessDiagram, "steps": AccessStep}
COLOURS = {"identity": kit.GOOD, "issuer": kit.PLAIN, "policy": kit.ACCENT, "resource": kit.PLAIN, "step": kit.PLAIN}


def validate_iamaccess_data(data: Dict[str, object]) -> IamAccessDiagram:
    return kit.validate_with(IamAccessDiagram, MODELS, check_iamaccess, data)


def _texts(step: AccessStep):
    texts = list(kit.block(step.label, step.text, STEP_W - 14, 2, 2))
    for key in ("who", "may"):
        value = getattr(step, key)
        if value:
            texts += [SceneText(line, kit.TEXT_SIZE, color=MUTED) for line in
                      kit.wrap(f"{key}: {value}", STEP_W - 14, kit.TEXT_SIZE, 2)]
    return tuple(texts)


def build_iamaccess_scene(diagram: IamAccessDiagram, caption: bool = True) -> Scene:
    boxes, lines, labels, frames = [], [], [], []
    texts = [_texts(step) for step in diagram.steps]
    heights = [kit.block_height(t, 50.0) for t in texts]
    tallest = max(heights)
    mid = MARGIN + tallest / 2
    x = MARGIN
    lowest = MARGIN + tallest
    for index, step in enumerate(diagram.steps):
        h = heights[index]
        y = mid - h / 2
        colours = COLOURS[step.kind]
        boxes.append(kit.box(step.id, x, y, STEP_W, h, colours, texts[index], stroke_width=2.0 if step.kind == "policy"
                             else 1.5, link=step.link, note=step.note, kind=f"iam-{step.kind}"))
        if index:
            lines.append(kit.line(x - GAP, mid, x, mid))
            if step.via:
                words = tuple(SceneText(line, kit.TEXT_SIZE, color=MUTED)
                              for line in kit.wrap(step.via, GAP + 10, kit.TEXT_SIZE, 3))
                labels.append(kit.label(f"{step.id}-via", x - GAP - 5, mid - 4 - len(words) * kit.LINE_H, GAP + 10,
                                        words, align="center"))
        if step.denied:
            words = kit.block("Denied", step.denied, STEP_W - 14, 1, 3, label_colour=kit.CRITICAL[1])
            dh = kit.block_height(words, 40.0)
            dy = y + h + 34
            kit.dashed(f"{step.id}-denied", x, dy, STEP_W, dh, kit.CRITICAL, words, frames, labels)
            lines.append(kit.line(x + STEP_W / 2, y + h, x + STEP_W / 2, dy, stroke=kit.CRITICAL[1], dashed=True))
            lowest = max(lowest, dy + dh)
        x += STEP_W + GAP
    width = x - GAP + MARGIN
    height = lowest + MARGIN
    if diagram.note:
        ny = lowest + 22
        frames.append(SceneFrame(id="note", label="", x=MARGIN, y=ny, w=width - 2 * MARGIN, h=32, style="dashed",
                                 label_position="none", fill="#FFFFFF", stroke="#9AA5B1"))
        labels.append(kit.label("note-text", MARGIN, ny + 9, width - 2 * MARGIN,
                                (SceneText(diagram.note, kit.LABEL_SIZE, color=MUTED),), align="center"))
        height = ny + 32 + MARGIN
    scene = Scene(width=width, height=height, frames=frames, boxes=boxes, lines=lines, labels=labels)
    return kit.finish(scene, diagram, caption)


def place_iamaccess(diagram: IamAccessDiagram) -> IamAccessDiagram:
    return diagram


def check_iamaccess(diagram: IamAccessDiagram):
    rule = "diagram_iam_access_rule"
    problems = kit.unique_ids([step.id for step in diagram.steps], rule)
    if len(diagram.steps) > 6:
        problems.append(problem(rule, "an IAM access map shows at most 6 steps; split it"))
    if diagram.steps[0].via:
        problems.append(problem(rule, "the first step has no arrow into it, so no 'via'"))
    for step in diagram.steps:
        if (step.who or step.may) and step.kind != "policy":
            problems.append(problem(rule, f"step '{step.id}': 'who' and 'may' belong to a policy step"))
    if not any(step.kind == "policy" for step in diagram.steps):
        problems.append(problem(rule, "an access map usually shows the policy that decides; none is marked", "warning"))
    problems += kit.link_problems(diagram.steps, rule)
    return problems


def iamaccess_visible_text(diagram: IamAccessDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for step in diagram.steps:
        texts += [value for value in (step.label, step.text, step.via, step.denied) if value]
        texts += [f"{key}: {getattr(step, key)}" for key in ("who", "may") if getattr(step, key)]
        if step.denied:
            texts.append("Denied")
    if diagram.note:
        texts.append(diagram.note)
    return texts


def iamaccess_to_yaml(diagram: IamAccessDiagram) -> str:
    return kit.dump(diagram)
