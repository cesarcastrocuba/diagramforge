"""Diagram exchange tests: draw.io export/import, PlantUML import, R13 image round-trips.

All fixture content is invented.
"""

from __future__ import annotations

import re

from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXCHANGE_FIXTURES = ROOT / "tests" / "fixtures" / "exchange" / "diagrams"


    # Skipped in environments without the draw.io desktop binary.


def test_r5_every_drawio_key_is_a_style_drawio_draws():
    """The keys come from draw.io's sidebars: an Azure image or an AWS resource icon."""
    import re

    from diagramforge.icons.catalog import drawio_signature, load_index

    pattern = re.compile(
        r"^(image=img/lib/azure2/[a-z_]+/[A-Za-z0-9_\-\.()]+\.svg"
        r"|shape=mxgraph\.aws4\.resourceIcon;resIcon=mxgraph\.aws4\.[a-z0-9_]+;fillColor=#[0-9A-F]{6};strokeColor=#ffffff)$"
    )
    seen = set()
    for pack in ("aws", "azure", "gcp"):
        for entry in load_index(pack):
            if entry.drawio:
                assert pattern.match(entry.drawio), entry.id
                assert drawio_signature(entry.drawio) not in seen, entry.id
                seen.add(drawio_signature(entry.drawio))
    assert len(seen) > 150


def test_r5_reverse_lookup_ignores_colours_and_label_settings():
    from diagramforge.icons.catalog import icon_for_drawio_shape

    style = (
        "sketch=0;outlineConnect=0;fontColor=#232F3E;fillColor=#123456;"
        "shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.lambda;verticalLabelPosition=bottom;"
    )
    assert icon_for_drawio_shape(style).id == "aws/lambda"
    assert icon_for_drawio_shape(
        "image;aspect=fixed;html=1;image=img/lib/azure2/compute/Kubernetes_Services.svg;"
    ).id == "azure/aks"
    assert icon_for_drawio_shape("rounded=1;whiteSpace=wrap;") is None


FOREIGN = EXCHANGE_FIXTURES / "bakery-foreign.drawio"


def _foreign_checks(result):
    d = result.diagram
    assert d.type == "deployment"
    by_label = {e.label: e for e in d.elements}
    assert by_label["Order API"].kind == "container"
    assert by_label["Order API"].technology == "Python"
    assert by_label["Order API"].description == "Takes bread orders"
    assert by_label["Orders"].kind == "database"
    assert by_label["Ovens"].icon == "azure/aks"
    assert by_label["Baker"].kind == "person"
    assert by_label["Flour supplier"].kind == "container"
    assert any("ellipse" in note for note in result.notes)
    assert any("Zk3-10" in note for note in result.notes)  # an edge into a frame
    (node,) = d.nodes
    assert node.label == "Bakery cloud"
    assert {by_label[name].id for name in ("Order API", "Orders", "Ovens")} == set(node.contains)
    places = {e.label: tuple(e.at) for e in d.elements}
    assert places["Order API"][0] == places["Orders"][0]  # same row
    assert places["Order API"][1] < places["Orders"][1]
    assert places["Baker"][1] == places["Flour supplier"][1]  # same column
    relation = next(r for r in d.relations if r.label == "Places orders")
    assert relation.technology == "HTTPS"


def test_r9_a_foreign_drawio_file_is_read_from_what_it_draws():
    from diagramforge.importers import import_file

    _foreign_checks(import_file(FOREIGN))


def test_r9_a_compressed_page_is_inflated(tmp_path: Path):
    import base64
    import re
    import zlib
    from urllib.parse import quote

    from diagramforge.importers import import_file

    text = FOREIGN.read_text(encoding="utf-8")
    model = re.search(r"<mxGraphModel.*</mxGraphModel>", text, re.S).group(0)
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = base64.b64encode(packer.compress(quote(model).encode()) + packer.flush()).decode()
    compressed = tmp_path / "bakery.drawio"
    compressed.write_text(
        f'<mxfile><diagram id="p1" name="Bakery">{packed}</diagram></mxfile>', encoding="utf-8"
    )
    _foreign_checks(import_file(compressed))


def test_r9_a_sequence_page_is_refused(tmp_path: Path):
    from diagramforge.importers import DiagramImportError, import_file

    page = tmp_path / "seq.drawio"
    page.write_text(
        '<mxfile><diagram id="p"><mxGraphModel><root><mxCell id="0"/>'
        '<object id="1" label="" docforge_type="sequence"><mxCell parent="0"/></object>'
        "</root></mxGraphModel></diagram></mxfile>",
        encoding="utf-8",
    )
    with pytest.raises(DiagramImportError, match="sequence"):
        import_file(page)


PLANTUML = Path(__file__).parent / "fixtures" / "exchange" / "plantuml"


def test_r10_c4_plantuml_becomes_a_container_diagram():
    from diagramforge.importers import import_file

    result = import_file(PLANTUML / "bakery-c4.puml")
    d = result.diagram
    assert d.type == "c4-container"
    assert d.title == "Invented bakery orders"
    kinds = {e.id: (e.kind, e.external) for e in d.elements}
    assert kinds == {
        "baker": ("person", False),
        "order-api": ("container", False),
        "order-db": ("database", False),
        "mill": ("system", True),
    }
    assert d.boundaries[0].contains == ["order-api", "order-db"]
    assert ("order-api", "order-db", "SQL") in {(r.from_, r.to, r.technology) for r in d.relations}
    assert any("LAYOUT_LEFT_RIGHT" in note for note in result.notes)
    assert any("named arguments" in note for note in result.notes)


