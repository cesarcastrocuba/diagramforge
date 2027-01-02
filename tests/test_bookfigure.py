"""YAML figures in the books: the book look, the shared manifest, and DiagramForge's look restored."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from diagramforge import bookfigure, dataflow, graphviz, infographic, layout, mindmap, swimlane

FIXTURES = Path(__file__).parent / "fixtures" / "graphviz"
YAML = (FIXTURES / "ch03-recovery.yaml").read_text(encoding="utf-8")


def _book(tmp_path: Path) -> graphviz.Book:
    book = graphviz.Book(tmp_path)
    book.src.mkdir(parents=True)
    for source in [*FIXTURES.glob("*.dot"), *FIXTURES.glob("*.yaml")]:
        shutil.copy(source, book.src)
    return book


def test_book_style_shares_the_look():
    composed = graphviz.compose((FIXTURES / "ch01-ea-purpose.dot").read_text(encoding="utf-8"), "book")
    assert 'bgcolor="transparent"' in composed
    assert f'fillcolor="{bookfigure.LOOK["accent_light"]}"' in composed  # the focal node
    assert graphviz.STYLES["book"]["accent"] == bookfigure.LOOK["accent"]
    assert graphviz.STYLES["book"]["edge"] == bookfigure.LOOK["border"]
    # The other styles keep composing exactly what they did.
    assert "fillcolor=white" in graphviz.compose((FIXTURES / "ch01-ea-purpose.dot").read_text(encoding="utf-8"))


def test_yaml_svg_uses_the_look_and_restores_diagramforge():
    before = (
        json.dumps(layout.DIAGRAM_STYLES, sort_keys=True),
        json.dumps(dataflow.DATAFLOW_STYLES, sort_keys=True),
        json.dumps(swimlane.SWIMLANE_STYLES, sort_keys=True),
        mindmap.BRANCH_TINTS,
        infographic.BRANCH_TINTS,
        swimlane.LANE_FILLS,
        dataflow.TRUST_STROKE,
    )
    drawing = bookfigure.svg(YAML)
    # A timeline is drawn plain, as the Graphviz figures: near-white panels, grey borders.
    assert f'fill="{bookfigure.LOOK["panel"]}" stroke="{bookfigure.LOOK["border"]}"' in drawing
    from diagramforge import svg as svg_module
    assert svg_module.ROUND_RADIUS == 6.0
    assert "Identity" in drawing and "restored" in drawing
    after = (
        json.dumps(layout.DIAGRAM_STYLES, sort_keys=True),
        json.dumps(dataflow.DATAFLOW_STYLES, sort_keys=True),
        json.dumps(swimlane.SWIMLANE_STYLES, sort_keys=True),
        mindmap.BRANCH_TINTS,
        infographic.BRANCH_TINTS,
        swimlane.LANE_FILLS,
        dataflow.TRUST_STROKE,
    )
    assert after == before


def test_sequence_participants_follow_the_look():
    source = (
        "type: sequence\ntitle: t\nparticipants:\n  - {id: a, kind: person, label: A}\n"
        "  - {id: b, kind: system, label: B}\nmessages:\n  - {from: a, to: b, label: call}\n"
    )
    drawing = bookfigure.svg(source)
    # Plain in print since LOOK v11: grey participants, no blue.
    assert bookfigure.LOOK["panel"] in drawing
    assert bookfigure.LOOK["accent_light"] not in drawing
    assert layout.DIAGRAM_STYLES["system"]["fill"] not in drawing


def test_yaml_in_the_manifest_without_a_renderer(tmp_path, monkeypatch):
    def fake_render(book, path, style):
        book.out.mkdir(parents=True, exist_ok=True)
        (book.out / f"{path.stem}.png").write_bytes(path.suffix.encode())
        return 640

    monkeypatch.setattr(graphviz, "render", fake_render)
    book = _book(tmp_path)
    graphviz.render_all(book, style="book")
    data = json.loads(book.manifest.read_text(encoding="utf-8"))
    assert set(data["diagrams"]) == {"ch01-ea-purpose", "ch02-operating-models", "ch03-recovery"}
    assert book.style_name() == "book" and graphviz.check_manifest(book) == []
    # A change of the look makes a YAML figure stale, not the Graphviz ones.
    monkeypatch.setitem(bookfigure.LOOK, "version", 99)
    assert graphviz.check_manifest(book) == [
        "ch03-recovery: source, composed source or PNG hash differs; render it again"
    ]


def test_two_sources_with_one_name_are_refused(tmp_path):
    book = _book(tmp_path)
    (book.src / "ch01-ea-purpose.yaml").write_text(YAML, encoding="utf-8")
    with pytest.raises(SystemExit, match="two sources share a name: ch01-ea-purpose"):
        book.sources()


@pytest.mark.skipif(shutil.which("pdftocairo") is None, reason="Poppler is not installed")
def test_real_yaml_render_is_transparent(tmp_path):
    pytest.importorskip("weasyprint")
    book = _book(tmp_path)
    width = graphviz.render(book, book.source("ch03-recovery"), "book")
    png = (book.out / "ch03-recovery.png").read_bytes()
    assert 0 < width <= graphviz.STYLES["book"]["max_width_px"]
    assert png[25] == 6 and b"pHYs" in png
    assert book.svg("ch03-recovery").startswith("<svg")


def test_titled_node_gets_a_bold_title_over_a_muted_detail():
    from diagramforge import graphviz

    text = graphviz.compose('digraph G { a [class="titled", label="Asset\\nvalue to the business"]; }', "book")
    assert '<<b>Asset</b><br/><font color="#3e4c59">value to the business</font>>' in text
    assert "class" not in text.split("node [width")[-1]


def test_book_boxes_fit_their_text():
    from diagramforge import infographic

    source = "type: cycle\ntitle: Loop\nitems:\n  - {label: Plan}\n  - {label: Do}\n  - {label: Check and act on findings}\n"
    drawn = bookfigure.scene(source)
    widths = sorted(box.w for box in drawn.boxes if box.kind == "infographic-item")
    assert widths[0] < widths[-1]
    assert infographic.FIT_TEXT is False


def test_colour_svg_keeps_the_default_palette():
    source = "type: steps\ntitle: T\nitems:\n  - label: One\n  - label: Two\n"
    plain, colour = bookfigure.svg(source), bookfigure.svg(source, colour=True)
    assert plain != colour
