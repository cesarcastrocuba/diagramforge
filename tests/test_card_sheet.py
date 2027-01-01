"""Cards in the book look: a chapter on a full page (DG-DEC-015)."""

import re

from lxml import etree

from diagramforge.card import card_visible_text, render_card_svg, validate_card_data
from diagramforge.card_word import render_card_drawing, render_card_openxml

SHEET = {
    "type": "reference-card", "orientation": "portrait", "look": "book", "icon": "shield-lock",
    "eyebrow": "Handbook · Chapter 1 at a glance", "title": "Foundations",
    "levels": {"items": [{"label": "Tier 1", "text": "Top"}, {"label": "Tier 2", "text": "Base"}]},
    "panels": [
        {"kind": "key", "title": "Key Takeaway", "text": "Treat security as an architecture."},
        {"kind": "takeaways", "title": "Remember", "items": ["One.", "Two.", "Three."], "columns": 2},
        {"kind": "decisions", "title": "Decisions", "entries": [
            {"title": "Choose where to place it.", "items": ["Inside", "Outside"], "note": "1.1", "link": "ch1.html#a"}]},
        {"kind": "pitfalls", "title": "Avoid", "half": True, "entries": [{"title": "The product diagram.", "text": "Describe services first."}]},
        {"kind": "checklist", "title": "Before you sign off", "half": True, "items": ["Scope is defined.", "Owner named."]},
        {"kind": "results", "title": "In the worked example (1.6)", "entries": [
            {"title": "from 38% to 91%", "text": "the share of assets with an owner"},
            {"title": "from 17 to 2", "text": "open high risks"}]},
        {"kind": "links", "title": "Standards", "entries": [{"title": "ISO/IEC 27001"}, {"note": "EA", "title": "15.1 SABSA", "link": "https://example.org/x"}]},
    ],
    "footer": "Edition 1.0.0",
}


def _y(svg: str, text: str) -> float:
    match = re.search(r'y="([\d.]+)"[^>]*>' + re.escape(text) + "<", svg)
    assert match, text
    return float(match.group(1))


def test_book_look_draws_every_panel_in_the_sober_palette():
    card = validate_card_data(SHEET)
    svg = render_card_svg(card, "light", background=False)
    etree.fromstring(svg.encode())
    for text in ("KEY TAKEAWAY", "REMEMBER", "Choose where to place it.", "Inside · Outside", "from 38% to 91%",
                 "ISO/IEC 27001", "EA · 15.1 SABSA", "Scope is defined."):
        assert text in svg
    assert "#1F2933" in svg and "#0065B3" in svg  # slate header, one blue box
    assert "#0F766E" not in svg  # none of the classic hues


def test_key_box_sits_above_the_drawing_and_half_panels_share_a_row():
    svg = render_card_svg(validate_card_data(SHEET), "light", background=False)
    assert _y(svg, "KEY TAKEAWAY") < _y(svg, "Tier 1") < _y(svg, "REMEMBER")
    assert _y(svg, "AVOID") == _y(svg, "BEFORE YOU SIGN OFF")


def test_shapes_take_the_figures_fill_in_the_book_look():
    svg = render_card_svg(validate_card_data(SHEET), "light", background=False)
    assert re.search(r'<polygon [^>]*fill="#F5F7FA" stroke="#7B8794"', svg)


def test_dark_scheme_and_parts():
    svg = render_card_svg(validate_card_data(SHEET), "dark", parts=True, id_prefix="ch1")
    for part in ("header", "panel-key", "main", "panel-decisions", "panel-pitfalls", "panel-checklist", "panel-links"):
        assert f'data-part="{part}"' in svg


def test_entries_are_visible_text_and_links_are_checked():
    texts = card_visible_text(validate_card_data(SHEET))
    assert {"Choose where to place it.", "Inside", "1.1", "Describe services first.", "open high risks"} <= set(texts)


def test_word_drawing_and_table_take_a_sheet():
    card = validate_card_data(SHEET)
    drawing = render_card_drawing(card, 470, 650)
    assert "Choose where to place it." in drawing and "wps:wsp" in drawing
    assert "Inside · Outside" in render_card_openxml(card)


def test_classic_cards_are_unchanged_by_the_book_look():
    classic = dict(SHEET, look="classic", panels=SHEET["panels"][:2])
    svg = render_card_svg(validate_card_data(classic), "light")
    assert "#0F3D3A" in svg  # the classic header
