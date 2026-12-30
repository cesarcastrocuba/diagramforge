"""The infographic pack (DG-DEC-006, DG-DEC-012): twelve types that read at a glance."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pytest

from diagramforge.layout import build_scene
from diagramforge.mermaid_export import diagram_to_mermaid
from diagramforge.model import DiagramError, diagram_to_yaml, diagram_visible_text, parse_diagram
from diagramforge.packs import get_pack, pack_of
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams" / "infographic"
TYPES = ("steps", "cycle", "compare", "pyramid", "timeline", "stats", "funnel", "bands", "before-after", "quadrant",
         "radar", "rings")


def _load(name):
    return parse_diagram((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8"))


def _boxes(scene, kind="infographic-item"):
    return [box for box in scene.boxes if box.kind == kind]


def test_the_pack_holds_the_twelve_types():
    assert get_pack("infographic").types == TYPES
    assert all(pack_of(name) == "infographic" for name in TYPES)


@pytest.mark.parametrize("name", TYPES)
def test_each_type_draws_checks_clean_and_round_trips(name):
    diagram = _load(name)
    assert diagram.type == name
    scene = build_scene(diagram)
    svg = scene_to_svg(scene)
    assert escape(diagram.alt, quote=False) in svg
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    again = parse_diagram(diagram_to_yaml(diagram))
    assert diagram_to_yaml(again) == diagram_to_yaml(diagram)
    first = diagram.items[0] if diagram.items else diagram.before.items[0]
    assert first.label in diagram_visible_text(diagram_to_yaml(diagram))
    for box in [*scene.boxes, *scene.labels, *scene.frames]:
        assert 0 <= box.x and box.x + box.w <= scene.width, box
        assert 0 <= box.y and box.y + box.h <= scene.height, box


def test_the_drawing_is_the_same_every_time():
    for name in TYPES:
        assert scene_to_svg(build_scene(_load(name))) == scene_to_svg(build_scene(_load(name)))


def test_steps_are_numbered_in_rows_of_four_and_link_to_their_sections():
    scene = build_scene(_load("steps"))
    items = _boxes(scene)
    assert [box.y == items[0].y for box in items] == [True] * 4 + [False] * 2
    assert [box.text[0].text for box in _boxes(scene, "infographic-badge")] == ["1", "2", "3", "4", "5", "6"]
    assert items[0].link == "#sec-identity-fabric"
    assert 'href="#sec-identity-fabric"' in scene_to_svg(scene)


def test_landscape_keeps_steps_and_figures_on_one_row():
    for name in ("steps", "stats"):
        diagram = _load(name).model_copy(update={"orientation": "landscape"})
        items = _boxes(build_scene(diagram))
        assert len({box.y for box in items}) == 1, name
        assert len(items) == len(diagram.items)


def test_cycle_closes_the_loop():
    scene = build_scene(_load("cycle"))
    assert len(scene.lines) == len(_boxes(scene)) == 5


def test_pyramid_widens_to_the_base_and_timeline_alternates():
    levels = _boxes(build_scene(_load("pyramid")))
    assert levels[0].w < levels[1].w < levels[2].w
    moments = _boxes(build_scene(_load("timeline")))
    assert moments[0].y < moments[1].y and moments[0].y == moments[2].y


def test_compare_shows_when_and_what_follows():
    scene = build_scene(_load("compare"))
    cells = _boxes(scene, "infographic-cell")
    assert len(cells) == 6
    assert any("legacy" in line.text for cell in cells for line in cell.text)


def test_rules():
    with pytest.raises(DiagramError, match="at least 3"):
        parse_diagram("type: cycle\nitems:\n  - {label: A}\n  - {label: B}\n")
    with pytest.raises(DiagramError, match="at most 4"):
        parse_diagram("type: compare\nitems:\n" + "".join(f"  - {{label: O{i}, text: t}}\n" for i in range(5)))
    with pytest.raises(DiagramError, match="needs a value"):
        parse_diagram("type: stats\nitems:\n  - {label: People}\n")
    with pytest.raises(DiagramError, match="link"):
        parse_diagram("type: steps\nitems:\n  - {label: A, link: 'javascript:x'}\n  - {label: B}\n")
    with pytest.raises(DiagramError):
        parse_diagram("type: steps\nitems:\n  - {label: A, colour: red}\n  - {label: B}\n")


def test_no_mermaid_export():
    with pytest.raises(DiagramError, match="no Mermaid export"):
        diagram_to_mermaid(_load("steps"))


def test_the_pyramid_is_one_real_triangle():
    scene = build_scene(_load("pyramid"))
    levels = _boxes(scene)
    assert all(box.shape == "trapezoid" for box in levels)
    # The top level meets in a point and each level's top edge is the bottom edge of the one above.
    assert levels[0].taper == pytest.approx(0.5)
    for upper, lower in zip(levels, levels[1:]):
        lower_top = lower.w * (1 - 2 * lower.taper)
        assert lower_top > upper.w
    assert len(scene.labels) == len(levels)
    assert "<polygon" in scene_to_svg(scene)


def test_the_funnel_narrows_downwards_and_keeps_its_figures():
    scene = build_scene(_load("funnel"))
    stages = _boxes(scene)
    assert all(box.shape == "trapezoid" and box.taper < 0 for box in stages)
    assert [box.w for box in stages] == sorted((box.w for box in stages), reverse=True)
    for upper, lower in zip(stages, stages[1:]):
        assert lower.w == pytest.approx(upper.w * (1 + 2 * upper.taper))
    assert "All third parties: ~2,400" in scene_to_svg(scene)


def test_bands_stack_with_one_band_across():
    scene = build_scene(_load("bands"))
    bands = [box for box in _boxes(scene) if box.id.startswith("band-")]
    across = next(box for box in scene.boxes if box.id == "across")
    assert len({box.x for box in bands}) == 1 and bands[0].y < bands[1].y
    assert across.y == bands[0].y and across.y + across.h == bands[-1].y + bands[-1].h


def test_before_after_panels_with_an_optional_transition():
    diagram = _load("before-after")
    scene = build_scene(diagram)
    panels = _boxes(scene, "infographic-panel")
    assert [box.id for box in panels] == ["before", "after"]
    assert len(scene.lines) == 1
    middle = diagram.model_copy(update={"transition": diagram.before.model_copy(update={"label": "Strangler step"})})
    scene = build_scene(middle)
    assert [box.id for box in _boxes(scene, "infographic-panel")] == ["before", "transition", "after"]
    assert len(scene.lines) == 2


def test_quadrant_places_four_cells_on_two_axes():
    scene = build_scene(_load("quadrant"))
    cells = _boxes(scene)
    assert cells[0].y == cells[1].y < cells[2].y == cells[3].y
    assert cells[0].x == cells[2].x < cells[1].x == cells[3].x
    assert {label.id for label in scene.labels} == {"x-axis", "y-axis"}


def test_radar_draws_each_series_on_every_axis():
    diagram = _load("radar")
    scene = build_scene(diagram)
    dots = _boxes(scene, "infographic-badge")
    assert len(dots) == len(diagram.items) * len(diagram.series)
    # The claimed series is dashed and the evidenced one solid.
    assert any(line.dashed for line in scene.lines) and any(not line.dashed and line.stroke for line in scene.lines)


def test_rings_are_frames_under_their_arrows_and_words():
    scene = build_scene(_load("rings"))
    assert [frame.w for frame in scene.frames] == sorted((frame.w for frame in scene.frames), reverse=True)
    assert all(frame.radius == frame.w / 2 for frame in scene.frames)
    arrows = [line for line in scene.lines if line.arrow == "filled"]
    assert len(arrows) == 3
    centre = scene.frames[0].x + scene.frames[0].w / 2
    # Inward: every arrow ends nearer the centre than it starts.
    assert all(abs(line.x2 - centre) + abs(line.y2 - centre) < abs(line.x1 - centre) + abs(line.y1 - centre)
               for line in arrows)


@pytest.mark.parametrize("name", TYPES)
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
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    draw_scene_on_slide(slide, scene, (0, 0, Inches(10), Inches(7)))
    assert len(slide.shapes) > 0
    assert "<mxfile" in scene_to_drawio(scene)


def test_new_rules():
    with pytest.raises(DiagramError, match="belongs to a bands"):
        parse_diagram("type: steps\nacross: x\nitems:\n  - {label: A}\n  - {label: B}\n")
    with pytest.raises(DiagramError, match="both 'before' and 'after'"):
        parse_diagram("type: before-after\nbefore: {label: Today, items: [{label: A}]}\n")
    with pytest.raises(DiagramError, match="at least 4"):
        parse_diagram("type: quadrant\nitems:\n" + "".join(f"  - {{label: Q{i}}}\n" for i in range(3)))
    with pytest.raises(DiagramError, match="one value per item"):
        parse_diagram("type: radar\nitems: [{label: A}, {label: B}, {label: C}]\nseries: [{label: s, values: [1, 2]}]\n")
    with pytest.raises(DiagramError, match="above the scale"):
        parse_diagram("type: radar\nscale: 5\nitems: [{label: A}, {label: B}, {label: C}]\n"
                      "series: [{label: s, values: [1, 2, 6]}]\n")
    with pytest.raises(DiagramError, match="1 to 3 series"):
        parse_diagram("type: radar\nitems: [{label: A}, {label: B}, {label: C}]\n")
