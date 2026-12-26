"""Reveal a diagram step by step: which part of an SVG appears at which step.

A video (MediaForge) or a slide shows a diagram a part at a time, as the narration names each
part. This module knows the structure of the drawing; the caller knows the time. It reads the
parts of an SVG, gives each one a step from a short plan, and writes the step on the part's group
as ``data-df-step``. The caller then shows step *n* when it wants, for instance with a CSS rule
per step. Nothing here animates, so the same staged SVG serves a video, a slide or a web page.

Two kinds of SVG have parts:

- Graphviz SVG (the books' figures, :func:`diagramforge.graphviz.svg`): every ``<g>`` of class
  ``node``, ``edge`` or ``cluster``, named by its ``<title>``: the node's name, ``a->b`` (or
  ``a--b``) for an edge, ``cluster_x`` for a cluster.
- DiagramForge SVG drawn with stable ids (``scene_to_svg(scene, ids="")``, or
  :func:`diagram_svg` for a YAML source): every ``<g>`` that carries ``data-df-id`` and
  ``data-df-kind`` (``node``, ``edge`` or ``group``), with ``data-df-source`` and
  ``data-df-target`` on a relation. An element is named by its model id, a relation
  ``source->target``, a boundary by its id. A label drawn above every shape (a relation's label
  or pill, a boundary's title) names its part with ``data-df-for`` and takes the same step.

A plan is a list of steps, each a list of part names; the first step is 1. A part that the plan
does not name takes its step from the parts it belongs to:

- an edge appears with the later of its two ends, so a line never points at nothing;
- a cluster or group appears with the first node drawn inside it;
- any other part is there from the start (step 0).

An unknown name is an error that lists the names the drawing has, so a script author sees at once
what to write.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from dataclasses import dataclass

__all__ = ["Part", "RevealError", "Staged", "diagram_svg", "inline", "parts", "stage"]

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
_SVG = f"{{{SVG_NS}}}"
_GRAPHVIZ_KINDS = {"node": "node", "edge": "edge", "cluster": "cluster"}
_NATIVE_KINDS = {"node": "node", "edge": "edge", "group": "cluster"}
_EDGE_NAME = re.compile(r"^(.+?)\s*-[->]\s*(.+)$")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?")


class RevealError(ValueError):
    """A plan names a part the drawing does not have, or the SVG cannot be read."""


@dataclass(frozen=True)
class Part:
    """One revealable part of a drawing."""

    kind: str  # node, edge or cluster
    name: str  # what a plan calls it
    source: str = ""  # an edge's ends
    target: str = ""
    box: tuple[float, float, float, float] | None = None  # x0, y0, x1, y1 in the drawing's units


@dataclass(frozen=True)
class Staged:
    """A staged SVG and how many steps its plan has (the last value of ``data-df-step``)."""

    svg: str
    steps: int
    parts: tuple[Part, ...]


def _register() -> None:
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", XLINK_NS)


def _parse(svg: str) -> ET.Element:
    _register()
    text = re.sub(r"<!DOCTYPE[^>]*>", "", svg, count=1)
    text = re.sub(r"^<\?xml[^>]*\?>", "", text.lstrip(), count=1)
    try:
        return ET.fromstring(text)
    except ET.ParseError as error:
        raise RevealError(f"not a readable SVG: {error}") from error


def _shapes(element: ET.Element):
    """Every element drawn under ``element``, without entering a nested ``<svg>`` (an icon draws
    in its own coordinates; the nested element itself stands for it, at its x, y, width, height)."""
    for child in element:
        yield child
        if child.tag.removeprefix(_SVG) != "svg":
            yield from _shapes(child)


def _box(group: ET.Element) -> tuple[float, float, float, float] | None:
    """The bounding box of the points a group draws (paths, polygons, lines, ellipses, circles,
    rectangles and nested pictures)."""
    xs: list[float] = []
    ys: list[float] = []
    for element in _shapes(group):
        tag = element.tag.removeprefix(_SVG)
        if tag in ("path", "polygon", "polyline"):
            numbers = [
                float(n) for n in _NUMBER.findall(element.get("d") or element.get("points") or "")
            ]
            xs += numbers[0::2]
            ys += numbers[1::2]
        elif tag == "line":
            xs += [float(element.get("x1", 0)), float(element.get("x2", 0))]
            ys += [float(element.get("y1", 0)), float(element.get("y2", 0))]
        elif tag in ("ellipse", "circle"):
            cx, cy = float(element.get("cx", 0)), float(element.get("cy", 0))
            rx = float(element.get("rx", element.get("r", 0)))
            ry = float(element.get("ry", element.get("r", 0)))
            xs += [cx - rx, cx + rx]
            ys += [cy - ry, cy + ry]
        elif tag in ("rect", "svg"):
            x, y = float(element.get("x", 0)), float(element.get("y", 0))
            xs += [x, x + float(element.get("width", 0))]
            ys += [y, y + float(element.get("height", 0))]
    if not xs or not ys:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def _groups(root: ET.Element) -> list[tuple[ET.Element, Part]]:
    found: list[tuple[ET.Element, Part]] = []
    for group in root.iter(f"{_SVG}g"):
        native = group.get("data-df-kind")
        if native in _NATIVE_KINDS and group.get("data-df-id"):
            kind = _NATIVE_KINDS[native]
            name = group.get("data-df-id", "")
            found.append(
                (
                    group,
                    Part(
                        kind,
                        name,
                        group.get("data-df-source", ""),
                        group.get("data-df-target", ""),
                        _box(group),
                    ),
                )
            )
            continue
        classes = (group.get("class") or "").split()
        kind = next((_GRAPHVIZ_KINDS[c] for c in classes if c in _GRAPHVIZ_KINDS), "")
        title = group.find(f"{_SVG}title")
        if not kind or title is None or not (title.text or "").strip():
            continue
        name = (title.text or "").strip()
        source = target = ""
        if kind == "edge":
            match = _EDGE_NAME.match(name)
            if match:
                source, target = (end.split(":")[0].strip() for end in match.groups())
                name = f"{source}->{target}"
        found.append((group, Part(kind, name, source, target, _box(group))))
    return found


def diagram_svg(source: str, *, prefix: str = "", style: str | None = None) -> str:
    """A DiagramForge diagram (its YAML source) drawn with stable ids, ready for :func:`stage`.

    ``prefix`` starts every ``id``, so two inline drawings on one page stay apart. A diagram the
    model refuses raises :class:`RevealError`.
    """
    from diagramforge.layout import build_scene
    from diagramforge.model import DiagramError, parse_diagram
    from diagramforge.svg import scene_to_svg

    try:
        scene = build_scene(parse_diagram(source), style=style)
    except DiagramError as error:
        raise RevealError(str(error)) from error
    return scene_to_svg(scene, ids=prefix)


def parts(svg: str) -> list[Part]:
    """The revealable parts of an SVG, in drawing order."""
    return [part for _, part in _groups(_parse(svg))]


def _inside(
    inner: tuple[float, float, float, float] | None, outer: tuple[float, float, float, float] | None
) -> bool:
    if inner is None or outer is None:
        return False
    cx, cy = (inner[0] + inner[2]) / 2, (inner[1] + inner[3]) / 2
    return outer[0] <= cx <= outer[2] and outer[1] <= cy <= outer[3]


def plan_steps(found: Sequence[Part], plan: Sequence[Sequence[str]]) -> dict[str, int]:
    """The step of every part name under ``plan`` (see the module's rules)."""
    names = {part.name for part in found}
    edges_by_alias: dict[str, str] = {}
    for part in found:
        if part.kind == "edge" and part.source:
            edges_by_alias[f"{part.source}--{part.target}"] = part.name
            edges_by_alias[f"{part.source}->{part.target}"] = part.name
    step: dict[str, int] = {}
    unknown: list[str] = []
    for index, names_in_step in enumerate(plan, start=1):
        for raw in names_in_step:
            name = edges_by_alias.get(raw.replace(" ", ""), raw)
            if name not in names:
                unknown.append(raw)
            elif name not in step:
                step[name] = index
    if unknown:
        known = ", ".join(sorted(names))
        raise RevealError(
            f"the drawing has no part {', '.join(map(repr, unknown))}; its parts are: {known}"
        )
    nodes = [part for part in found if part.kind == "node"]
    for part in found:
        if part.name in step:
            continue
        if part.kind == "node":
            step[part.name] = 0
    for part in found:
        if part.name in step:
            continue
        if part.kind == "edge":
            step[part.name] = max(step.get(part.source, 0), step.get(part.target, 0))
        elif part.kind == "cluster":
            inside = [step[node.name] for node in nodes if _inside(node.box, part.box)]
            step[part.name] = min(inside) if inside else 0
        else:
            step[part.name] = 0
    return step


def stage(svg: str, plan: Sequence[Sequence[str]]) -> Staged:
    """``svg`` with ``data-df-step`` on every part's group, from ``plan`` (a list of steps of names)."""
    root = _parse(svg)
    groups = _groups(root)
    found = tuple(part for _, part in groups)
    steps = plan_steps(found, plan)
    for group, part in groups:
        group.set("data-df-step", str(steps[part.name]))
        group.set("data-df-part", part.name)
    # A label drawn above every shape names its part with data-df-for and appears with it.
    for group in root.iter(f"{_SVG}g"):
        owner = group.get("data-df-for")
        if owner in steps and group.get("data-df-step") is None:
            group.set("data-df-step", str(steps[owner]))
    return Staged(ET.tostring(root, encoding="unicode"), len(plan), found)


def inline(svg: str, prefix: str) -> str:
    """``svg`` ready to sit inside an HTML page: no XML declaration, doctype or comments, every
    ``id`` (and each reference to one) prefixed so two drawings on one page stay apart, and the
    fixed ``width``/``height`` dropped so the page sizes it (the ``viewBox`` keeps the shape)."""
    root = _parse(svg)
    ids = {element.get("id") for element in root.iter() if element.get("id")}
    for element in root.iter():
        if element.get("id"):
            element.set("id", prefix + element.get("id", ""))
        for attribute, value in list(element.attrib.items()):
            if attribute == "id":
                continue
            if value.startswith("#") and value[1:] in ids:
                element.set(attribute, "#" + prefix + value[1:])
            elif "url(#" in value:
                element.set(
                    attribute,
                    re.sub(
                        r"url\(#([^)]+)\)",
                        lambda m: (
                            f"url(#{prefix}{m.group(1)})" if m.group(1) in ids else m.group(0)
                        ),
                        value,
                    ),
                )
    for attribute in ("width", "height"):
        root.attrib.pop(attribute, None)
    return ET.tostring(root, encoding="unicode")
