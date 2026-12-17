"""Revealing a figure step by step: parts, the plan's rules, inline SVG and the command."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from diagramforge import graphviz, reveal
from diagramforge.cli import main

FIXTURES = Path(__file__).parent / "fixtures" / "graphviz"
SVG = (FIXTURES / "reveal.svg").read_text(encoding="utf-8")


def steps_of(svg: str) -> dict[str, int]:
    return {
        part.replace("&gt;", ">"): int(step)
        for step, part in re.findall(r'data-df-step="(\d+)" data-df-part="([^"]+)"', svg)
    }


def test_parts_of_a_graphviz_figure() -> None:
    found = {(part.kind, part.name) for part in reveal.parts(SVG)}
    assert found == {
        ("cluster", "cluster_consumers"),
        ("node", "own"),
        ("node", "api"),
        ("node", "proj"),
        ("node", "an"),
        ("edge", "own->api"),
        ("edge", "api->proj"),
        ("edge", "own->an"),
    }
    edge = next(part for part in reveal.parts(SVG) if part.name == "own->an")
    assert (edge.source, edge.target) == ("own", "an")


def test_plan_rules_edges_clusters_and_unlisted_nodes() -> None:
    staged = reveal.stage(SVG, [["own"], ["api"], ["proj", "an"]])
    assert staged.steps == 3
    assert steps_of(staged.svg) == {
        "own": 1,
        "api": 2,
        "proj": 3,
        "an": 3,
        "own->api": 2,  # the later of its ends
        "api->proj": 3,
        "own->an": 3,
        "cluster_consumers": 3,  # with the first node inside it
    }


def test_unlisted_nodes_are_there_from_the_start_and_listed_edges_keep_their_step() -> None:
    staged = reveal.stage(SVG, [["api"], ["own->an", "an"]])
    steps = steps_of(staged.svg)
    assert steps["own"] == 0 and steps["proj"] == 0
    assert steps["own->an"] == 2
    assert steps["api->proj"] == 1
    assert steps["cluster_consumers"] == 0  # proj, inside it, is there from the start


def test_an_unknown_name_lists_the_parts() -> None:
    with pytest.raises(reveal.RevealError, match=r"no part 'nope'.*api->proj"):
        reveal.stage(SVG, [["nope"]])


def test_staging_only_adds_attributes() -> None:
    staged = reveal.stage(SVG, [["own"], ["api"]])
    drawn = lambda text: re.findall(r"<(?:path|polygon|ellipse|text)\b", text)  # noqa: E731
    assert drawn(staged.svg) == drawn(SVG)


def test_inline_prefixes_ids_and_drops_the_fixed_size() -> None:
    page = reveal.inline(reveal.stage(SVG, [["own"]]).svg, "fig1-")
    assert not page.startswith("<?xml") and "<!DOCTYPE" not in page and "<!--" not in page
    ids = re.findall(r' id="([^"]+)"', page)
    assert ids and all(i.startswith("fig1-") for i in ids)
    head = page[: page.index(">")]
    assert "viewBox" in head and " width=" not in head and " height=" not in head


def test_native_svg_with_stable_ids() -> None:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        '<g data-df-kind="group" data-df-id="zone"><rect x="0" y="0" width="100" height="60"/></g>'
        '<g data-df-kind="node" data-df-id="a"><rect x="10" y="10" width="20" height="20"/></g>'
        '<g data-df-kind="node" data-df-id="b"><rect x="60" y="70" width="20" height="20"/></g>'
        '<g data-df-kind="edge" data-df-id="a-b" data-df-source="a" data-df-target="b"><path d="M20,30 L70,70"/></g>'
        "</svg>"
    )
    steps = steps_of(reveal.stage(svg, [["b"], ["a"]]).svg)
    assert steps == {"zone": 2, "a": 2, "b": 1, "a-b": 2}


def test_reveal_command_lists_and_stages(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figure = tmp_path / "figure.svg"
    figure.write_text(SVG, encoding="utf-8")
    assert main(["reveal", str(figure)]) == 0
    assert "edge\town->api" in capsys.readouterr().out
    out = tmp_path / "staged.svg"
    assert main(["reveal", str(figure), "--plan", "own | api proj", "-o", str(out)]) == 0
    assert steps_of(out.read_text(encoding="utf-8"))["api->proj"] == 2
    assert main(["reveal", str(figure), "--plan", "ghost"]) == 1


@pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz is not installed")
def test_svg_draws_the_house_style() -> None:
    svg = graphviz.svg((FIXTURES / "reveal.dot").read_text(encoding="utf-8"))
    assert '<g id="node1" class="node">' in svg
    assert 'transform="scale(1 1)' in svg  # drawn in points, so the viewBox fits the drawing
    assert {part.name for part in reveal.parts(svg)} == {part.name for part in reveal.parts(SVG)}


def test_book_svg_needs_the_source(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        graphviz.Book(tmp_path).svg("missing")