def test_r10_plantuml_sequence_keeps_aliases_replies_and_fragments():
    from diagramforge.importers import import_file

    result = import_file(PLANTUML / "bakery-sequence.puml")
    d = result.diagram
    assert [(p.id, p.label, p.kind) for p in d.participants] == [
        ("baker", "Baker", "person"),
        ("order-api", "Order API", "container"),
        ("order-db", "Orders", "container"),
    ]
    kinds = [(m.label, m.kind) for m in d.messages]
    assert ("Stored", "reply") in kinds
    assert ("Receipt", "reply") in kinds  # "Baker <-- orderApi" is the API's reply
    assert ("Bake now", "async") in kinds
    assert [f.kind for f in d.fragments] == ["alt"]
    assert any("else" in note for note in result.notes)


def test_r10_c4_plantuml_deployment_nodes(tmp_path: Path):
    from diagramforge.importers import import_file

    source = tmp_path / "ovens.puml"
    source.write_text(
        "@startuml\n"
        "Deployment_Node(bakeryCloud, \"Bakery cloud\", \"Invented region\") {\n"
        "  Container(ovenApi, \"Oven API\", \"Go\", \"Schedules ovens\")\n"
        "}\n"
        "Person(baker, \"Baker\")\n"
        "Rel(baker, ovenApi, \"Books an oven\")\n"
        "@enduml\n",
        encoding="utf-8",
    )
    d = import_file(source).diagram
    assert d.type == "deployment"
    assert d.nodes[0].id == "bakery-cloud"
    assert d.nodes[0].contains == ["oven-api"]


@pytest.mark.parametrize(
    "text, kind",
    [
        ("@startuml\nclass Oven\nclass Bread\nOven --> Bread\n@enduml\n", "class"),
        ("@startmindmap\n* Bakery\n@endmindmap\n", "@startmindmap"),
    ],
)
def test_r10_other_plantuml_diagrams_are_refused(tmp_path: Path, text, kind):
    from diagramforge.importers import DiagramImportError, import_file

    source = tmp_path / "other.puml"
    source.write_text(text, encoding="utf-8")
    with pytest.raises(DiagramImportError, match=kind):
        import_file(source)


def test_mermaid_participant_without_an_alias_is_read():
    from diagramforge.importers import import_mermaid

    d = import_mermaid("sequenceDiagram\nparticipant oven\nparticipant baker\noven->>baker: Ready\n").diagram
    assert [(p.id, p.label) for p in d.participants] == [("oven", "oven"), ("baker", "baker")]


FOREIGN_SVG = EXCHANGE_FIXTURES / "bakery-foreign.svg"


def test_r13_a_foreign_svg_is_read_from_its_shapes():
    from diagramforge.importers import import_file

    result = import_file(FOREIGN_SVG)
    d = result.diagram
    by_label = {e.label: e for e in d.elements}
    assert set(by_label) == {"Order API", "Orders", "Flour mill"}
    assert by_label["Order API"].technology == "Python"
    assert by_label["Orders"].kind == "database"  # the lid makes it a cylinder
    names = {e.id: e.label for e in d.elements}
    relations = {(names[r.from_], names[r.to]): (r.label, r.technology) for r in d.relations}
    assert relations[("Order API", "Orders")] == ("Stores", "SQL")
    # The arrowhead sits at the API end, so the mill delivers to the API.
    assert relations[("Flour mill", "Order API")] == ("Delivers flour", None)
    assert tuple(by_label["Order API"].at)[0] == tuple(by_label["Orders"].at)[0]
    assert any("polygon" in note or "path" in note for note in result.notes if "not imported" in note)


def test_r13_drawio_svg_and_png_exports_are_read_through_r9(tmp_path: Path):
    from html import escape as html_escape
    from urllib.parse import quote

    from diagramforge.embed import PNG_SIGNATURE, _chunk
    from diagramforge.importers import import_file

    mxfile = FOREIGN.read_text(encoding="utf-8")
    svg = tmp_path / "bakery.svg"
    svg.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" content="{html_escape(mxfile, quote=True)}" '
        'width="10" height="10"><rect x="0" y="0" width="5" height="5"/></svg>',
        encoding="utf-8",
    )
    png = tmp_path / "bakery.png"
    png.write_bytes(
        PNG_SIGNATURE + _chunk(b"IHDR", b"\x00" * 13)
        + _chunk(b"tEXt", b"mxfile\x00" + quote(mxfile).encode("latin-1")) + _chunk(b"IEND", b"")
    )
    for path in (svg, png):
        result = import_file(path)
        assert any(re.search(r"\bdraw\.io\b", note) for note in result.notes)
        _foreign_checks(result)


def test_r13_a_raster_image_without_source_stops_with_the_ways_forward(tmp_path: Path):
    from diagramforge.embed import PNG_SIGNATURE, _chunk
    from diagramforge.importers import DiagramImportError, import_file

    png = tmp_path / "whiteboard.png"
    png.write_bytes(PNG_SIGNATURE + _chunk(b"IHDR", b"\x00" * 13) + _chunk(b"IEND", b""))
    with pytest.raises(DiagramImportError) as error:
        import_file(png)
    message = str(error.value)
    assert "![...](whiteboard.png)" in message and "diagramforge compare" in message
    (tmp_path / "photo.jpg").write_bytes(b"\xff\xd8\xff")
    with pytest.raises(DiagramImportError, match="raster"):
        import_file(tmp_path / "photo.jpg")
