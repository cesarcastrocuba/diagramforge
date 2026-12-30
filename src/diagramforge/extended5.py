"""Dispatch for the phase 5 diagram types, without touching the C4 path.

``parse_diagram``, ``check_diagram``, ``build_scene``, ``place_diagram``,
``diagram_to_yaml`` and ``diagram_visible_text`` call these functions when the
type is one of :data:`EXTENDED_TYPES`. Every model, layout and
check lives in its own module; this one only routes and serialises.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import yaml

# The security pack (DG-DEC-004): type -> (module, name stem). Each module has
# validate_<stem>_data, check_<stem>, build_<stem>_scene, place_<stem>,
# <stem>_visible_text and <stem>_to_yaml.
SECURITY_TYPES = {
    "attack-tree": ("attack_tree", "attack_tree"),
    "coverage-matrix": ("coverage_matrix", "coverage_matrix"),
    "incident-timeline": ("incident_timeline", "incident_timeline"),
}

# The infographic pack (DG-DEC-006, DG-DEC-012): twelve types sharing one module.
INFOGRAPHIC_TYPES = {name: ("infographic", "infographic") for name in (
    "steps", "cycle", "compare", "pyramid", "timeline", "stats", "funnel", "bands", "before-after", "quadrant", "radar",
    "rings")}

# The charts of the generic pack (DG-DEC-012): four types sharing one module.
CHART_TYPES = {name: ("charts", "chart") for name in ("bars", "durations", "responsibility", "fishbone")}

# Types with a module of their own, laid out the same way: the security pack, the mind map, the
# infographics and the charts.
# Trees drawn top-down (DG-DEC-012): a decision tree and a cloud account hierarchy.
TREE_TYPES = {name: ("trees", "tree") for name in ("decision-tree", "account-hierarchy")}

# The UML use case diagram of the architecture pack (DG-DEC-012).
MODULE_TYPES = {**SECURITY_TYPES, "mindmap": ("mindmap", "mindmap"), **INFOGRAPHIC_TYPES, **CHART_TYPES,
                **TREE_TYPES, "use-case": ("usecase", "usecase"),
                # One module each (DG-DEC-012): a pipeline of stages, lineage, an event flow, an IAM
                # access map, a network map and a star schema.
                "pipeline": ("pipeline", "pipeline"), "lineage": ("lineage", "lineage"),
                "event-flow": ("eventflow", "eventflow"), "iam-access": ("iamaccess", "iamaccess"),
                "network-map": ("networkmap", "networkmap"), "star-schema": ("starschema", "starschema")}

EXTENDED_TYPES = frozenset(
    {"swimlane", "dataflow", "capability-map", "units", "context-map", "layered-view", "value-stream", "class-diagram", "er-diagram", "state-machine", "module-dependencies"}
    | set(MODULE_TYPES)
)


def _security(diagram_type, pattern: str):
    """The function ``pattern`` (with ``{}`` for the stem) of a type with its own module, or None."""
    entry = MODULE_TYPES.get(diagram_type)
    if entry is None:
        return None
    from importlib import import_module

    module, stem = entry
    return getattr(import_module(f"diagramforge.{module}"), pattern.format(stem))


def validate_extended(data: Dict[str, object]):
    """Build the model for a non-C4 type from parsed YAML."""
    handler = _security(data.get("type"), "validate_{}_data")
    if handler is not None:
        return handler(data)
    if data.get("type") in ("class-diagram", "er-diagram"):
        from diagramforge.structure import validate_structure_data

        return validate_structure_data(data)
    if data.get("type") == "state-machine":
        from diagramforge.state_machine import validate_state_machine_data

        return validate_state_machine_data(data)
    if data.get("type") == "module-dependencies":
        from diagramforge.dependencies import validate_dependencies_data

        return validate_dependencies_data(data)
    if data.get("type") == "layered-view":
        from diagramforge.layered import validate_layered_data

        return validate_layered_data(data)
    if data.get("type") == "value-stream":
        from diagramforge.value_stream import validate_value_stream_data

        return validate_value_stream_data(data)
    if data.get("type") == "context-map":
        from diagramforge.context_map import validate_context_map_data

        return validate_context_map_data(data)
    if data.get("type") == "swimlane":
        from diagramforge.swimlane import validate_swimlane_data

        return validate_swimlane_data(data)
    if data.get("type") == "capability-map":
        from diagramforge.capability import validate_capability_data

        return validate_capability_data(data)
    if data.get("type") == "units":
        from diagramforge.units import validate_units_data

        return validate_units_data(data)
    from diagramforge.dataflow import validate_dataflow_data

    return validate_dataflow_data(data)


def check_extended(diagram, *, region=None):
    """Check one non-C4 diagram with its own rules."""
    handler = _security(diagram.type, "check_{}")
    if handler is not None:
        return handler(diagram)
    if diagram.type in ("class-diagram", "er-diagram"):
        from diagramforge.structure import check_structure

        return check_structure(diagram)
    if diagram.type == "state-machine":
        from diagramforge.state_machine import check_state_machine

        return check_state_machine(diagram, region=region)
    if diagram.type == "module-dependencies":
        from diagramforge.dependencies import check_dependencies

        return check_dependencies(diagram, region=region)
    if diagram.type == "layered-view":
        from diagramforge.layered import check_layered

        return check_layered(diagram)
    if diagram.type == "value-stream":
        from diagramforge.value_stream import check_value_stream

        return check_value_stream(diagram)
    if diagram.type == "context-map":
        from diagramforge.context_map import check_context_map

        return check_context_map(diagram, region=region)
    if diagram.type == "swimlane":
        from diagramforge.swimlane import check_swimlane

        return check_swimlane(diagram)
    if diagram.type == "capability-map":
        from diagramforge.capability import check_capability_map

        return check_capability_map(diagram)
    if diagram.type == "units":
        from diagramforge.units import check_units

        return check_units(diagram)
    from diagramforge.dataflow import check_dataflow

    return check_dataflow(diagram, region=region)


def scene_for_extended(diagram, caption: bool, *, region=None):
    """Lay out one non-C4 diagram as the shared ``Scene``."""
    handler = _security(diagram.type, "build_{}_scene")
    if handler is not None:
        return handler(diagram, caption)
    if diagram.type in ("class-diagram", "er-diagram"):
        from diagramforge.structure import build_structure_scene

        return build_structure_scene(diagram, caption)
    if diagram.type == "state-machine":
        from diagramforge.state_machine import build_state_machine_scene

        return build_state_machine_scene(diagram, caption, region=region)
    if diagram.type == "module-dependencies":
        from diagramforge.dependencies import build_dependencies_scene

        return build_dependencies_scene(diagram, caption, region=region)
    if diagram.type == "layered-view":
        from diagramforge.layered import build_layered_scene

        return build_layered_scene(diagram, caption)
    if diagram.type == "value-stream":
        from diagramforge.value_stream import build_value_stream_scene

        return build_value_stream_scene(diagram, caption)
    if diagram.type == "context-map":
        from diagramforge.context_map import build_context_map_scene

        return build_context_map_scene(diagram, caption, region=region)
    if diagram.type == "swimlane":
        from diagramforge.swimlane import build_swimlane_scene

        return build_swimlane_scene(diagram, caption)
    if diagram.type == "capability-map":
        from diagramforge.capability import build_capability_scene

        return build_capability_scene(diagram, caption)
    if diagram.type == "units":
        from diagramforge.units import build_units_scene

        return build_units_scene(diagram, caption, region=region)
    from diagramforge.dataflow import build_dataflow_scene

    return build_dataflow_scene(diagram, caption, region=region)


def place_extended(diagram, *, region=None):
    """Fill in the computed coordinates of a non-C4 diagram."""
    handler = _security(diagram.type, "place_{}")
    if handler is not None:
        return handler(diagram)
    if diagram.type in ("class-diagram", "er-diagram"):
        from diagramforge.structure import place_structure

        return place_structure(diagram)
    if diagram.type == "state-machine":
        from diagramforge.state_machine import place_state_machine

        return place_state_machine(diagram, region=region)
    if diagram.type == "module-dependencies":
        from diagramforge.dependencies import place_dependencies

        return place_dependencies(diagram, region=region)
    if diagram.type == "layered-view":
        from diagramforge.layered import place_layered

        return place_layered(diagram)
    if diagram.type == "value-stream":
        from diagramforge.value_stream import place_value_stream

        return place_value_stream(diagram)
    if diagram.type == "context-map":
        from diagramforge.context_map import place_context_map

        return place_context_map(diagram, region=region)
    if diagram.type == "swimlane":
        from diagramforge.swimlane import place_swimlane

        return place_swimlane(diagram)
    if diagram.type == "capability-map":
        from diagramforge.capability import place_capability_map

        return place_capability_map(diagram)
    if diagram.type == "units":
        from diagramforge.units import place_units

        return place_units(diagram)
    from diagramforge.dataflow import place_dataflow

    return place_dataflow(diagram, region=region)


def extended_visible_text(diagram) -> List[str]:
    """Everything a reader sees, for the evidence check."""
    handler = _security(diagram.type, "{}_visible_text")
    if handler is not None:
        return handler(diagram)
    if diagram.type in ("class-diagram", "er-diagram"):
        from diagramforge.structure import structure_visible_text

        return structure_visible_text(diagram)
    if diagram.type == "state-machine":
        from diagramforge.state_machine import state_machine_visible_text

        return state_machine_visible_text(diagram)
    if diagram.type == "module-dependencies":
        from diagramforge.dependencies import dependencies_visible_text

        return dependencies_visible_text(diagram)
    if diagram.type == "layered-view":
        from diagramforge.layered import layered_visible_text

        return layered_visible_text(diagram)
    if diagram.type == "value-stream":
        from diagramforge.value_stream import value_stream_visible_text

        return value_stream_visible_text(diagram)
    if diagram.type == "context-map":
        from diagramforge.context_map import context_map_visible_text

        return context_map_visible_text(diagram)
    if diagram.type == "units":
        from diagramforge.units import units_visible_text

        return units_visible_text(diagram)
    texts: List[str] = []
    if diagram.title:
        texts.append(diagram.title)
    if diagram.type == "capability-map":
        for item in diagram.capabilities:
            texts.append(item.name)
            if item.owner:
                texts.append(item.owner)
            texts.extend(item.applications)
        return texts
    if diagram.type == "swimlane":
        for lane in diagram.lanes:
            texts.append(lane.label)
        for step in diagram.steps:
            if step.label:
                texts.append(step.label)
        for flow in diagram.flows:
            if flow.label:
                texts.append(flow.label)
        return texts
    for element in diagram.elements:
        texts.append(element.label)
    for boundary in diagram.boundaries:
        texts.append(boundary.label)
    for relation in diagram.relations:
        texts.append(relation.label)
        if relation.technology:
            texts.append(f"[{relation.technology}]")
    return texts


class _ExtendedDumper(yaml.SafeDumper):
    """Block mappings and indented sequences, the hand-written diagram style."""

    def increase_indent(self, flow: bool = False, indentless: bool = False):
        return super().increase_indent(flow, False)


def extended_to_yaml(diagram, include_layout: bool = True) -> str:
    """Serialise a non-C4 diagram in a stable key order."""
    handler = _security(diagram.type, "{}_to_yaml")
    if handler is not None:
        return handler(diagram)
    if diagram.type in ("class-diagram", "er-diagram"):
        from diagramforge.structure import structure_to_yaml

        return structure_to_yaml(diagram, include_layout)
    if diagram.type == "state-machine":
        from diagramforge.state_machine import state_machine_to_yaml

        return state_machine_to_yaml(diagram, include_layout)
    if diagram.type == "module-dependencies":
        from diagramforge.dependencies import dependencies_to_yaml

        return dependencies_to_yaml(diagram, include_layout)
    if diagram.type == "layered-view":
        from diagramforge.layered import layered_to_yaml

        return layered_to_yaml(diagram)
    if diagram.type == "value-stream":
        from diagramforge.value_stream import value_stream_to_yaml

        return value_stream_to_yaml(diagram)
    if diagram.type == "context-map":
        from diagramforge.context_map import context_map_to_yaml

        return context_map_to_yaml(diagram, include_layout)
    if diagram.type == "units":
        from diagramforge.units import units_to_yaml

        return units_to_yaml(diagram)
    if diagram.type == "capability-map":
        data: Dict[str, object] = {"type": "capability-map"}
        if diagram.title:
            data["title"] = diagram.title
        if getattr(diagram, "style", None):
            data["style"] = diagram.style
        if diagram.heat_scale != "maturity":
            data["heat_scale"] = diagram.heat_scale
        if getattr(diagram, "legend", None):
            data["legend"] = diagram.legend
        if diagram.orientation != "auto":
            data["orientation"] = diagram.orientation
        entries: List[Dict[str, object]] = []
        for item in diagram.capabilities:
            entry: Dict[str, object] = {
                "id": item.id,
                "name": item.name,
                "level": item.level,
                "heat": item.heat,
            }
            if item.parent:
                entry["parent"] = item.parent
            if item.owner:
                entry["owner"] = item.owner
            if item.applications:
                entry["applications"] = list(item.applications)
            entries.append(entry)
        data["capabilities"] = entries
        return _dump(data)

    if diagram.type == "swimlane":
        data: Dict[str, object] = {"type": "swimlane"}
        if diagram.title:
            data["title"] = diagram.title
        if getattr(diagram, "style", None):
            data["style"] = diagram.style
        if include_layout and diagram.direction != "LR":
            data["direction"] = diagram.direction
        if getattr(diagram, "density", "normal") != "normal":
            data["density"] = diagram.density
        if getattr(diagram, "legend", None):
            data["legend"] = diagram.legend
        if diagram.orientation != "auto":
            data["orientation"] = diagram.orientation
        data["lanes"] = [
            {"id": lane.id, "label": lane.label} for lane in diagram.lanes
        ]
        steps: List[Dict[str, object]] = []
        for step in diagram.steps:
            item: Dict[str, object] = {
                "id": step.id,
                "lane": step.lane,
                "kind": step.kind,
            }
            if step.label:
                item["label"] = step.label
            if step.at is not None:
                item["at"] = step.at
            steps.append(item)
        data["steps"] = steps
        if diagram.flows:
            data["flows"] = [
                _flow_yaml(flow.from_, flow.to, flow.label) for flow in diagram.flows
            ]
        return _dump(data)

    data = {"type": "dataflow"}
    if diagram.title:
        data["title"] = diagram.title
    if getattr(diagram, "style", None):
        data["style"] = diagram.style
    if include_layout and diagram.layout:
        data["layout"] = diagram.layout
    if getattr(diagram, "legend", None):
        data["legend"] = diagram.legend
    if diagram.orientation != "auto":
        data["orientation"] = diagram.orientation
    data["elements"] = [
        _element_yaml(element) for element in diagram.elements
    ]
    if diagram.boundaries:
        data["boundaries"] = [
            {"id": boundary.id, "label": boundary.label, "contains": list(boundary.contains)}
            for boundary in diagram.boundaries
        ]
    if diagram.relations:
        data["relations"] = [
            _flow_yaml(relation.from_, relation.to, relation.label, relation.technology)
            for relation in diagram.relations
        ]
    return _dump(data)


def _element_yaml(element) -> Dict[str, object]:
    data: Dict[str, object] = {
        "id": element.id,
        "kind": element.kind,
        "label": element.label,
    }
    if element.at is not None:
        data["at"] = list(element.at)
    if getattr(element, "size", "normal") != "normal":
        data["size"] = element.size
    if list(getattr(element, "span", [1, 1])) != [1, 1]:
        data["span"] = list(element.span)
    return data


def _flow_yaml(
    source: str,
    target: str,
    label: Optional[str],
    technology: Optional[str] = None,
) -> Dict[str, object]:
    data: Dict[str, object] = {"from": source, "to": target}
    if label:
        data["label"] = label
    if technology:
        data["technology"] = technology
    return data


def _dump(data: Dict[str, object]) -> str:
    return yaml.dump(
        data,
        Dumper=_ExtendedDumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )


def dump_extended(data: Dict[str, object]) -> str:
    """Alias of the shared dumper, for a diagram module with its own serializer."""
    return _dump(data)
