"""Tests for native Word shapes generated from a laid-out diagram scene."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import docx
from diagramforge import build_scene, parse_diagram
from diagramforge.docx import EMU_PER_PT, add_scene_paragraph


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "diagrams"


def shapes_of(document) -> list:
    return document.element.body.xpath(".//*[local-name()='wsp']")


def shape_name(shape) -> str:
    names = shape.xpath("./*[local-name()='cNvPr']/@name")
    return names[0] if names else ""


def content_shapes(document) -> list:
    """The drawing's own shapes, without the ones that draw the legend key."""
    return [shape for shape in shapes_of(document) if not shape_name(shape).startswith("Diagram legend")]


def test_custom_geometry_text_rectangle_is_the_whole_shape():
    """A zero text rectangle squeezes a folder's or store's text into a corner in Word."""
    source = """
type: c4-container
elements:
  - id: files
    kind: container
    shape: folder
    label: Settlement files
    at: [0, 0]
  - id: blobs
    kind: container
    shape: bucket
    label: Invoices
    at: [1, 0]
"""
    scene = build_scene(parse_diagram(source), caption=False)
    document = docx.Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 500)
    rects = document.element.body.xpath(".//*[local-name()='custGeom']/*[local-name()='rect']")
    assert rects
    for rect in rects:
        assert (rect.get("l"), rect.get("t"), rect.get("r"), rect.get("b")) == ("l", "t", "r", "b")


def test_queue_marker_is_drawn_as_three_white_strokes():
    source = """
type: c4-container
elements:
  - id: events
    kind: queue
    label: Order payments
    at: [0, 0]
"""
    scene = build_scene(parse_diagram(source), caption=False)
    document = docx.Document()
    paragraph = document.add_paragraph()
    add_scene_paragraph(document, paragraph, scene, 500)

    shapes = content_shapes(document)
    assert len(shapes) == 1 + 3  # the box (with its text) and three strokes
    markers = [shape for shape in shapes if shape.xpath("./*[local-name()='cNvCnPr']")]
    assert len(markers) == 3

    # Canvas positions start at the drawing's top-left corner, which is the
    # queue box here; compare the markers with the box's own coordinates.
    queue = dataclasses.replace(scene.boxes[0], x=0.0, y=0.0)
    for marker in markers:
        geometry = marker.xpath("./*[local-name()='spPr']/*[local-name()='prstGeom']")[0]
        assert geometry.get("prst") == "straightConnector1"
        line = marker.xpath("./*[local-name()='spPr']/*[local-name()='ln']")[0]
        colour = line.xpath(".//*[local-name()='srgbClr']")[0]
        assert colour.get("val") == "FFFFFF"
        offset = min(
            float(off.get("y"))
            for off in marker.xpath("./*[local-name()='spPr']/*[local-name()='xfrm']/*[local-name()='off']")
        ) / EMU_PER_PT
        assert queue.y + queue.h / 2 - 5 <= offset <= queue.y + queue.h / 2 + 5


# Canvas and glued connectors


GLUE_SOURCE = """
type: c4-container
legend: none
elements:
  - {id: user, kind: person, label: Customer, at: [0, 0]}
  - {id: a, kind: container, label: Alpha, technology: Java, at: [1, 0]}
  - {id: c, kind: database, label: Charlie, technology: SQL, at: [1, 1]}
  - {id: d, kind: container, label: Delta, technology: Go, at: [2, 1]}
relations:
  - {from: user, to: a, label: Opens, technology: HTTPS}
  - {from: a, to: c, label: Writes, technology: JDBC}
  - {from: a, to: d, label: Calls, technology: gRPC}
"""


def _xfrm_box(shape) -> tuple:
    """A shape's position and size in points, from its xfrm."""
    off = shape.xpath("./*[local-name()='spPr']/*[local-name()='xfrm']/*[local-name()='off']")[0]
    ext = shape.xpath("./*[local-name()='spPr']/*[local-name()='xfrm']/*[local-name()='ext']")[0]
    return (
        int(off.get("x")) / EMU_PER_PT,
        int(off.get("y")) / EMU_PER_PT,
        int(ext.get("cx")) / EMU_PER_PT,
        int(ext.get("cy")) / EMU_PER_PT,
    )


def _glue_document():
    scene = build_scene(parse_diagram(GLUE_SOURCE), caption=False)
    document = docx.Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 100000)
    return scene, document


def _ids_by_name(document) -> dict:
    return {
        shape_name(shape): shape.xpath("./*[local-name()='cNvPr']/@id")[0]
        for shape in shapes_of(document)
    }


