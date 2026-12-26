"""Drawings to scale: a caller's positions and values, drawn where they are (DG-DEC-011).

The other types of DiagramForge lay a diagram out; here every mark has its own coordinates, so
nothing is placed, routed or moved. The package needs only the standard library:

- ``canvas``: marks at exact coordinates as byte-stable SVG;
- ``beam``: a beam with its supports, loads and dimensions above its diagrams, as SVG;
- ``text``: the same beam, and its diagrams with braille dots, for a terminal;
- ``plan``: elements in plan with their tags, for a terminal.

The caller calculates, chooses the colours and writes every text and number, in its own language
and units; nothing here rounds, translates or invents one.
"""

from __future__ import annotations

from diagramforge.scaled.beam import (
    Beam,
    Curve,
    Dimension,
    DistributedLoad,
    Look,
    Plot,
    PointLoad,
    Support,
    SupportKind,
    beam_svg,
)
from diagramforge.scaled.canvas import Axis, Canvas, svg_document
from diagramforge.scaled.plan import PlanMark, plan_rows
from diagramforge.scaled.text import (
    DOTS_ACROSS,
    DOTS_DOWN,
    DotCanvas,
    Row,
    TextLook,
    beam_rows,
    leading,
    plot_rows,
)

__all__ = [
    "DOTS_ACROSS",
    "DOTS_DOWN",
    "Axis",
    "Beam",
    "Canvas",
    "Curve",
    "Dimension",
    "DistributedLoad",
    "DotCanvas",
    "Look",
    "PlanMark",
    "Plot",
    "PointLoad",
    "Row",
    "Support",
    "SupportKind",
    "TextLook",
    "beam_rows",
    "beam_svg",
    "leading",
    "plan_rows",
    "plot_rows",
    "svg_document",
]
