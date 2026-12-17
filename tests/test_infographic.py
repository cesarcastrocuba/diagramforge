"""The infographic pack (DG-DEC-006): steps, cycle, compare, pyramid, timeline and stats."""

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
TYPES = ("steps", "cycle", "compare", "pyramid", "timeline", "stats")


def _load(name):
    return parse_diagram((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8"))


def _boxes(scene, kind="infographic-item"):
    return [box for box in scene.boxes if box.kind == kind]


def test_the_pack_holds_the_six_types():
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
    assert diagram.items[0].label in diagram_visible_text(diagram_to_yaml(diagram))
    for box in scene.boxes:
        assert 0 <= box.x and box.x + box.w <= scene.width
        assert 0 <= box.y and box.y + box.h <= scene.height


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
