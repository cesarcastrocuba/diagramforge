"""Stable ids in the SVG (phase D3): one group per element, relation and boundary."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import pytest

from diagramforge.layout import build_scene
from diagramforge.model import DiagramError, parse_diagram
from diagramforge.svg import edge_ids, scene_to_svg

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams"
SVG = "{http://www.w3.org/2000/svg}"


def _scenes():
    for path in sorted(FIXTURES.rglob("*.yaml")):
        if path.name.startswith("bad-"):
            continue
        try:
            scene = build_scene(parse_diagram(path.read_text()))
        except (DiagramError, ValueError, KeyError, OSError):
            continue
        yield pytest.param(scene, id=str(path.relative_to(FIXTURES)))


SCENES = list(_scenes())


def _primitives(svg: str) -> Counter:
    """Every drawn line of the SVG except the group tags that ids add."""
    return Counter(
        line
        for line in svg.splitlines()
        if not line.startswith("<g ") and line != "</g>"
    )


def test_there_are_fixtures_to_check():
    assert len(SCENES) >= 10


@pytest.mark.parametrize("scene", SCENES)
def test_ids_only_add_groups_and_draw_the_same_shapes(scene):
    plain = scene_to_svg(scene)
    grouped = scene_to_svg(scene, ids="d1-")
    assert _primitives(grouped) == _primitives(plain)
    assert 'id="d1-' not in plain


@pytest.mark.parametrize("scene", SCENES)
def test_every_element_relation_and_boundary_has_one_unique_id(scene):
    root = ElementTree.fromstring(scene_to_svg(scene, ids="d1-"))
    groups = [g for g in root.iter(f"{SVG}g") if g.get("id")]
    ids = [g.get("id") for g in groups]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("d1-") for i in ids)
    by_class = Counter(g.get("class") for g in groups)
    assert by_class["df-node"] == len(scene.boxes)
    assert by_class["df-edge"] == len(scene.lines)
    assert by_class["df-group"] == len(scene.frames)
    known = set(ids)
    for g in root.iter(f"{SVG}g"):
        if g.get("data-df-for"):
            assert g.get("data-df-for") in known


def test_edge_ids_name_the_ends_and_count_parallel_relations():
    class Line:
        def __init__(self, source="", target=""):
            self.source, self.target = source, target

    lines = [Line("api", "db"), Line("api", "db"), Line(), Line("web app", "api")]
    assert edge_ids("v-", lines) == [
        "v-edge-api-db",
        "v-edge-api-db-2",
        "v-edge-3",
        "v-edge-web_app-api",
    ]


def test_node_groups_carry_the_model_id_and_kind():
    scene = SCENES[0].values[0]
    root = ElementTree.fromstring(scene_to_svg(scene, ids=""))
    box = scene.boxes[0]
    group = next(g for g in root.iter(f"{SVG}g") if g.get("data-df-id") == box.id and g.get("class") == "df-node")
    assert group.get("data-df-kind") == box.kind