def test_diagram_is_a_canvas_with_glued_connectors():
    """Word keeps connectors glued only inside a drawing canvas."""
    scene, document = _glue_document()
    assert document.element.body.xpath(".//*[local-name()='wpc']")
    assert not document.element.body.xpath(".//*[local-name()='wgp']")
    ids = _ids_by_name(document)
    connectors = [
        shape for shape in shapes_of(document) if shape.xpath("./*[local-name()='cNvCnPr']")
    ]
    glued = {}
    for connector in connectors:
        start = connector.xpath(".//*[local-name()='stCxn']")
        end = connector.xpath(".//*[local-name()='endCxn']")
        assert bool(start) == bool(end)
        if start:
            glued[(start[0].get("id"), end[0].get("id"))] = (start[0].get("idx"), end[0].get("idx"))
    # Charlie sits beside Alpha: Alpha's right site (3) to Charlie's left (1).
    assert glued[(ids["Element a"], ids["Element c"])] == ("3", "1")
    assert (ids["Element a"], ids["Element d"]) in glued
    assert len(glued) == len(scene.lines)


def test_cylinder_lists_its_connection_sites_as_guides():
    """The preset can numbers its sites differently; the freeform lists them."""
    _, document = _glue_document()
    cylinder = next(shape for shape in shapes_of(document) if shape_name(shape) == "Element c")
    sites = cylinder.xpath(".//*[local-name()='cxnLst']/*[local-name()='cxn']/*[local-name()='pos']")
    assert [(site.get("x"), site.get("y")) for site in sites] == [
        ("hc", "t"),
        ("l", "vc"),
        ("hc", "b"),
        ("r", "vc"),
    ]
    assert not cylinder.xpath(".//*[local-name()='prstGeom']")


def test_glued_connector_runs_site_to_site():
    """A diagonal ends on the facing sides' midpoints, as in PowerPoint."""
    _, document = _glue_document()
    shapes = {shape_name(shape): shape for shape in shapes_of(document)}
    alpha = _xfrm_box(shapes["Element a"])
    delta = _xfrm_box(shapes["Element d"])
    connector = next(
        shape
        for shape in shapes_of(document)
        if shape.xpath(".//*[local-name()='endCxn'][@id=$id]", id=shapes["Element d"].xpath("./*[local-name()='cNvPr']/@id")[0])
    )
    x, y, w, h = _xfrm_box(connector)
    xfrm = connector.xpath("./*[local-name()='spPr']/*[local-name()='xfrm']")[0]
    flip_v = xfrm.get("flipV") == "1"
    start = (x, y + h if flip_v else y)
    end = (x + w, y if flip_v else y + h)
    sites_alpha = {(alpha[0] + alpha[2], alpha[1] + alpha[3] / 2), (alpha[0] + alpha[2] / 2, alpha[1] + alpha[3])}
    sites_delta = {(delta[0], delta[1] + delta[3] / 2), (delta[0] + delta[2] / 2, delta[1])}
    assert any(abs(start[0] - sx) < 0.01 and abs(start[1] - sy) < 0.01 for sx, sy in sites_alpha)
    assert any(abs(end[0] - ex) < 0.01 and abs(end[1] - ey) < 0.01 for ex, ey in sites_delta)


def test_box_text_stays_inside_the_box_and_wraps():
    """Text inside the box moves with it; wrapping stops Word shrinking the box."""
    _, document = _glue_document()
    alpha = next(shape for shape in shapes_of(document) if shape_name(shape) == "Element a")
    assert "Alpha" in "".join(alpha.xpath(".//*[local-name()='t']/text()"))
    body = alpha.xpath("./*[local-name()='bodyPr']")[0]
    assert body.get("wrap") == "square"


def _glued_connectors(document) -> list:
    return [
        shape
        for shape in shapes_of(document)
        if shape.xpath(".//*[local-name()='stCxn']")
    ]


def test_dataflow_lines_glue_to_the_ellipse_diagonal_sites():
    """Word's ellipse has eight sites, so a data flow's diagonals glue too."""
    diagram = parse_diagram((FIXTURES / "dataflow.yaml").read_text(encoding="utf-8"))
    scene = build_scene(diagram, caption=False)
    document = docx.Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 100000)
    glued = _glued_connectors(document)
    assert len(glued) == len(scene.lines)
    indices = {
        int(index)
        for shape in glued
        for index in shape.xpath(".//*[local-name()='stCxn' or local-name()='endCxn']/@idx")
    }
    assert indices <= set(range(8))


def test_swimlane_elbows_are_glued_elbow_connectors():
    """One-bend flows become Word elbow connectors glued at both ends."""
    diagram = parse_diagram((FIXTURES / "swimlane.yaml").read_text(encoding="utf-8"))
    scene = build_scene(diagram, caption=False)
    document = docx.Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 100000)
    glued = _glued_connectors(document)
    elbows = [
        shape for shape in glued
        if shape.xpath(".//*[local-name()='prstGeom'][@prst='bentConnector2']")
    ]
    assert elbows
    assert len(elbows) == sum(1 for line in scene.lines if len(line.points) == 1)
    assert len(glued) == len(scene.lines)
