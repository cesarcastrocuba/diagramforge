"""A beam in a terminal: its loading in characters, and its diagrams with braille dots.

A row is a tuple of runs, each a text and its style. A style is any string the caller's terminal
library knows (a colour, a theme name); it is passed through, never read. The marks are the ones
of ``beam``, with styles in the place of colours.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from diagramforge.scaled.beam import MIN_RANGE, Beam, Curve, Plot, SupportKind

DOTS_ACROSS = 2
DOTS_DOWN = 4
"""Dots of a braille character, across and down."""
BLANK_BRAILLE = 0x2800
DOT_BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))
"""The bit of each dot of a braille character, by row and column."""
SUPPORT_SIGNS = {SupportKind.PIN: "▲", SupportKind.ROLLER: "●", SupportKind.FIXED: "█"}

Run = tuple[str, str]
"""A text and its style."""
Row = tuple[Run, ...]
Cells = list[Run]
"""One line while it is written: each character with its style."""
BLANK: Run = (" ", "")


@dataclass(frozen=True, slots=True)
class TextLook:
    """The style of what has none of its own; empty is the terminal's."""

    beam: str = ""
    support: str = ""
    axis: str = ""
    leading: str = ""
    """The curve with the largest value of a diagram."""
    behind: str = ""
    """The other curves, and the text of the dimensions."""


def runs(cells: Iterable[Run]) -> Row:
    """Join neighbours with the same style into one run."""
    return tuple(
        ("".join(text for text, _ in same), style)
        for style, same in itertools.groupby(cells, key=lambda cell: cell[1])
    )


class DotCanvas:
    """A grid of braille characters; the last style drawn in a character wins."""

    def __init__(self, width: int, height: int) -> None:
        """Start empty, ``width`` by ``height`` characters."""
        self.width, self.height = width, height
        self._bits = [[0] * width for _ in range(height)]
        self._styles = [[""] * width for _ in range(height)]

    def dot(self, x: int, y: int, style: str) -> None:
        """Set one dot; ``y`` grows downward. Outside the grid it does nothing."""
        column, row = x // DOTS_ACROSS, y // DOTS_DOWN
        if 0 <= column < self.width and 0 <= row < self.height:
            self._bits[row][column] |= DOT_BITS[y % DOTS_DOWN][x % DOTS_ACROSS]
            self._styles[row][column] = style

    def line(self, start: tuple[float, float], end: tuple[float, float], style: str) -> None:
        """Draw a straight line between two points, in dots."""
        (x1, y1), (x2, y2) = start, end
        count = max(1, 2 * round(max(abs(x2 - x1), abs(y2 - y1))))  # so that no dot is skipped
        for step in range(count + 1):
            part = step / count
            self.dot(round(x1 + (x2 - x1) * part), round(y1 + (y2 - y1) * part), style)

    def cells(self) -> list[Cells]:
        """Return the grid character by character, to write over it."""
        return [
            [
                (chr(BLANK_BRAILLE + bits), style) if bits else BLANK
                for bits, style in zip(bit_row, style_row, strict=True)
            ]
            for bit_row, style_row in zip(self._bits, self._styles, strict=True)
        ]

    def rows(self) -> list[Row]:
        """Return the grid, one row of runs per line."""
        return [runs(line) for line in self.cells()]


def leading(plot: Plot) -> tuple[Curve, int]:
    """Return the curve with the largest value of ``plot``, and the station where it is.

    The plot needs at least one curve.
    """
    curve = max(plot.curves, key=lambda item: max(map(abs, item.values)))
    return curve, max(range(len(curve.values)), key=lambda index: abs(curve.values[index]))


