"""Diagrams phase 14 review 1: frame icons and routes the checks accept.

Both faults were found on a real deck the fixtures did not cover: a compact
frame header with an icon raised ``NameError`` (the geometry used
``FRAME_ICON_GAP`` without importing it), and the cloud router drew a route its
own ``check_diagram`` rejects (a forced orthogonal relation hugging the border
of its source box).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from diagramforge import parse_diagram
from diagramforge.layout import (
    BORDER_SHADOW_DISTANCE,
    build_scene,
    line_hugs_box_border,
    line_points,
)
from diagramforge.validate import check_diagram, check_diagram_source


PHASE13 = Path(__file__).parent / "fixtures" / "diagrams" / "phase13"
PHASE14 = Path(__file__).parent / "fixtures" / "diagrams" / "phase14"
ICON_FIXTURE = PHASE14 / "review1-frame-icons.yaml"
HUG_FIXTURE = PHASE14 / "review1-hug2.yaml"
LINE_RULES = frozenset(
    {
        "diagram_line_crosses_element",
        "diagram_line_crosses_header",
        "diagram_line_hugs_element",
    }
)
ALLOWED_CLOUD_TYPES = frozenset({"c4-context", "c4-container", "deployment"})


def _line_errors(problems):
    return [
        problem
        for problem in problems
        if problem.rule in LINE_RULES and problem.severity == "error"
    ]


# R1 of the review: a compact frame header with an icon must not crash.


def test_node_icons_check_without_a_name_error():
    problems = check_diagram_source(ICON_FIXTURE.read_text(encoding="utf-8"))

    assert _line_errors(problems) == []
    assert [problem for problem in problems if problem.severity == "error"] == []


# R2 of the review: the router may not draw a route `check_diagram` rejects.


def test_hug2_repro_checks_clean():
    problems = check_diagram_source(HUG_FIXTURE.read_text(encoding="utf-8"))

    assert _line_errors(problems) == []
    assert [problem for problem in problems if problem.severity == "error"] == []


def test_hug2_repro_draws_no_route_along_its_own_border():
    diagram = parse_diagram(HUG_FIXTURE.read_text(encoding="utf-8"))
    scene = build_scene(diagram, caption=False)
    boxes = {box.id: box for box in scene.boxes}

    for line in scene.lines:
        points = line_points(line)
        for element_id in (line.source, line.target):
            box = boxes[element_id]
            assert not line_hugs_box_border(
                points,
                (box.x, box.y, box.w, box.h),
                BORDER_SHADOW_DISTANCE,
            ), f"{line.source} -> {line.target} hugs '{element_id}'"


def _fixtures():
    return sorted(PHASE13.glob("*.yaml")) + sorted(PHASE14.glob("*.yaml"))


def _styles(diagram):
    declared = getattr(diagram, "style", "classic")
    styles = [declared]
    for style in ("classic", "outline", "cloud"):
        if style == declared:
            continue
        if style == "cloud" and getattr(diagram, "type", "") not in ALLOWED_CLOUD_TYPES:
            continue
        styles.append(style)
    return styles


@pytest.mark.parametrize("path", _fixtures(), ids=lambda path: path.name)
def test_every_phase13_and_14_fixture_reports_no_line_error(path: Path):
    source = path.read_text(encoding="utf-8")
    diagram = parse_diagram(source)

    for style in _styles(diagram):
        variant = (
            diagram
            if style == getattr(diagram, "style", "classic")
            else diagram.model_copy(update={"style": style})
        )
        problems = _line_errors(check_diagram(variant))
        assert problems == [], (path.name, style, problems)
