"""Diagram packs: every diagram type belongs to exactly one pack.

A pack groups the diagram types of one field, so a reader finds a type by what it is for and
the list does not grow as one flat catalogue. The pack names are the ones DocForge uses for its
document packs (``generic``, ``architecture``, ``security``), so a document and its diagrams
come from the pack of the same name; ``infographic``, ``infrastructure`` and ``data`` group the
types of a field that has no document pack of its own. Type names stay unique across packs: a diagram's YAML names
only its ``type`` and never its pack, and adding packs breaks no published diagram.

Icon packs (``diagramforge icons``) are a different thing: they hold vendor icons, not types.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DiagramPack:
    """One pack: its name, a title for pages and its diagram types in reading order."""

    name: str
    title: str
    description: str
    types: tuple[str, ...]


PACKS: tuple[DiagramPack, ...] = (
    DiagramPack(
        name="generic",
        title="Generic",
        description=(
            "Diagrams of any field: interactions, processes, data flows, unit charts, mind maps, bars against a "
            "threshold, durations on a time axis, who does what, the causes of an effect, decisions and "
            "pipelines of stages."
        ),
        types=("sequence", "swimlane", "dataflow", "units", "mindmap", "bars", "durations", "responsibility",
               "fishbone", "decision-tree", "pipeline"),
    ),
    DiagramPack(
        name="architecture",
        title="Architecture",
        description=(
            "Software, solution and enterprise architecture: C4, layers, capabilities, value streams, "
            "domains, structure, states, dependencies, use cases and event flows."
        ),
        types=(
            "c4-context",
            "c4-container",
            "c4-component",
            "layered-view",
            "capability-map",
            "value-stream",
            "context-map",
            "class-diagram",
            "state-machine",
            "module-dependencies",
            "use-case",
            "event-flow",
        ),
    ),
    DiagramPack(
        name="infrastructure",
        title="Infrastructure",
        description=(
            "Cloud, network and infrastructure: where software runs (with vendor icons and a current to "
            "target view), how networks connect and how accounts are organised."
        ),
        types=("deployment", "network-map", "account-hierarchy"),
    ),
    DiagramPack(
        name="data",
        title="Data",
        description=(
            "Data architecture, engineering and governance: entities and their relationships, where a datum "
            "comes from, and a fact with its dimensions."
        ),
        types=("er-diagram", "lineage", "star-schema"),
    ),
    DiagramPack(
        name="security",
        title="Security",
        description=(
            "Security architecture, delivery and operations: attack trees, coverage of "
            "controls or detections, incident timelines and how an identity reaches a resource."
        ),
        types=("attack-tree", "coverage-matrix", "incident-timeline", "iam-access"),
    ),
    DiagramPack(
        name="infographic",
        title="Infographic",
        description=(
            "A few items to read at a glance: steps, a cycle, options side by side, a pyramid "
            "of levels, a timeline, key figures, a funnel, stacked bands, before and after, a two by "
            "two grid, a radar and concentric rings."
        ),
        types=("steps", "cycle", "compare", "pyramid", "timeline", "stats", "funnel", "bands", "before-after",
               "quadrant", "radar", "rings"),
    ),
)
"""Every pack, in the order the documentation shows them."""

MOVED: dict[str, tuple[str, str]] = {
    "deployment": ("architecture", "infrastructure"),
    "er-diagram": ("architecture", "data"),
}
"""Types that changed pack: type -> (old pack, new pack). The YAML is unchanged (it names only the
type); the documentation keeps a notice and a redirect at the old place."""


def pack_names() -> tuple[str, ...]:
    """The pack names, in documentation order."""
    return tuple(pack.name for pack in PACKS)


def get_pack(name: str) -> DiagramPack:
    """The pack called ``name``; ``KeyError`` names the known packs when there is none."""
    for pack in PACKS:
        if pack.name == name:
            return pack
    raise KeyError(f"unknown diagram pack '{name}'; known packs: {', '.join(pack_names())}")


def pack_of(diagram_type: str) -> str:
    """The name of the pack that holds ``diagram_type``."""
    for pack in PACKS:
        if diagram_type in pack.types:
            return pack.name
    raise KeyError(f"diagram type '{diagram_type}' is in no pack")


def all_types() -> tuple[str, ...]:
    """Every diagram type, pack by pack."""
    return tuple(diagram_type for pack in PACKS for diagram_type in pack.types)
