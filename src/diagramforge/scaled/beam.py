"""A beam as in a textbook: supports, loads and dimensions above its diagrams, on one scale.

The loading takes the full width; below it, one key for the curves and the diagrams side by side.
Positions are measured along the beam from its left end, in any unit.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from diagramforge.scaled.canvas import FONT, INK, PAPER, Axis, Canvas, svg_document

WIDTH = 680.0
COLUMNS = 3
"""Diagrams in a row; fewer keep the same width, more share the row."""
LEFT = 30.0
RIGHT = 18.0
LOAD_ROW = 22.0
POINT_LABEL_ROW = 14.0
ARROW_SPACING = 22.0
POINT_WIDTH = 2.4
UP_ARROW = 26.0
PLOT_HEIGHT = 64.0
GAP = 18.0
DIMENSION_HEIGHT = 46.0
DIMENSION_ROWS = 2
"""Rows of dimensions that ``DIMENSION_HEIGHT`` has room for; each one more adds its own."""
DIMENSION_ROW = 16.0
KEY_ROW = 12.0
SUPPORT_SIZE = 10.0
MIN_RANGE = 1e-9
"""Values closer to zero than this are zero: they are not labelled."""
CHARACTER = 4.4
"""Width of a character of a label, to keep the label inside its diagram."""


class SupportKind(StrEnum):
    """How a beam is held at a point."""

    PIN = "pin"
    ROLLER = "roller"
    FIXED = "fixed"
    FREE = "free"
    """Not held: only its label is drawn."""


@dataclass(frozen=True, slots=True)
class Support:
    """A support, or a free end, with the text under it."""

    at: float
    kind: SupportKind
    label: str = ""


@dataclass(frozen=True, slots=True)
class DistributedLoad:
    """A uniform load between two positions, drawn as a band of arrows."""

    start: float
    end: float
    color: str = INK
    up: bool = False
    label: str = ""


@dataclass(frozen=True, slots=True)
class PointLoad:
    """What acts at one position, drawn as one bold arrow."""

    at: float
    color: str = INK
    up: bool = False
    label: str = ""


@dataclass(frozen=True, slots=True)
class Dimension:
    """A dimension line under the beam; ``row`` 0 is the nearest to it."""

    start: float
    end: float
    label: str
    row: int = 0


@dataclass(frozen=True, slots=True)
class Curve:
    """One curve of a diagram: its label in the key and its values along the beam."""

    label: str
    x: tuple[float, ...]
    values: tuple[float, ...]
    color: str = INK


def _value(value: float, _x: float, _curve: Curve) -> str:
    return f"{value:g}"


@dataclass(frozen=True, slots=True)
class Plot:
    """One diagram: its title and its curves."""

    title: str
    curves: tuple[Curve, ...]
    downward_positive: bool = False
    describe: Callable[[float, float, Curve], str] = _value
    """Writes the label of the largest and the smallest value: value, position and curve."""


@dataclass(frozen=True, slots=True)
class Look:
    """What is not chosen mark by mark."""

    ink: str = INK
    font: str = FONT
    paper: str = PAPER

    def canvas(self) -> Canvas:
        return Canvas(ink=self.ink, font=self.font, paper=self.paper)


@dataclass(frozen=True, slots=True)
class Beam:
    """Everything the drawing shows."""

    length: float
    supports: tuple[Support, ...] = ()
    distributed: tuple[DistributedLoad, ...] = ()
    points: tuple[PointLoad, ...] = ()
    """In the order of their labels, from the top."""
    dimensions: tuple[Dimension, ...] = ()
    plots: tuple[Plot, ...] = ()
    title: str = ""


def _axis(beam: Beam, width: float) -> Axis:
    return Axis(LEFT, width - LEFT - RIGHT, beam.length)


def _support(canvas: Canvas, kind: SupportKind, x: float, y: float) -> None:
    size = SUPPORT_SIZE
    if kind in {SupportKind.PIN, SupportKind.ROLLER}:
        corners = [(x, y), (x - size / 2, y + size), (x + size / 2, y + size)]
        canvas.polygon(corners, fill=canvas.paper, stroke=canvas.ink)
        if kind is SupportKind.ROLLER:
            canvas.line((x - size / 2, y + size + 3), (x + size / 2, y + size + 3))
    elif kind is SupportKind.FIXED:
        canvas.line((x, y - size), (x, y + size), width=2)
        for step in range(4):
            top = y - size + step * size / 2
            canvas.line((x, top), (x - size / 2, top + size / 2))


def _distributed(
    canvas: Canvas, axis: Axis, load: DistributedLoad, top: float, bottom: float
) -> None:
    start, end = axis.at(load.start), axis.at(load.end)
    canvas.line((start, top), (end, top), load.color)
    count = max(2, round((end - start) / ARROW_SPACING))
    tail, head = (bottom - 1, top) if load.up else (top, bottom - 1)
    for index in range(count + 1):
        canvas.vertical_arrow(start + (end - start) * index / count, tail, head, load.color)
    if load.label:
        canvas.boxed_text(((start + end) / 2, top + LOAD_ROW / 2 + 3), load.label)


def _point(canvas: Canvas, x: float, load: PointLoad, label_y: float, beam_y: float) -> None:
    """Draw a load down from the row of its label, or up from below the beam."""
    anchor, offset = ("end", -4.0) if x > WIDTH / 2 else ("start", 4.0)
    tail, head = (beam_y + UP_ARROW, beam_y + 2) if load.up else (label_y, beam_y - 1)
    if load.label:
        at = (x + offset, tail if load.up else label_y + 4)
        canvas.text(at, load.label, anchor=anchor, size=9)
    canvas.vertical_arrow(x, tail, head, load.color, POINT_WIDTH)


def _loading(canvas: Canvas, beam: Beam) -> float:
    """Draw loads, beam, supports and dimensions; return the y where the diagrams start."""
    axis = _axis(beam, WIDTH)
    if beam.title:
        canvas.text((LEFT - 8, 14), beam.title, anchor="start", size=11)
    label_top = 30.0
    bands_top = label_top + len(beam.points) * POINT_LABEL_ROW + 6
    beam_y = bands_top + max(len(beam.distributed), 1) * LOAD_ROW
    for row, load in enumerate(beam.distributed):
        top = bands_top + row * LOAD_ROW
        _distributed(canvas, axis, load, top, top + LOAD_ROW)
    for row, point in enumerate(beam.points):
        _point(canvas, axis.at(point.at), point, label_top + row * POINT_LABEL_ROW, beam_y)
    canvas.line((axis.at(0.0), beam_y), (axis.at(beam.length), beam_y), width=3)
    for support in beam.supports:
        _support(canvas, support.kind, axis.at(support.at), beam_y + 2)
    support_y = beam_y + SUPPORT_SIZE + 16
    for support in beam.supports:
        canvas.text((axis.at(support.at), support_y), support.label, size=8)
    for item in beam.dimensions:
        y = support_y + 14 + item.row * DIMENSION_ROW
        canvas.dimension(axis.at(item.start), axis.at(item.end), y, item.label)
    rows = max((item.row + 1 for item in beam.dimensions), default=0)
    return support_y + DIMENSION_HEIGHT + max(0, rows - DIMENSION_ROWS) * DIMENSION_ROW


def _key(canvas: Canvas, curves: Sequence[Curve], top: float, width: float) -> float:
    """Draw the key of ``curves`` in rows from ``top``; return the y below it."""
    if len(curves) < 2:
        return top
    x, y = LEFT, top + KEY_ROW - 3
    for curve in curves:
        needed = 22 + len(curve.label) * 5.0
        if x + needed > width - RIGHT:
            x, y = LEFT, y + KEY_ROW
        canvas.line((x, y - 3), (x + 14, y - 3), curve.color, 1.6)
        canvas.text((x + 18, y), curve.label, anchor="start", size=8)
        x += needed + 8
    return y + 6


def _plot(canvas: Canvas, beam: Beam, plot: Plot, width: float, *, key: bool) -> float:
    """Draw one diagram, with the key of its curves if ``key``; return the y below."""
    axis = _axis(beam, width)
    canvas.text((LEFT - 8, 10.0), plot.title, anchor="start", size=11)
    sign = -1.0 if plot.downward_positive else 1.0
    every = [0.0, *(sign * value for curve in plot.curves for value in curve.values)]
    high, low = max(every), min(every)
    plot_top = (_key(canvas, plot.curves, 14.0, width) if key else 14.0) + 16
    scale = (PLOT_HEIGHT - 26) / max(high - low, MIN_RANGE)

    def y(value: float) -> float:
        return plot_top + (high - sign * value) * scale

    zero = y(0.0)
    canvas.line((axis.at(0.0), zero), (axis.at(beam.length), zero), width=0.6)
    for curve in plot.curves:
        points = [(axis.at(x), y(v)) for x, v in zip(curve.x, curve.values, strict=True)]
        canvas.polyline(points, curve.color, 1.2)
    for value, x, curve in _extremes(plot):
        _describe(canvas, plot.describe(value, x, curve), (axis.at(x), y(value)), zero, width)
    return plot_top + PLOT_HEIGHT


def _extremes(plot: Plot) -> list[tuple[float, float, Curve]]:
    """Return the largest and the smallest value of all curves, where they are not zero."""
    stations = [
        (value, x, curve)
        for curve in plot.curves
        for x, value in zip(curve.x, curve.values, strict=True)
    ]
    if not stations:
        return []
    largest = max(stations, key=lambda station: station[0])
    smallest = min(stations, key=lambda station: station[0])
    found = [largest] if largest == smallest else [largest, smallest]
    return [station for station in found if abs(station[0]) >= MIN_RANGE]


def _describe(
    canvas: Canvas, label: str, at: tuple[float, float], zero: float, width: float
) -> None:
    """Write a label beside a point of a curve, moved so that it does not leave the diagram."""
    x, y = at
    needed = CHARACTER * len(label)
    above = y - 4 if y < zero else y + 11
    if x > width / 2:
        canvas.text((max(x - 12, needed), above), label, anchor="end", size=9)
    else:
        canvas.text((min(x + 4, width - needed), above), label, anchor="start", size=9)


def _shared_key(plots: Sequence[Plot]) -> tuple[Curve, ...]:
    """Return the curves whose key is drawn once, for every diagram with the same labels."""
    if len(plots) < 2:
        return ()
    first, second = plots[0].curves, plots[1].curves
    return first if _labels(first) == _labels(second) else ()


def _labels(curves: Sequence[Curve]) -> tuple[str, ...]:
    return tuple(curve.label for curve in curves)


def beam_svg(beam: Beam, look: Look = Look()) -> str:
    """Return the beam and its diagrams as one standalone SVG, 680 wide."""
    loading = look.canvas()
    top = _loading(loading, beam)
    groups = [loading.group()]
    shared = _shared_key(beam.plots)
    if shared:
        key = look.canvas()
        below = _key(key, shared, 0.0, WIDTH)
        groups.append(key.group(0.0, top))
        top += below + 6
    width = WIDTH / max(COLUMNS, len(beam.plots))
    heights = [0.0]
    for column, plot in enumerate(beam.plots):
        canvas = look.canvas()
        own_key = _labels(plot.curves) != _labels(shared)
        heights.append(_plot(canvas, beam, plot, width, key=own_key) + GAP)
        groups.append(canvas.group(column * width, top))
    return svg_document(WIDTH, top + max(heights), groups)
