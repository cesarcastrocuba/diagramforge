"""UML use case diagrams (DG-DEC-012): who uses a system for what.

The notation follows UML 2.5.1, clause 18 (OMG, *Unified Modeling Language* 2.5.1, 2017): the
subject is a rectangle named after the system, each use case an ellipse inside it, each actor a
stick figure outside it, joined to the use cases it takes part in by a plain line (an
association). Between use cases, ``include`` and ``extend`` are dashed arrows labelled
«include» (from the base to the included case) and «extend» (from the extension to the base,
with its condition under the keyword); ``generalization`` is a solid line with a hollow
triangle at the parent, between use cases or, through an actor's ``parent``, between actors.

The layout is automatic: use cases in one column (two from seven on) in the order written,
actors spread down the left (``side: left``, the default) or the right of the subject, and
dashed relations inside one column routed beside it so that they never cross a use case.
"""

from __future__ import annotations

import math
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge import kit
from diagramforge.layout import CAPTION_HEIGHT, MARGIN, Scene, SceneBox, SceneDecoration, SceneFrame, SceneText
from diagramforge.model import DiagramError, describe_validation_errors, diagram_caption
from diagramforge.security_style import MUTED, TEXT_COLOUR, problem
from diagramforge.structure import end_marker

MAX_ACTORS, MAX_CASES = 8, 14
CASE_W, CASE_MIN_H = 176.0, 46.0
CASE_GAP, COLUMN_GAP = 22.0, 70.0
ACTOR_W, ACTOR_H = 64.0, 60.0
ACTOR_GAP = 58.0
INK = "#2D3748"


