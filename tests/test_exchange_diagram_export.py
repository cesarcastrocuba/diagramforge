"""Diagram exports: --to svg|png|pdf|mermaid and the Mermaid exporter (platform N R4, R6).

All content is invented.
"""

from __future__ import annotations

import glob
import re
from pathlib import Path

import pytest
from diagramforge.importers import import_mermaid
from diagramforge.mermaid_export import HEADER, diagram_to_mermaid, mermaid_dropped
from diagramforge.model import DiagramError, parse_diagram
from diagramforge.packs import get_pack


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "diagrams"
C4 = FIXTURES / "phase16" / "r1-c4.yaml"


def _model(path: Path):
    return parse_diagram(path.read_text())


def test_c4_exports_as_c4_mermaid_that_reimports():
    text = diagram_to_mermaid(_model(C4))
    assert text.startswith(HEADER)
    assert "C4Container" in text and "System_Boundary(" in text
    assert 'ContainerDb(db, "Loans store", "PostgreSQL"' in text
    imported = import_mermaid(text)
    original = _model(C4)
    assert {e.id for e in imported.diagram.elements} == {e.id for e in original.elements}
    assert len(imported.diagram.relations) == len(original.relations)


def test_sequence_exports_as_sequence_diagram_that_reimports():
    source = FIXTURES / "phase4" / "sequence.yaml"
    text = diagram_to_mermaid(_model(source))
    assert "sequenceDiagram" in text
    imported = import_mermaid(text)
    assert len(imported.diagram.messages) == len(_model(source).messages)


def test_deployment_exports_as_flowchart_with_a_subgraph_per_node():
    text = diagram_to_mermaid(_model(FIXTURES / "phase18" / "r1-bundle.yaml"))
    assert "flowchart LR" in text
    assert re.search(r'subgraph cloud\["Depot cloud"\]', text)
    assert '-->|"Routes parcel calls [HTTPS 8443]"|' in text
    # Mermaid front matter must come first.
    assert text.startswith("---\ntitle: Depot gateway\n---\n")


def test_swimlane_exports_with_a_subgraph_per_lane_and_safe_ids():
    text = diagram_to_mermaid(_model(FIXTURES / "swimlane.yaml"))
    assert 'subgraph support["Support"]' in text
    # "e" is fine; a step called "end" must not break Mermaid.
    assert "\n    end\n" not in text.replace("  end\n", "")


# The infographic and security packs, the charts, the trees and the use case diagram draw kinds
# Mermaid has no equivalent for: they say so.
NO_MERMAID = {*get_pack("infographic").types, *get_pack("security").types, "bars", "durations", "responsibility",
              "fishbone", "decision-tree", "account-hierarchy", "use-case", "pipeline", "lineage", "event-flow",
              "iam-access", "network-map", "star-schema"}


def test_every_valid_fixture_exports():
    exported = 0
    for name in sorted(glob.glob(str(FIXTURES / "**" / "*.yaml"), recursive=True)):
        if "bad" in Path(name).name:
            continue
        try:
            model = parse_diagram(Path(name).read_text())
        except Exception:  # noqa: BLE001 - fixtures of broken input
            continue
        if getattr(model, "type", None) == "infra-model":
            continue
        if getattr(model, "type", None) in NO_MERMAID:
            with pytest.raises(DiagramError, match="has no Mermaid export"):
                diagram_to_mermaid(model)
            continue
        assert diagram_to_mermaid(model).strip(), name
        exported += 1
    assert exported > 50


def test_dropped_lists_what_the_export_leaves_out():
    dropped = mermaid_dropped(_model(FIXTURES / "phase18" / "r1-bundle.yaml"))
    assert dropped[0] == "layout" and "pills" in dropped
