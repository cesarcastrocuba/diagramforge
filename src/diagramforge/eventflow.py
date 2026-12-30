"""Event flows (DG-DEC-012, architecture pack): who publishes, who consumes, what happens on failure.

Each mark has its own meaning, so a reader tells the patterns apart at a glance:

- a ``topic`` (publish-subscribe) is a pill with the number of its subscribers in a badge on
  its fan-out;
- a ``queue`` (point-to-point) is a square box with three bars;
- a consumer ``group`` (competing consumers) is a dashed frame around its consumers;
- a ``retry`` is a dotted orange path from the consumers back to their channel, with its rule;
- a ``dead_letter`` channel is a red dashed box, reached by a red dashed ``failed`` arrow.

Producers sit on the left, channels in the middle, consumers on the right and dead-letter
channels beyond them. The layout is automatic, in the order written.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene, SceneDecoration, SceneFrame, SceneText
from diagramforge.security_style import MUTED, problem

ID = r"^[a-z0-9][a-z0-9_-]*$"
PRODUCER_W, CHANNEL_W, CONSUMER_W, DLQ_W = 150.0, 190.0, 186.0, 160.0
GAP_X, GAP_Y = 64.0, 20.0
RETRY = "#B54708"


class Party(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=ID)
    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=100)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class DeadLetter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=100)
    when: str = Field("failed", min_length=1, max_length=30)


class Channel(Party):
    kind: Literal["topic", "queue"]
    publishers: List[str] = Field(..., min_length=1)
    publish_label: Optional[str] = Field(None, min_length=1, max_length=30)
    retry: Optional[str] = Field(None, min_length=1, max_length=80)
    dead_letter: Optional[DeadLetter] = None


class Consumer(Party):
    channel: str
    group: Optional[str] = Field(None, min_length=1, max_length=60)


class EventFlowDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["event-flow"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    producers: List[Party] = Field(..., min_length=1)
    channels: List[Channel] = Field(..., min_length=1)
    consumers: List[Consumer] = Field(..., min_length=1)


MODELS = {"": EventFlowDiagram, "producers": Party, "channels": Channel, "consumers": Consumer,
          "dead_letter": DeadLetter}


def validate_eventflow_data(data: Dict[str, object]) -> EventFlowDiagram:
    return kit.validate_with(EventFlowDiagram, MODELS, check_eventflow, data)


def _bars(x: float, y: float, w: float, h: float, colour: str):
    """Three small bars in a queue's lower right corner."""
    return tuple(SceneDecoration(kind="rect", x=x + w - 34 + i * 9, y=y + h - 16, w=6, h=10, fill=colour)
                 for i in range(3))


