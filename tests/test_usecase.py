"""The UML use case diagram of the architecture pack (DG-DEC-012)."""

from __future__ import annotations

from pathlib import Path

import pytest

from diagramforge.layout import build_scene
from diagramforge.model import DiagramError, diagram_to_yaml, parse_diagram
from diagramforge.packs import pack_of
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

SOURCE = (Path(__file__).parent / "fixtures" / "diagrams" / "usecase" / "use-case.yaml").read_text(encoding="utf-8")


def test_draws_the_classic_notation():
    diagram = parse_diagram(SOURCE)
    assert pack_of("use-case") == "architecture"
    scene = build_scene(diagram)
    svg = scene_to_svg(scene)
    assert [box.shape for box in scene.boxes if box.kind == "usecase-case"] == ["ellipse"] * 5
    assert len([box for box in scene.boxes if box.kind == "usecase-actor"]) == 3
    assert scene.frames[0].label == "Order platform"
    for word in ("«include»", "«extend»", "[member pays with points]", "Payment provider"):
        assert word in svg
    assert len([line for line in scene.lines if line.dashed]) == 2
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    assert diagram_to_yaml(parse_diagram(diagram_to_yaml(diagram))) == diagram_to_yaml(diagram)
    assert svg == scene_to_svg(build_scene(parse_diagram(SOURCE)))
    for box in [*scene.boxes, *scene.labels]:
        assert 0 <= box.x and box.x + box.w <= scene.width, box


def test_exports_to_word_powerpoint_and_drawio():
    from docx import Document
    from pptx import Presentation
    from pptx.util import Inches

    from diagramforge.docx import add_scene_paragraph
    from diagramforge.drawio import scene_to_drawio
    from diagramforge.pptx import draw_scene_on_slide

    scene = build_scene(parse_diagram(SOURCE))
    document = Document()
    add_scene_paragraph(document, document.add_paragraph(), scene, 450)
    deck = Presentation()
    draw_scene_on_slide(deck.slides.add_slide(deck.slide_layouts[6]), scene, (0, 0, Inches(10), Inches(7)))
    assert "<mxfile" in scene_to_drawio(scene)


def test_rules():
    base = "type: use-case\nsystem: S\nactors: [{id: a, label: A}]\ncases: [{id: c, label: C}, {id: d, label: D}]\n"
    with pytest.raises(DiagramError, match="unknown actor"):
        parse_diagram(base + "links: [{actor: z, case: c}]\n")
    with pytest.raises(DiagramError, match="unknown use case"):
        parse_diagram(base + "relations: [{from: c, to: z, kind: include}]\n")
    with pytest.raises(DiagramError, match="itself"):
        parse_diagram(base + "relations: [{from: c, to: c, kind: include}]\n")
    with pytest.raises(DiagramError, match="extend relation"):
        parse_diagram(base + "relations: [{from: c, to: d, kind: include, condition: x}]\n")
    with pytest.raises(DiagramError, match="unique"):
        parse_diagram("type: use-case\nsystem: S\nactors: [{id: a, label: A}]\ncases: [{id: a, label: C}]\n")
    with pytest.raises(DiagramError, match="own ancestor"):
        parse_diagram("type: use-case\nsystem: S\nactors: [{id: a, label: A, parent: b}, {id: b, label: B, parent: a}]\n"
                      "cases: [{id: c, label: C}]\n")
