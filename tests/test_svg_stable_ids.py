"""Stable ids in the SVG (phase D3): one group per element, relation and boundary, ready to reveal."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

import pytest

from diagramforge import reveal
from diagramforge.cli import main
from diagramforge.layout import build_scene
from diagramforge.model import DiagramError, parse_diagram
from diagramforge.svg import edge_ids, scene_to_svg

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams"
CONTAINER = FIXTURES / "container.yaml"
SVG = "{http://www.w3.org/2000/svg}"


def _scenes():
    for path in sorted(FIXTURES.rglob("*.yaml")):
        if path.name.startswith("bad-"):
            continue
        try:
            scene = build_scene(parse_diagram(path.read_text(encoding="utf-8")))
        except (DiagramError, ValueError, KeyError, OSError):
            continue
        yield pytest.param(scene, id=str(path.relative_to(FIXTURES)))


SCENES = list(_scenes())


def _primitives(svg: str) -> Counter:
    """Every drawn line of the SVG except the group tags that ids add."""
    return Counter(line for line in svg.splitlines() if not line.startswith("<g ") and line != "</g>")


def _steps(svg: str) -> dict[str, int]:
    root = ElementTree.fromstring(svg)
    return {
        g.get("data-df-part") or "for:" + g.get("data-df-for", ""): int(g.get("data-df-step"))
        for g in root.iter(f"{SVG}g")
        if g.get("data-df-step") is not None
    }


def test_there_are_fixtures_to_check():
    assert len(SCENES) >= 10


@pytest.mark.parametrize("scene", SCENES)
def test_without_ids_nothing_changes_and_with_ids_only_groups_are_added(scene):
    plain = scene_to_svg(scene)
    assert scene_to_svg(scene, ids=None) == plain
    assert "data-df-" not in plain and 'class="df-' not in plain
    assert _primitives(scene_to_svg(scene, ids="d1-")) == _primitives(plain)


@pytest.mark.parametrize("scene", SCENES)
def test_every_element_relation_and_boundary_is_one_revealable_part(scene):
    svg = scene_to_svg(scene, ids="d1-")
    root = ElementTree.fromstring(svg)
    groups = [g for g in root.iter(f"{SVG}g") if g.get("id")]
    ids = [g.get("id") for g in groups]
    assert len(ids) == len(set(ids))
    assert all(i.startswith("d1-") for i in ids)
    kinds = Counter(g.get("data-df-kind") for g in groups if g.get("data-df-kind"))
    assert kinds == Counter(
        {k: v for k, v in (("node", len(scene.boxes)), ("edge", len(scene.lines)),
                           ("group", len(scene.frames))) if v}
    )
    names = {g.get("data-df-id") for g in groups if g.get("data-df-kind")}
    for g in root.iter(f"{SVG}g"):
        if g.get("data-df-for"):
            assert g.get("data-df-for") in names
    found = reveal.parts(svg)
    assert {p.name for p in found if p.kind == "node"} == {box.id for box in scene.boxes}
    assert {p.name for p in found if p.kind == "cluster"} == {frame.id for frame in scene.frames}
    assert sum(p.kind == "edge" for p in found) == len(scene.lines)


@pytest.mark.parametrize("scene", SCENES)
def test_a_relation_group_holds_only_its_line_and_arrowheads(scene):
    """MediaForge draws a relation's line from its group's own shapes, up to the first ``</g>``."""
    svg = scene_to_svg(scene, ids="")
    for match in re.finditer(r'<g [^>]*data-df-kind="edge"[^>]*>', svg):
        body = svg[match.end() : svg.index("</g>", match.end())]
        assert "<g" not in body
        assert re.search(r"<(polyline|line)\b", body)


def test_edge_ids_name_the_ends_and_count_parallel_relations():
    class Line:
        def __init__(self, source="", target=""):
            self.source, self.target = source, target

    lines = [Line("api", "db"), Line("api", "db"), Line(), Line("web app", "api")]
    assert edge_ids("v-", lines) == ["v-edge-api-db", "v-edge-api-db-2", "v-edge-3", "v-edge-web_app-api"]


def test_a_node_group_carries_its_model_id_type_and_a_persons_head():
    scene = build_scene(parse_diagram(CONTAINER.read_text(encoding="utf-8")))
    root = ElementTree.fromstring(scene_to_svg(scene, ids=""))
    shopper = next(g for g in root.iter(f"{SVG}g") if g.get("id") == "node-shopper")
    assert shopper.get("data-df-kind") == "node"
    assert shopper.get("data-df-id") == "shopper"
    assert shopper.get("data-df-type") == "person"
    assert shopper.find(f"{SVG}circle") is not None  # the head joins the person


def test_a_diagram_is_revealed_with_its_labels_and_boundary():
    svg = reveal.diagram_svg(CONTAINER.read_text(encoding="utf-8"), prefix="v1-")
    staged = reveal.stage(svg, [["shopper"], ["api"], ["db"], ["merchant"]])
    assert staged.steps == 4
    assert _steps(staged.svg) == {
        "platform": 2,  # with api, the first element inside it
        "shopper->api": 2,  # with the later of its ends
        "api->db": 3,
        "api->merchant": 4,
        "shopper": 1,
        "api": 2,
        "db": 3,
        "merchant": 4,
        "for:shopper->api": 2,  # a relation's label and pill come with it
        "for:api->db": 3,
        "for:api->merchant": 4,
        "for:platform": 2,  # the boundary's title comes with the boundary
    }


def test_an_unknown_part_of_a_diagram_lists_its_parts():
    svg = reveal.diagram_svg(CONTAINER.read_text(encoding="utf-8"))
    with pytest.raises(reveal.RevealError, match=r"no part 'ghost'.*api->db"):
        reveal.stage(svg, [["ghost"]])


def test_a_broken_diagram_is_a_reveal_error():
    with pytest.raises(reveal.RevealError):
        reveal.diagram_svg("type: c4-container\nelements: []\nrelations: [{from: a, to: b}]\n")


def test_a_nested_icon_does_not_move_its_elements_box():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
        '<g data-df-kind="group" data-df-id="zone"><rect x="100" y="100" width="100" height="100"/></g>'
        '<g data-df-kind="node" data-df-id="a"><rect x="120" y="120" width="40" height="40"/>'
        '<svg x="125" y="125" width="10" height="10" viewBox="0 0 24 24"><path d="M0,0 L24,24"/></svg></g>'
        "</svg>"
    )
    box = next(p.box for p in reveal.parts(svg) if p.name == "a")
    assert box == (120.0, 120.0, 160.0, 160.0)
    assert _steps(reveal.stage(svg, [["a"]]).svg)["zone"] == 1


def test_reveal_command_draws_a_diagram(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    assert main(["reveal", str(CONTAINER)]) == 0
    listed = capsys.readouterr().out.splitlines()
    assert "node\tshopper" in listed and "edge\tapi->db" in listed and "cluster\tplatform" in listed
    out = tmp_path / "staged.svg"
    assert main(["reveal", str(CONTAINER), "--plan", "shopper | api db", "--prefix", "f-", "-o", str(out)]) == 0
    staged = out.read_text(encoding="utf-8")
    assert 'id="f-node-api"' in staged
    assert _steps(staged)["api->db"] == 2
    assert main(["reveal", str(CONTAINER), "--plan", "ghost"]) == 1


def test_reveal_command_picks_a_markdown_block(capsys: pytest.CaptureFixture[str]):
    two = FIXTURES / "two-diagrams.md"
    assert main(["reveal", str(two)]) == 1
    assert "--block 1..2" in capsys.readouterr().err
    assert main(["reveal", str(two), "--block", "2"]) == 0
    assert capsys.readouterr().out.strip()
    assert main(["reveal", str(two), "--block", "3"]) == 1


def test_render_draws_ids_only_when_asked(tmp_path: Path):
    plain, grouped = tmp_path / "plain.svg", tmp_path / "grouped.svg"
    assert main(["render", str(CONTAINER), "-o", str(plain), "--no-source"]) == 0
    assert main(["render", str(CONTAINER), "-o", str(grouped), "--no-source", "--ids", "--prefix", "p-"]) == 0
    scene = build_scene(parse_diagram(CONTAINER.read_text(encoding="utf-8")))
    assert plain.read_text(encoding="utf-8") == scene_to_svg(scene)
    assert 'id="p-node-shopper"' in grouped.read_text(encoding="utf-8")
