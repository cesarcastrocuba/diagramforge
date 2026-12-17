"""The mind map (generic pack): drawing, rules, exports and maps built from Markdown headings."""

from __future__ import annotations

from html import escape
from pathlib import Path

import pytest

from diagramforge.cli import main
from diagramforge.layout import build_scene
from diagramforge.mermaid_export import diagram_to_mermaid
from diagramforge.mindmap import outline_headings, outline_to_mindmap
from diagramforge.model import DiagramError, diagram_to_yaml, diagram_visible_text, parse_diagram
from diagramforge.packs import pack_of
from diagramforge.svg import scene_to_svg
from diagramforge.validate import check_diagram

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams" / "mindmap"


def _load():
    return parse_diagram((FIXTURES / "mindmap.yaml").read_text(encoding="utf-8"))


def _boxes(scene):
    return {box.id: box for box in scene.boxes}


def test_mindmap_draws_checks_clean_and_round_trips():
    diagram = _load()
    assert diagram.type == "mindmap"
    assert pack_of("mindmap") == "generic"
    svg = scene_to_svg(build_scene(diagram))
    assert escape(diagram.alt, quote=False) in svg
    assert [p for p in check_diagram(diagram) if p.severity == "error"] == []
    again = parse_diagram(diagram_to_yaml(diagram))
    assert diagram_to_yaml(again) == diagram_to_yaml(diagram)
    assert "Passkeys" in diagram_visible_text(diagram_to_yaml(diagram))


def test_branches_split_to_both_sides_and_keep_their_order():
    boxes = _boxes(build_scene(_load()))
    centre = boxes["identity"].x + boxes["identity"].w / 2
    right = [name for name in ("fabric", "assurance", "federation", "attacks") if boxes[name].x > centre]
    left = [name for name in ("fabric", "assurance", "federation", "attacks") if boxes[name].x < centre]
    assert right == ["fabric", "assurance"]
    assert left == ["federation", "attacks"]
    assert boxes["fabric"].y < boxes["assurance"].y
    # A sub-branch sits further out than its branch, on the same side, in the branch's colour.
    assert boxes["sources"].x > boxes["fabric"].x
    assert boxes["saml"].x < boxes["federation"].x
    assert boxes["sources"].stroke == boxes["fabric"].stroke
    assert boxes["fabric"].stroke != boxes["assurance"].stroke


def test_layout_right_and_side_choose_where_branches_go():
    source = (FIXTURES / "mindmap.yaml").read_text(encoding="utf-8")
    boxes = _boxes(build_scene(parse_diagram(source + "layout: right\n")))
    assert all(boxes[name].x > boxes["identity"].x for name in ("fabric", "federation", "attacks"))
    sided = source.replace("{id: fabric, label: The identity fabric, parent: identity}",
                           "{id: fabric, label: The identity fabric, parent: identity, side: left}")
    boxes = _boxes(build_scene(parse_diagram(sided)))
    assert boxes["fabric"].x < boxes["identity"].x
    assert boxes["assurance"].x > boxes["identity"].x


def test_no_two_nodes_overlap():
    boxes = list(build_scene(_load()).boxes)
    for index, one in enumerate(boxes):
        for two in boxes[index + 1:]:
            apart = (
                one.x + one.w <= two.x or two.x + two.w <= one.x
                or one.y + one.h <= two.y or two.y + two.h <= one.y
            )
            assert apart, (one.id, two.id)


def test_a_map_needs_one_topic_and_known_parents():
    with pytest.raises(DiagramError, match="exactly one topic"):
        parse_diagram("type: mindmap\nnodes:\n  - {id: a, label: A}\n  - {id: b, label: B}\n")
    with pytest.raises(DiagramError, match="not a node"):
        parse_diagram("type: mindmap\nnodes:\n  - {id: a, label: A}\n  - {id: b, label: B, parent: c}\n")


def test_a_deep_map_and_a_long_label_are_warned():
    nodes = ["  - {id: n0, label: Topic}"] + [
        f"  - {{id: n{i}, label: Level {i}, parent: n{i - 1}}}" for i in range(1, 6)
    ]
    nodes.append("  - {id: long, label: " + "word " * 40 + ", parent: n0}")
    diagram = parse_diagram("type: mindmap\nnodes:\n" + "\n".join(nodes) + "\n")
    rules = {(p.rule, p.severity) for p in check_diagram(diagram)}
    assert ("diagram_mindmap_rule", "warning") in rules
    assert ("diagram_text_overflow", "warning") in rules


def test_mermaid_export_is_a_native_mindmap():
    text = diagram_to_mermaid(_load())
    assert "mindmap" in text.splitlines()
    assert "  identity((Identity architecture))" in text
    assert "      saml[SAML 2.0]" in text


