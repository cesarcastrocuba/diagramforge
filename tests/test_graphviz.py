"""The books' Graphviz renderer: classic stays byte-identical, transparent keeps text on light."""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
import zlib
from pathlib import Path

import pytest

from diagramforge import graphviz

FIXTURES = Path(__file__).parent / "fixtures" / "graphviz"

# styled_source_sha256 from the Enterprise Architecture Handbook's render-manifest.json, written by
# the script this module replaces: classic must compose exactly the same text.
EA_FROZEN = {
    "ch01-ea-purpose": "87ef7f19da70fe70086e8b7b9d8a78fdbdf0c25d1c806f3bd9efa01760ee01b7",
    "ch02-operating-models": "e5df6837cd06440d07a1706824b39036cf448d0867bfbf6982bfe9c1a17e3bcb",
}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_classic_composes_what_the_books_froze():
    for name, frozen in EA_FROZEN.items():
        source = (FIXTURES / f"{name}.dot").read_text(encoding="utf-8")
        assert _sha(graphviz.compose(source, "classic")) == frozen, name


def test_transparent_keeps_text_on_light_panels():
    composed = graphviz.compose((FIXTURES / "ch02-operating-models.dot").read_text(encoding="utf-8"))
    assert 'bgcolor="transparent"' in composed
    assert 'style="rounded,dashed,filled"; fillcolor="#fafafa"' in composed
    assert 'label="Centralized"' in composed  # cluster labels stay plain text on the panel
    assert 'c1 [label="Central EA team\\nall architects"]' in composed  # node labels too
    edge = graphviz.compose((FIXTURES / "ch01-ea-purpose.dot").read_text(encoding="utf-8"))
    assert (
        'ent->ea [style=dashed, label=<<table border="0" cellborder="0" cellspacing="0" '
        'cellpadding="2" bgcolor="#ffffff"><tr><td><font color="#333333">feedback: measures,<br/>'
        "incidents, debt</font></td></tr></table>>]"
    ) in edge
    assert "focal" not in edge and 'color="#0065b3"' in edge


def test_html_label_escapes_text():
    label = graphviz._html_label('a < b & \\"c\\"\\lend', graphviz.STYLES["transparent"])
    assert "a &lt; b &amp; \"c\"<br align=\"left\"/>end" in label


def _fake_png(path: Path, width: int) -> None:
    ihdr = struct.pack(">IIBBBBB", width, 10, 8, 6, 0, 0, 0)
    chunk = struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr
    chunk += struct.pack(">I", zlib.crc32(chunk[4:]) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk + b"IEND")


def _book(tmp_path: Path) -> graphviz.Book:
    book = graphviz.Book(tmp_path)
    book.src.mkdir(parents=True)
    for source in FIXTURES.glob("*.dot"):
        shutil.copy(source, book.src)
    return book


def test_manifest_round_trip_without_graphviz(tmp_path, monkeypatch):
    def fake_render(book, path, style):
        book.out.mkdir(parents=True, exist_ok=True)
        _fake_png(book.out / f"{path.stem}.png", 640)
        return 640

    monkeypatch.setattr(graphviz, "render", fake_render)
    book = _book(tmp_path)
    assert book.style_name() == "transparent"
    assert graphviz.render_all(book) == [(640, "ch01-ea-purpose.dot"), (640, "ch02-operating-models.dot")]
    data = json.loads(book.manifest.read_text(encoding="utf-8"))
    assert data["version"] == 3 and data["style"]["name"] == "transparent"
    assert graphviz.check_manifest(book) == []
    assert graphviz.main(["--check", "--root", str(tmp_path)]) == 0

    # A changed source is stale until it is rendered again.
    (book.src / "ch01-ea-purpose.dot").write_text("digraph G { a -> b; }\n", encoding="utf-8")
    assert graphviz.check_manifest(book) == ["ch01-ea-purpose: source, composed source or PNG hash differs; render it again"]
    graphviz.render_all(book, ["ch01-ea-purpose"])
    assert graphviz.check_manifest(book) == []

    # Switching style renders every figure and records the classic (version 2) manifest.
    graphviz.render_all(book, ["ch01-ea-purpose"], style="classic")
    data = json.loads(book.manifest.read_text(encoding="utf-8"))
    assert data["version"] == 2 and data["style"] == graphviz.STYLES["classic"] and len(data["diagrams"]) == 2
    assert book.style_name() == "classic" and graphviz.check_manifest(book) == []


def test_check_without_sources_or_manifest(tmp_path, capsys):
    assert graphviz.main(["--check", "--root", str(tmp_path)]) == 0
    assert "nothing to check" in capsys.readouterr().out
    book = _book(tmp_path)
    assert graphviz.check_manifest(book)[0].startswith("manifest unavailable")


@pytest.mark.skipif(shutil.which("dot") is None, reason="Graphviz is not installed")
def test_real_render_has_alpha(tmp_path):
    book = _book(tmp_path)
    widths = graphviz.render_all(book)
    assert all(0 < width <= 1700 for width, _ in widths)
    png = (book.out / "ch01-ea-purpose.png").read_bytes()
    assert png[25] == 6  # colour type 6: RGBA
    assert b"pHYs" in png
    assert graphviz.check_manifest(book) == []


def test_titled_wrapped_title_ends_at_empty_line():
    values = graphviz.STYLES["book"]
    one = graphviz._titled('"Title\\ndetail one\\ndetail two"', values)
    assert "<b>Title</b>" in one and "detail one<br/>detail two" in one
    two = graphviz._titled('"Confidentiality, integrity,\\navailability\\n\\nrated high"', values)
    assert "<b>Confidentiality, integrity,<br/>availability</b>" in two
    assert ">rated high</font>" in two
    only = graphviz._titled('"Authenticity,\\nprivacy\\n"', values)
    assert only == "<<b>Authenticity,<br/>privacy</b>>"


def test_web_style_is_the_colour_copy(tmp_path):
    web = graphviz.STYLES["web"]
    assert web["node_fill"] != graphviz.STYLES["book"]["node_fill"]
    # Every colour comes from the palette: the note pair for nodes, the accent for the focal node.
    assert [web["node_fill"], web["node_border"]] == graphviz.WEB_PALETTE["note"]
    other = graphviz.web_style({"note": ["#ffffff", "#123456"], "accent": "#000000"})
    assert other["node_border"] == "#123456" and other["accent"] == "#000000"
    assert other["palette"]["tip"] == graphviz.WEB_PALETTE["tip"]
    composed = graphviz.compose('digraph { a [class="titled", label="T\\nd"]; b [shape=diamond]; }', "web")
    assert web["title_text"] in composed and web["diamond_border"] in composed
    book = graphviz.Book(tmp_path, web=True)
    assert book.out == tmp_path / "assets/diagrams/rendered-web"
