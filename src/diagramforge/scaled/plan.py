"""Elements in plan in a terminal: lines and points at one scale, each with its tag.

Approximate, to see where things are: a tag takes the nearest free place, and one with no room is
left out. The result has the rows of ``text``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from diagramforge.scaled.text import DOTS_ACROSS, DOTS_DOWN, DotCanvas, Row, Run, runs

MARGIN = 3
"""Characters left empty at each side of the plan, for the tags."""
POINT_SIGN = "■"

Point = tuple[float, float]


@dataclass(frozen=True, slots=True)
class PlanMark:
    """One element: a line, or a point if it has no ``end``; ``y`` grows upward."""

    tag: str
    start: Point
    end: Point | None = None
    style: str = ""
    tag_style: str = ""


def _scale(low: Point, high: Point, width: int, height: int) -> Callable[[Point], Point]:
    """Return what turns a position into dots: the same scale both ways, centred."""
    (left, bottom), (right, top) = low, high
    across = max(1, width - 2 * MARGIN) * DOTS_ACROSS
    down = max(1, height - 2) * DOTS_DOWN
    dots = min(across / max(right - left, 1.0), down / max(top - bottom, 1.0))
    x0 = (width * DOTS_ACROSS - (right - left) * dots) / 2
    y0 = (height * DOTS_DOWN - (top - bottom) * dots) / 2

    def at(point: Point) -> Point:
        return x0 + (point[0] - left) * dots, y0 + (top - point[1]) * dots

    return at


class _Tags:
    """Writes tags over the drawing, each where no other is."""

    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.letters: dict[tuple[int, int], Run] = {}

    def write(self, row: int, column: int, text: str, style: str) -> bool:
        """Write the text if it fits there, with a free place at each side."""
        places = [(row, column + offset) for offset in range(-1, len(text) + 1)]
        inside = 0 <= row < self.height and 0 <= column <= self.width - len(text)
        if not inside or any(place in self.letters for place in places):
            return False
        for offset, letter in enumerate(text):
            self.letters[row, column + offset] = (letter, style)
        return True

    def near(self, center: Point, text: str, style: str, *, beside: bool) -> None:
        """Write the text near a point given in dots, in the first place that is free."""
        row, column = round(center[1]) // DOTS_DOWN, round(center[0]) // DOTS_ACROSS
        over = [(row + step, column - len(text) // 2) for step in (-1, 1)]
        sides = [(row, column + 2), (row, column - len(text) - 1)]
        far = [(row + step, at) for step in (-1, 1, -2, 2) for _, at in sides]
        places = [*sides, *over, *far] if beside else [*over, *sides, *far]
        any(self.write(r, c, text, style) for r, c in places)


def _write(tags: _Tags, marks: Sequence[PlanMark], at: Callable[[Point], Point]) -> None:
    """Write the sign of each point, and then every tag where there is room."""
    for mark in marks:
        if mark.end is None:
            x, y = at(mark.start)
            column = min(round(x) // DOTS_ACROSS, tags.width - 1)
            tags.write(min(round(y) // DOTS_DOWN, tags.height - 1), column, POINT_SIGN, mark.style)
    for mark in marks:
        start, end = at(mark.start), at(mark.end or mark.start)
        steep = abs(end[1] - start[1]) > abs(end[0] - start[0])
        middle = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        tags.near(middle, mark.tag, mark.tag_style, beside=steep)


def plan_rows(
    marks: Sequence[PlanMark], low: Point, high: Point, width: int, height: int
) -> list[Row]:
    """Draw ``marks`` between the corners ``low`` and ``high``, ``width`` by ``height`` characters.

    The first marks matter most: they are drawn over the others and choose their place first.
    """
    at = _scale(low, high, width, height)
    canvas, tags = DotCanvas(width, height), _Tags(width, height)
    for mark in reversed(marks):
        if mark.end is not None:
            canvas.line(at(mark.start), at(mark.end), mark.style)
    _write(tags, marks, at)
    cells = canvas.cells()
    for (row, column), letter in tags.letters.items():
        cells[row][column] = letter
    return [runs(line) for line in cells]
