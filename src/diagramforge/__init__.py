"""Diagrams described as YAML inside a Markdown draft.

The package parses and validates a diagram, lays it out once, and lets each
output format draw the same scene: SVG for HTML and PDF, native shapes for
PowerPoint and Word. Diagrams can also be laid out automatically and imported
from Mermaid and D2.
"""

from __future__ import annotations

from importlib import import_module
from importlib.util import find_spec
from typing import TYPE_CHECKING, Any

__version__ = "0.11.0"

if TYPE_CHECKING:
    from diagramforge.autolayout import auto_positions, place_diagram
    from diagramforge.capability import (
        Capability,
        CapabilityDiagram,
        build_capability_scene,
        check_capability_map,
    )
    from diagramforge.dataflow import DataflowDiagram, DataflowElement
    from diagramforge.deployment import (
        DeploymentDiagram,
        DeploymentNode,
        build_deployment_scene,
        check_deployment,
        deployment_positions,
        place_deployment,
    )
    from diagramforge.drawio import scene_to_drawio
    from diagramforge.importers import (
        DiagramImportError,
        ImportedDiagram,
        import_d2,
        import_file,
        import_mermaid,
    )
    from diagramforge.layout import (
        Scene,
        build_scene,
        diagram_page_orientation,
        outline_point,
        scene_min_font_size,
    )
    from diagramforge.page import (
        DEFAULT_GEOMETRY,
        DiagramFit,
        PaperGeometry,
        figure_height,
        fit_diagram,
        page_geometry_for_template,
        resolve_orientation,
    )
    from diagramforge.model import (
        Diagram,
        DiagramBlock,
        DiagramError,
        Element,
        Boundary,
        Relation,
        diagram_to_yaml,
        diagram_visible_text,
        draft_diagram_style,
        draft_icon_theme,
        find_diagram_blocks,
        layout_mode,
        parse_diagram,
        strip_diagram_blocks,
    )
    from diagramforge.sequence import (
        Fragment,
        Message,
        Participant,
        SequenceDiagram,
        build_sequence_scene,
        check_sequence,
    )
    from diagramforge.svg import scene_to_svg
    from diagramforge.swimlane import SwimlaneDiagram, SwimlaneFlow, SwimlaneLane, SwimlaneStep
    from diagramforge.validate import (
        DiagramProblem,
        bidirectional_problems,
        check_diagram,
        check_diagram_source,
        frame_label_box_problems,
    )

_HOME = {
    "autolayout": ("auto_positions", "place_diagram"),
    "capability": (
        "Capability",
        "CapabilityDiagram",
        "build_capability_scene",
        "check_capability_map",
    ),
    "dataflow": ("DataflowDiagram", "DataflowElement"),
    "deployment": (
        "DeploymentDiagram",
        "DeploymentNode",
        "build_deployment_scene",
        "check_deployment",
        "deployment_positions",
        "place_deployment",
    ),
    "drawio": ("scene_to_drawio",),
    "importers": (
        "DiagramImportError",
        "ImportedDiagram",
        "import_d2",
        "import_file",
        "import_mermaid",
    ),
    "layout": (
        "Scene",
        "build_scene",
        "diagram_page_orientation",
        "outline_point",
        "scene_min_font_size",
    ),
    "page": (
        "DEFAULT_GEOMETRY",
        "DiagramFit",
        "PaperGeometry",
        "figure_height",
        "fit_diagram",
        "page_geometry_for_template",
        "resolve_orientation",
    ),
    "model": (
        "Diagram",
        "DiagramBlock",
        "DiagramError",
        "Element",
        "Boundary",
        "Relation",
        "diagram_to_yaml",
        "diagram_visible_text",
        "draft_diagram_style",
        "draft_icon_theme",
        "find_diagram_blocks",
        "layout_mode",
        "parse_diagram",
        "strip_diagram_blocks",
    ),
    "sequence": (
        "Fragment",
        "Message",
        "Participant",
        "SequenceDiagram",
        "build_sequence_scene",
        "check_sequence",
    ),
    "svg": ("scene_to_svg",),
    "swimlane": ("SwimlaneDiagram", "SwimlaneFlow", "SwimlaneLane", "SwimlaneStep"),
    "validate": (
        "DiagramProblem",
        "bidirectional_problems",
        "check_diagram",
        "check_diagram_source",
        "frame_label_box_problems",
    ),
}
"""The module of each public name, loaded the first time the name is used."""
_MODULES = {name: module for module, names in _HOME.items() for name in names}


def __getattr__(name: str) -> Any:
    """Load a public name, or a module of the package, when it is first asked for.

    Importing the package costs almost nothing, so a caller that needs one small part of it, such
    as ``diagramforge.scaled``, does not wait for the rest.
    """
    if name in _MODULES:
        value = getattr(import_module(f"{__name__}.{_MODULES[name]}"), name)
    elif not name.startswith("_") and find_spec(f"{__name__}.{name}"):
        value = import_module(f"{__name__}.{name}")
    else:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})


__all__ = [
    "Boundary",
    "Capability",
    "CapabilityDiagram",
    "DataflowDiagram",
    "DataflowElement",
    "DeploymentDiagram",
    "DeploymentNode",
    "Diagram",
    "DiagramBlock",
    "DiagramError",
    "DiagramFit",
    "DiagramImportError",
    "DiagramProblem",
    "DEFAULT_GEOMETRY",
    "Element",
    "figure_height",
    "fit_diagram",
    "Fragment",
    "ImportedDiagram",
    "Message",
    "PaperGeometry",
    "Participant",
    "Relation",
    "Scene",
    "SequenceDiagram",
    "SwimlaneDiagram",
    "SwimlaneFlow",
    "SwimlaneLane",
    "SwimlaneStep",
    "auto_positions",
    "bidirectional_problems",
    "build_capability_scene",
    "build_deployment_scene",
    "build_scene",
    "build_sequence_scene",
    "check_capability_map",
    "check_deployment",
    "check_diagram",
    "check_diagram_source",
    "check_sequence",
    "deployment_positions",
    "diagram_page_orientation",
    "diagram_to_yaml",
    "diagram_visible_text",
    "draft_diagram_style",
    "draft_icon_theme",
    "find_diagram_blocks",
    "frame_label_box_problems",
    "import_d2",
    "import_file",
    "import_mermaid",
    "layout_mode",
    "outline_point",
    "page_geometry_for_template",
    "parse_diagram",
    "place_deployment",
    "place_diagram",
    "resolve_orientation",
    "scene_min_font_size",
    "scene_to_drawio",
    "scene_to_svg",
    "strip_diagram_blocks",
]