def build_eventflow_scene(diagram: EventFlowDiagram, caption: bool = True) -> Scene:
    boxes, lines, labels, frames = [], [], [], []
    accent, good = kit.ACCENT, kit.GOOD
    # Rows: each channel takes the height of its consumers (and its group frame).
    blocks = []
    for channel in diagram.channels:
        members = [c for c in diagram.consumers if c.channel == channel.id]
        grouped = any(c.group for c in members)
        heights = [kit.block_height(kit.block(c.label, c.text, CONSUMER_W - 14, 2, 2), 40.0) for c in members]
        inner = sum(heights) + GAP_Y * 0.6 * (len(members) - 1)
        block_h = inner + (40 if grouped else 0)
        blocks.append((channel, members, heights, grouped, max(block_h, 70.0)))
    x_prod = MARGIN
    x_chan = x_prod + PRODUCER_W + GAP_X
    x_cons = x_chan + CHANNEL_W + GAP_X + 30
    x_dlq = x_cons + CONSUMER_W + 24 + GAP_X
    y = MARGIN
    centres: Dict[str, tuple] = {}
    retry_bottom = []
    for channel, members, heights, grouped, block_h in blocks:
        ch_texts = kit.block(channel.label, channel.text or ("publish-subscribe" if channel.kind == "topic"
                                                             else "point-to-point"), CHANNEL_W - 24, 2, 2)
        ch_h = max(56.0, kit.block_height(ch_texts))
        ch_y = y + (block_h - ch_h) / 2
        if channel.kind == "topic":
            box = kit.box(channel.id, x_chan, ch_y, CHANNEL_W, ch_h, accent, ch_texts, stroke_width=2.0,
                          link=channel.link, note=channel.note, kind="event-topic")
            box = _round_ends(box)
        else:
            box = kit.box(channel.id, x_chan, ch_y, CHANNEL_W, ch_h, accent, ch_texts, shape="rect", stroke_width=2.0,
                          link=channel.link, note=channel.note, kind="event-queue")
            box = _with(box, decorations=_bars(x_chan, ch_y, CHANNEL_W, ch_h, accent[1]))
        boxes.append(box)
        centres[channel.id] = (x_chan, ch_y, CHANNEL_W, ch_h)
        # Consumers, inside a dashed group frame when they compete.
        cy = y + (20 if grouped else 0) + (block_h - (sum(heights) + GAP_Y * 0.6 * (len(members) - 1)
                                                      + (40 if grouped else 0))) / 2
        top_of_consumers = cy
        group_label = next((c.group for c in members if c.group), None)
        consumer_x = x_cons + (12 if grouped else 0)
        targets = []
        for consumer, h in zip(members, heights):
            texts = kit.tinted(kit.block(consumer.label, consumer.text, CONSUMER_W - 14, 2, 2), good[1])
            boxes.append(kit.box(consumer.id, consumer_x, cy, CONSUMER_W, h, ("#FFFFFF", good[1]), texts,
                                 link=consumer.link, note=consumer.note, kind="event-consumer"))
            targets.append((consumer_x, cy + h / 2))
            cy += h + GAP_Y * 0.6
        out_x = x_chan + CHANNEL_W
        mid_y = ch_y + ch_h / 2
        if grouped:
            fx, fy = x_cons, top_of_consumers - 26
            fw, fh = CONSUMER_W + 24, cy - GAP_Y * 0.6 - fy + 12
            frames.append(SceneFrame(id=f"{channel.id}-group", label="", x=fx, y=fy, w=fw, h=fh, style="dashed",
                                     label_position="none", fill="#FBFCFD", stroke=good[1]))
            labels.append(kit.label(f"{channel.id}-group-label", fx + 10, fy + 4, fw - 20,
                                    (SceneText(f"Consumer group: {group_label}", kit.TEXT_SIZE, bold=True,
                                               color=good[1]),)))
            lines.append(kit.line(out_x, mid_y, fx, mid_y))
            exit_x, exit_y = fx + fw, fy + fh / 2
            retry_bottom.append((channel, fx + fw / 2, fy + fh))
        else:
            fan = channel.kind == "topic" and len(members) > 1
            hub_x = out_x + 26
            for tx, ty in targets:
                if fan:
                    lines.append(kit.line(hub_x + 9, mid_y, tx, ty))
                else:
                    lines.append(kit.line(out_x, mid_y, tx, ty))
            if fan:
                lines.append(kit.line(out_x, mid_y, hub_x - 9, mid_y, arrow="none"))
                boxes.append(kit.box(f"{channel.id}-fanout", hub_x - 9, mid_y - 9, 18, 18, (accent[1], accent[1]),
                                     (SceneText(str(len(members)), kit.TEXT_SIZE, bold=True, color="#FFFFFF"),),
                                     shape="circle", kind="event-fanout"))
                labels.append(kit.label(f"{channel.id}-fanout-label", hub_x - 30, mid_y + 12, 60,
                                        (SceneText("fan-out", kit.TEXT_SIZE, color=accent[1]),), align="center"))
            exit_x, exit_y = consumer_x + CONSUMER_W, targets[-1][1]
            if channel.retry:
                retry_bottom.append((channel, consumer_x + CONSUMER_W / 2, cy - GAP_Y * 0.6))
        if channel.dead_letter:
            dl = channel.dead_letter
            texts = kit.block(dl.label, dl.text, DLQ_W - 14, 2, 2)
            h = kit.block_height(texts, 46.0)
            kit.dashed(f"{channel.id}-dead-letter", x_dlq, exit_y - h / 2, DLQ_W, h, kit.CRITICAL, texts, frames, labels)
            lines.append(kit.line(exit_x, exit_y, x_dlq, exit_y, stroke=kit.CRITICAL[1], dashed=True))
            labels.append(kit.label(f"{channel.id}-dead-letter-when", exit_x + 4, exit_y - kit.LINE_H - 6,
                                    x_dlq - exit_x - 8, (SceneText(dl.when, kit.TEXT_SIZE, bold=True,
                                                                   color=kit.CRITICAL[1]),), align="center"))
        y += block_h + GAP_Y * 2 + (34 if channel.retry else 0)
    # Retries: a dotted path from below the consumers back to the channel's bottom.
    for channel, start_x, start_y in retry_bottom:
        if not channel.retry:
            continue
        cx, cy0, cw, ch = centres[channel.id]
        low = max(start_y, cy0 + ch) + 18
        lines.append(kit.line(start_x, start_y, cx + cw / 2, cy0 + ch, stroke=RETRY, dashed=True,
                              points=((start_x, low), (cx + cw / 2, low))))
        labels.append(kit.label(f"{channel.id}-retry", cx + cw / 2 + 8, low + 2, start_x - cx - cw / 2 - 16,
                                (SceneText(channel.retry, kit.TEXT_SIZE, bold=True, color=RETRY),), align="center"))
    # Producers, centred on the channels they publish to.
    for producer in diagram.producers:
        published = [centres[c.id] for c in diagram.channels if producer.id in c.publishers]
        texts = kit.block(producer.label, producer.text, PRODUCER_W - 14, 2, 2)
        h = kit.block_height(texts, 46.0)
        mids = [p[1] + p[3] / 2 for p in published]
        py = (min(mids) + max(mids)) / 2 - h / 2 if mids else MARGIN
        boxes.append(kit.box(producer.id, x_prod, py, PRODUCER_W, h, kit.PLAIN, texts, link=producer.link,
                             note=producer.note, kind="event-producer"))
        for channel in diagram.channels:
            if producer.id in channel.publishers:
                bx, by, bw, bh = centres[channel.id]
                lines.append(kit.line(x_prod + PRODUCER_W, py + h / 2, bx, by + bh / 2))
                if channel.publish_label:
                    labels.append(kit.label(f"{channel.id}-{producer.id}-publish", x_prod + PRODUCER_W + 4,
                                            (py + h / 2 + by + bh / 2) / 2 - kit.LINE_H - 2, GAP_X,
                                            (SceneText(channel.publish_label, kit.TEXT_SIZE, color=MUTED),),
                                            fill="#FFFFFF"))
    right = max([b.x + b.w for b in boxes] + [f.x + f.w for f in frames] + [label.x + label.w for label in labels])
    bottom = max([b.y + b.h for b in boxes] + [f.y + f.h for f in frames] + [label.y + label.h for label in labels]
                 + [p[1] for line in lines for p in line.points])
    scene = Scene(width=right + MARGIN, height=bottom + MARGIN, frames=frames, boxes=boxes, lines=lines, labels=labels)
    return kit.finish(scene, diagram, caption)


