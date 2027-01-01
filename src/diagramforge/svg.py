"""Draw a laid-out Scene as a standalone, byte-stable SVG."""

from __future__ import annotations

import math
import re
from typing import Tuple
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from diagramforge.layout import (
    can_radius,
    DIAGRAM_STYLES,
    ICON_TILE_RADIUS,
    LANE_HEADER_W,
    LINE_HEIGHT,
    MARKER_FILL,
    MARKER_RADIUS,
    MARKER_STROKE,
    MARKER_TEXT_COLOR,
    MARKER_TEXT_SIZE,
    PILL_TEXT_COLOR,
    Scene,
    SceneBox,
    SceneFrame,
    SceneIcon,
    SceneLabel,
    SceneLegendItem,
    SceneLine,
    ScenePill,
    SceneText,
    box_text_color,
    trapezoid_corners,
    box_text_center,
    frame_label_color,
    frame_label_lines,
    frame_label_rect,
    frame_stroke,
    line_dash,
    line_key_text,
    icon_tile_rect,
    line_label_center,
    line_points,
    line_stroke,
)

from diagramforge.host import builtin_data

FONT_FAMILY = builtin_data()["type"]["text_family"] + ", Arial, Helvetica, sans-serif"
ARROW_LENGTH = 8.0
ARROW_HALF_WIDTH = 4.0


# Stable ids for a step-by-step reveal (phase D3 of ``DG-DEC-001``). Off by default, so every
# published SVG stays byte for byte what it was; a caller that reveals a diagram part by part
# (``diagramforge reveal``, MediaForge) asks for them with a prefix that keeps two inline SVGs on
# one page apart. The ``data-df-*`` attributes are what ``diagramforge.reveal`` reads.
_ID_UNSAFE = re.compile(r"[^A-Za-z0-9_-]+")

# Corner radius of a rounded box (a host look may round it more).
ROUND_RADIUS = 6.0


def _safe_id(value: str) -> str:
    """An XML-safe id fragment: anything but letters, digits, ``_`` and ``-`` becomes ``_``."""
    return _ID_UNSAFE.sub("_", value).strip("_") or "x"


def node_id(prefix: str, box_id: str) -> str:
    """The ``id`` of an element's group in an SVG drawn with ``ids``."""
    return f"{prefix}node-{_safe_id(box_id)}"


def frame_id(prefix: str, frame: str) -> str:
    """The ``id`` of a boundary's group in an SVG drawn with ``ids``."""
    return f"{prefix}group-{_safe_id(frame)}"


def edge_name(line, index: int) -> str:
    """What a reveal plan calls a relation: ``source->target``, or ``line-<n>`` without ends.

    Parallel relations share their name, as a Graphviz figure's do, so they appear together.
    ``index`` is the line's 1-based position among the scene's lines.
    """
    if line.source and line.target:
        return f"{line.source}->{line.target}"
    return f"line-{index}"


def edge_ids(prefix: str, lines) -> list[str]:
    """The ``id`` of each relation's group, in scene order.

    A relation is ``edge-<source>-<target>``; a second relation between the same two elements
    gets ``-2``, and so on, in relation order. A segment without ends (a sequence message) is
    ``edge-<n>``, its 1-based position among the scene's lines.
    """
    seen: dict[str, int] = {}
    result: list[str] = []
    for index, line in enumerate(lines, start=1):
        if line.source and line.target:
            base = f"{prefix}edge-{_safe_id(line.source)}-{_safe_id(line.target)}"
        else:
            base = f"{prefix}edge-{index}"
        count = seen.get(base, 0) + 1
        seen[base] = count
        result.append(base if count == 1 else f"{base}-{count}")
    return result