def plot_rows(plot: Plot, width: int, height: int, look: TextLook = TextLook()) -> list[Row]:
    """Return a diagram: the leading curve over the others, which share one style."""
    canvas = DotCanvas(width, height)
    if not plot.curves:
        return canvas.rows()
    at = _dots(plot, width, height)
    first, _ = leading(plot)
    canvas.line(at(first.x[0], 0), at(first.x[-1], 0), look.axis)
    for curve in (*(item for item in plot.curves if item is not first), first):
        points = [at(x, value) for x, value in zip(curve.x, curve.values, strict=True)]
        for start, end in itertools.pairwise(points):
            canvas.line(start, end, look.leading if curve is first else look.behind)
    return canvas.rows()


def _dots(plot: Plot, width: int, height: int) -> Callable[[float, float], tuple[float, float]]:
    """Return what turns a position and a value of ``plot`` into dots."""
    values = [0.0, *(value for curve in plot.curves for value in curve.values)]
    low, high = min(values), max(values)
    extent = max(high - low, MIN_RANGE)
    length = max(curve.x[-1] for curve in plot.curves)
    last_x, last_y = width * DOTS_ACROSS - 1, height * DOTS_DOWN - 1

    def at(x: float, value: float) -> tuple[float, float]:
        up = (value - low) / extent
        return x / length * last_x, (up if plot.downward_positive else 1 - up) * last_y

    return at


def _place(row: Cells, column: int, text: str, style: str) -> None:
    """Write ``text`` centred on ``column``, moved inside the row if it does not fit."""
    start = max(0, min(column - len(text) // 2, len(row) - len(text)))
    for offset, letter in enumerate(text[: len(row)]):
        row[start + offset] = (letter, style)


def _dimensions(beam: Beam, column: Callable[[float], int], width: int, look: TextLook) -> Cells:
    """Return the nearest row of dimensions as one ruler; a label with no room is left out."""
    row: Cells = [BLANK] * width
    nearest = [
        (column(item.start), column(item.end), item.label)
        for item in beam.dimensions
        if item.row == 0
    ]
    if not nearest:
        return row
    for start, end, label in nearest:
        row[start : end + 1] = [("─", look.axis)] * (end + 1 - start)
        said = next((text for text in (f" {label} ", label) if len(text) < end - start), "")
        _place(row, (start + end + 1) // 2, said, look.behind)
    ends = sorted({place for start, end, _ in nearest for place in (start, end)})
    for place in ends:
        row[place] = ("┼", look.axis)
    row[ends[0]], row[ends[-1]] = ("├", look.axis), ("┤", look.axis)
    return row


def _loads(beam: Beam, column: Callable[[float], int], width: int) -> tuple[Cells, Cells]:
    """Return the labels of the point loads, and the arrows of every load."""
    labels: Cells = [BLANK] * width
    arrows: Cells = [BLANK] * width
    step = DOTS_ACROSS * len(beam.distributed)
    for order, load in enumerate(beam.distributed):
        for place in range(column(load.start), column(load.end) + 1):
            if place % step == DOTS_ACROSS * order + 1:
                arrows[place] = ("↑" if load.up else "↓", load.color)
    for point in beam.points:
        arrows[column(point.at)] = ("▲" if point.up else "▼", point.color)
        _place(labels, column(point.at), point.label, point.color)
    return labels, arrows


def beam_rows(beam: Beam, width: int, look: TextLook = TextLook()) -> list[Row]:
    """Return a beam on the axis of its diagrams.

    Five rows: the labels of the point loads, the arrows, the beam, the supports and the
    dimensions. The distributed loads take turns along the row of the arrows.
    """

    def column(at: float) -> int:
        return round(at / beam.length * (width - 1))

    supports: Cells = [BLANK] * width
    for support in beam.supports:
        if support.kind is not SupportKind.FREE:
            text = f"{SUPPORT_SIGNS[support.kind]}{support.label}"
            _place(supports, column(support.at), text, look.support)
    line: Cells = [("━", look.beam)] * width
    ruler = _dimensions(beam, column, width, look)
    return [runs(cells) for cells in (*_loads(beam, column, width), line, supports, ruler)]
