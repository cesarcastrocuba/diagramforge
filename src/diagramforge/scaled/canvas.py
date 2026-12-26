"""Marks at exact coordinates, as SVG text that is the same on every machine.

Coordinates are printed with one decimal and attributes always in the same order, so the same
drawing gives the same bytes. A caller with symbols of its own draws them with these marks.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from html import escape

FONT = "Inter, Helvetica, Arial, sans-serif"
INK = "#000000"
PAPER = "white"
ARROW = 5.0
"""Length of an arrowhead; it is as wide."""
TICK = 4.0
"""Half the height of the tick at each end of a dimension."""

Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class Axis:
    """Turns a value from 0 to ``extent`` into a coordinate from ``start``, ``length`` long."""

    start: float
    length: float
    extent: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.extent) and self.extent > 0.0):
            raise ValueError(f"the extent of an axis must be a positive number, not {self.extent}")

    def at(self, value: float) -> float:
        return self.start + self.length * value / self.extent


def _points(points: Iterable[Point]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def _stroke(color: str, width: float | None) -> str:
    stroke = f'stroke="{escape(color)}"'
    return stroke if width is None else f'{stroke} stroke-width="{width:g}"'


@dataclass(slots=True)
class Canvas:
    """SVG marks in the order they are drawn; ``y`` grows downward."""

    ink: str = INK
    """Colour of the text, the dimensions and the marks with no colour of their own."""
    font: str = FONT
    paper: str = PAPER
    """Colour behind a boxed label and inside a hollow symbol."""
    parts: list[str] = field(default_factory=list)

    def line(self, start: Point, end: Point, color: str = "", width: float | None = None) -> None:
        (x1, y1), (x2, y2) = start, end
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f"{_stroke(color or self.ink, width)}/>"
        )

    def polyline(self, points: Iterable[Point], color: str = "", width: float = 1.0) -> None:
        self.parts.append(
            f'<polyline points="{_points(points)}" fill="none" '
            f"{_stroke(color or self.ink, width)}/>"
        )

    def polygon(self, points: Iterable[Point], fill: str, stroke: str | None = None) -> None:
        edge = "" if stroke is None else f" {_stroke(stroke, None)}"
        self.parts.append(f'<polygon points="{_points(points)}" fill="{escape(fill)}"{edge}/>')

    def text(self, at: Point, content: str, anchor: str = "middle", size: int = 10) -> None:
        """Write ``content`` on one line; ``anchor`` is ``start``, ``middle`` or ``end``."""
        x, y = at
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
            f'font-family="{escape(self.font)}" fill="{escape(self.ink)}">{escape(content)}</text>'
        )

    def boxed_text(self, at: Point, content: str) -> None:
        """Write ``content`` on a box, readable over other marks."""
        x, y = at
        width = len(content) * 5.0 + 6
        self.parts.append(
            f'<rect x="{x - width / 2:.1f}" y="{y - 9:.1f}" width="{width:.1f}" height="12" '
            f'fill="{escape(self.paper)}" fill-opacity="0.9"/>'
        )
        self.text(at, content, size=9)

    def vertical_arrow(
        self, x: float, tail: float, head: float, color: str = "", width: float = 1.0
    ) -> None:
        """Draw an arrow at ``x`` from ``tail`` to ``head``, up or down."""
        color = color or self.ink
        self.line((x, tail), (x, head), color, width)
        wing = ARROW if head > tail else -ARROW
        corners = [(x, head), (x - ARROW / 2, head - wing), (x + ARROW / 2, head - wing)]
        self.polygon(corners, fill=color)

    def dimension(self, left: float, right: float, y: float, label: str) -> None:
        """Draw a dimension line with a tick at each end and its label above."""
        self.line((left, y), (right, y), width=0.6)
        for x in (left, right):
            self.line((x, y - TICK), (x, y + TICK), width=0.6)
        self.text(((left + right) / 2, y - 3), label, size=9)

    def group(self, x: float = 0.0, y: float = 0.0) -> str:
        """Return the marks as one group moved to ``x``, ``y``."""
        body = "\n".join(self.parts)
        return f'<g transform="translate({x:.1f},{y:.1f})">\n{body}\n</g>'


def svg_document(width: float, height: float, groups: Sequence[str]) -> str:
    """Return ``groups`` as one standalone SVG of that size."""
    body = "\n".join(groups)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}">\n{body}\n</svg>'
    )
