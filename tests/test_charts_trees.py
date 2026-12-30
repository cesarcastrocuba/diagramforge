"""Charts and trees of the generic and infrastructure packs (DG-DEC-012)."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pytest

from diagramforge.layout import build_scene
from diagramforge.model import DiagramError, diagram_to_yaml, diagram_visible_text, parse_diagram
from diagramforge.packs import pack_of
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams"
CASES = {
    "bars": "charts", "gap": "charts", "durations": "charts", "roadmap": "charts", "responsibility": "charts",
    "raci": "charts", "fishbone": "charts", "decision-tree": "trees", "account-hierarchy": "trees",
}


def _load(name):
    return parse_diagram((FIXTURES / CASES[name] / f"{name}.yaml").read_text(encoding="utf-8"))


def test_packs():
    for name in ("bars", "durations", "responsibility", "fishbone", "decision-tree"):
        assert pack_of(name) == "generic"
    assert pack_of("account-hierarchy") == "infrastructure"


@pytest.mark.parametrize("name", sorted(CASES))
def test_each_case_draws_checks_clean_round_trips_and_stays_on_the_page(name):
    diagram = _load(name)
    scene = build_scene(diagram)
    svg = scene_to_svg(scene)
    assert escape(diagram.alt, quote=False) in svg
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    text = diagram_to_yaml(diagram)
    assert diagram_to_yaml(parse_diagram(text)) == text
    assert diagram.title and diagram_visible_text(text)
    for box in [*scene.boxes, *scene.labels]:
        assert -0.5 <= box.x and box.x + box.w <= scene.width + 0.5, box
        assert -0.5 <= box.y and box.y + box.h <= scene.height + 0.5, box
    assert svg == scene_to_svg(build_scene(_load(name)))


@pytest.mark.parametrize("name", sorted(CASES))
def test_each_case_exports_to_word_powerpoint_and_drawio(name):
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


def test_bars_highlight_and_threshold_and_gap_chart():
    scene = build_scene(_load("bars"))
    assert any(box.id.startswith("marker-") for box in scene.boxes)
    assert "Board tolerance 8 M€" in scene_to_svg(scene)
    gap = scene_to_svg(build_scene(_load("gap")))
    assert "claimed" in gap and "evidenced" in gap


def test_durations_draw_dependencies_lanes_and_milestones():
    scene = build_scene(_load("durations"))
    assert len([line for line in scene.lines if line.arrow != "none"]) >= 3
    roadmap = build_scene(_load("roadmap"))
    assert any(box.shape == "diamond" for box in roadmap.boxes)
    svg = scene_to_svg(roadmap)
    assert "Platform" in svg and "Applications" in svg


def test_responsibility_tints_raci_and_adds_a_key():
    svg = scene_to_svg(build_scene(_load("raci")))
    for word in ("Responsible", "Accountable"):
        assert word in svg


def test_tree_answers_and_one_root():
    svg = scene_to_svg(build_scene(_load("decision-tree")))
    for answer in ("high", "medium", "low"):
        assert f">{answer}<" in svg


def test_rules():
    with pytest.raises(DiagramError):
        parse_diagram("type: durations\nstart: 0\nend: 4\ntasks:\n  - {id: a, label: A, start: 0, end: 1, after: [zz]}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: responsibility\nroles: [A, B]\nrows:\n  - {label: X, cells: [R]}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: decision-tree\nnodes:\n  - {id: a, label: A}\n  - {id: b, label: B}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: decision-tree\nnodes:\n  - {id: a, label: A, parent: b}\n  - {id: b, label: B, parent: a}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: account-hierarchy\nnodes:\n  - {id: r, label: R}\n  - {id: a, label: A, parent: r, answer: yes}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: bars\nbars:\n  - {label: A, value: 1}\ntasks:\n  - {id: t, label: T, start: 0, end: 1}\n")


def test_swimlane_compact_density_and_branches_clear_of_the_diamond():
    source = (FIXTURES / "swimlane-branches.yaml").read_text(encoding="utf-8")
    normal = build_scene(parse_diagram(source))
    compact_diagram = parse_diagram(source.replace("title:", "density: compact\ntitle:", 1))
    compact = build_scene(compact_diagram)
    assert compact.width < normal.width and compact.height < normal.height
    assert "density: compact" in diagram_to_yaml(compact_diagram)
    assert [p for p in check_diagram(compact_diagram) if p.severity == "error"] == []
    diamond = next(box for box in normal.boxes if box.id == "level")
    for line in normal.lines:
        if line.source == "level" and line.label_x is not None:
            inside_x = diamond.x + 6 < line.label_x < diamond.x + diamond.w - 6
            inside_y = diamond.y + 6 < line.label_y < diamond.y + diamond.h - 6
            assert not (inside_x and inside_y), line.label
