"""``diagramforge report``, ``layout`` and ``icons list|show``: what DocForge's CLI did alone."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import jsonschema

from diagramforge.cli import main
from diagramforge.report import REPORT_SCHEMA

FIXTURES = Path(__file__).parent / "fixtures" / "diagrams"
PHASE18 = FIXTURES / "phase18"
SCHEMA = json.loads(REPORT_SCHEMA.read_text(encoding="utf-8"))
UNPLACED = """\
type: c4-container
title: Orders
layout: grid
elements:
  - id: web  # the shop
    kind: container
    label: Web shop
  - {id: api, kind: container, label: Orders API}
relations:
  - {from: web, to: api, label: Sends orders to}
"""


def test_report_json_follows_the_packaged_schema(capsys):
    assert main(["report", str(PHASE18 / "r1-bundle.yaml"), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    jsonschema.validate(data, SCHEMA)
    entry = data["diagrams"][0]
    assert entry["line"] == 1 and entry["crossings"] == 0 and entry["pills_hidden"] == 0


def test_report_against_a_baseline_shows_each_change(tmp_path, capsys):
    saved = tmp_path / "before.json"
    assert main(["report", str(PHASE18 / "r1-no-bundle.yaml"), "--json"]) == 0
    saved.write_text(capsys.readouterr().out, encoding="utf-8")
    assert main(["report", str(PHASE18 / "r3-spacing-auto.yaml"), "--json", "--baseline", str(saved)]) == 0
    data = json.loads(capsys.readouterr().out)
    jsonschema.validate(data, SCHEMA)
    assert "delta" in data["diagrams"][0]
    assert main(["report", str(PHASE18 / "r3-spacing-auto.yaml"), "--baseline", str(saved)]) == 0
    assert re.search(r"line length: [0-9.]+ \([+-]", capsys.readouterr().out)


def test_report_reads_every_block_of_a_markdown_file(tmp_path, capsys):
    draft = tmp_path / "draft.md"
    draft.write_text("# Draft\n\n```diagram\n" + UNPLACED + "```\n\nText.\n\n```diagram\n"
                     + (PHASE18 / "r1-bundle.yaml").read_text(encoding="utf-8") + "```\n",
                     encoding="utf-8")
    assert main(["report", str(draft), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    jsonschema.validate(data, SCHEMA)
    assert [entry["line"] for entry in data["diagrams"]] == [3, 18]


def test_report_skips_a_broken_diagram_and_fails(capsys):
    assert main(["report", str(FIXTURES / "bad-syntax.yaml")]) == 1
    assert "bad-syntax.yaml:1:" in capsys.readouterr().err


def test_layout_prints_every_computed_cell(tmp_path, capsys):
    source = tmp_path / "orders.yaml"
    source.write_text(UNPLACED, encoding="utf-8")
    assert main(["layout", str(source)]) == 0
    printed = capsys.readouterr().out
    assert printed.count("at:") == 2 and "layout:" not in printed
    assert source.read_text(encoding="utf-8") == UNPLACED


def test_layout_suggest_keeps_comments_and_write_saves(tmp_path, capsys):
    source = tmp_path / "orders.yaml"
    source.write_text(UNPLACED, encoding="utf-8")
    assert main(["layout", str(source), "--suggest"]) == 0
    suggested = capsys.readouterr().out
    assert "# the shop" in suggested and suggested.count("at: [") == 2
    assert source.read_text(encoding="utf-8") == UNPLACED
    assert main(["layout", str(source), "--suggest", "--write"]) == 0
    assert source.read_text(encoding="utf-8") == suggested
    assert main(["layout", str(source), "--suggest", "--write"]) == 0
    assert "nothing to write" in capsys.readouterr().err


def test_layout_suggest_writes_into_markdown_blocks(tmp_path):
    draft = tmp_path / "draft.md"
    draft.write_text("# Draft\n\n```diagram\n" + UNPLACED + "```\n\nAfter.\n", encoding="utf-8")
    assert main(["layout", str(draft), "--suggest", "--write"]) == 0
    text = draft.read_text(encoding="utf-8")
    assert text.startswith("# Draft\n\n```diagram\n") and text.endswith("```\n\nAfter.\n")
    assert text.count("at: [") == 2


def test_layout_write_needs_suggest(tmp_path):
    source = shutil.copy(PHASE18 / "r1-bundle.yaml", tmp_path / "d.yaml")
    assert main(["layout", str(source), "--write"]) == 2


def test_check_reads_markdown_blocks_with_their_line(tmp_path, capsys):
    draft = tmp_path / "draft.md"
    draft.write_text("Intro\n\n```diagram\n" + (FIXTURES / "bad-duplicate.yaml").read_text(encoding="utf-8")
                     + "```\n", encoding="utf-8")
    assert main(["check", str(draft), "--json"]) == 1
    problems = json.loads(capsys.readouterr().out)["problems"]
    assert problems and all(problem["line"] == 3 for problem in problems)


def test_icons_list_and_show(capsys):
    assert main(["icons", "list", "generic", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)["icons"]
    assert {"id": "generic/user", "title": "User", "pack": "generic", "category": "actor",
            "synced": True} in rows
    assert main(["icons", "list", "--search", "browser"]) == 0
    assert "generic/browser" in capsys.readouterr().out
    assert main(["icons", "show", "generic/user", "--json"]) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["release"] == "1.0" and len(shown["sha256"]) == 64 and shown["width"] > 0


def test_icons_list_and_show_explain_what_is_missing(capsys):
    assert main(["icons", "list", "nope"]) == 1
    assert "unknown icon pack 'nope'" in capsys.readouterr().err
    assert main(["icons", "show", "azure/aks"]) == 1
    assert "run `diagramforge icons sync azure`" in capsys.readouterr().err
    assert main(["icons", "show", "generic/usr"]) == 1
    assert "generic/user" in capsys.readouterr().err