def test_outline_skips_code_blocks_and_callout_titles():
    headings = outline_headings((FIXTURES / "chapter.qmd").read_text(encoding="utf-8"))
    texts = [text for _level, text, _anchor in headings]
    assert "Key Takeaway" not in texts
    assert not any("Not a heading" in text for text in texts)
    assert "6.1.2 Directories, Brokers and Proxies" in texts
    assert (2, "6.2 Federation", "sec-federation") in headings


def test_outline_to_mindmap_follows_the_headings():
    diagram = outline_to_mindmap((FIXTURES / "chapter.qmd").read_text(encoding="utf-8"), depth=2)
    by_id = {node.id: node for node in diagram.nodes}
    assert by_id["sec-identity"].parent is None
    assert by_id["sec-fabric"].parent == "sec-identity"
    assert by_id["sources-of-truth"].parent == "sec-fabric"
    assert by_id["further-reading"].parent == "sec-identity"
    assert not any(node.label == "Too deep for depth 2" for node in diagram.nodes)
    assert diagram.alt and "Identity Architecture" in diagram.alt
    deeper = outline_to_mindmap((FIXTURES / "chapter.qmd").read_text(encoding="utf-8"), depth=3)
    assert any(node.label == "Too deep for depth 2" for node in deeper.nodes)


def test_several_top_headings_hang_under_the_title():
    diagram = outline_to_mindmap("# One\n\n# Two\n\n## Two a\n", title="Book")
    assert diagram.nodes[0].label == "Book"
    assert [node.parent for node in diagram.nodes[1:]] == ["book", "book", "two"]
    with pytest.raises(DiagramError, match="no headings"):
        outline_to_mindmap("Just words.\n")


def test_cli_writes_the_map(tmp_path, capsys):
    out = tmp_path / "map.yaml"
    assert main(["mindmap", str(FIXTURES / "chapter.qmd"), "--depth", "1", "-o", str(out)]) == 0
    diagram = parse_diagram(out.read_text(encoding="utf-8"))
    assert [node.id for node in diagram.nodes] == ["sec-identity", "sec-fabric", "sec-federation", "further-reading"]
    assert main(["mindmap", str(tmp_path / "missing.md")]) == 1


def test_links_and_notes_reach_the_svg():
    source = (FIXTURES / "mindmap.yaml").read_text(encoding="utf-8").replace(
        "{id: passkeys, label: Passkeys, parent: assurance}",
        '{id: passkeys, label: Passkeys, parent: assurance, link: "ch06.html#sec-passkeys", '
        'note: "Passkeys are FIDO credentials & more."}',
    )
    diagram = parse_diagram(source)
    svg = scene_to_svg(build_scene(diagram))
    assert '<a href="ch06.html#sec-passkeys" class="diagram-node" data-node="passkeys"' in svg
    assert 'data-note="Passkeys are FIDO credentials &amp; more."' in svg
    assert "<title>Passkeys are FIDO credentials &amp; more.</title>" in svg
    assert svg.count("<a ") == 1 and svg.count("</a>") == 1
    assert diagram_to_yaml(parse_diagram(diagram_to_yaml(diagram))) == diagram_to_yaml(diagram)
    # A drawing without links or notes has no wrapper at all.
    assert "diagram-node" not in scene_to_svg(build_scene(_load()))


def test_an_unsafe_link_is_an_error_and_never_drawn():
    source = (FIXTURES / "mindmap.yaml").read_text(encoding="utf-8").replace(
        "{id: passkeys, label: Passkeys, parent: assurance}",
        '{id: passkeys, label: Passkeys, parent: assurance, link: "javascript:alert(1)", note: "N"}',
    )
    diagram = parse_diagram(source)
    assert any(p.severity == "error" and "link" in p.message for p in check_diagram(diagram))
    svg = scene_to_svg(build_scene(diagram))
    assert "javascript" not in svg
    assert '<g class="diagram-node" data-node="passkeys" data-note="N">' in svg


def test_outline_links_anchors_and_notes_first_sentences():
    diagram = outline_to_mindmap(
        (FIXTURES / "chapter.qmd").read_text(encoding="utf-8"), depth=2, link_base="ch06.html"
    )
    by_id = {node.id: node for node in diagram.nodes}
    assert by_id["sec-identity"].link == "ch06.html#sec-identity"
    assert by_id["sec-identity"].note == "Intro words."
    # A subsection without an anchor links to the closest anchored heading above it.
    assert by_id["sources-of-truth"].link == "ch06.html#sec-fabric"
    assert by_id["sources-of-truth"].note == "Sources are authoritative."
    assert by_id["sec-fabric"].note is None
    plain = outline_to_mindmap((FIXTURES / "chapter.qmd").read_text(encoding="utf-8"), notes=False)
    assert all(node.link is None and node.note is None for node in plain.nodes)
