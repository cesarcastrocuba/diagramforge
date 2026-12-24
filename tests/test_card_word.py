"""Cards drawn as native Word content: tables and paragraphs, never a picture."""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from lxml import etree

from diagramforge.card import card_visible_text, validate_card_data
from diagramforge.card_word import render_card_openxml

FIXTURES = Path(__file__).parent / "fixtures" / "cards"
SHAPES = ("reference-card", "process", "compare", "steps", "levels", "cycle", "timeline", "stats", "checklist", "case")
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def body(name: str) -> etree._Element:
    card = validate_card_data(yaml.safe_load((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8")))
    xml = render_card_openxml(card)
    namespaces = (f'xmlns:w="{WORD}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                  'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')
    return card, etree.fromstring(f"<w:body {namespaces}>{xml}</w:body>".encode())


def test_every_shape_is_well_formed_word_with_every_word_as_text():
    for name in SHAPES:
        card, root = body(name)
        assert root.findall(f"{{{WORD}}}tbl"), name
        # The only drawings are icons, drawn as vector shapes: never a picture.
        assert not root.xpath("//*[local-name()='pic' or local-name()='blip' or local-name()='pict']"), name
        written = " ".join(root.xpath("//w:t/text()", namespaces={"w": WORD}))
        for text in card_visible_text(card):
            for word in text.split():
                assert word.lower() in written.lower(), (name, word)


def test_rows_never_split_and_the_card_keeps_together():
    for name in SHAPES:
        _, root = body(name)
        rows = root.findall(f".//{{{WORD}}}tr")
        assert rows and all(r.find(f"{{{WORD}}}trPr/{{{WORD}}}cantSplit") is not None for r in rows), name
        # Tables never touch: Word would merge two adjacent tables into one.
        children = [child.tag.split("}")[1] for child in root]
        assert "tbl,tbl" not in ",".join(children), name


def test_same_card_same_xml():
    a = render_card_openxml(body("reference-card")[0])
    assert a == render_card_openxml(body("reference-card")[0])
    assert not re.search(r"<w:hyperlink", a)


def test_icons_are_vector_shapes_from_the_pack():
    from diagramforge.card import _concepts
    from diagramforge.card_word import _icon_geometry, path_commands

    for name in _concepts()[0]:
        assert "<a:cubicBezTo>" in _icon_geometry(name) or "<a:lnTo>" in _icon_geometry(name), name
    # An arc written with packed flags ("a.5.5 0 0 1 ...") ends where SVG says.
    commands = path_commands("M0 0a8 8 0 0 1 16 0")
    assert commands[-1][0] == "C" and [round(v, 6) for v in commands[-1][-1]] == [16.0, 0.0]
    _, root = body("reference-card")
    assert root.xpath("//*[local-name()='custGeom']")


def drawing(name: str, width: float = 468, height: float | None = 680):
    from diagramforge.card_word import render_card_drawing

    card = validate_card_data(yaml.safe_load((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8")))
    namespaces = (f'xmlns:w="{WORD}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                  'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')
    return card, etree.fromstring(f"<w:body {namespaces}>{render_card_drawing(card, width, height)}</w:body>".encode())


def test_the_drawing_is_word_shapes_and_text_boxes_with_every_word():
    for name in SHAPES:
        card, root = drawing(name)
        assert len(root.xpath("//*[local-name()='wgp']")) == 1, name
        assert root.xpath("//*[local-name()='wsp']"), name
        assert not root.xpath("//*[local-name()='pic' or local-name()='blip' or local-name()='pict']"), name
        written = " ".join(root.xpath("//w:t/text()", namespaces={"w": WORD}))
        for text in card_visible_text(card):
            for word in text.split():
                assert word.lower() in written.lower(), (name, word)


def test_the_drawing_fits_the_box_it_is_given():
    emu = 12700
    for name in SHAPES:
        _, root = drawing(name, 400, 500)
        extent = root.xpath("//*[local-name()='extent']")[0]
        assert int(extent.get("cx")) <= 400 * emu + 1 and int(extent.get("cy")) <= 500 * emu + 1, name


def test_same_card_same_drawing():
    for name in SHAPES:
        assert etree.tostring(drawing(name)[1]) == etree.tostring(drawing(name)[1]), name


def test_the_drawing_has_only_opaque_colours():
    for name in SHAPES:
        _, root = drawing(name)
        assert not root.xpath("//*[local-name()='alpha']"), name


def test_a_paragraph_is_one_text_box_not_one_per_line():
    from diagramforge.card import render_card_svg

    for name in SHAPES:
        card, root = drawing(name)
        lines = render_card_svg(card, "light", background=False).count("<text ")
        boxes = len(root.xpath("//*[local-name()='cNvSpPr'][@txBox='1']"))
        assert boxes < lines, name
