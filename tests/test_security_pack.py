"""The security pack (DG-DEC-004): attack-tree, coverage-matrix and incident-timeline."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pytest

from diagramforge.layout import build_scene
from diagramforge.model import DiagramError, diagram_to_yaml, diagram_visible_text, parse_diagram
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams" / "security"
TYPES = ("attack-tree", "coverage-matrix", "incident-timeline")


def _load(name: str):
    return parse_diagram((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", TYPES)
def test_each_type_draws_checks_clean_and_round_trips(name):
    diagram = _load(name)
    assert diagram.type == name
    scene = build_scene(diagram)
    svg = scene_to_svg(scene)
    assert svg.lstrip().startswith(("<svg", "<?xml"))
    assert escape(diagram.alt, quote=False) in svg
    assert scene.legend is not None and scene.legend.items
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    again = parse_diagram(diagram_to_yaml(diagram))
    assert diagram_to_yaml(again) == diagram_to_yaml(diagram)
    for text in diagram_visible_text(diagram_to_yaml(diagram)):
        assert text


@pytest.mark.parametrize("name", TYPES)
def test_legend_none_drops_the_key(name):
    source = (FIXTURES / f"{name}.yaml").read_text(encoding="utf-8") + "legend: none\n"
    assert build_scene(parse_diagram(source)).legend is None


def test_attack_tree_writes_the_gate_and_rates_the_steps():
    scene = build_scene(_load("attack-tree"))
    gates = sorted(label.text[0].text for label in scene.labels)
    assert gates == ["AND", "OR", "OR"]
    stuffing = next(box for box in scene.boxes if box.id == "stuffing")
    assert any(text.text == "Feasibility: high" for text in stuffing.text)
    assert any(box.id == "stuffing-mitigation-2" for box in scene.boxes)


def test_attack_tree_needs_one_goal_and_known_parents():
    with pytest.raises(DiagramError, match="exactly one goal"):
        parse_diagram("type: attack-tree\nnodes:\n  - {id: a, label: A}\n  - {id: b, label: B}\n")
    with pytest.raises(DiagramError, match="not a node"):
        parse_diagram("type: attack-tree\nnodes:\n  - {id: a, label: A}\n  - {id: b, label: B, parent: c}\n")


def test_attack_tree_mitigations_belong_on_steps():
    diagram = parse_diagram(
        "type: attack-tree\nnodes:\n  - {id: a, label: A, mitigations: [M]}\n  - {id: b, label: B, parent: a}\n"
    )
    assert any(p.rule == "diagram_attack_tree_rule" and p.severity == "error" for p in check_diagram(diagram))


def test_coverage_is_written_not_only_tinted_and_counted_in_the_key():
    scene = build_scene(_load("coverage-matrix"))
    cell = next(box for box in scene.boxes if box.id == "credential-access-2")
    assert any(text.text == "T1539 · None" for text in cell.text)
    assert [item.label for item in scene.legend.items] == ["Full (2)", "Partial (1)", "None (2)"]


def test_timeline_warns_when_times_go_backwards_and_rejects_unknown_phases():
    diagram = parse_diagram(
        "type: incident-timeline\nevents:\n  - {id: a, time: '10:00', label: A}\n  - {id: b, time: '09:00', label: B}\n"
    )
    assert any(p.rule == "diagram_timeline_order" for p in check_diagram(diagram))
    with pytest.raises(DiagramError, match="not in phases"):
        parse_diagram("type: incident-timeline\nevents:\n  - {id: a, time: '10:00', label: A, phase: x}\n")


def test_timeline_draws_one_band_per_run_of_a_phase():
    scene = build_scene(_load("incident-timeline"))
    bands = [box.id for box in scene.boxes if box.kind == "timeline-phase"]
    assert bands == ["phase-detect-1", "phase-respond-3", "phase-recover-5"]


@pytest.mark.parametrize("name", TYPES)
def test_each_type_draws_as_native_powerpoint_shapes(name):
    pptx = pytest.importorskip("pptx")
    from diagramforge.pptx import draw_scene_on_slide

    deck = pptx.Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    draw_scene_on_slide(slide, build_scene(_load(name)), (0, 0, deck.slide_width, deck.slide_height))
    assert len(slide.shapes) > 5


@pytest.mark.parametrize("name", TYPES)
def test_each_type_draws_as_a_word_canvas(name):
    docx = pytest.importorskip("docx")
    from diagramforge.docx import add_scene_paragraph

    document = docx.Document()
    paragraph = document.add_paragraph()
    add_scene_paragraph(document, paragraph, build_scene(_load(name)), 450.0)
    assert "wpc" in paragraph._p.xml or "drawing" in paragraph._p.xml
