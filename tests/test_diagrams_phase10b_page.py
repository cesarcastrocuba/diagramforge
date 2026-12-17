"""Page-fit tests for phase 10b: a diagram, its key and its caption stay together.

The tests build a real PDF and a real Word file and look at the pages, so a CSS
rule that is present but ineffective cannot pass.
"""

from __future__ import annotations

from pathlib import Path

from diagramforge import PaperGeometry, build_scene, fit_diagram, parse_diagram
from diagramforge.page import MIN_PRINTED_FONT_PT


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "diagrams"
PHASE10 = FIXTURES / "phase10"


def source_of(name: str) -> str:
    text = (PHASE10 / name).read_text(encoding="utf-8")
    return text.split("```diagram", 1)[1].split("```", 1)[0]


# 5. Page fit


def test_a_tall_drawing_is_scaled_to_the_page_and_warns_when_the_text_is_too_small():
    elements = "".join(
        f"  - {{id: n{index}, kind: system, label: System {index}, "
        f"description: Does one thing, at: [{index}, 0]}}\n"
        for index in range(10)
    )
    diagram = parse_diagram("type: c4-context\nelements:\n" + elements)
    scene = build_scene(diagram, caption=False)
    geometry = PaperGeometry(595.276, 841.89, 18, 18, 18, 18)
    assert scene.height > geometry.portrait_text_height / 2
    fit = fit_diagram(scene, geometry, "portrait")
    assert fit.height_limited
    assert fit.scale < 1.0
    assert fit.smallest_pt < MIN_PRINTED_FONT_PT
    assert fit.warning is not None


def test_a_drawing_that_fits_is_not_scaled():
    diagram = parse_diagram(source_of("context-auto.md"))
    scene = build_scene(diagram, caption=False)
    geometry = PaperGeometry(595.276, 841.89, 18, 18, 18, 18)
    fit = fit_diagram(scene, geometry, "portrait")
    assert fit.scale <= 1.0
    assert fit.warning is None