def _attribute(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def _open_part(ident: str, role: str, kind: str, name: str, **data: str) -> str:
    """The opening tag of a revealable part: ``df-<role>`` with ``data-df-kind`` and ``data-df-id``."""
    extra = "".join(f' data-df-{key}="{_attribute(value)}"' for key, value in data.items() if value)
    return (
        f'<g id="{ident}" class="df-{role}" data-df-kind="{kind}" '
        f'data-df-id="{_attribute(name)}"{extra}>'
    )


def _open_for(role: str, owner: str) -> str:
    """A group drawn apart from its part (a label over every shape), tied by ``data-df-for``."""
    return f'<g class="df-{role}" data-df-for="{_attribute(owner)}">'


def _owner_box(boxes, x: float, y: float, above: float = 0.0):
    """The smallest box that holds the point, allowing ``above`` points over its top."""
    best = None
    for box in boxes:
        if box.x <= x <= box.x + box.w and box.y - above <= y <= box.y + box.h:
            if best is None or box.w * box.h < best.w * best.h:
                best = box
    return best


def _n(value: float) -> str:
    return f"{value:.1f}"


def _width(value: float) -> str:
    """A stroke width without a needless decimal zero, as the SVG wrote 1."""
    return f"{value:g}"


def _text_element(
    line: SceneText,
    x: float,
    y: float,
    anchor: str = "middle",
    color: str = "#FFFFFF",
) -> str:
    weight = ' font-weight="bold"' if line.bold else ""
    return (
        f'<text x="{_n(x)}" y="{_n(y)}" font-size="{_n(line.size)}"{weight} '
        f'text-anchor="{anchor}" fill="{color}">{escape(line.text)}</text>'
    )


def _stacked_lines_from(
    lines: tuple[SceneText, ...], x: float, top: float, anchor: str, color: str
) -> list[str]:
    """Draw lines from a known top edge."""
    output: list[str] = []
    cursor = top
    for line in lines:
        baseline = cursor + line.size
        output.append(
            _text_element(line, x, baseline, anchor, line.color or color)
        )
        cursor += line.size * LINE_HEIGHT
    return output


def _stacked_lines(
    lines: tuple[SceneText, ...], x: float, center_y: float, anchor: str, color: str
) -> list[str]:
    """Draw lines as one vertically centred block."""
    if not lines:
        return []
    total = sum(line.size * LINE_HEIGHT for line in lines)
    return _stacked_lines_from(lines, x, center_y - total / 2, anchor, color)


def _shape(box: SceneBox) -> list[str]:
    x, y, w, h = box.x, box.y, box.w, box.h
    style = (
        f'fill="{box.fill}" stroke="{box.stroke}" '
        f'stroke-width="{_width(box.stroke_width)}"'
    )
    if box.shape == "can":
        # The same cap the outline geometry assumes: an arrow stops on this curve.
        radius = can_radius(h, box.compact)
        half = w / 2
        body = (
            f'<path d="M {_n(x)},{_n(y + radius)} L {_n(x)},{_n(y + h - radius)} '
            f'A {_n(half)},{_n(radius)} 0 0 0 {_n(x + w)},{_n(y + h - radius)} '
            f'L {_n(x + w)},{_n(y + radius)} Z" {style}/>'
        )
        top = (
            f'<ellipse cx="{_n(x + w / 2)}" cy="{_n(y + radius)}" '
            f'rx="{_n(half)}" ry="{_n(radius)}" {style}/>'
        )
        return [body, top]
    if box.shape == "bucket":
        # An object-store cylinder whose bottom is narrower than its top.
        radius = min(10.0, h * 0.2)
        inset = min(10.0, w * 0.12)
        body = (
            f'<path d="M {_n(x)},{_n(y + radius)} '
            f'L {_n(x + inset)},{_n(y + h - radius)} '
            f'A {_n(w / 2 - inset)},{_n(radius)} 0 0 0 {_n(x + w - inset)},{_n(y + h - radius)} '
            f'L {_n(x + w)},{_n(y + radius)} Z" {style}/>'
        )
        top = (
            f'<ellipse cx="{_n(x + w / 2)}" cy="{_n(y + radius)}" '
            f'rx="{_n(w / 2)}" ry="{_n(radius)}" {style}/>'
        )
        return [body, top]
    if box.shape == "folder":
        tab = min(w * 0.42, 46.0)
        tab_h = min(8.0, h * 0.14)
        # Square corners in every emitter, matching the freeform in PowerPoint
        # and the custom geometry in Word.
        path = (
            f'M {_n(x)},{_n(y)} '
            f'L {_n(x + tab)},{_n(y)} L {_n(x + tab + 6)},{_n(y + tab_h)} '
            f'L {_n(x + w)},{_n(y + tab_h)} '
            f'L {_n(x + w)},{_n(y + h)} L {_n(x)},{_n(y + h)} Z'
        )
        return [f'<path d="{path}" {style}/>']
    if box.shape == "queue":
        parts = [
            f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" '
            f'rx="6" ry="6" {style}/>'
        ]
        marker_x = x + w - 14
        marker_stroke = box.chrome_color or "#FFFFFF"
        for offset in (-5.0, 0.0, 5.0):
            parts.append(
                f'<line x1="{_n(marker_x)}" y1="{_n(y + h / 2 + offset)}" '
                f'x2="{_n(marker_x + 8)}" y2="{_n(y + h / 2 + offset)}" '
                f'stroke="{marker_stroke}" stroke-width="1"/>'
            )
        return parts
    if box.shape == "ellipse":
        return [
            f'<ellipse cx="{_n(x + w / 2)}" cy="{_n(y + h / 2)}" '
            f'rx="{_n(w / 2)}" ry="{_n(h / 2)}" {style}/>'
        ]
    if box.shape == "circle":
        radius = min(w, h) / 2
        return [
            f'<ellipse cx="{_n(x + w / 2)}" cy="{_n(y + h / 2)}" '
            f'rx="{_n(radius)}" ry="{_n(radius)}" {style}/>'
        ]
    if box.shape == "diamond":
        points = " ".join(
            f"{_n(px)},{_n(py)}"
            for px, py in (
                (x + w / 2, y),
                (x + w, y + h / 2),
                (x + w / 2, y + h),
                (x, y + h / 2),
            )
        )
        return [f'<polygon points="{points}" {style}/>']
    if box.shape == "trapezoid":
        points = " ".join(f"{_n(px)},{_n(py)}" for px, py in trapezoid_corners(box))
        return [f'<polygon points="{points}" {style}/>']
    if box.shape == "store":
        # A data store: open on the right side, top, left and bottom drawn.
        open_style = (
            f'fill="none" stroke="{box.stroke}" '
            f'stroke-width="{_width(box.stroke_width)}"'
        )
        return [
            f'<path d="M {_n(x + w)},{_n(y)} L {_n(x)},{_n(y)} '
            f'L {_n(x)},{_n(y + h)} L {_n(x + w)},{_n(y + h)}" {open_style}/>'
        ]
    if box.shape == "rect" or box.shape == "node":
        return [
            f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" '
            f'{style}/>'
        ]
    return [
        f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" '
        f'rx="{ROUND_RADIUS:g}" ry="{ROUND_RADIUS:g}" {style}/>'
    ]


def _decorations(box: SceneBox) -> list[str]:
    """Draw the chrome and icons of a box, in the order the layout lists them."""
    parts: list[str] = []
    for item in box.decorations:
        if item.kind == "line":
            stroke = item.stroke or "#FFFFFF"
            parts.append(
                f'<line x1="{_n(item.x)}" y1="{_n(item.y)}" '
                f'x2="{_n(item.x + item.w)}" y2="{_n(item.y + item.h)}" '
                f'stroke="{stroke}" stroke-width="{_width(item.stroke_width)}"/>'
            )
        elif item.kind == "rect":
            fill = item.fill or "none"
            stroke = item.stroke or "none"
            parts.append(
                f'<rect x="{_n(item.x)}" y="{_n(item.y)}" width="{_n(item.w)}" '
                f'height="{_n(item.h)}" fill="{fill}" stroke="{stroke}" '
                f'stroke-width="{_width(item.stroke_width)}"/>'
            )
        elif item.kind == "ellipse":
            fill = item.fill or "none"
            stroke = item.stroke or "none"
            parts.append(
                f'<ellipse cx="{_n(item.x + item.w / 2)}" cy="{_n(item.y + item.h / 2)}" '
                f'rx="{_n(item.w / 2)}" ry="{_n(item.h / 2)}" fill="{fill}" '
                f'stroke="{stroke}" stroke-width="{_width(item.stroke_width)}"/>'
            )
        else:
            anchor = "start" if item.align == "left" else "middle"
            x = item.x if anchor == "start" else item.x + item.w / 2
            weight = ' font-weight="bold"' if item.bold else ""
            parts.append(
                f'<text x="{_n(x)}" y="{_n(item.y + item.size)}" '
                f'font-size="{_n(item.size)}"{weight} text-anchor="{anchor}" '
                f'fill="{item.fill or "#FFFFFF"}">{escape(item.text)}</text>'
            )
    return parts


def _prefixed_svg(icon: SceneIcon, number: int) -> str:
    """Inline one vendor SVG as a nested ``<svg>`` with ids made unique.

    Two icons may both use an internal ``id="a"`` or a gradient named ``a``;
    every occurrence gets its own ``icon<n>-`` prefix, so the second never
    borrows the first one's paint. The aspect ratio is preserved inside the
    scene box and the artwork is never cropped, rotated or recoloured.
    """
    try:
        root = ElementTree.fromstring(icon.icon.svg)
    except ElementTree.ParseError:
        return ""
    if root.tag.rsplit("}", 1)[-1] != "svg":
        return ""
    prefix = f"icon{number}-"
    names = {
        element.get("id"): prefix + element.get("id")
        for element in root.iter()
        if element.get("id")
    }

    def rewrite(value: str) -> str:
        for old, new in names.items():
            value = value.replace(f"url(#{old})", f"url(#{new})")
            if value == f"#{old}":
                value = f"#{new}"
        return value

    for element in root.iter():
        for name, value in list(element.attrib.items()):
            if name == "id":
                element.set(name, names[value])
            elif "url(#" in value or value.startswith("#"):
                element.set(name, rewrite(value))
    root.set(
        "viewBox",
        root.get("viewBox") or f"0 0 {_n(icon.icon.width)} {_n(icon.icon.height)}",
    )
    root.set("x", _n(icon.x))
    root.set("y", _n(icon.y))
    # User units, like x and y: the outer viewBox already maps one unit to one
    # point, so a "pt" suffix here would scale the icon by 4/3 a second time.
    root.set("width", _n(icon.width))
    root.set("height", _n(icon.height))
    root.set("preserveAspectRatio", "xMidYMid meet")
    root.set("role", "img")
    root.set("aria-label", icon.icon.title)
    ElementTree.register_namespace("", "http://www.w3.org/2000/svg")
    ElementTree.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    markup = ElementTree.tostring(root, encoding="unicode")
    tile = icon_tile_rect(icon)
    if tile is None:
        if not icon.dashed:
            return markup
        return (
            f'<rect x="{_n(icon.x - 2)}" y="{_n(icon.y - 2)}" '
            f'width="{_n(icon.width + 4)}" height="{_n(icon.height + 4)}" '
            f'rx="{_width(ICON_TILE_RADIUS)}" ry="{_width(ICON_TILE_RADIUS)}" '
            f'fill="none" stroke="#8A8886" stroke-width="1" '
            f'stroke-dasharray="3 2"/>\n{markup}'
        )
    return (
        f'<rect x="{_n(tile[0])}" y="{_n(tile[1])}" width="{_n(tile[2])}" '
        f'height="{_n(tile[3])}" rx="{_width(ICON_TILE_RADIUS)}" '
        f'ry="{_width(ICON_TILE_RADIUS)}" fill="#FFFFFF"/>\n{markup}'
    )


def _arrow_head(
    tip: Tuple[float, float],
    previous: Tuple[float, float],
    stroke: str,
    arrow: str,
) -> list[str]:
    """One arrowhead at ``tip``, pointing away from ``previous``."""
    dx = tip[0] - previous[0]
    dy = tip[1] - previous[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    base_x = tip[0] - ux * ARROW_LENGTH
    base_y = tip[1] - uy * ARROW_LENGTH
    left = (base_x - uy * ARROW_HALF_WIDTH, base_y + ux * ARROW_HALF_WIDTH)
    right = (base_x + uy * ARROW_HALF_WIDTH, base_y - ux * ARROW_HALF_WIDTH)
    if arrow == "open":
        points = " ".join(f"{_n(px)},{_n(py)}" for px, py in (left, tip, right))
        return [
            f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="1"/>'
        ]
    points = " ".join(f"{_n(px)},{_n(py)}" for px, py in (tip, left, right))
    return [f'<polygon points="{points}" fill="{stroke}"/>']


def _line_segment(line: SceneLine) -> list[str]:
    stroke = line_stroke(line)
    pattern = {"dashed": "4 3", "dotted": "1 2"}.get(line_dash(line))
    dash = f' stroke-dasharray="{pattern}"' if pattern else ""
    if line.points:
        points = " ".join(f"{_n(px)},{_n(py)}" for px, py in line_points(line))
        parts = [
            f'<polyline points="{points}" fill="none" stroke="{stroke}" '
            f'stroke-width="{_width(line.stroke_width)}"{dash}/>'
        ]
    else:
        parts = [
            f'<line x1="{_n(line.x1)}" y1="{_n(line.y1)}" x2="{_n(line.x2)}" '
            f'y2="{_n(line.y2)}" stroke="{stroke}" '
            f'stroke-width="{_width(line.stroke_width)}"{dash}/>'
        ]
    if line.arrow == "none":
        return parts
    previous = line.points[-1] if line.points else (line.x1, line.y1)
    parts.extend(
        _arrow_head((line.x2, line.y2), previous, stroke, str(line.arrow))
    )
    if line.bidirectional:
        following = line.points[0] if line.points else (line.x2, line.y2)
        parts.extend(
            _arrow_head((line.x1, line.y1), following, stroke, str(line.arrow))
        )
    return parts


def _line_label(line: SceneLine) -> list[str]:
    if not line.label or line.marker:
        return []
    mid_x, mid_y = line_label_center(line)
    widest = max(len(item.text) * item.size * 0.55 for item in line.label)
    total_height = sum(item.size * LINE_HEIGHT for item in line.label)
    parts = [] if line.label_beside else [
        f'<rect x="{_n(mid_x - widest / 2 - 2)}" y="{_n(mid_y - total_height / 2 - 1)}" '
        f'width="{_n(widest + 4)}" height="{_n(total_height + 2)}" fill="#FFFFFF"/>'
    ]
    parts.extend(
        _stacked_lines(line.label, mid_x, mid_y, "middle", DIAGRAM_STYLES["relation"]["text"])
    )
    return parts


def _pill(pill: ScenePill) -> list[str]:
    """A technology pill: an opaque rounded rectangle with its one text line."""
    radius = pill.radius or pill.h / 2
    return [
        f'<rect x="{_n(pill.x)}" y="{_n(pill.y)}" width="{_n(pill.w)}" '
        f'height="{_n(pill.h)}" rx="{_width(radius)}" ry="{_width(radius)}" '
        f'fill="{pill.fill}" stroke="{pill.stroke}" stroke-width="1"/>',
        _text_element(
            pill.text,
            pill.x + pill.w / 2,
            pill.y + pill.h / 2 + pill.text.size / 2 - 0.5,
            "middle",
            PILL_TEXT_COLOR,
        ),
    ]


def _line_marker(line: SceneLine) -> list[str]:
    """The numbered circle that replaced a relation label."""
    if not line.marker:
        return []
    centre_x, centre_y = line_label_center(line)
    fill = line.marker_fill or MARKER_FILL
    stroke = line.marker_stroke or MARKER_STROKE
    colour = line.marker_text_color or MARKER_TEXT_COLOR
    return [
        f'<circle cx="{_n(centre_x)}" cy="{_n(centre_y)}" r="{_n(MARKER_RADIUS)}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="1"/>',
        _text_element(
            SceneText(str(line.marker), MARKER_TEXT_SIZE, bold=True),
            centre_x,
            centre_y + MARKER_TEXT_SIZE / 2 - 0.5,
            "middle",
            colour,
        ),
    ]


def _key(key) -> list[str]:
    """The numbered key under the figure, for labels drawn as markers."""
    return _stacked_lines_from(
        key.lines, key.x, key.y, "start", DIAGRAM_STYLES["boundary"]["text"]
    )


def _frame_shape(frame: SceneFrame) -> list[str]:
    stroke = frame_stroke(frame)
    dash = ' stroke-dasharray="5 3"' if frame.style == "dashed" else ""
    fill = frame.fill or "none"
    radius = (
        f' rx="{_width(frame.radius)}" ry="{_width(frame.radius)}"'
        if frame.radius
        else ""
    )
    parts = [
        f'<rect x="{_n(frame.x)}" y="{_n(frame.y)}" width="{_n(frame.w)}" '
        f'height="{_n(frame.h)}" fill="{fill}"{radius} '
        f'stroke="{stroke}" stroke-width="{_width(frame.stroke_width)}"{dash}/>'
    ]
    if frame.label_position == "left-header":
        divider_x = frame.x + LANE_HEADER_W
        parts.append(
            f'<line x1="{_n(divider_x)}" y1="{_n(frame.y)}" '
            f'x2="{_n(divider_x)}" y2="{_n(frame.y + frame.h)}" '
            f'stroke="{stroke}" stroke-width="{_width(frame.stroke_width)}"/>'
        )
    return parts


def _frame_label(frame: SceneFrame) -> list[str]:
    lines = frame_label_lines(frame)
    colour = frame_label_color(frame)
    parts: list[str] = []
    rect = frame_label_rect(frame)
    if rect is not None:
        fill = frame.label_fill or frame.fill or "#FFFFFF"
        parts.append(
            f'<rect x="{_n(rect[0])}" y="{_n(rect[1])}" width="{_n(rect[2])}" '
            f'height="{_n(rect[3])}" fill="{fill}"/>'
        )
    if frame.label_position == "left-header":
        parts.extend(
            _stacked_lines(lines, frame.x + 4, frame.y + frame.h / 2, "start", colour)
        )
        return parts
    if rect is None:
        return parts

    if frame.label_position == "top-left":
        cursor = frame.label_y if frame.label_y is not None else frame.y + 6
        baselines = []
        for line in lines:
            baselines.append(cursor + line.size)
            cursor += line.size * LINE_HEIGHT
    else:
        bottom = frame.y + frame.h - 6
        baselines = []
        cursor = bottom
        for line in reversed(lines):
            baselines.append(cursor)
            cursor -= line.size * LINE_HEIGHT
        baselines.reverse()
    label_x = rect[0] + 2.0
    parts.extend(
        _text_element(line, label_x, baseline, "start", line.color or colour)
        for line, baseline in zip(lines, baselines)
    )
    return parts


_QUOTE = {'"': "&quot;"}


def safe_link(value: str) -> bool:
    """A link a figure may carry: a fragment, a relative path or an http(s) address."""
    lowered = value.strip().lower()
    if not lowered or any(ord(ch) < 32 for ch in lowered):
        return False
    scheme = lowered.split(":", 1)[0] if ":" in lowered.split("/", 1)[0] else ""
    return scheme in ("", "http", "https")


def _open_node(box: SceneBox) -> tuple[list[str], str]:
    """``<a>`` (with a safe link) or ``<g>`` (a note only) around a box, and its closing tag.

    A plain box gets neither, so every drawing without links or notes is unchanged.
    """
    if not box.link and not box.note:
        return [], ""
    attributes = f'class="diagram-node" data-node="{escape(box.id, _QUOTE)}"'
    if box.note:
        attributes += f' data-note="{escape(box.note, _QUOTE)}"'
    if box.link and safe_link(box.link):
        opened, closing = [f'<a href="{escape(box.link, _QUOTE)}" {attributes}>'], "</a>"
    else:
        opened, closing = [f"<g {attributes}>"], "</g>"
    if box.note:
        opened.append(f"<title>{escape(box.note)}</title>")
    return opened, closing


def _box_label(box: SceneBox) -> str:
    label = " ".join(item.text for item in box.text if item.bold).strip()
    if not label:
        # A start, end or event circle has no bold line, but its label is text.
        label = " ".join(item.text for item in box.text).strip()
    return label or box.id


def _scene_label(label: SceneLabel) -> list[str]:
    """A white label rectangle with its text, drawn above frames and lifelines."""
    stroke = label.stroke or "none"
    parts = [
        f'<rect x="{_n(label.x)}" y="{_n(label.y)}" width="{_n(label.w)}" '
        f'height="{_n(label.h)}" fill="{label.fill}" stroke="{stroke}" '
        f'stroke-width="{_width(label.stroke_width)}"/>'
    ]
    if label.align == "left":
        x = label.x + 4
        anchor = "start"
    elif label.align == "right":
        x = label.x + label.w - 4
        anchor = "end"
    else:
        x = label.x + label.w / 2
        anchor = "middle"
    parts.extend(
        _stacked_lines(label.text, x, label.y + label.h / 2, anchor, label.text_color)
    )
    return parts


def _legend_item(item: SceneLegendItem, number: int = 0) -> list[str]:
    """One legend entry: its real swatch, then its short label."""
    parts: list[str] = []
    if item.icon is not None:
        markup = _prefixed_svg(item.icon, 1000 + number)
        if markup:
            parts.append(markup)
    if item.swatch is not None:
        parts.extend(_shape(item.swatch))
        parts.extend(_decorations(item.swatch))
    if item.head is not None:
        parts.append(
            f'<circle cx="{_n(item.head.cx)}" cy="{_n(item.head.cy)}" r="{_n(item.head.r)}" '
            f'fill="{item.head.fill}" stroke="{item.head.stroke}" '
            f'stroke-width="{_width(item.head.stroke_width)}"/>'
        )
    if item.frame is not None:
        parts.extend(_frame_shape(item.frame))
    if item.line is not None:
        parts.extend(_line_segment(item.line))
    parts.extend(
        _stacked_lines(
            item.text,
            item.text_x,
            item.text_y,
            "start",
            DIAGRAM_STYLES["boundary"]["text"],
        )
    )
    return parts


def _legend(legend) -> list[str]:
    parts: list[str] = []
    for number, item in enumerate(legend.items, start=1):
        parts.extend(_legend_item(item, number))
    return parts


def scene_description(scene: Scene) -> str:
    """Plain words for the elements and relations, used by <desc> and DOCX alt text."""
    if getattr(scene, "alt", ""):
        return scene.alt
    elements = "Elements: " + ", ".join(
        f"{_box_label(box)} ({box.kind}{', external' if box.external else ''})"
        for box in scene.boxes
    )
    if scene.frames:
        elements += ". Boundaries: " + ", ".join(frame.label for frame in scene.frames)
    if scene.pills:
        elements += ". Line labels: " + ", ".join(
            f"{pill.text.text} on {pill.source} to {pill.target}" for pill in scene.pills
        )
    if not scene.lines:
        return elements + "."
    relations = "Relations: " + "; ".join(
        line_key_text(line) or "related" for line in scene.lines
    )
    return f"{elements}. {relations}."


def scene_to_svg(scene: Scene, ids: str | None = None) -> str:
    """Render one scene as an inline SVG document.

    With ``ids`` (a prefix, possibly empty) every boundary, relation and element is drawn inside
    its own ``<g>``, ready for ``diagramforge.reveal``:

    - an element: ``id="<prefix>node-<id>"``, ``class="df-node"``, ``data-df-kind="node"``,
      ``data-df-id`` (its model id) and ``data-df-type`` (its kind); a person's head and an
      element's icon join its group;
    - a relation: ``<prefix>edge-<source>-<target>`` (``-2``, ``-3`` for parallel relations),
      ``df-edge``, ``data-df-kind="edge"``, ``data-df-id="<source>-><target>"`` and
      ``data-df-source``/``data-df-target``;
    - a boundary: ``<prefix>group-<id>``, ``df-group``, ``data-df-kind="group"``, ``data-df-id``.

    Labels drawn above every shape (relation labels, pills, markers, boundary labels, operator
    tags) keep their place in the stacking order and name their part with ``data-df-for``, so a
    reveal shows them with it. Without ``ids`` the output is byte for byte the same as before, so
    a published diagram does not change.
    """
    grouped = ids is not None
    prefix = ids or ""
    title = scene.caption or "Diagram"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(scene.width)} {_n(scene.height)}" '
        f'width="{_n(scene.width)}pt" height="{_n(scene.height)}pt" role="img">',
        f"<title>{escape(title)}</title>",
        f"<desc>{escape(scene_description(scene))}</desc>",
        f'<g font-family="{escape(scene.font_family or FONT_FAMILY)}">',
    ]

    def wrapped(opening: str, body: list[str]) -> list[str]:
        if not grouped or not body:
            return body
        return [opening, *body, "</g>"]

    line_ids = edge_ids(prefix, scene.lines) if grouped else []
    line_names = [edge_name(line, index) for index, line in enumerate(scene.lines, start=1)]
    known = {box.id for box in scene.boxes} | {frame.id for frame in scene.frames}

    for frame in scene.frames:
        opening = _open_part(frame_id(prefix, frame.id), "group", "group", frame.id) if grouped else ""
        parts.extend(wrapped(opening, _frame_shape(frame)))

    for index, line in enumerate(scene.lines):
        opening = (
            _open_part(
                line_ids[index], "edge", "edge", line_names[index],
                source=line.source, target=line.target,
            )
            if grouped
            else ""
        )
        parts.extend(wrapped(opening, _line_segment(line)))

    # A person's head and an element's icon are drawn after every box; with ids they join the
    # group of the box that holds them, so they appear with it.
    heads: dict[str, list[str]] = {}
    loose_circles: list[str] = []
    for circle in scene.circles:
        markup = (
            f'<circle cx="{_n(circle.cx)}" cy="{_n(circle.cy)}" r="{_n(circle.r)}" '
            f'fill="{circle.fill}" stroke="{circle.stroke}" '
            f'stroke-width="{_width(circle.stroke_width)}"/>'
        )
        owner = (
            _owner_box(scene.boxes, circle.cx, circle.cy, above=circle.r * 2 + 4)
            if grouped
            else None
        )
        if owner is None:
            loose_circles.append(markup)
        else:
            heads.setdefault(owner.id, []).append(markup)

    icons: dict[str, list[str]] = {}
    loose_icons: list[str] = []
    for number, icon in enumerate(scene.icons, start=1):
        markup = _prefixed_svg(icon, number)
        if not markup:
            continue
        owner = (
            _owner_box(scene.boxes, icon.x + icon.width / 2, icon.y + icon.height / 2)
            if grouped
            else None
        )
        if owner is None:
            loose_icons.append(markup)
        else:
            icons.setdefault(owner.id, []).append(markup)

    for box in scene.boxes:
        opened, closing = _open_node(box)
        body = [*opened, *_shape(box), *_decorations(box)]
        if box.label_below:
            body.extend(
                _stacked_lines_from(
                    box.text,
                    box.x + box.w / 2,
                    box.y + box.h + 2,
                    "middle",
                    box_text_color(box),
                )
            )
        else:
            block_height = sum(line.size * LINE_HEIGHT for line in box.text)
            body.extend(
                _stacked_lines(
                    box.text,
                    box.x + box.w / 2,
                    box_text_center(box, block_height),
                    "middle",
                    box_text_color(box),
                )
            )
        if closing:
            body.append(closing)
        if grouped:
            body.extend(heads.get(box.id, []))
            body.extend(icons.get(box.id, []))
        opening = (
            _open_part(node_id(prefix, box.id), "node", "node", box.id, type=box.kind)
            if grouped
            else ""
        )
        parts.extend(wrapped(opening, body))

    parts.extend(loose_circles)
    parts.extend(loose_icons)

    # Relation and frame labels go last so no box can cover them.
    first_name = {}
    for line, name in zip(scene.lines, line_names):
        if line.source and line.target:
            first_name.setdefault((line.source, line.target), name)
    for pill in scene.pills:
        owner = first_name.get((pill.source, pill.target), "")
        parts.extend(wrapped(_open_for("edge-label", owner), _pill(pill)) if owner else _pill(pill))

    for index, line in enumerate(scene.lines):
        body = _line_label(line) + _line_marker(line)
        opening = _open_for("edge-label", line_names[index]) if grouped else ""
        parts.extend(wrapped(opening, body))

    for frame in scene.frames:
        parts.extend(wrapped(_open_for("group-label", frame.id), _frame_label(frame)))

    for label in scene.labels:
        # An operator tag or a gate is named after its part: "<frame>-tag", "<node>-gate".
        owner = label.id.rsplit("-", 1)[0] if "-" in label.id else ""
        opening = (
            _open_for("label", owner)
            if owner in known
            else f'<g id="{prefix}label-{_safe_id(label.id)}" class="df-label">'
        )
        parts.extend(wrapped(opening, _scene_label(label)))

    if scene.key is not None:
        parts.append('<g class="diagram-key">')
        parts.extend(_key(scene.key))
        parts.append("</g>")

    if scene.legend is not None:
        parts.append('<g class="diagram-legend">')
        parts.extend(_legend(scene.legend))
        parts.append("</g>")

    if scene.caption:
        parts.append(
            _text_element(
                SceneText(scene.caption, 10.0, bold=True),
                scene.width / 2,
                scene.height - 8,
                "middle",
                DIAGRAM_STYLES["boundary"]["text"],
            )
        )

    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)
