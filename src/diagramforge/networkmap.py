"""Network maps (DG-DEC-012, infrastructure pack): a hub, its spokes and what lies outside.

A ``network-map`` draws one ``region`` (a dashed frame) holding a ``hub`` with its shared
``functions`` (firewalls, transit, DNS, egress), the ``spokes`` peered to it below, each with its
``subnets``, and the ``outside`` networks beside the hub (the internet, colocation, an office),
each joined to the hub by a ``link``: ``solid``, ``dashed`` (through a control) or ``heavy`` (a
private interconnect). ``to`` points the link at one of the hub's functions, and ``tone:
critical`` colours a function or a link red. The layout is automatic.
"""

from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from diagramforge import kit
from diagramforge.layout import MARGIN, Scene, SceneFrame, SceneLine, SceneText
from diagramforge.security_style import MUTED, problem

SPOKE_W, SUBNET_W, SUBNET_H = 236.0, 100.0, 30.0
OUTSIDE_W = 176.0


class Function(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=24)
    tone: Optional[Literal["critical"]] = None


class Hub(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    functions: List[Function] = Field(default_factory=list)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Spoke(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    subnets: List[str] = Field(default_factory=list)
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class Outside(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    text: Optional[str] = Field(None, min_length=1, max_length=100)
    side: Literal["left", "right"] = "left"
    link_label: Optional[str] = Field(None, min_length=1, max_length=30)
    link_style: Literal["solid", "dashed", "heavy"] = "solid"
    tone: Optional[Literal["critical"]] = None
    to: Optional[str] = None
    link: Optional[str] = Field(None, min_length=1, max_length=2000)
    note: Optional[str] = Field(None, min_length=1, max_length=600)


class NetworkMapDiagram(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    type: Literal["network-map"]
    alt: Optional[str] = Field(None, min_length=1, max_length=1000)
    title: Optional[str] = None
    style: Optional[Literal["classic", "outline"]] = None
    legend: Optional[Literal["auto", "none"]] = None
    min_text: Optional[float] = Field(None, gt=0, le=40)
    region: Optional[str] = Field(None, min_length=1, max_length=60)
    hub: Hub
    spokes: List[Spoke] = Field(..., min_length=1)
    spoke_label: Optional[str] = Field(None, min_length=1, max_length=40)
    outside: List[Outside] = Field(default_factory=list)


MODELS = {"": NetworkMapDiagram, "hub": Hub, "functions": Function, "spokes": Spoke, "outside": Outside}


def validate_networkmap_data(data: Dict[str, object]) -> NetworkMapDiagram:
    return kit.validate_with(NetworkMapDiagram, MODELS, check_networkmap, data)


def build_networkmap_scene(diagram: NetworkMapDiagram, caption: bool = True) -> Scene:
    boxes, lines, labels, frames = [], [], [], []
    spokes = diagram.spokes
    spoke_tint = kit.tint(0)
    row_w = len(spokes) * SPOKE_W + (len(spokes) - 1) * 24
    left = [o for o in diagram.outside if o.side == "left"]
    right = [o for o in diagram.outside if o.side == "right"]
    pad = 24.0
    # Hub: functions as chips in rows of three.
    chip_w, chip_h = 80.0, 26.0
    per_row = 3
    rows = (len(diagram.hub.functions) + per_row - 1) // per_row
    hub_w = max(250.0, min(len(diagram.hub.functions), per_row) * (chip_w + 8) + 24)
    hub_h = 40 + rows * (chip_h + 8) + 8
    inner_w = max(row_w, hub_w + (OUTSIDE_W + 60) * 2)
    region_x = MARGIN
    content_x = region_x + pad
    top = MARGIN + (30 if diagram.region else 10)
    hub_x = content_x + (inner_w - hub_w) / 2
    hub_y = top
    hub_texts = (SceneText(diagram.hub.label, kit.LABEL_SIZE + 2, bold=True),)
    boxes.append(kit.box("hub", hub_x, hub_y, hub_w, hub_h, kit.ACCENT, (), stroke_width=2.0, link=diagram.hub.link,
                         note=diagram.hub.note, kind="network-hub"))
    labels.append(kit.label("hub-label", hub_x, hub_y + 10, hub_w, hub_texts, align="center"))
    chips: Dict[str, tuple] = {}
    for index, function in enumerate(diagram.hub.functions):
        row, col = divmod(index, per_row)
        in_row = min(per_row, len(diagram.hub.functions) - row * per_row)
        cx = hub_x + (hub_w - in_row * (chip_w + 8) + 8) / 2 + col * (chip_w + 8)
        cy = hub_y + 38 + row * (chip_h + 8)
        colour = kit.CRITICAL[1] if function.tone else kit.ACCENT[1]
        boxes.append(kit.box(f"function-{index + 1}", cx, cy, chip_w, chip_h, ("#FFFFFF", colour),
                             (SceneText(function.label, kit.TEXT_SIZE, bold=True, color=colour),), stroke_width=1.5,
                             kind="network-function"))
        chips[function.label] = (cx, cy, chip_w, chip_h)
    # Outside networks, beside the hub.
    for members, side in ((left, "left"), (right, "right")):
        y = hub_y
        for index, item in enumerate(members):
            texts = kit.block(item.label, item.text, OUTSIDE_W - 14, 2, 2)
            h = kit.block_height(texts, 46.0)
            x = content_x if side == "left" else content_x + inner_w - OUTSIDE_W
            colours = kit.GREY if item.link_style == "heavy" else kit.PLAIN
            boxes.append(kit.box(f"outside-{side}-{index + 1}", x, y, OUTSIDE_W, h, colours, texts, link=item.link,
                                 note=item.note, kind="network-outside"))
            sx = x + OUTSIDE_W if side == "left" else x
            sy = y + h / 2
            if item.to and item.to in chips:
                fx, fy, fw, fh = chips[item.to]
                ex, ey = (fx if side == "left" else fx + fw), fy + fh / 2
            else:
                ex, ey = (hub_x if side == "left" else hub_x + hub_w), hub_y + hub_h / 2
            stroke = kit.CRITICAL[1] if item.tone else ("#1A202C" if item.link_style == "heavy" else kit.LINE_COLOUR)
            lines.append(SceneLine(x1=sx, y1=sy, x2=ex, y2=ey, arrow="none", glued=False, stroke=stroke,
                                   dashed=item.link_style == "dashed",
                                   stroke_width=3.0 if item.link_style == "heavy" else 1.5))
            if item.link_label:
                lx = min(sx, ex) + 4
                labels.append(kit.label(f"outside-{side}-{index + 1}-link", lx, min(sy, ey) - kit.LINE_H - 6,
                                        max(abs(ex - sx) - 8, 60), (SceneText(item.link_label, kit.TEXT_SIZE,
                                                                              color=MUTED),), align="center"))
            y += h + 16
    # Spokes in one row under the hub, peered to it.
    spoke_y = max(hub_y + hub_h, *[b.y + b.h for b in boxes]) + 70
    sx0 = content_x + (inner_w - row_w) / 2
    lowest = spoke_y
    for index, spoke in enumerate(spokes):
        x = sx0 + index * (SPOKE_W + 24)
        per = 2
        srows = max(1, (len(spoke.subnets) + per - 1) // per)
        h = 40 + srows * (SUBNET_H + 8) + 6
        boxes.append(kit.box(f"spoke-{index + 1}", x, spoke_y, SPOKE_W, h, ("#FFFFFF", spoke_tint[1]), (),
                             link=spoke.link, note=spoke.note, kind="network-spoke"))
        labels.append(kit.label(f"spoke-{index + 1}-label", x, spoke_y + 9, SPOKE_W,
                                (SceneText(spoke.label, kit.LABEL_SIZE + 1, bold=True, color=spoke_tint[1]),),
                                align="center"))
        for k, subnet in enumerate(spoke.subnets):
            r, c = divmod(k, per)
            in_row = min(per, len(spoke.subnets) - r * per)
            bx = x + (SPOKE_W - in_row * (SUBNET_W + 10) + 10) / 2 + c * (SUBNET_W + 10)
            by = spoke_y + 36 + r * (SUBNET_H + 8)
            boxes.append(kit.box(f"spoke-{index + 1}-subnet-{k + 1}", bx, by, SUBNET_W, SUBNET_H, spoke_tint,
                                 (SceneText(subnet, kit.TEXT_SIZE),), stroke_width=1.0, kind="network-subnet"))
        lines.append(SceneLine(x1=x + SPOKE_W / 2, y1=spoke_y, x2=hub_x + hub_w / 2, y2=hub_y + hub_h, arrow="none",
                               glued=False, stroke=kit.LINE_COLOUR, stroke_width=2.0))
        lowest = max(lowest, spoke_y + h)
    if diagram.spoke_label:
        labels.append(kit.label("spoke-label", hub_x + hub_w / 2 - 168, hub_y + hub_h + 38, 160,
                                (SceneText(diagram.spoke_label, kit.TEXT_SIZE, color=MUTED),), align="right"))
    region_w = inner_w + 2 * pad
    region_h = lowest + pad - MARGIN
    if diagram.region:
        frames.insert(0, SceneFrame(id="region", label="", x=region_x, y=MARGIN, w=region_w, h=region_h,
                                    style="dashed", label_position="none", fill="#FBFCFD", stroke="#9AA5B1"))
        labels.append(kit.label("region-label", region_x + 12, MARGIN + 8, 200,
                                (SceneText(diagram.region, kit.LABEL_SIZE, bold=True, color=MUTED),)))
    scene = Scene(width=region_x + region_w + MARGIN, height=MARGIN + region_h + MARGIN, frames=frames, boxes=boxes,
                  lines=lines, labels=labels)
    return kit.finish(scene, diagram, caption)


def place_networkmap(diagram: NetworkMapDiagram) -> NetworkMapDiagram:
    return diagram


def check_networkmap(diagram: NetworkMapDiagram):
    rule = "diagram_network_map_rule"
    problems = []
    if len(diagram.spokes) > 5:
        problems.append(problem(rule, "a network map shows at most 5 spokes; group some"))
    if len(diagram.hub.functions) > 9:
        problems.append(problem(rule, "a hub shows at most 9 functions"))
    for spoke in diagram.spokes:
        if len(spoke.subnets) > 6:
            problems.append(problem(rule, f"spoke '{spoke.label}' shows at most 6 subnets"))
    names = {function.label for function in diagram.hub.functions}
    for item in diagram.outside:
        if item.to and item.to not in names:
            problems.append(problem(rule, f"'{item.label}' links to unknown hub function '{item.to}'"))
    for side in ("left", "right"):
        if len([o for o in diagram.outside if o.side == side]) > 3:
            problems.append(problem(rule, f"a network map shows at most 3 outside networks on the {side}"))
    problems += kit.link_problems([diagram.hub, *diagram.spokes, *diagram.outside], rule)
    return problems


def networkmap_visible_text(diagram: NetworkMapDiagram) -> List[str]:
    texts: List[str] = [diagram.title] if diagram.title else []
    texts += [value for value in (diagram.region, diagram.hub.label, diagram.spoke_label) if value]
    texts += [function.label for function in diagram.hub.functions]
    for spoke in diagram.spokes:
        texts += [spoke.label, *spoke.subnets]
    for item in diagram.outside:
        texts += [value for value in (item.label, item.text, item.link_label) if value]
    return texts


def networkmap_to_yaml(diagram: NetworkMapDiagram) -> str:
    return kit.dump(diagram)
