"""Tests for diagram parsing, validation, layout, SVG, integration and the CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from diagramforge import (
    DiagramError,
    build_scene,
    check_diagram_source,
    find_diagram_blocks,
    parse_diagram,
    scene_to_svg,
)
from diagramforge.layout import line_label_center, line_label_rect
from diagramforge.layout import (
    CAPTION_HEIGHT,
    CELL_H,
    CELL_W,
    GAP_X,
    GAP_Y,
    MARGIN,
    relation_label_lines,
)
from lxml import etree


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "diagrams"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


# Parsing


@pytest.mark.parametrize(
    ("name", "diagram_type"),
    [("context.yaml", "c4-context"), ("container.yaml", "c4-container")],
)
def test_parse_valid_diagrams(name: str, diagram_type: str):
    diagram = parse_diagram(fixture(name))
    assert diagram.type == diagram_type
    assert diagram.elements
    assert check_diagram_source(fixture(name)) == []


def test_find_diagram_blocks_reports_index_source_and_line():
    markdown = "before\n\n```diagram\ntype: c4-context\n```\n\nafter\n"
    blocks = find_diagram_blocks(markdown)
    assert len(blocks) == 1
    assert blocks[0].index == 0
    assert blocks[0].line == 3
    assert "type: c4-context" in blocks[0].source


def test_find_diagram_blocks_ignores_fenced_examples_and_supports_tildes():
    markdown = (
        "````markdown\n```diagram\ntype: c4-context\n```\n````\n\n"
        "~~~diagram\ntype: c4-context\nelements: []\n~~~\n"
    )
    blocks = find_diagram_blocks(markdown)
    assert len(blocks) == 1
    assert blocks[0].line == 7
    assert "elements: []" in blocks[0].source


def test_unknown_field_error_has_a_did_you_mean_hint():
    with pytest.raises(DiagramError) as error:
        parse_diagram(fixture("bad-syntax.yaml"))
    assert "did you mean 'label'" in str(error.value)


def test_invalid_yaml_is_a_diagram_error():
    with pytest.raises(DiagramError):
        parse_diagram("type: [unclosed\n")


# Validation rules


@pytest.mark.parametrize(
    ("name", "rule"),
    [
        ("bad-kind.yaml", "diagram_kind"),
        ("bad-duplicate.yaml", "diagram_duplicate_id"),
        ("bad-reference.yaml", "diagram_unknown_reference"),
        ("bad-overlap.yaml", "diagram_overlap"),
        ("bad-boundary.yaml", "diagram_boundary_overlap"),
        ("bad-self-relation.yaml", "diagram_self_relation"),
        ("bad-crossing.yaml", "diagram_line_crosses_element"),
        ("bad-overflow.yaml", "diagram_text_overflow"),
        ("bad-vertical.yaml", "diagram_text_overflow"),
        ("bad-relation-overflow.yaml", "diagram_text_overflow"),
        ("bad-syntax.yaml", "diagram_syntax"),
    ],
)
def test_each_validation_rule_is_reported(name: str, rule: str):
    problems = check_diagram_source(fixture(name))
    assert rule in {problem.rule for problem in problems}


# Layout


def test_grid_positions_are_deterministic():
    scene = build_scene(parse_diagram(fixture("grid.yaml")))
    positions = {box.id: (box.x, box.y, box.w, box.h) for box in scene.boxes}
    assert positions["a"] == (MARGIN, MARGIN, CELL_W, CELL_H)
    assert positions["b"] == (MARGIN + CELL_W + GAP_X, MARGIN, CELL_W, CELL_H)
    assert positions["c"] == (MARGIN, MARGIN + CELL_H + GAP_Y, CELL_W, CELL_H)
    assert positions["d"] == (
        MARGIN + CELL_W + GAP_X,
        MARGIN + CELL_H + GAP_Y,
        CELL_W,
        CELL_H,
    )


def test_empty_rows_and_columns_are_compacted():
    source = """
type: c4-context
elements:
  - id: only
    kind: system
    label: Only
    at: [5, 9]
"""
    scene = build_scene(parse_diagram(source))
    assert (scene.boxes[0].x, scene.boxes[0].y) == (MARGIN, MARGIN)


def test_boundary_frame_encloses_its_members():
    scene = build_scene(parse_diagram(fixture("container.yaml")))
    frame = scene.frames[0]
    members = [box for box in scene.boxes if box.id in ("api", "db")]
    assert all(frame.x < box.x and frame.y < box.y for box in members)
    assert all(
        frame.x + frame.w > box.x + box.w and frame.y + frame.h > box.y + box.h
        for box in members
    )


def test_line_endpoints_lie_on_box_borders():
    scene = build_scene(parse_diagram(fixture("grid.yaml")))
    alpha = next(box for box in scene.boxes if box.id == "a")
    beta = next(box for box in scene.boxes if box.id == "b")
    line = scene.lines[0]
    assert line.x1 == alpha.x + alpha.w
    assert line.x2 == beta.x
    assert line.y1 == alpha.y + alpha.h / 2
    assert line.y2 == beta.y + beta.h / 2


def test_same_row_person_relation_is_horizontal():
    source = """
type: c4-container
elements:
  - {id: user, kind: person, label: User, at: [0, 0]}
  - {id: web, kind: container, label: Web, at: [0, 1]}
relations:
  - {from: user, to: web, label: Uses}
"""
    scene = build_scene(parse_diagram(source))
    user = next(box for box in scene.boxes if box.id == "user")
    web = next(box for box in scene.boxes if box.id == "web")
    line = scene.lines[0]
    overlap_top = max(user.y, web.y)
    overlap_bottom = min(user.y + user.h, web.y + web.h)
    assert line.y1 == line.y2 == (overlap_top + overlap_bottom) / 2
    assert line.x1 == user.x + user.w
    assert line.x2 == web.x


def test_stacked_boxes_join_at_the_middle_of_their_horizontal_overlap():
    source = """
