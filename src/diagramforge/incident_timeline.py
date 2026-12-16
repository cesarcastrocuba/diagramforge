"""Incident timelines: what happened and what the responders did, in order.

An ``incident-timeline`` draws the events of one incident left to right on a time axis, as a
post-incident report or a NIST SP 800-61 Rev. 3 lessons-learned review lays them out. Each event
has the ``time`` the author writes (a clock time, a date or an offset such as ``T+40m``), a
label and a ``kind``: an ``event`` (something that happened), an ``action`` (something the
responders did) or a ``milestone`` (a declared state: incident opened, contained, closed).
Optional ``phases`` (for example Detect, Respond, Recover) are drawn as bands over the events
that belong to them.

Events are evenly spaced in the order written, not scaled to their times: the order is what a
reader checks, and an incident's quiet hours would otherwise take most of the page. The check
warns when times that it can read (``HH:MM``, ISO dates and date-times) go backwards.
"""

from __future__ import annotations

import re
from typing import Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from diagramforge.host import current_tokens
from diagramforge.layout import (
    CAPTION_HEIGHT,
    MARGIN,
    TEXT_PAD,
    Scene,
    SceneBox,
    SceneFrame,
    SceneLine,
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
    BAD,
    HEADER,
    LINE_COLOUR,
    MUTED,
    PHASE_TINTS,
    PLAIN,
    TEXT_COLOUR,
    add_key,
    problem,
)

SLOT_W = 116.0
BAND_H = 22.0
BAND_GAP = 10.0
TIME_H = 14.0
MARK = 14.0
STEM = 14.0
CARD_W = 106.0
CARD_H = 58.0
LABEL_SIZE = 8.5
TIME_SIZE = 8.0
BAND_SIZE = 9.0

KIND_STYLE: Dict[str, Tuple[str, Tuple[str, str]]] = {
    "event": ("circle", PLAIN),
    "action": ("rect", HEADER),
    "milestone": ("diamond", BAD),
}
KIND_NAMES = {"event": "Event", "action": "Response action", "milestone": "Milestone"}


class TimelinePhase(BaseModel):
    """One phase band, such as Detect, Respond or Recover."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ELEMENT_ID_PATTERN)
    label: str = Field(..., min_length=1)


class TimelineEvent(BaseModel):
    """One event on the axis."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ELEMENT_ID_PATTERN)
    time: str = Field(..., min_length=1, max_length=24)
    label: str = Field(..., min_length=1)
    kind: Literal["event", "action", "milestone"] = "event"
    phase: Optional[str] = Field(None, pattern=ELEMENT_ID_PATTERN)

    @property
    def at(self) -> None:
        return None


