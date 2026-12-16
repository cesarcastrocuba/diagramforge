"""The colours and helpers the security pack's diagram types share (``DG-DEC-004``).

``attack-tree``, ``coverage-matrix`` and ``incident-timeline`` rate things on short ordered
scales (feasibility, coverage). Every scale uses the same three tints so a reader learns them
once: a red tint for the worst value, amber for the middle, green for the best. Each tint is a
light fill with a dark stroke, and text is always the token's text colour on the light fill, so
the drawing passes the contrast check on light and dark pages alike. The tint is never the only
cue: the value is written in the box or in the key.
"""

from __future__ import annotations

from typing import Dict, Tuple

# fill, stroke
BAD: Tuple[str, str] = ("#FDE2E1", "#B42318")
MIDDLE: Tuple[str, str] = ("#FEF0C7", "#B54708")
GOOD: Tuple[str, str] = ("#DCFAE6", "#067647")
NEUTRAL: Tuple[str, str] = ("#F2F4F7", "#667085")
PLAIN: Tuple[str, str] = ("#FFFFFF", "#475467")
HEADER: Tuple[str, str] = ("#DCE8F7", "#2B6CB0")
LINE_COLOUR = "#475467"
TEXT_COLOUR = "#1A202C"
MUTED = "#475467"

# Phase bands of an incident timeline, in order; they repeat after the last.
PHASE_TINTS: Tuple[Tuple[str, str], ...] = (
    ("#EAF2FB", "#2B6CB0"),
    ("#FDF2E9", "#B54708"),
    ("#ECFDF3", "#067647"),
    ("#F4F3FF", "#5925DC"),
    ("#F2F4F7", "#475467"),
)


def feasibility_tint(value: str | None) -> Tuple[str, str]:
    """An attacker's feasibility: high is the worst news for the defender."""
    return {"high": BAD, "medium": MIDDLE, "low": GOOD}.get(value or "", PLAIN)


COVERAGE_TINTS: Dict[str, Tuple[str, str]] = {
    "none": BAD,
    "partial": MIDDLE,
    "full": GOOD,
    "not-applicable": NEUTRAL,
}


def problem(rule: str, message: str, severity: str = "error"):
    from diagramforge.validate import DiagramProblem

    return DiagramProblem(rule, message, severity=severity)


def add_key(scene, entries) -> None:
    """Put a one-row key of tinted swatches under the drawing, above the caption.

    ``entries`` is a sequence of ``(label, (fill, stroke))``. The row wraps when it is wider
    than the drawing.
    """
    from diagramforge.layout import (
        CAPTION_HEIGHT,
        LEGEND_ENTRY_GAP,
        LEGEND_ROW_GAP,
        LEGEND_SIZE,
        LEGEND_SWATCH_GAP,
        LEGEND_SWATCH_H,
        LEGEND_SWATCH_W,
        LEGEND_TOP_GAP,
        MARGIN,
        SceneBox,
        SceneLegend,
        SceneLegendItem,
        SceneText,
    )

    if not entries:
        return
    bottom = scene.height - MARGIN - (CAPTION_HEIGHT if scene.caption else 0.0)
    top = bottom + LEGEND_TOP_GAP
    limit = max(scene.width - 2 * MARGIN, 200.0)
    items = []
    x, y, right = MARGIN, top, MARGIN
    for index, (label, (fill, stroke)) in enumerate(entries):
        text_w = len(label) * LEGEND_SIZE * 0.55
        width = LEGEND_SWATCH_W + LEGEND_SWATCH_GAP + text_w
        if x > MARGIN and x + width > MARGIN + limit:
            x, y = MARGIN, y + LEGEND_SWATCH_H + LEGEND_ROW_GAP
        items.append(
            SceneLegendItem(
                label=label,
                text=(SceneText(label, LEGEND_SIZE),),
                text_x=x + LEGEND_SWATCH_W + LEGEND_SWATCH_GAP,
                text_y=y + LEGEND_SWATCH_H / 2,
                text_w=text_w,
                swatch=SceneBox(
                    id=f"key-{index + 1}",
                    kind="key",
                    x=x,
                    y=y,
                    w=LEGEND_SWATCH_W,
                    h=LEGEND_SWATCH_H,
                    fill=fill,
                    stroke=stroke,
                    shape="rect",
                    text_color=TEXT_COLOUR,
                ),
            )
        )
        right = max(right, x + width)
        x += width + LEGEND_ENTRY_GAP
    height = y + LEGEND_SWATCH_H - top
    scene.legend = SceneLegend(x=MARGIN, y=top, w=right - MARGIN, h=height, items=tuple(items))
    scene.height += LEGEND_TOP_GAP + height
    scene.width = max(scene.width, right + MARGIN)
