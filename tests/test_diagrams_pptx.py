"""Tests for drawing diagrams as native PowerPoint shapes (phase 2)."""

from __future__ import annotations

from pathlib import Path

import pytest
from diagramforge import build_scene, parse_diagram
from diagramforge.pptx import draw_scene_on_slide, fit_scale
from pptx import Presentation
from pptx.util import Pt


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "diagrams"
EMU_PER_PT = 12700


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def diagram_source(name: str) -> str:
    return fixture(name).split("```diagram\n", 1)[1].split("```", 1)[0]


def test_scene_lines_carry_their_source_target_and_parallel_flag():
    scene = build_scene(parse_diagram(diagram_source("deck-parallel.md")))
    assert [(line.source, line.target, line.parallel) for line in scene.lines] == [
        ("api", "merchant", True),
        ("merchant", "api", True),
        ("api", "bus", False),
    ]


def test_a_wide_scene_is_scaled_down_inside_the_region():
    source = "type: c4-context\nelements:\n" + "".join(
        f"  - id: e{column}\n    kind: system\n    label: Box {column}\n    at: [0, {column}]\n"
        for column in range(5)
    )
    scene = build_scene(parse_diagram(source), caption=False)
    region = (0, 0, Pt(600), Pt(300))
    scale = fit_scale(scene, region)
    assert scale < 1.0

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    draw_scene_on_slide(slide, scene, region)
    tolerance = EMU_PER_PT
    for shape in slide.shapes:
        assert 0 <= shape.left <= region[2]
        assert 0 <= shape.top <= region[3]
        assert shape.left + shape.width <= region[2] + tolerance
        assert shape.top + shape.height <= region[3] + tolerance

    box = slide.shapes[0]
    run = box.text_frame.paragraphs[0].runs[0]
    assert run.font.size.pt == pytest.approx(11.0 * scale, abs=0.01)