type: c4-container
elements:
  - {id: wide, kind: container, label: Wide, at: [0, 0]}
  - {id: narrow, kind: container, label: Narrow, at: [1, 0]}
relations:
  - {from: wide, to: narrow, label: Calls}
"""
    scene = build_scene(parse_diagram(source))
    wide = next(box for box in scene.boxes if box.id == "wide")
    narrow = next(box for box in scene.boxes if box.id == "narrow")
    line = scene.lines[0]
    assert line.x1 == line.x2
    assert line.y1 == wide.y + wide.h
    assert line.y2 == narrow.y


def test_parallel_relations_are_offset_apart():
    source = """
type: c4-context
elements:
  - id: a
    kind: system
    label: Alpha
    at: [0, 0]
  - id: b
    kind: system
    label: Beta
    at: [0, 1]
relations:
  - from: a
    to: b
    label: Sends
  - from: b
    to: a
    label: Answers
"""
    scene = build_scene(parse_diagram(source))
    assert len(scene.lines) == 2
    assert scene.lines[0].y1 != scene.lines[1].y1
    assert abs(scene.lines[0].y1 - scene.lines[1].y1) == 20.0
    assert scene.lines[0].label[0].text == "Sends"
    assert scene.lines[1].label[0].text == "Answers"


def test_parallel_relation_labels_do_not_intersect():
    source = """
type: c4-context
elements:
  - id: a
    kind: system
    label: Alpha
    at: [0, 0]
  - id: b
    kind: system
    label: Beta
    at: [0, 1]
relations:
  - from: a
    to: b
    label: Sends invoices to
    technology: HTTPS/JSON
  - from: b
    to: a
    label: Confirms
"""
    scene = build_scene(parse_diagram(source))
    # Each label sits beside its own line, one on each side, without a panel (DG-DEC-017).
    first, second = (line_label_rect(line) for line in scene.lines[:2])
    (_, y0), (_, y1) = line_label_center(scene.lines[0]), line_label_center(scene.lines[1])
    assert (y0 - scene.lines[0].y1) * (y1 - scene.lines[1].y1) < 0
    assert all(line.label_beside for line in scene.lines[:2])
    tree = etree.fromstring(scene_to_svg(scene).encode("utf-8"))
    assert not tree.xpath(".//*[local-name()='rect' and @fill='#FFFFFF']")
    intersects = (
        first[0] < second[0] + second[2] and second[0] < first[0] + first[2]
        and first[1] < second[1] + second[3] and second[1] < first[1] + first[3]
    )
    assert not intersects


def test_box_shows_the_c4_type_line():
    scene = build_scene(parse_diagram(fixture("container.yaml")))
    texts = {box.id: [line.text for line in box.text] for box in scene.boxes}
    assert texts["shopper"][1] == "[Person]"
    assert texts["api"][1] == "[Container: Java, Spring Boot]"
    assert texts["db"][1] == "[Database: Azure SQL]"
    assert texts["merchant"][1] == "[Software System]"


def test_caption_band_can_be_left_to_the_caller():
    diagram = parse_diagram(fixture("container.yaml"))
    with_caption = build_scene(diagram)
    without_caption = build_scene(diagram, caption=False)
    assert with_caption.caption == "Container diagram: Online shop payments platform"
    assert without_caption.caption is None
    assert with_caption.height - without_caption.height == CAPTION_HEIGHT


def test_horizontal_relation_labels_use_the_narrow_gap_width():
    from diagramforge.model import Relation

    relation = Relation(from_="a", to="b", label="Sends invoices to the merchant")
    horizontal = relation_label_lines(relation, dx=230.0, dy=0.0)
    vertical = relation_label_lines(relation, dx=0.0, dy=230.0)
    assert len(horizontal) > len(vertical)
    assert all(len(line.text) <= int(60 / (line.size * 0.55)) for line in horizontal)


# SVG


def test_svg_is_well_formed_and_contains_every_label():
    scene = build_scene(parse_diagram(fixture("container.yaml")))
    svg = scene_to_svg(scene)
    tree = etree.fromstring(svg.encode("utf-8"))
    assert tree.tag.endswith("svg")
    for text in (
        "Online shopper",
        "Payments API",
        "[Container: Java, Spring Boot]",
        "Transactions DB",
        "[Database: Azure SQL]",
        "Merchant systems",
        "[Software System]",
        "Payments platform",
        "Sends",
        "invoices to",
        "HTTPS/JSON",
    ):
        assert text in svg


def test_svg_output_is_byte_stable():
    diagram = parse_diagram(fixture("container.yaml"))
    assert scene_to_svg(build_scene(diagram)) == scene_to_svg(build_scene(diagram))


def test_relation_labels_are_drawn_after_boxes_and_circles():
    scene = build_scene(parse_diagram(fixture("container.yaml")))
    svg = scene_to_svg(scene)
    drawing = svg.split('<g class="diagram-legend">')[0]
    label = drawing.rindex("Sends")
    assert label > drawing.rindex("fill=\"#08427B\"")
    assert label > drawing.rindex("<circle")
    assert label > drawing.rindex("rx=\"6\"")


def test_svg_escapes_markup_in_labels():
    source = """
type: c4-context
elements:
  - id: team
    kind: system
    label: "R&D <team>"
    at: [0, 0]
"""
    svg = scene_to_svg(build_scene(parse_diagram(source)))
    assert "R&amp;D &lt;team&gt;" in svg
    tree = etree.fromstring(svg.encode("utf-8"))
    assert "R&D <team>" in "".join(tree.itertext())


# Markdown and checks


# Integration


# CLI
