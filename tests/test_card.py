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
    for name in ("reference-card", "process", "compare", "steps", "levels", "cycle", "timeline", "stats", "checklist", "case"):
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


def test_one_main_block_and_shapes_by_width():
    card = load("compare")
    with pytest.raises(DiagramError, match="one main block"):
        validate_card_data({**card, "steps": load("steps")["steps"]})
    # Four options sit side by side on a screen and two by two on a book page.
    options = card["compare"]["options"]
    four = {**card, "compare": {**card["compare"], "options": options + [options[0]]}}
    wide = render_card_svg(validate_card_data(four))
    narrow = render_card_svg(validate_card_data({**four, "orientation": "portrait"}))

    def rows(svg: str) -> set:
        # Each option's header is a path tinted with its hue (two hex digits of alpha).
        return set(re.findall(r'<path d="M[\d.]+,[\d.]+ V[\d.]+ Q[\d.]+,([\d.]+) [^"]+" fill="#[0-9A-F]{6}14"', svg))

    assert len(rows(wide)) == 1 and len(rows(narrow)) == 2


def test_levels_and_steps_draw_every_item():
    levels = validate_card_data(load("levels"))
    svg = render_card_svg(levels, "dark", id_prefix="ch13")
    assert svg.count("<polygon") == len(levels.levels.items)
    steps = validate_card_data(load("steps"))
    svg = render_card_svg(steps)
    assert svg.count("<circle") >= len(steps.steps.items)
    assert "a path of" in svg and "a pyramid of" in render_card_svg(levels)


def test_cycle_timeline_stats_and_checklist_draw_every_item():
    cycle = render_card_svg(validate_card_data(load("cycle")))
    # One numbered stop on the ring and one numbered clause beside it per item.
    assert cycle.count('r="14"') == len(load("cycle")["cycle"]["items"])
    wide = validate_card_data(load("timeline"))
    narrow = validate_card_data({**load("timeline"), "orientation": "portrait", "panels": []})
    # Across the card when each moment gets 120 pt; down a numbered rail otherwise.
    assert render_card_svg(wide).count('r="8"') == 4
    stats = load("stats")
    svg = render_card_svg(validate_card_data(stats))
    assert all(f">{f['value'].split()[0]}" in svg for f in stats["stats"]["items"])
    assert stats["stats"]["measure"] in svg
    checklist = render_card_svg(validate_card_data(load("checklist")))
    assert len(re.findall(r'height="15" rx="3"[^>]*stroke-width="1.8"', checklist)) == len(load("checklist")["checklist"]["items"])
    assert render_card_svg(narrow)
    with pytest.raises(DiagramError, match="one main block"):
        check_card(validate_card_data({**load("cycle"), "checklist": load("checklist")["checklist"]}))


def test_case_tells_the_worked_example_in_its_parts():
    case = load("case")
    wide = render_card_svg(validate_card_data({**case, "panels": []}))
    narrow = render_card_svg(validate_card_data(case))
    labels = [p["label"] for p in case["case"]["items"]]
    # Side by side with arrows when each part gets 150 pt, down a rail beside the panels otherwise.
    assert wide.count("stroke-linejoin=\"round\"") == len(labels) - 1 and narrow.count('r="7"') == len(labels)
    moments = [{"when": f"Hour {n}", "text": "A step."} for n in range(1, 13)]
    timeline = validate_card_data({**load("timeline"), "timeline": {"items": moments}})
    assert render_card_svg(timeline).count("Hour 12") == 1


def test_parts_are_named_groups_and_change_nothing_else():
    for name in ("reference-card", "process", "compare", "levels"):
        for orientation in ("landscape", "portrait"):
            card = validate_card_data(dict(load(name), orientation=orientation))
            plain = render_card_svg(card, id_prefix="c")
            grouped = render_card_svg(card, id_prefix="c", parts=True)
            assert "data-part" not in plain
            stripped = re.sub(r'<g id="c-[a-z-]+" data-part="[a-z-]+">', "", grouped)
            assert stripped.replace("</g>", "") == plain.replace("</g>", ""), (name, orientation)
            found = re.findall(r'data-part="([a-z-]+)"', grouped)
            assert found[0] == "header" and "main" in found, (name, found)
            assert sorted(p for p in found if p.startswith("panel-")) == sorted(f"panel-{p.kind}" for p in card.panels)
            if card.chips:
                assert "sections" in found


def test_a_wider_page_makes_a_tall_process_card_shorter_for_its_width():
    card = validate_card_data(dict(yaml.safe_load((FIXTURES / "process.yaml").read_text(encoding="utf-8")),
                                   orientation="portrait"))

    def ratio(c):
        w, h = (float(v) for v in re.search(r'width="([\d.]+)" height="([\d.]+)"', render_card_svg(c, "light")).groups())
        return w, h / w
    narrow, wide = ratio(card), ratio(validate_card_data(dict(card.model_dump(exclude_none=True), width=900)))
    assert wide[0] == 900 and wide[1] < narrow[1]