def _with(box, **changes):
    from dataclasses import replace

    return replace(box, **changes)


def _round_ends(box):
    """A topic is a pill: an ellipse would cut its words, a rounded box with full ends does not."""
    return _with(box, shape="round")


def place_eventflow(diagram: EventFlowDiagram) -> EventFlowDiagram:
    return diagram


def check_eventflow(diagram: EventFlowDiagram):
    rule = "diagram_event_flow_rule"
    ids = [p.id for p in diagram.producers] + [c.id for c in diagram.channels] + [c.id for c in diagram.consumers]
    problems = kit.unique_ids(ids, rule)
    producers = {p.id for p in diagram.producers}
    channels = {c.id: c for c in diagram.channels}
    for channel in diagram.channels:
        for publisher in channel.publishers:
            if publisher not in producers:
                problems.append(problem(rule, f"channel '{channel.id}' names unknown producer '{publisher}'"))
        members = [c for c in diagram.consumers if c.channel == channel.id]
        if not members:
            problems.append(problem(rule, f"channel '{channel.id}' has no consumer", "warning"))
        groups = {c.group for c in members if c.group}
        if len(groups) > 1:
            problems.append(problem(rule, f"channel '{channel.id}' shows one consumer group; it has {len(groups)}"))
        if groups and channel.kind == "topic" and len(members) != len([c for c in members if c.group]):
            problems.append(problem(rule, f"channel '{channel.id}': every consumer of a grouped channel is in the group"))
        if len(members) > 6:
            problems.append(problem(rule, f"channel '{channel.id}' shows at most 6 consumers"))
    for consumer in diagram.consumers:
        if consumer.channel not in channels:
            problems.append(problem(rule, f"consumer '{consumer.id}' reads unknown channel '{consumer.channel}'"))
    if len(diagram.channels) > 5:
        problems.append(problem(rule, "an event flow shows at most 5 channels; split it"))
    problems += kit.link_problems([*diagram.producers, *diagram.channels, *diagram.consumers], rule)
    return problems


def eventflow_visible_text(diagram: EventFlowDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    for party in [*diagram.producers, *diagram.channels, *diagram.consumers]:
        texts += [value for value in (party.label, party.text) if value]
    for channel in diagram.channels:
        texts += [value for value in (channel.publish_label, channel.retry) if value]
        if channel.dead_letter:
            texts += [value for value in (channel.dead_letter.label, channel.dead_letter.text, channel.dead_letter.when)
                      if value]
    texts += sorted({f"Consumer group: {c.group}" for c in diagram.consumers if c.group})
    return texts


def eventflow_to_yaml(diagram: EventFlowDiagram) -> str:
    return kit.dump(diagram)
