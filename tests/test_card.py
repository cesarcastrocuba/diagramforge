"""Reference cards and process cards (DG-DEC-009)."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from diagramforge.card import (
    auto_icon,
    card_visible_text,
    check_card,
    icon_path,
    render_card_svg,
    text_width,
    validate_card_data,
    wrap,
)
from diagramforge.model import DiagramError

FIXTURES = Path(__file__).parent / "fixtures" / "cards"


def load(name: str) -> dict:
    return yaml.safe_load((FIXTURES / f"{name}.yaml").read_text(encoding="utf-8"))


def test_fixtures_validate_and_render_every_text():
    for name in ("reference-card", "process"):
        card = validate_card_data(load(name))
        svg = render_card_svg(card)
        drawn = " ".join(re.findall(r">([^<]+)</text>", svg))
        drawn = drawn.replace("&amp;", "&").replace("&#x27;", "'").replace("&quot;", '"')
        for text in card_visible_text(card):
            # Every word the caller gave is on the page, whatever the line breaks (the eyebrow is upper case).
            for word in text.split():
                assert word.lower() in drawn.lower(), (name, word)


def test_same_yaml_same_svg():
    card = validate_card_data(load("reference-card"))
    assert render_card_svg(card) == render_card_svg(validate_card_data(load("reference-card")))


def test_dark_scheme_and_portrait():
    card = validate_card_data(load("reference-card"))
    light, dark = render_card_svg(card, "light"), render_card_svg(card, "dark")
    assert 'fill="#FFFFFF"/>' in light and 'fill="#0B1220"/>' in dark
    portrait = render_card_svg(validate_card_data({**load("reference-card"), "orientation": "portrait"}))
    assert 'width="640"' in portrait and 'width="1200"' in light
    assert 'id="card-light-table"' in light and 'id="ch1-dark-table"' in render_card_svg(card, "dark", id_prefix="ch1")
    with pytest.raises(DiagramError):
        render_card_svg(card, "sepia")


def test_links_wrap_rows_tiles_and_chips():
    data = load("process")
    data["phases"][0]["steps"][0]["link"] = "#sec-requirements"
    svg = render_card_svg(validate_card_data(data))
    assert '<a href="#sec-requirements" target="_top">' in svg
    data["phases"][0]["steps"][0]["link"] = "javascript:alert(1)"
    with pytest.raises(DiagramError, match="link"):
        validate_card_data(data)


def test_icons_auto_explicit_and_unknown():
    assert auto_icon("Availability") == "clock-history"
    assert auto_icon("Infrastructure and Cloud Architecture") == "cloud"
    assert auto_icon("Functional fit") is None
    assert icon_path("concepts/shield-lock") is not None
    data = load("reference-card")
    data["table"]["rows"][0]["icon"] = "no-such-icon"
    with pytest.raises(DiagramError, match="unknown concept icon"):
        validate_card_data(data)


def test_row_without_icon_gets_a_number():
    data = load("reference-card")
    data["table"]["rows"][0]["cells"][0] = "Functional fit"
    data["table"]["rows"][0]["icon"] = "auto"
    svg = render_card_svg(validate_card_data(data))
    assert 'r="8.5"' in svg


def test_structure_rules():
    data = load("reference-card")
    data["table"]["rows"][0]["cells"] = ["only one"]
    with pytest.raises(DiagramError, match="row 1 has 1 cells"):
        validate_card_data(data)
    assert check_card(validate_card_data({"type": "process", "title": "x", "phases": [
        {"label": "a", "steps": [{"label": "b"}]}]})) == []
    with pytest.raises(DiagramError, match="needs at least one phase"):
        validate_card_data({"type": "process", "title": "x"})


def test_wrap_uses_inter_widths():
    assert text_width("iiii", 10) < text_width("WWWW", 10)
    lines = wrap("Can users use the function when they need it?", 120, 10.5)
    assert len(lines) == 3
    assert all(text_width(line, 10.5) <= 120 for line in lines)
    assert wrap(None, 100, 10) == []


def test_command_writes_svg(tmp_path):
    target = tmp_path / "card.svg"
    result = subprocess.run(
        [sys.executable, "-m", "diagramforge", "card", str(FIXTURES / "process.yaml"), "-o", str(target)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert target.read_text(encoding="utf-8").startswith("<svg")
