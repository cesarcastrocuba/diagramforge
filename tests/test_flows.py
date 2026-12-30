"""Pipeline, lineage, event flow, IAM access map, network map and star schema (DG-DEC-012)."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pytest

from diagramforge.layout import build_scene
from diagramforge.mermaid_export import diagram_to_mermaid
from diagramforge.model import DiagramError, diagram_to_yaml, diagram_visible_text, parse_diagram
from diagramforge.packs import pack_of
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams" / "flows"
PACKS = {"pipeline": "generic", "lineage": "data", "event-flow": "architecture", "iam-access": "security",
         "network-map": "infrastructure", "star-schema": "data"}


def _load(name):
    return parse_diagram((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(PACKS))
def test_each_type_draws_checks_clean_round_trips_and_stays_on_the_page(name):
    diagram = _load(name)
    assert pack_of(name) == PACKS[name]
    scene = build_scene(diagram)
    svg = scene_to_svg(scene)
    assert escape(diagram.alt, quote=False) in svg
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    text = diagram_to_yaml(diagram)
    assert diagram_to_yaml(parse_diagram(text)) == text
    for word in diagram_visible_text(text)[:6]:
        assert escape(word, quote=False) in svg, word
    for box in [*scene.boxes, *scene.labels, *scene.frames]:
        assert -0.5 <= box.x and box.x + box.w <= scene.width + 0.5, box
        assert -0.5 <= box.y and box.y + box.h <= scene.height + 0.5, box
    assert svg == scene_to_svg(build_scene(_load(name)))
    with pytest.raises(DiagramError, match="no Mermaid export"):
        diagram_to_mermaid(diagram)


@pytest.mark.parametrize("name", sorted(PACKS))
def test_each_type_exports_to_word_powerpoint_and_drawio(name):
    from docx import Document
    from pptx import Presentation
    from pptx.util import Inches

    from diagramforge.docx import add_scene_paragraph
    from diagramforge.drawio import scene_to_drawio
    from diagramforge.pptx import draw_scene_on_slide

    scene = build_scene(_load(name))
    document = Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 450)
    deck = Presentation()
    draw_scene_on_slide(deck.slides.add_slide(deck.slide_layouts[6]), scene, (0, 0, Inches(10), Inches(7)))
    assert "<mxfile" in scene_to_drawio(scene)


def test_event_flow_marks():
    scene = build_scene(_load("event-flow"))
    svg = scene_to_svg(scene)
    assert any(box.kind == "event-fanout" and box.text[0].text == "2" for box in scene.boxes)
    assert any(box.kind == "event-queue" and box.decorations for box in scene.boxes)
    assert any(frame.id == "settlement-group" for frame in scene.frames)
    assert any(frame.id == "settlement-dead-letter" for frame in scene.frames)
    assert "retry until retries are exhausted" in svg and "Consumer group: settlement" in svg


def test_lineage_gap_is_dashed_and_keyed():
    scene = build_scene(_load("lineage"))
    assert any(frame.id == "sheet" for frame in scene.frames)
    assert any(line.dashed for line in scene.lines)
    assert "not covered by automated lineage" in scene_to_svg(scene)


def test_rules():
    with pytest.raises(DiagramError, match="unknown stage"):
        parse_diagram("type: pipeline\nstages: [{id: a, label: A}, {id: b, label: B}]\nside: [{label: S, under: z}]\n")
    with pytest.raises(DiagramError, match="one way"):
        parse_diagram("type: lineage\nnodes: [{id: a, label: A}, {id: b, label: B}]\n"
                      "edges: [{from: a, to: b}, {from: b, to: a}]\n")
    with pytest.raises(DiagramError, match="unknown producer"):
        parse_diagram("type: event-flow\nproducers: [{id: p, label: P}]\n"
                      "channels: [{id: t, label: T, kind: topic, publishers: [z]}]\n"
                      "consumers: [{id: c, label: C, channel: t}]\n")
    with pytest.raises(DiagramError, match="belong to a policy"):
        parse_diagram("type: iam-access\nsteps: [{id: a, label: A, who: x}, {id: b, label: B, kind: policy}]\n")
    with pytest.raises(DiagramError, match="unknown hub function"):
        parse_diagram("type: network-map\nhub: {label: H, functions: [{label: F}]}\nspokes: [{label: S}]\n"
                      "outside: [{label: I, to: Z}]\n")
    with pytest.raises(DiagramError, match="unique"):
        parse_diagram("type: star-schema\nfact: {label: F, measures: [m], grain: g}\n"
                      "dimensions: [{label: D}, {label: D}]\n")
