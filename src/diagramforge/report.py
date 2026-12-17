"""A quality report per diagram block (diagrams phase 18 R4).

``diagramforge check --report`` (and ``docforge diagram --report`` in DocForge) measures what an author judges by eye: the
smallest printed text, crossings, bends, line length, pills that had to give
way, how evenly the white space is spread, and the steps phase 16 took. It
reads a finished scene and never changes any output.
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

REPORT_VERSION = 1
# The JSON Schema of a report (``diagramforge report --json``), shipped in the wheel.
REPORT_SCHEMA = Path(__file__).parent / "schemas" / "diagram-report.schema.json"
METRICS = (
    "smallest_text",
    "crossings",
    "bends_total",
    "bends_max",
    "line_length",
    "pills_hidden",
    "pills_shortened",
    "whitespace_balance",
)


def _bends(line) -> int:
    return len(line.points or ())


def _length(line) -> float:
    points = [(line.x1, line.y1), *list(line.points or ()), (line.x2, line.y2)]
    return sum(
        math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:])
    )


def _balance(scene) -> Optional[float]:
    """The widest gap between grid tracks over the narrowest, both axes."""
    from diagramforge.layout import track_gaps

    widths: List[float] = []
    for axis in (0, 1):
        widths.extend(end - start for start, end in track_gaps(scene, axis) if end - start > 0.5)
    if len(widths) < 2:
        return None
    return round(max(widths) / min(widths), 2)


def _shortened(diagram) -> int:
    """Relations whose pill shows less than their technology (port or key)."""
    from diagramforge.layout import relation_pill_text

    count = 0
    for relation in getattr(diagram, "relations", ()) or ():
        technology = (getattr(relation, "technology", None) or "").strip()
        if not technology:
            continue
        text = relation_pill_text(relation)
        if text != technology:
            count += 1
    return count


def measure(source: str, *, region: Optional[Tuple[float, float]] = None, problems=()) -> Dict:
    """The report of one diagram block; ``problems`` are its check results."""
    from diagramforge.bundles import merged_reverse
    from diagramforge.economy import effective_diagram
    from diagramforge.layout import (
        build_scene,
        relation_labels_technology,
        scene_min_font_size,
        scene_slide_font_size,
    )
    from diagramforge.model import parse_diagram
    from diagramforge.routing import line_crossing_pairs

    diagram = parse_diagram(source)
    entry: Dict = {
        "id": getattr(diagram, "id", None),
        "type": diagram.type,
        "region": "slide" if region is not None else "page",
    }
    if diagram.type == "infra-model":
        entry["model"] = True
        return entry
    scene = build_scene(diagram, region=region)
    lines = list(scene.lines)
    smallest = (
        scene_slide_font_size(scene, region) if region is not None else scene_min_font_size(scene)
    )
    technology = relation_labels_technology(diagram)
    entry.update(
        {
            "smallest_text": round(smallest, 2) if smallest else None,
            "crossings": len(line_crossing_pairs(lines)),
            "bends_total": sum(_bends(line) for line in lines),
            "bends_max": max((_bends(line) for line in lines), default=0),
            "line_length": round(sum(_length(line) for line in lines), 1),
            "pills_hidden": sum(1 for pill in scene.pills if not pill.placed) if technology else 0,
            "pills_shortened": _shortened(merged_reverse(effective_diagram(diagram)))
            if technology
            else 0,
            "whitespace_balance": _balance(scene),
            "steps": _steps(problems),
        }
    )
    return entry


def _steps(problems) -> List[str]:
    for problem in problems:
        if getattr(problem, "rule", getattr(problem, "code", "")) != "diagram_auto_adjusted":
            continue
        match = re.search(r"took: (.*?) \(key at", problem.message)
        if match:
            return [step.strip() for step in match.group(1).split(",")]
    return []


def compare(report: Sequence[Dict], baseline: Sequence[Dict]) -> List[Dict]:
    """Each block's metrics with their change against a baseline report.

    Blocks match by id, then by position.
    """
    by_id = {entry.get("id"): entry for entry in baseline if entry.get("id")}
    rows = []
    for index, entry in enumerate(report):
        before = by_id.get(entry.get("id")) if entry.get("id") else None
        if before is None and index < len(baseline):
            before = baseline[index]
        delta: Dict[str, Optional[float]] = {}
        for metric in METRICS:
            now, then = entry.get(metric), (before or {}).get(metric)
            if isinstance(now, (int, float)) and isinstance(then, (int, float)):
                delta[metric] = round(now - then, 2)
        rows.append({**entry, "delta": delta})
    return rows


def load_baseline(path) -> List[Dict]:
    """The diagrams of a saved report: a ``--report --json`` output, its data, or the bare list.

    Raises ``FileNotFoundError`` when the file is missing.
    """
    import json

    before = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(before, dict):
        before = before.get("data", before).get("diagrams", [])
    return list(before)


def format_table(report: Sequence[Dict]) -> str:
    """The report as plain text, one block per paragraph."""
    lines: List[str] = []
    for index, entry in enumerate(report, 1):
        name = entry.get("id") or f"block {index}"
        lines.append(f"{name} ({entry['type']}, {entry['region']})")
        if entry.get("model"):
            lines.append("  model: draws nothing")
            continue
        delta = entry.get("delta", {})
        for metric in METRICS:
            value = entry.get(metric)
            shown = "-" if value is None else f"{value:g}" if isinstance(value, float) else str(value)
            change = delta.get(metric)
            if change:
                shown += f" ({change:+g})"
            lines.append(f"  {metric.replace('_', ' ')}: {shown}")
        if entry.get("steps"):
            lines.append("  steps: " + ", ".join(entry["steps"]))
    return "\n".join(lines) + "\n"