class IncidentTimelineDiagram(BaseModel):
    """A complete incident timeline."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["incident-timeline"] = "incident-timeline"
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    layout: Optional[Literal["auto"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    orientation: Literal["auto", "portrait", "landscape"] = "auto"
    min_text: Optional[float] = Field(None, gt=0, le=40)
    phases: List[TimelinePhase] = Field(default_factory=list)
    events: List[TimelineEvent] = Field(..., min_length=1)


INCIDENT_TIMELINE_MODELS = {"": IncidentTimelineDiagram, "phases": TimelinePhase, "events": TimelineEvent}


def validate_incident_timeline_data(data: Dict[str, object]) -> IncidentTimelineDiagram:
    try:
        diagram = IncidentTimelineDiagram.model_validate(data)
    except ValidationError as error:
        raise DiagramError(describe_validation_errors(error, INCIDENT_TIMELINE_MODELS)) from error
    known = {phase.id for phase in diagram.phases}
    unknown = [f"event '{e.id}' names phase '{e.phase}'" for e in diagram.events if e.phase and e.phase not in known]
    if unknown:
        raise DiagramError("; ".join(unknown) + ", which is not in phases")
    return diagram


def _runs(diagram: IncidentTimelineDiagram) -> List[Tuple[str, int, int]]:
    """Each unbroken run of events in one phase: (phase id, first index, last index)."""
    runs: List[Tuple[str, int, int]] = []
    for index, event in enumerate(diagram.events):
        if event.phase is None:
            continue
        if runs and runs[-1][0] == event.phase and runs[-1][2] == index - 1:
            runs[-1] = (event.phase, runs[-1][1], index)
        else:
            runs.append((event.phase, index, index))
    return runs


def build_incident_timeline_scene(diagram: IncidentTimelineDiagram, caption: bool = True) -> Scene:
    boxes: List[SceneBox] = []
    lines: List[SceneLine] = []
    frames: List[SceneFrame] = []
    labels_by_phase = {phase.id: phase.label for phase in diagram.phases}
    tint_by_phase = {phase.id: PHASE_TINTS[i % len(PHASE_TINTS)] for i, phase in enumerate(diagram.phases)}
    count = len(diagram.events)
    # The time sits on the page colour, so it reads as a label, not a box.
    canvas = current_tokens().color_value("canvas")
    top = MARGIN
    if diagram.phases:
        for phase_id, first, last in _runs(diagram):
            fill, stroke = tint_by_phase[phase_id]
            x = MARGIN + first * SLOT_W + 2
            width = (last - first + 1) * SLOT_W - 4
            boxes.append(
                SceneBox(
                    id=f"phase-{phase_id}-{first + 1}",
                    kind="timeline-phase",
                    x=x,
                    y=top,
                    w=width,
                    h=BAND_H,
                    fill=fill,
                    stroke=stroke,
                    text=tuple(
                        SceneText(line, BAND_SIZE, bold=True)
                        for line in wrap_text(labels_by_phase[phase_id], width - 2 * TEXT_PAD, BAND_SIZE)[:1]
                    ),
                    shape="rect",
                    text_color=TEXT_COLOUR,
                )
            )
        top += BAND_H + BAND_GAP
    time_y = top
    axis_y = time_y + TIME_H + MARK / 2 + 2
    card_y = axis_y + MARK / 2 + STEM
    lines.append(
        SceneLine(
            x1=MARGIN,
            y1=axis_y,
            x2=MARGIN + count * SLOT_W,
            y2=axis_y,
            arrow="filled",
            source="",
            target="",
            glued=False,
            stroke=LINE_COLOUR,
        )
    )
    for index, event in enumerate(diagram.events):
        centre = MARGIN + index * SLOT_W + SLOT_W / 2
        shape, (fill, stroke) = KIND_STYLE[event.kind]
        boxes.append(
            SceneBox(
                id=f"{event.id}-time",
                kind="timeline-time",
                x=centre - SLOT_W / 2 + 4,
                y=time_y,
                w=SLOT_W - 8,
                h=TIME_H,
                fill=canvas,
                stroke=canvas,
                text=(SceneText(event.time, TIME_SIZE, bold=True, color=MUTED),),
                shape="rect",
                stroke_width=0.0,
                text_color=MUTED,
            )
        )
        boxes.append(
            SceneBox(
                id=f"{event.id}-mark",
                kind=f"timeline-{event.kind}",
                x=centre - MARK / 2,
                y=axis_y - MARK / 2,
                w=MARK,
                h=MARK,
                fill=fill,
                stroke=stroke,
                shape=shape,
                stroke_width=1.5,
                text_color=TEXT_COLOUR,
            )
        )
        lines.append(
            SceneLine(
                x1=centre,
                y1=axis_y + MARK / 2,
                x2=centre,
                y2=card_y,
                arrow="none",
                source=f"{event.id}-mark",
                target=event.id,
                glued=False,
                stroke=LINE_COLOUR,
            )
        )
        boxes.append(
            SceneBox(
                id=event.id,
                kind="timeline-card",
                x=centre - CARD_W / 2,
                y=card_y,
                w=CARD_W,
                h=CARD_H,
                fill="#FFFFFF",
                stroke=stroke,
                text=tuple(
                    SceneText(line, LABEL_SIZE, bold=event.kind == "milestone")
                    for line in wrap_text(event.label, CARD_W - 2 * TEXT_PAD, LABEL_SIZE)[:4]
                ),
                shape="round",
                text_color=TEXT_COLOUR,
            )
        )
    width = MARGIN + count * SLOT_W + MARGIN
    scene = Scene(width=width, height=card_y + CARD_H + MARGIN, boxes=boxes, lines=lines, frames=frames)
    if caption:
        scene.caption = diagram_caption(diagram)
        scene.height += CAPTION_HEIGHT
    from diagramforge.legend import legend_mode

    if legend_mode(diagram) != "none":
        used = [kind for kind in KIND_NAMES if any(event.kind == kind for event in diagram.events)]
        add_key(scene, [(KIND_NAMES[kind], KIND_STYLE[kind][1]) for kind in used])
    return scene


def place_incident_timeline(diagram: IncidentTimelineDiagram) -> IncidentTimelineDiagram:
    """A timeline is always automatic; there is nothing to freeze."""
    return diagram


_CLOCK = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?(?:Z|[+-]\d{2}:?\d{2})?$")


def _sortable(time: str) -> Optional[Tuple[int, str]]:
    """A key to compare two times of the same form, or ``None`` when the form is unknown."""
    text = time.strip()
    clock = _CLOCK.match(text)
    if clock:
        return (0, f"{int(clock.group(1)):02d}:{clock.group(2)}:{clock.group(3) or '00'}")
    if _ISO.match(text):
        return (1, text.replace(" ", "T"))
    return None


def check_incident_timeline(diagram: IncidentTimelineDiagram):
    problems = []
    seen: Dict[str, int] = {}
    for item in [*diagram.phases, *diagram.events]:
        seen[item.id] = seen.get(item.id, 0) + 1
    for identifier, number in seen.items():
        if number > 1:
            problems.append(problem("diagram_duplicate_id", f"'{identifier}' is declared {number} times"))
    previous: Optional[Tuple[str, Tuple[int, str]]] = None
    for event in diagram.events:
        key = _sortable(event.time)
        if key is None:
            continue
        if previous is not None and previous[1][0] == key[0] and key[1] < previous[1][1]:
            problems.append(
                problem(
                    "diagram_timeline_order",
                    f"event '{event.id}' at {event.time} comes after '{previous[0]}' but is earlier; "
                    "write the events in time order (use a date when the incident crosses midnight)",
                    severity="warning",
                )
            )
        previous = (event.id, key)
    runs = _runs(diagram)
    phases_seen: Dict[str, int] = {}
    for phase_id, _, _ in runs:
        phases_seen[phase_id] = phases_seen.get(phase_id, 0) + 1
    for phase_id, number in phases_seen.items():
        if number > 1:
            problems.append(
                problem(
                    "diagram_timeline_phase",
                    f"phase '{phase_id}' is split into {number} bands; that is fine when the work went back "
                    "to it, otherwise keep its events together",
                    severity="info",
                )
            )
    if diagram.phases and any(event.phase is None for event in diagram.events):
        problems.append(
            problem(
                "diagram_timeline_phase",
                "some events have no phase; give every event one or drop the phases",
                severity="warning",
            )
        )
    if len(diagram.events) > 12:
        problems.append(
            problem(
                "diagram_timeline_rule",
                f"the timeline has {len(diagram.events)} events; keep one figure to twelve or fewer and "
                "split the incident by phase",
                severity="warning",
            )
        )
    for event in diagram.events:
        if len(wrap_text(event.label, CARD_W - 2 * TEXT_PAD, LABEL_SIZE)) > 4:
            problems.append(
                problem(
                    "diagram_text_overflow",
                    f"event '{event.id}' label needs more than four lines; shorten it",
                    severity="warning",
                )
            )
    return problems


def incident_timeline_visible_text(diagram: IncidentTimelineDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts.extend(phase.label for phase in diagram.phases)
    for event in diagram.events:
        texts.extend([event.time, event.label])
    return texts


def incident_timeline_to_yaml(diagram: IncidentTimelineDiagram) -> str:
    from diagramforge.extended5 import dump_extended

    data: Dict[str, object] = {"type": "incident-timeline"}
    if diagram.title:
        data["title"] = diagram.title
    if diagram.alt:
        data["alt"] = diagram.alt
    if diagram.legend:
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    if diagram.phases:
        data["phases"] = [{"id": phase.id, "label": phase.label} for phase in diagram.phases]
    events: List[Dict[str, object]] = []
    for event in diagram.events:
        entry: Dict[str, object] = {"id": event.id, "time": event.time, "label": event.label}
        if event.kind != "event":
            entry["kind"] = event.kind
        if event.phase:
            entry["phase"] = event.phase
        events.append(entry)
    data["events"] = events
    return dump_extended(data)
