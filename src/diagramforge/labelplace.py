"""Relation labels beside their arrow, not on it (DG-DEC-017).

A relation label used to sit on its line, on a white panel that hid the line under it. Here each
label moves beside its line: to the right of a vertical run, above a horizontal one, off a slanted
one along its normal. The text then needs no panel, so nothing looks laid over the line.

A label moves only to a place where it overlaps no box, no other label, no pill, no frame label and
no line, and stays inside the drawing. When no such place exists near its line, it stays where it
was, on its white panel: a collision never gets worse than before.
"""

from __future__ import annotations

import dataclasses
import math
from typing import List, Optional, Sequence, Tuple

from diagramforge.layout import (
    Scene,
    SceneLine,
    arrow_head_rects,
    frame_border_segments,
    frame_label_rect,
    line_label_center,
    line_label_rect,
    line_points,
)

__all__ = ["GAP", "ENABLED", "place_beside"]

ENABLED = True
"""Relation labels go beside their arrow. ``False`` restores the labels on their line."""

GAP = 3.0
"""Points between a line and the nearest edge of its label."""

_CLEAR = 1.5  # room kept around every obstacle
_SLIDES = (0.5, 0.38, 0.62, 0.26, 0.74, 0.15, 0.85)

Rect = Tuple[float, float, float, float]
Segment = Tuple[Tuple[float, float], Tuple[float, float]]


def _overlaps(a: Rect, b: Rect, pad: float = _CLEAR) -> bool:
    return not (a[0] + a[2] + pad <= b[0] or b[0] + b[2] + pad <= a[0]
                or a[1] + a[3] + pad <= b[1] or b[1] + b[3] + pad <= a[1])


def _crosses(rect: Rect, segment: Segment, pad: float = 1.0) -> bool:
    """Does a segment pass through a rectangle (grown by ``pad``)? Liang-Barsky clipping."""
    (x1, y1), (x2, y2) = segment
    left, top = rect[0] - pad, rect[1] - pad
    right, bottom = rect[0] + rect[2] + pad, rect[1] + rect[3] + pad
    dx, dy = x2 - x1, y2 - y1
    low, high = 0.0, 1.0
    for p, q in ((-dx, x1 - left), (dx, right - x1), (-dy, y1 - top), (dy, bottom - y1)):
        if abs(p) < 1e-9:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            low = max(low, t)
        else:
            high = min(high, t)
        if low > high:
            return False
    return True


def _segments(line: SceneLine) -> List[Segment]:
    points = line_points(line)
    return [(a, b) for a, b in zip(points, points[1:]) if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.5]