class Actor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=60)
    side: Literal["left", "right"] = "left"
    parent: Optional[str] = None
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class UseCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9_-]*$")
    label: str = Field(..., min_length=1, max_length=80)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Association(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actor: str
    case: str


class CaseRelation(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: str = Field(..., alias="from")
    to: str
    kind: Literal["include", "extend", "generalization"]
    condition: Optional[str] = Field(None, min_length=1, max_length=60)


class UseCaseDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["use-case"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    system: str = Field(..., min_length=1, max_length=80)
    actors: List[Actor] = Field(..., min_length=1)
    cases: List[UseCase] = Field(..., min_length=1)
    links: List[Association] = Field(default_factory=list)
    relations: List[CaseRelation] = Field(default_factory=list)


MODELS = {"": UseCaseDiagram, "actors": Actor, "cases": UseCase, "links": Association, "relations": CaseRelation}


def validate_usecase_data(data: Dict[str, object]) -> UseCaseDiagram:
    try:
        diagram = UseCaseDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, MODELS)) from error
    errors = [p.message for p in check_usecase(diagram) if p.severity == "error"]
    if errors:
        raise DiagramError("; ".join(errors))
    return diagram


def ellipse_point(cx: float, cy: float, rx: float, ry: float, tx: float, ty: float) -> Tuple[float, float]:
    """Where the line from an ellipse's centre towards ``(tx, ty)`` meets its border."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    scale = 1.0 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
    return cx + dx * scale, cy + dy * scale


def _stick_figure(x: float, y: float) -> Tuple[SceneDecoration, ...]:
    """A UML actor: head, body, arms and legs, centred in an ``ACTOR_W`` by ``ACTOR_H`` cell."""
    cx = x + ACTOR_W / 2

    def seg(x1, y1, x2, y2):
        return SceneDecoration(kind="line", x=x1, y=y1, w=x2 - x1, h=y2 - y1, stroke=INK, stroke_width=1.5)

    return (
        SceneDecoration(kind="ellipse", x=cx - 9, y=y + 2, w=18, h=18, fill="#FFFFFF", stroke=INK, stroke_width=1.5),
        seg(cx, y + 20, cx, y + 42),
        seg(cx - 15, y + 28, cx + 15, y + 28),
        seg(cx, y + 42, cx - 12, y + 58),
        seg(cx, y + 42, cx + 12, y + 58),
    )


def build_usecase_scene(diagram: UseCaseDiagram, caption: bool = True) -> Scene:
    cases = diagram.cases
    columns = 2 if len(cases) > 6 else 1
    per_column = math.ceil(len(cases) / columns)
    column_of = {case.id: index // per_column for index, case in enumerate(cases)}
    texts = {case.id: kit.block(case.label, None, CASE_W * 0.74, 3, 0) for case in cases}
    heights = {case.id: max(CASE_MIN_H, len(texts[case.id]) * kit.LINE_H + 20) for case in cases}

    # Relations inside one column are routed in lanes beside it: right of the last column,
    # between the columns for the first. Each lane is as wide as its words, so a label sits
    # between its own lane and the next one.
    words_of: Dict[int, List[SceneText]] = {}
    for index, relation in enumerate(diagram.relations):
        words = []
        keyword = {"include": "«include»", "extend": "«extend»"}.get(relation.kind)
        if keyword:
            words.append(SceneText(keyword, kit.TEXT_SIZE, color=MUTED))
        if relation.condition:
            words.append(SceneText(f"[{relation.condition}]", kit.TEXT_SIZE, color=MUTED))
        words_of[index] = words
    lane_x_of: Dict[int, float] = {}
    lane_room: Dict[int, float] = {}
    for index, relation in enumerate(diagram.relations):
        if column_of[relation.from_] != column_of[relation.to]:
            continue
        column = column_of[relation.from_]
        words = words_of[index]
        room = max([kit.text_width_of(w.text, kit.TEXT_SIZE, bold=False) for w in words] + [0.0]) + 12
        lane_x_of[index] = lane_room.get(column, 0.0) + 18
        lane_room[column] = lane_x_of[index] + room

    left_actors = [actor for actor in diagram.actors if actor.side == "left"]
    right_actors = [actor for actor in diagram.actors if actor.side == "right"]
    label_room = max([kit.text_width_of(actor.label) for actor in diagram.actors] + [ACTOR_W])
    left_w = (max(ACTOR_W, label_room) + ACTOR_GAP) if left_actors else 0.0
    inner_pad, title_h = 26.0, 34.0
    box_x = MARGIN + left_w
    column_x = []
    cursor = box_x + inner_pad
    for column in range(columns):
        column_x.append(cursor)
        cursor += CASE_W + lane_room.get(column, 0.0)
        if column < columns - 1:
            cursor += COLUMN_GAP
    box_w = cursor - box_x + inner_pad
    places: Dict[str, Tuple[float, float, float, float]] = {}
    column_bottom = []
    for column in range(columns):
        y = MARGIN + title_h + 10
        for case in cases:
            if column_of[case.id] != column:
                continue
            places[case.id] = (column_x[column], y, CASE_W, heights[case.id])
            y += heights[case.id] + CASE_GAP
        column_bottom.append(y - CASE_GAP)
    box_h = max(column_bottom) - MARGIN + inner_pad
    box_y = MARGIN

    boxes: List[SceneBox] = []
    lines, labels = [], []
    extra: Dict[str, List[SceneDecoration]] = {case.id: [] for case in cases}
    fill, stroke = kit.tint(0)
    for case in cases:
        x, y, w, h = places[case.id]
        boxes.append(kit.box(case.id, x, y, w, h, (fill, stroke), texts[case.id], shape="ellipse",
                             link=case.link, note=case.note, kind="usecase-case"))
    frames = [SceneFrame(id="system", label=diagram.system, x=box_x, y=box_y, w=box_w, h=box_h, style="solid",
                         label_position="none", fill="#FBFCFD", stroke="#9AA5B1")]
    labels.append(kit.label("system-label", box_x, box_y + 9, box_w,
                            (SceneText(diagram.system, kit.LABEL_SIZE + 1, bold=True, color=MUTED),), align="center"))

    # Actors: beside the use cases they take part in, pushed apart so that none overlap.
    actor_place: Dict[str, Tuple[float, float]] = {}
    right_x = box_x + box_w + ACTOR_GAP
    slot = ACTOR_H + 44
    for side, members in (("left", left_actors), ("right", right_actors)):
        wanted = []
        for actor in members:
            centres = [places[link.case][1] + places[link.case][3] / 2 for link in diagram.links if link.actor == actor.id]
            wanted.append((sum(centres) / len(centres) - ACTOR_H / 2) if centres else box_y + box_h / 2)
        ys: List[float] = []
        for y in wanted:
            y = max(y, box_y, ys[-1] + slot if ys else box_y)
            ys.append(y)
        for index, actor in enumerate(members):
            x = MARGIN + (left_w - ACTOR_GAP - ACTOR_W) / 2 if side == "left" else right_x + (label_room - ACTOR_W) / 2
            y = ys[index]
            actor_place[actor.id] = (x, y)
            boxes.append(SceneBox(id=actor.id, kind="usecase-actor", x=x, y=y, w=ACTOR_W, h=ACTOR_H, fill="none",
                                  stroke="none", shape="rect", text_color=TEXT_COLOUR, note=actor.note,
                                  decorations=_stick_figure(x, y)))
            labels.append(kit.label(f"{actor.id}-label", x + ACTOR_W / 2 - label_room / 2, y + ACTOR_H + 2, label_room,
                                    (SceneText(actor.label, kit.LABEL_SIZE, bold=True),), align="center"))

    # Associations: from the actor's shoulders to the ellipse.
    for link in diagram.links:
        ax, ay = actor_place[link.actor]
        x, y, w, h = places[link.case]
        cx, cy = x + w / 2, y + h / 2
        side = next(actor.side for actor in diagram.actors if actor.id == link.actor)
        sx = ax + ACTOR_W / 2 + (17 if side == "left" else -17)
        sy = ay + 28
        ex, ey = ellipse_point(cx, cy, w / 2, h / 2, sx, sy)
        lines.append(kit.line(sx, sy, ex, ey, arrow="none", stroke=INK))

    # Actor generalization: a solid line with a hollow triangle at the parent.
    for actor in diagram.actors:
        if not actor.parent:
            continue
        cx, cy = actor_place[actor.id]
        px, py = actor_place[actor.parent]
        start = (cx + ACTOR_W / 2, cy if py < cy else cy + ACTOR_H)
        end = (px + ACTOR_W / 2, py + ACTOR_H + 22 if py < cy else py)
        unit = _unit(end, start)
        parts, inset = end_marker("triangle", end, unit)
        extra.setdefault(actor.parent, []).extend(parts)
        lines.append(kit.line(start[0], start[1], end[0] + unit[0] * inset, end[1] + unit[1] * inset,
                              arrow="none", stroke=INK))

    for index, relation in enumerate(diagram.relations):
        source, target = places[relation.from_], places[relation.to]
        dashed = relation.kind != "generalization"
        arrow = "open" if dashed else "none"
        words = words_of[index]
        if index in lane_x_of:
            column = column_of[relation.from_]
            lane_x = column_x[column] + CASE_W + lane_x_of[index]
            s_cx, s_cy = source[0] + source[2] / 2, source[1] + source[3] / 2
            t_cx, t_cy = target[0] + target[2] / 2, target[1] + target[3] / 2
            # Leave and enter at the upper right, so actors' lines keep the right end of the ellipse.
            reach = math.sqrt(1 - 0.3 ** 2)
            sx, sy = s_cx + source[2] / 2 * reach, s_cy - source[3] * 0.15
            ex, ey = t_cx + target[2] / 2 * reach + 2, t_cy - target[3] * 0.15
            end_unit = (1.0, 0.0)
            points = ((lane_x, sy), (lane_x, ey))
            mid_y = (sy + ey) / 2
            label_x = lane_x + 4
        else:
            s_cx, s_cy = source[0] + source[2] / 2, source[1] + source[3] / 2
            t_cx, t_cy = target[0] + target[2] / 2, target[1] + target[3] / 2
            sx, sy = ellipse_point(s_cx, s_cy, source[2] / 2, source[3] / 2, t_cx, t_cy)
            ex, ey = ellipse_point(t_cx, t_cy, target[2] / 2, target[3] / 2, s_cx, s_cy)
            end_unit = _unit((ex, ey), (sx, sy))
            points = ()
            mid_y = (sy + ey) / 2 - 8
            label_x = (sx + ex) / 2 + 4
        if not dashed:
            parts, inset = end_marker("triangle", (ex, ey), end_unit)
            extra[relation.to].extend(parts)
            ex, ey = ex + end_unit[0] * inset, ey + end_unit[1] * inset
        lines.append(kit.line(sx, sy, ex, ey, arrow=arrow, dashed=dashed, stroke=INK, points=points))
        if words:
            width = max(kit.text_width_of(word.text, kit.TEXT_SIZE, bold=False) for word in words) + 6
            labels.append(kit.label(f"relation-{index + 1}", label_x, mid_y - len(words) * kit.LINE_H / 2, width,
                                    words, fill="#FFFFFF"))
    boxes = [
        SceneBox(**{**box.__dict__, "decorations": box.decorations + tuple(extra.get(box.id, ()))})
        if extra.get(box.id) else box
        for box in boxes
    ]
    right_edge = max([box_x + box_w] + [label.x + label.w for label in labels]
                     + [actor_place[a.id][0] + ACTOR_W for a in right_actors])
    width = right_edge + MARGIN
    bottom = max([box_y + box_h] + [label.y + label.h for label in labels])
    height = bottom + MARGIN
    scene = Scene(width=width, height=height, frames=frames, boxes=boxes, lines=lines, labels=labels)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    return scene


def _unit(point, towards):
    """The unit vector from ``point`` towards ``towards``."""
    dx, dy = towards[0] - point[0], towards[1] - point[1]
    length = math.hypot(dx, dy) or 1.0
    return dx / length, dy / length


def place_usecase(diagram: UseCaseDiagram) -> UseCaseDiagram:
    """Use case diagrams are always laid out automatically."""
    return diagram


def check_usecase(diagram: UseCaseDiagram):
    from diagramforge.svg import safe_link

    rule = "diagram_usecase_rule"
    problems = []
    actor_ids = [actor.id for actor in diagram.actors]
    case_ids = [case.id for case in diagram.cases]
    ids = actor_ids + case_ids
    if len(ids) != len(set(ids)):
        problems.append(problem(rule, "actor and use case ids must be unique"))
    if len(actor_ids) > MAX_ACTORS:
        problems.append(problem(rule, f"a use case diagram shows at most {MAX_ACTORS} actors; split it"))
    if len(case_ids) > MAX_CASES:
        problems.append(problem(rule, f"a use case diagram shows at most {MAX_CASES} use cases; split it"))
    actors, cases = set(actor_ids), set(case_ids)
    for link in diagram.links:
        if link.actor not in actors:
            problems.append(problem(rule, f"link names unknown actor '{link.actor}'"))
        if link.case not in cases:
            problems.append(problem(rule, f"link names unknown use case '{link.case}'"))
    pairs = [(link.actor, link.case) for link in diagram.links]
    if len(pairs) != len(set(pairs)):
        problems.append(problem(rule, "a link between the same actor and use case is repeated", "warning"))
    for relation in diagram.relations:
        for end in (relation.from_, relation.to):
            if end not in cases:
                problems.append(problem(rule, f"relation names unknown use case '{end}'"))
        if relation.from_ == relation.to:
            problems.append(problem(rule, f"use case '{relation.from_}' cannot relate to itself"))
        if relation.condition and relation.kind != "extend":
            problems.append(problem(rule, "'condition' belongs to an extend relation"))
    parents = {actor.id: actor.parent for actor in diagram.actors}
    for actor in diagram.actors:
        if actor.parent is not None and actor.parent not in actors:
            problems.append(problem(rule, f"actor '{actor.id}' has unknown parent '{actor.parent}'"))
            continue
        seen, cursor = set(), actor.id
        while cursor is not None and cursor in parents:
            if cursor in seen:
                problems.append(problem(rule, f"actor '{actor.id}' is its own ancestor"))
                break
            seen.add(cursor)
            cursor = parents[cursor]
    general = {(r.from_, r.to) for r in diagram.relations if r.kind == "generalization"}
    for child, parent in general:
        if (parent, child) in general:
            problems.append(problem(rule, f"generalization cycle between '{child}' and '{parent}'"))
    linked = {link.case for link in diagram.links} | {r.from_ for r in diagram.relations} | {r.to for r in diagram.relations}
    for case in diagram.cases:
        if case.id not in linked and not problems:
            problems.append(problem(rule, f"use case '{case.id}' has no actor and no relation", "warning"))
        if case.link and not safe_link(case.link):
            problems.append(problem(rule, f"use case '{case.id}' link must be a #fragment, a relative path or an http(s) address"))
    return problems


def usecase_visible_text(diagram: UseCaseDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts.append(diagram.system)
    texts += [actor.label for actor in diagram.actors]
    texts += [case.label for case in diagram.cases]
    for relation in diagram.relations:
        if relation.kind != "generalization":
            texts.append(f"«{relation.kind}»")
        if relation.condition:
            texts.append(relation.condition)
    return texts


def usecase_to_yaml(diagram: UseCaseDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data = diagram.model_dump(exclude_none=True, exclude_defaults=True, by_alias=True)
    data = {"type": diagram.type, **{key: value for key, value in data.items() if key != "type"}}
    return dump_extended(data)
