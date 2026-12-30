"""Diagram packs (DG-DEC-004): every diagram type is in exactly one pack."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from diagramforge.cli import main
from diagramforge.extended5 import EXTENDED_TYPES
from diagramforge.model import DIAGRAM_TYPE_NAMES
from diagramforge.packs import PACKS, all_types, get_pack, pack_names, pack_of

# The pack names DocForge uses for its document packs, plus the infographic pack that serves its
# learning documents (DG-DEC-006) and the infrastructure and data packs of the cloud and data books
# (DG-DEC-012): a diagram pack never takes another name.
DOCFORGE_PACK_NAMES = {"generic", "architecture", "security", "curriculum", "presentation", "proposal", "infographic",
                       "infrastructure", "data"}


def test_every_type_is_in_exactly_one_pack():
    counts = Counter(all_types())
    assert [name for name, count in counts.items() if count > 1] == []
    assert set(counts) == set(DIAGRAM_TYPE_NAMES)


def test_every_dispatched_type_has_a_pack():
    assert EXTENDED_TYPES <= set(all_types())
    for diagram_type in EXTENDED_TYPES:
        assert pack_of(diagram_type) in pack_names()


def test_pack_names_follow_docforge():
    assert set(pack_names()) <= DOCFORGE_PACK_NAMES
    assert pack_names()[0] == "generic"


def test_unknown_names_say_what_exists():
    with pytest.raises(KeyError, match="generic"):
        get_pack("nope")
    with pytest.raises(KeyError):
        pack_of("nope")


def test_types_command(capsys):
    assert main(["types"]) == 0
    out = capsys.readouterr().out
    for pack in PACKS:
        assert sum(line.startswith(f"{pack.name}: ") for line in out.splitlines()) == 1
    assert main(["types", "--pack", "architecture", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["pack"] for row in rows] == ["architecture"]
    assert "c4-context" in rows[0]["types"]
    assert main(["types", "--pack", "nope"]) == 2


def test_the_docs_have_one_page_per_pack_and_the_overview_lists_every_type():
    from pathlib import Path

    docs = Path(__file__).resolve().parents[1] / "docs" / "packs"
    overview = (docs / "types.md").read_text(encoding="utf-8")
    for pack in PACKS:
        assert (docs / f"{pack.name}.md").is_file()
        assert f"({pack.name}.md)" in overview
        for diagram_type in pack.types:
            assert f"[`{diagram_type}`]({pack.name}.md#" in overview


def test_a_moved_type_names_its_new_pack():
    from diagramforge.packs import MOVED

    for diagram_type, (old, new) in MOVED.items():
        assert pack_of(diagram_type) == new
        assert diagram_type not in get_pack(old).types