def _home(line: SceneLine, segments: Sequence[Segment]) -> Segment:
    """The run the label belongs to: the one nearest its current centre."""
    cx, cy = line_label_center(line)

    def distance(segment: Segment) -> float:
        (x1, y1), (x2, y2) = segment
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((cx - x1) * dx + (cy - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(x1 + t * dx - cx, y1 + t * dy - cy)

    return min(segments, key=distance)


def _candidates(segment: Segment, w: float, h: float, start: float, gap: float = GAP):
    """Centres beside a run: both sides, sliding from the label's own place along the run."""
    (x1, y1), (x2, y2) = segment
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    # Distance from the line to the centre so the nearest corner keeps GAP.
    offset = gap + (abs(nx) * w + abs(ny) * h) / 2
    # Above before below, right before left.
    sides = (1, -1) if (ny < 0 or (abs(ny) < 1e-6 and nx > 0)) else (-1, 1)
    slides = sorted(_SLIDES, key=lambda t: abs(t - start))
    for t in slides:
        px, py = x1 + dx * t, y1 + dy * t
        for side in sides:
            yield px + side * nx * offset, py + side * ny * offset


def place_beside(scene: Scene) -> Scene:
    """Move every relation label beside its line where there is room (see the module)."""
    if not ENABLED:
        return scene
    movable = [i for i, line in enumerate(scene.lines) if line.label and not line.marker and not line.free]
    if not movable:
        return scene
    obstacles: List[Rect] = [(b.x, b.y, b.w, b.h) for b in scene.boxes if b.kind not in ("lifeline",)]
    obstacles += [(c.cx - c.r, c.cy - c.r, 2 * c.r, 2 * c.r) for c in scene.circles]
    obstacles += [(label.x, label.y, label.w, label.h) for label in scene.labels]
    obstacles += [(p.x, p.y, p.w, p.h) for p in scene.pills if p.placed]
    obstacles += [rect for rect in (frame_label_rect(f) for f in scene.frames) if rect]
    # Every arrowhead stays visible: no label lands on one.
    obstacles += [rect for line in scene.lines for rect in arrow_head_rects(line)]
    if scene.legend is not None:
        obstacles.append((scene.legend.x, scene.legend.y, scene.legend.w, scene.legend.h))
    all_segments = [segment for line in scene.lines for segment in _segments(line)]
    # A frame's border is a line too: a label must not sit on a boundary.
    all_segments += [((x1, y1), (x2, y2)) for frame in scene.frames
                     for x1, y1, x2, y2 in frame_border_segments(frame)]
    # Labels that stay on their line keep their panel: others must not land on them.
    placed: List[Rect] = []
    for index, line in enumerate(scene.lines):
        if index not in movable:
            rect = line_label_rect(line)
            if rect:
                placed.append(rect)
    lines = list(scene.lines)
    for index in movable:
        line = lines[index]
        rect = line_label_rect(line)
        segments = _segments(line)
        if rect is None or not segments:
            continue
        own = [r for r in placed]
        mine = set(segments)
        others = [segment for segment in all_segments if segment not in mine]
        w, h = rect[2], rect[3]
        if not any(_crosses(rect, segment, pad=0.5) for segment in all_segments):
            # Already beside its line (a sequence message, a self loop): it only loses its panel.
            lines[index] = dataclasses.replace(line, label_beside=True)
            placed.append(rect)
            continue
        home = _home(line, segments)
        cx, cy = line_label_center(line)
        (x1, y1), (x2, y2) = home
        dx, dy = x2 - x1, y2 - y1
        start = max(0.0, min(1.0, ((cx - x1) * dx + (cy - y1) * dy) / (dx * dx + dy * dy)))
        chosen: Optional[Tuple[float, float]] = None
        # The label's own run first, then the line's other runs; a second ring a little further out.
        runs = [(home, start)] + [(segment, 0.5) for segment in segments if segment != home]
        tries = [spot for gap in (GAP, GAP + 5.0) for run, at in runs
                 for spot in _candidates(run, w, h, at, gap)]
        for px, py in tries:
            box = (px - w / 2, py - h / 2, w, h)
            if box[0] < 0 or box[1] < 0 or box[0] + w > scene.width or box[1] + h > scene.height:
                continue
            if any(_overlaps(box, other) for other in obstacles) or any(_overlaps(box, other) for other in own):
                continue
            if any(_crosses(box, segment) for segment in all_segments):
                continue
            # Nearer its own line than any other, so a reader knows which arrow it names.
            if any(_crosses(box, segment, pad=GAP + 3.0) for segment in others):
                continue
            chosen = (px, py)
            break
        if chosen is None:
            placed.append(rect)
            continue
        lines[index] = dataclasses.replace(line, label_x=chosen[0], label_y=chosen[1], label_dx=0.0, label_dy=0.0,
                                           label_beside=True)
        placed.append(line_label_rect(lines[index]))
    scene.lines = lines
    _bare_frame_labels(scene)
    return scene


def _bare_frame_labels(scene: Scene) -> None:
    """A frame's name loses its white panel when no line or other border runs under it."""
    segments = [segment for line in scene.lines for segment in _segments(line)]
    frames = []
    for frame in scene.frames:
        rect = frame_label_rect(frame)
        if rect is None or frame.label_fill or frame.fill or frame.label_position == "left-header":
            frames.append(frame)
            continue
        borders = [((x1, y1), (x2, y2)) for other in scene.frames if other is not frame
                   for x1, y1, x2, y2 in frame_border_segments(other)]
        if any(_crosses(rect, segment, pad=0.5) for segment in segments + borders):
            frames.append(frame)
            continue
        frames.append(dataclasses.replace(frame, label_fill="none"))
    scene.frames = frames
