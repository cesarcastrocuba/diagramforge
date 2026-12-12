"""The ``diagramforge`` command (DG-DEC-003): render, check, import, icons, graphviz."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from diagramforge import __version__
from diagramforge.cli import main
from diagramforge.embed import read_source
from diagramforge.icons.catalog import cache_root

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams"


def test_version(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out.strip() == f"diagramforge {__version__}"


def test_render_writes_an_svg_that_carries_its_source(tmp_path):
    source = shutil.copy(FIXTURES / "swimlane.yaml", tmp_path / "swimlane.yaml")
    assert main(["render", str(source)]) == 0
    svg = tmp_path / "swimlane.svg"
    assert svg.read_text(encoding="utf-8").startswith("<svg")
    embedded = read_source(svg)
    assert embedded is not None and embedded.text == Path(source).read_text(encoding="utf-8")


def test_render_mermaid_and_no_source(tmp_path):
    out = tmp_path / "out" / "flow.mmd"
    assert main(["render", str(FIXTURES / "swimlane.yaml"), "--to", "mermaid", "-o", str(out)]) == 0
    assert out.read_text(encoding="utf-8").strip()
    bare = tmp_path / "bare.svg"
    assert main(["render", str(FIXTURES / "swimlane.yaml"), "--no-source", "-o", str(bare)]) == 0
    assert read_source(bare) is None


def test_check_passes_a_good_diagram_and_fails_a_bad_one(capsys):
    assert main(["check", str(FIXTURES / "swimlane.yaml")]) == 0
    assert "DIAGRAMS_OK" in capsys.readouterr().out
    assert main(["check", "--json", str(FIXTURES / "bad-duplicate.yaml")]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["errors"] >= 1
    assert any(problem["severity"] == "error" for problem in report["problems"])


def test_import_round_trips_an_exported_svg(tmp_path):
    source = shutil.copy(FIXTURES / "swimlane.yaml", tmp_path / "swimlane.yaml")
    assert main(["render", str(source), "-o", str(tmp_path / "picture.svg")]) == 0
    assert main(["import", str(tmp_path / "picture.svg"), "-o", str(tmp_path / "back.yaml")]) == 0
    assert (tmp_path / "back.yaml").read_text(encoding="utf-8") == Path(source).read_text(encoding="utf-8")


def test_import_mermaid(tmp_path):
    source = shutil.copy(FIXTURES / "import" / "mermaid-flowchart.mmd", tmp_path / "swimlane.mmd")
    assert main(["import", str(source)]) == 0
    assert (tmp_path / "swimlane.yaml").read_text(encoding="utf-8").strip()


def test_icons_status_lists_the_generic_pack(capsys):
    assert main(["icons", "status", "--json"]) == 0
    rows = {row["name"]: row for row in json.loads(capsys.readouterr().out)["packs"]}
    assert rows["generic"]["committed"] is True


def test_icons_sync_of_the_committed_pack_is_a_no_op(capsys):
    assert main(["icons", "sync", "generic"]) == 0
    assert "generic" in capsys.readouterr().out


def test_graphviz_check_without_sources(tmp_path, capsys):
    assert main(["graphviz", "--check", "--root", str(tmp_path)]) == 0
    assert "DIAGRAMS_OK" in capsys.readouterr().out


def test_unknown_command_is_a_usage_error():
    with pytest.raises(SystemExit) as stop:
        main(["draw"])
    assert stop.value.code == 2


def test_icon_cache_names(monkeypatch, tmp_path):
    monkeypatch.delenv("DIAGRAMFORGE_ICON_DIR", raising=False)
    monkeypatch.delenv("DOCFORGE_ICON_DIR", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    assert cache_root() == tmp_path / "diagramforge" / "icons"
    (tmp_path / "docforge" / "icons").mkdir(parents=True)
    assert cache_root() == tmp_path / "docforge" / "icons"  # an earlier sync still counts
    monkeypatch.setenv("DOCFORGE_ICON_DIR", str(tmp_path / "old"))
    assert cache_root() == tmp_path / "old"
    monkeypatch.setenv("DIAGRAMFORGE_ICON_DIR", str(tmp_path / "new"))
    assert cache_root() == tmp_path / "new"
