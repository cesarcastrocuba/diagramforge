"""DiagramForge YAML figures for the books, drawn in the books' ``book`` look.

A book may keep a DiagramForge source (``assets/diagrams/src/<name>.yaml``: a timeline, a
swimlane, a pyramid, any of the diagram types) beside its Graphviz sources. ``handbookforge
diagrams`` renders it to ``assets/diagrams/rendered/<name>.png`` with the same width rules,
resolution and transparent background as the Graphviz figures, and records it in the same
manifest, so ``--check`` proves it without any renderer.

The look is one palette shared with the Graphviz ``book`` style (:data:`LOOK`): near-white
panels, a slate grey for lines and text, one blue accent and four light tints for the types that
colour their parts (mind maps, infographics, charts). DiagramForge's own tokens are patched only
while a book figure is drawn; nothing changes for documents, decks or the DiagramForge site.

Drawing needs WeasyPrint (``diagramforge[pdf]``) and Poppler's ``pdftocairo``; checking needs
neither.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

__all__ = ["LOOK", "book_tokens", "document_scene", "look_digest", "render_png", "scene", "svg"]

LOOK = {
    "version": 10,
    # One family with the Graphviz figures: these types draw near-white boxes with a thin grey
    # border, plain text and grey arrows; colour stays where it carries meaning (decision
    # outcomes, charts, mind map branches).
    "plain_types": ["steps", "cycle", "bands", "pyramid", "funnel", "timeline", "before-after", "compare",
                    "quadrant", "stats", "decision-tree"],
    "round_radius": 14.0,
    # Titles in the plain types: "bold" (dark, over a grey detail), "plain" (all regular) or "accent" (blue).
    "titles": "bold",
    # Book pages print figures narrower than DiagramForge's own canvas: text is drawn larger, so
    # that at the print scale a title prints at 9 pt, the Graphviz figures' size.
    "text_scale": 1.225,
    # Figures print at this share of their canvas, so their text matches the Graphviz figures.
    "print_scale": 0.6,
    # Boxes fit their text, as Graphviz nodes do: these margins (7.8 and 6 pt printed, as the
    # Graphviz book style's) and, for steps and cycles, these widths as the wrap limits.
    "fit_pad": [13.0, 10.0],
    # Longer arrows between steps and around a cycle, as in the Graphviz figures.
    "step_width": 165.0,
    "step_gap": 48.0,
    "step_row_gap": 48.0,
    "cycle_width": 200.0,
    "cycle_spacing": 20.0,
    # A compact pyramid: wider side texts (fewer lines), a steeper triangle, a shorter leader.
    "pyramid": {"PYRAMID_SIDE_W": 330.0, "PYRAMID_MIN_LEVEL": 44.0, "PYRAMID_BASE_RATIO": 0.9,
                "PYRAMID_MIN_BASE": 200.0, "PYRAMID_SIDE_GAP": 28.0,
                # A cut top, as the chapter cards (16% of the base): the levels keep closer proportions.
                "PYRAMID_APEX": 0.16},
    "text": "#1f2933",
    "muted": "#3e4c59",
    "border": "#7b8794",
    "panel": "#f5f7fa",
    "accent": "#0065b3",
    "accent_light": "#e6f0fa",
    "danger": "#b42318",
    # (fill, stroke) for parts that a type colours one by one, in order.
    "tints": [
        ["#e6f0fa", "#0065b3"],
        ["#e3f2ef", "#0f7b6c"],
        ["#eef0f3", "#52606d"],
        ["#fbf1e1", "#a8650d"],
    ],
}
"""The book look. A change here changes every YAML figure of every book: bump ``version``."""


def look_digest() -> str:
    """A stable digest of :data:`LOOK`, recorded in the manifest's composed-source hash."""

    return hashlib.sha256(json.dumps(LOOK, sort_keys=True).encode()).hexdigest()


def _patch(data: dict) -> dict:
    """DiagramForge's token data with the book look applied to the diagram roles."""

    look = LOOK
    diagram = data["diagram"]
    for name, role in diagram["classic"].items():
        if isinstance(role, dict) and "fill" in role and role["fill"] != "none":
            external = "external" in name
            role.update(
                fill="#ffffff" if external else look["accent_light"],
                text=look["text"],
                stroke=look["border"] if external else look["accent"],
            )
    lane = diagram["swimlane"]
    lane["task"].update(fill=look["panel"], stroke=look["border"], text=look["text"])
    lane["decision"].update(fill="#ffffff", stroke=look["accent"], text=look["accent"])
    lane["lane_even"]["fill"] = "#f8fafc"
    lane["lane_odd"]["fill"] = "#ffffff"
    for key in ("start", "end"):
        lane[key].update(stroke=look["text"])
    flow = diagram["dataflow"]
    flow["process"].update(fill=look["accent_light"], stroke=look["accent"], text=look["text"])
    flow["external"].update(fill="#ffffff", stroke=look["border"], text=look["text"])
    flow["trust"]["stroke"] = look["danger"]
    return data


def book_tokens():
    """The packaged tokens with the book look applied."""

    from diagramforge import host

    base = host.default_host().load_tokens()
    return host.Tokens(_patch(copy.deepcopy(base.data)))


def _replace(target: dict, value: dict) -> None:
    # Modules import these dicts by name, so they are changed in place, never rebound.
    target.clear()
    target.update(copy.deepcopy(value))


def _one_more_line(wrap):
    def wrapped(text, width, size, limit):
        return wrap(text, width, size, limit + 1)

    return wrapped


@contextmanager
def _book_look() -> Iterator[None]:
    """Draw with the book look, then put DiagramForge's own look back.

    DiagramForge reads its diagram tokens once, when a module is imported; the look is applied
    to those module values for the drawing and restored afterwards.
    """

    from diagramforge import dataflow, host, infographic, kit, layout, mindmap, svg as svg_module, swimlane, trees

    tokens = book_tokens()
    diagram = tokens.data["diagram"]
    standalone = host.default_host()
    patched = host.Host(
        current_tokens=lambda: tokens,
        load_tokens=lambda path=None: tokens,
        builtin_data=standalone.builtin_data,
        platform_data=standalone.platform_data,
        finalize_pdf=standalone.finalize_pdf,
    )
    lanes = {k: {**v, "width": swimlane.SWIMLANE_STYLES[k].get("width", 1.0)} for k, v in diagram["swimlane"].items()}
    dicts = [
        (layout.DIAGRAM_STYLES, diagram["classic"]),
        (dataflow.DATAFLOW_STYLES, diagram["dataflow"]),
        (swimlane.SWIMLANE_STYLES, lanes),
    ]
    tints = tuple(tuple(pair) for pair in LOOK["tints"])
    values = [
        (mindmap, "BRANCH_TINTS", tints),
        (infographic, "BRANCH_TINTS", tints),
        (dataflow, "TRUST_STROKE", diagram["dataflow"]["trust"]["stroke"]),
        (swimlane, "LANE_FILLS", tuple(diagram["swimlane"][k]["fill"] for k in ("lane_even", "lane_odd"))),
    ]
    scale = LOOK["text_scale"]
    for module, names in ((kit, ("LINE_H", "LABEL_SIZE", "TEXT_SIZE")),
                          (infographic, ("LINE_H", "LABEL_SIZE", "TEXT_SIZE")),
                          (mindmap, ("LINE_H",)), (layout, ("LABEL_SIZE",))):
        values += [(module, name, getattr(module, name) * scale) for name in names]
    values += [(infographic, "STEP_GAP", LOOK["step_gap"]), (infographic, "STEP_ROW_GAP", LOOK["step_row_gap"]),
               (infographic, "CYCLE_SPACING", LOOK["cycle_spacing"]), (infographic, "STEP_WIDTH", LOOK["step_width"]),
               (infographic, "CYCLE_WIDTH", LOOK["cycle_width"]),
               (infographic, "STEP_EQUAL_HEIGHT", False), (infographic, "FIT_TEXT", True), (trees, "FIT_TEXT", True)]
    values += [(module, name, LOOK["fit_pad"][i]) for module in (infographic, trees)
               for i, name in enumerate(("FIT_PAD_X", "FIT_PAD_Y"))]
    values += [(infographic, name, value) for name, value in LOOK["pyramid"].items()]
    values.append((svg_module, "ROUND_RADIUS", LOOK["round_radius"]))
    # Larger text needs room: one more line before a text is cut, and the block label scaled too.
    values += [(module, name, _one_more_line(getattr(module, name))) for module, name in ((kit, "wrap"),
                                                                                       (infographic, "_wrap"))]
    defaults = kit.block.__defaults__
    values.append((kit.block, "__defaults__", defaults[:-1] + (defaults[-1] * scale,)))
    saved_dicts = [(target, copy.deepcopy(target)) for target, _ in dicts]
    saved_values = [(module, name, getattr(module, name)) for module, name, _ in values]
    try:
        for target, value in dicts:
            _replace(target, value)
        for module, name, value in values:
            setattr(module, name, value)
        with host.use_host(patched):
            yield
    finally:
        for target, value in saved_dicts:
            _replace(target, value)
        for module, name, value in saved_values:
            setattr(module, name, value)


def scene(source: str):
    """Lay out one DiagramForge YAML source in the book look (no caption: the book has one)."""

    from diagramforge.layout import build_scene
    from diagramforge.model import DiagramError, parse_diagram

    with _book_look():
        try:
            drawn = build_scene(parse_diagram(source), caption=False)
        except DiagramError as error:
            raise SystemExit(f"invalid DiagramForge source: {error}") from error
    # No white panels on the book's tinted page: labels show the page, and white boxes take the
    # panel colour of the Graphviz figures' nodes.
    if _type(source) in LOOK["plain_types"]:
        _plain(drawn)
    segments = [segment for line in drawn.lines for segment in _segments(line)]
    drawn.labels = [_beside(dataclasses.replace(label, fill="none"), segments) if _white(label.fill) else label
                    for label in drawn.labels]
    drawn.boxes = [dataclasses.replace(box, fill=LOOK["panel"]) if _white(box.fill) else box for box in drawn.boxes]
    return drawn


def _type(source: str) -> str:
    import yaml

    try:
        return str((yaml.safe_load(source) or {}).get("type", ""))
    except yaml.YAMLError:
        return ""


# Tints that mark a meaning (a decision's outcome), kept in the plain look.
_MEANING = ("#fde2e1", "#fef0c7", "#dcfae6")  # security_style BAD, MIDDLE, GOOD


def _plain(drawn) -> None:
    """The Graphviz figures' box: near-white, thin grey border, grey arrows.

    Blue means one thing, the key box (an item marked ``highlight``), drawn as the Graphviz
    figures' focal node. Weight makes the hierarchy: a title over its detail is bold and dark, the
    detail regular and grey; a title alone is regular. Red, amber and green stay for outcomes.
    """
    titles = LOOK.get("titles", "bold")
    boxes = []
    for box in drawn.boxes:
        if box.kind == "infographic-badge":
            colour = LOOK["accent"] if titles == "accent" else LOOK["border"]
            box = dataclasses.replace(box, fill=colour, stroke=colour)
        elif box.shape == "diamond":
            texts = tuple(dataclasses.replace(t, bold=False, color=LOOK["text"]) for t in box.text)
            box = dataclasses.replace(box, fill=LOOK["panel"], stroke=LOOK["border"], stroke_width=1.0, text=texts,
                                      text_color=LOOK["text"])
        elif box.kind == "infographic-cell" and box.stroke == "none":
            # A panel's heading (before-after): bold dark text on the panel, no frame of its own.
            texts = tuple(dataclasses.replace(t, bold=True, color=LOOK["text"]) for t in box.text)
            box = dataclasses.replace(box, fill="none", text=texts, text_color=LOOK["text"])
        elif box.fill and box.fill.lower() not in _MEANING and box.fill != "none":
            key = box.stroke_width >= 2.5
            box = dataclasses.replace(
                box, fill=LOOK["accent_light"] if key else LOOK["panel"], stroke=LOOK["accent"] if key else LOOK["border"],
                stroke_width=1.8 if key else 1.0, text=_weights(box.text, titles), text_color=LOOK["text"])
        boxes.append(box)
    drawn.boxes = boxes
    drawn.lines = [dataclasses.replace(line, stroke=LOOK["border"]) for line in drawn.lines]
    title = LOOK["accent"] if titles == "accent" else LOOK["text"]
    drawn.labels = [dataclasses.replace(label, text=tuple(dataclasses.replace(t, color=title) if t.bold
                                                          else t for t in label.text)) for label in drawn.labels]


def _weights(texts, titles):
    detail = any(not t.bold for t in texts)
    out = []
    for t in texts:
        if not t.bold:
            out.append(dataclasses.replace(t, color=LOOK["muted"]))
        elif titles == "plain" or not detail:
            out.append(dataclasses.replace(t, bold=False, color=LOOK["text"]))
        else:
            out.append(dataclasses.replace(t, color=LOOK["accent"] if titles == "accent" else LOOK["text"]))
    return tuple(out)


def _segments(line):
    points = [(line.x1, line.y1), *(getattr(line, "points", None) or ()), (line.x2, line.y2)]
    return list(zip(points, points[1:]))


def _beside(label, segments):
    """Without its white panel, a label that sat on a line moves beside it: right of a vertical
    line, above a horizontal one, so text and line never overlap."""
    left, top, right, bottom = label.x, label.y, label.x + label.w, label.y + label.h
    for (x1, y1), (x2, y2) in segments:
        if abs(x1 - x2) < 1 and left < x1 < right and min(y1, y2) < bottom and max(y1, y2) > top:
            words = max(len(t.text) for t in label.text) * max(t.size for t in label.text) * 0.6 if label.text else 0
            width = min(label.w, words + 8)
            return dataclasses.replace(label, x=x1 + 3, w=width, align="left")
        if abs(y1 - y2) < 1 and top < y1 < bottom and min(x1, x2) < right and max(x1, x2) > left:
            return dataclasses.replace(label, y=y1 - label.h - 1)
    return label


def _white(fill) -> bool:
    return isinstance(fill, str) and fill.lower() in ("#ffffff", "#fff", "white")


def svg(source: str) -> str:
    """One YAML source as SVG in the book look, without a background."""

    from diagramforge.svg import scene_to_svg

    with _book_look():
        return _transparent(scene_to_svg(scene(source)))


def _transparent(text: str) -> str:
    # A canvas rectangle (one that covers the whole drawing from its corner), when the emitter
    # draws one, loses its fill so the page shows; every other rectangle is a shape and keeps it.
    box = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', text)
    if box is None:
        return text
    width = float(box.group(1))

    def clear(match):
        tag = match.group(0)
        x = re.search(r'\bx="([\d.]+)"', tag)
        w = re.search(r'\bwidth="([\d.]+)"', tag)
        if (x is None or float(x.group(1)) == 0) and w is not None and abs(float(w.group(1)) - width) < 0.5:
            return re.sub(r'fill="#[0-9A-Fa-f]{6}"', 'fill="none"', tag)
        return tag

    return re.sub(r"<rect\b[^>]*>", clear, text)


_SIZE = re.compile(r'width="([\d.]+)(?:pt)?"[^>]*?height="([\d.]+)(?:pt)?"')


def render_png(source: str, out: Path, dpi: int, target_width_px: int) -> int:
    """Draw ``source`` to ``out`` as a transparent PNG; return the resolution to declare in it.

    The resolution is ``dpi`` unless the figure would be wider than ``target_width_px``; then it
    shrinks so the PNG is that wide, as Graphviz's size cap does for the ``.dot`` figures.
    """

    try:
        from weasyprint import HTML
    except Exception as error:  # pragma: no cover - depends on the machine
        raise SystemExit("drawing a YAML figure needs WeasyPrint: pip install 'diagramforge[pdf]'") from error
    if shutil.which("pdftocairo") is None:  # pragma: no cover - depends on the machine
        raise SystemExit("drawing a YAML figure needs Poppler's pdftocairo")
    drawing = svg(source)
    match = _SIZE.search(drawing)
    if match is None:
        raise SystemExit("the drawing has no size")
    width, height = float(match.group(1)), float(match.group(2))
    used = min(dpi, int(target_width_px * 72 / width))
    page = (
        '<!doctype html><html><head><meta charset="utf-8"><style>'
        f"@page {{ size: {width}pt {height}pt; margin: 0; }} html, body {{ margin: 0; padding: 0; "
        f"background: transparent; }} svg {{ width: {width}pt; height: {height}pt; display: block; }}"
        f"</style></head><body>{drawing}</body></html>"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        html = Path(folder) / "figure.html"
        pdf = Path(folder) / "figure.pdf"
        html.write_text(page, encoding="utf-8")
        HTML(str(html)).write_pdf(str(pdf))
        subprocess.run(
            ["pdftocairo", "-png", "-transp", "-r", str(used), "-singlefile", str(pdf), str(out.with_suffix(""))],
            check=True,
            capture_output=True,
        )
    # The PNG keeps its pixels; its declared resolution makes it print at the look's scale.
    return round(used / LOOK["print_scale"])


# --- The book look for documents (DG-DEC-016) --------------------------------------------------
#
# A document that a forge prints (a case's PDF or Word file) may draw its diagrams in the books'
# sober look while its web page keeps DiagramForge's colours. Only colours change: every position,
# size and text stays as laid out, so a figure takes the same room in both looks.

def _hue(colour):
    """Hue (degrees), saturation and lightness of ``#rrggbb``, or None for anything else."""
    import colorsys

    if not isinstance(colour, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        return None
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lightness, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, lightness


def _meaning(colour) -> bool:
    """A red, amber or green that says something (risk, status, an outcome): it stays."""
    found = _hue(colour)
    if found is None:
        return False
    hue, saturation, lightness = found
    if saturation < 0.35 or lightness > 0.97:
        return False
    return hue < 60 or hue >= 330 or 80 <= hue <= 165


def _dark(colour) -> bool:
    found = _hue(colour)
    return found is not None and found[2] < 0.55


def _key_boxes(boxes) -> set:
    """The one key box: the only emphasised box in a non-meaning colour, if there is exactly one."""
    emphasised = [i for i, box in enumerate(boxes)
                  if box.stroke_width >= 1.5 and not _meaning(box.fill) and _hue(box.fill)
                  and not _white(box.fill) and box.fill.lower() not in ("none",)]
    return set(emphasised) if len(emphasised) == 1 else set()


def _sober_text(texts, dark_fill: bool):
    out = []
    for t in texts:
        if t.color and (_meaning(t.color) or dark_fill or not _hue(t.color) or _hue(t.color)[2] > 0.7):
            colour = LOOK["text"] if t.bold else LOOK["muted"]
            out.append(dataclasses.replace(t, color=None if not t.color else colour))
        else:
            out.append(t)
    return tuple(out)


def _sober_box(box, key: bool = False):
    if box.fill in (None, "none") and box.shape not in ("store",):
        stroke = box.stroke if _meaning(box.stroke) else LOOK["border"]
        return dataclasses.replace(box, stroke=stroke)
    if _meaning(box.fill):
        return box
    if _dark(box.fill) and not box.text and box.w <= 24 and box.h <= 24:
        # A small solid mark without text (a state machine's start dot) stays solid.
        return dataclasses.replace(box, fill=LOOK["text"], stroke=LOOK["text"])
    dark = _dark(box.fill)
    if key:
        fill, stroke, width = LOOK["accent_light"], LOOK["accent"], max(box.stroke_width, 1.5)
    elif box.shape == "store" or box.fill in (None, "none"):
        fill, stroke, width = box.fill, LOOK["border"], box.stroke_width
    elif box.stroke_width == 0 or box.stroke == box.fill and not dark:
        # A band or a text cell without a border (a timeline's time column): the page shows.
        fill, stroke, width = "none" if _white(box.fill) or _hue(box.fill) and _hue(box.fill)[2] > 0.96 else LOOK["panel"], \
            "none" if box.stroke_width == 0 else LOOK["border"], box.stroke_width
    else:
        fill, stroke, width = LOOK["panel"], LOOK["border"], min(box.stroke_width, 1.0)
    text_color = LOOK["text"] if (dark or box.text_color is None or _meaning(box.text_color)
                                  or (_hue(box.text_color) or (0, 0, 0))[2] > 0.7) else box.text_color
    themed = dataclasses.replace(box, fill=fill, stroke=stroke, stroke_width=width, text_color=text_color,
                                 text=_sober_text(box.text, dark), chrome_color=LOOK["border"] if box.chrome_color else None)
    if box.decorations:
        themed = dataclasses.replace(themed, decorations=tuple(_sober_decoration(d) for d in box.decorations))
    return themed


def _sober_decoration(decoration):
    """Chrome drawn over a box (a browser's dots, a table's header band and its text), recoloured in place."""
    if decoration.kind == "text":
        fill = decoration.fill if _meaning(decoration.fill) else (LOOK["text"] if decoration.bold else LOOK["muted"])
        return dataclasses.replace(decoration, fill=fill)
    fill = decoration.fill
    if fill and fill != "none" and not _meaning(fill) and not _white(fill):
        fill = "#e4e7eb"
    stroke = decoration.stroke if _meaning(decoration.stroke) or not decoration.stroke else LOOK["border"]
    return dataclasses.replace(decoration, fill=fill, stroke=stroke)


def _sober_line(line):
    if _meaning(line.stroke) and line.tone in ("warning", "critical", "positive"):
        return line
    return dataclasses.replace(line, stroke=LOOK["border"],
                               marker_fill=LOOK["panel"] if line.marker_fill else None,
                               marker_stroke=LOOK["border"] if line.marker_stroke else None,
                               marker_text_color=LOOK["text"] if line.marker_text_color else None)


def _sober_frame(frame):
    if _meaning(frame.stroke):
        # A trust boundary keeps its red: it marks where the risk is.
        return frame
    fill = None if frame.fill is None else ("none" if frame.fill == "none" else LOOK["panel"])
    return dataclasses.replace(frame, stroke=LOOK["border"], fill=fill,
                               label_color=LOOK["text"] if frame.label_color else None,
                               sublabel_color=LOOK["muted"] if frame.sublabel_color else None)


def _sober_circle(circle):
    if _dark(circle.fill) and _dark(circle.stroke) and circle.fill == circle.stroke and circle.r < 8:
        # A state machine's start dot stays solid, in the text colour.
        return dataclasses.replace(circle, fill=LOOK["text"], stroke=LOOK["text"])
    return dataclasses.replace(circle, fill=LOOK["panel"], stroke=LOOK["border"], stroke_width=1.0)


# Types whose colours are the data (a heat map, unit counts): the book look leaves them alone.
DOCUMENT_KEEP_COLOURS = ("capability-map", "units", "layered-view")


def document_scene(scene, diagram_type: str = ""):
    """A laid-out scene recoloured in the book look, for a printed document (DG-DEC-016).

    Grey boxes with a thin border and dark text; blue only for the one key box (the figure's only
    emphasised box, such as an attack tree's goal); red, amber and green only where they carry a
    meaning (risk, status, an outcome, a trust boundary). Geometry and text are untouched, so the
    same source prints in this look and shows in colour on the web. A type whose colours are its
    data (:data:`DOCUMENT_KEEP_COLOURS`) is returned as it is.
    """
    if diagram_type in DOCUMENT_KEEP_COLOURS:
        return scene
    if diagram_type in LOOK["plain_types"]:
        # The books' own figure types: the same treatment as a book figure (numbers, steps and
        # levels drawn in sequence colours become grey; only the marked key box is blue).
        _plain(scene)
        scene.labels = [dataclasses.replace(label, text=tuple(
            dataclasses.replace(t, color=LOOK["text"] if t.bold else LOOK["muted"]) if t.color else t
            for t in label.text)) for label in scene.labels]
        return scene
    keys = _key_boxes(scene.boxes)
    scene.boxes = [_sober_box(box, index in keys) for index, box in enumerate(scene.boxes)]
    scene.lines = [_sober_line(line) for line in scene.lines]
    scene.frames = [_sober_frame(frame) for frame in scene.frames]
    scene.circles = [_sober_circle(circle) for circle in scene.circles]
    scene.labels = [dataclasses.replace(label, stroke=LOOK["border"] if label.stroke else None,
                                        text_color=LOOK["text"]) for label in scene.labels]
    scene.pills = [dataclasses.replace(pill, stroke=LOOK["border"]) for pill in scene.pills]
    if scene.legend is not None:
        items = []
        for item in scene.legend.items:
            items.append(dataclasses.replace(
                item,
                swatch=_sober_box(item.swatch) if item.swatch is not None else None,
                head=_sober_circle(item.head) if item.head is not None else None,
                line=_sober_line(item.line) if item.line is not None else None,
                frame=_sober_frame(item.frame) if item.frame is not None else None,
            ))
        scene.legend = dataclasses.replace(scene.legend, items=tuple(items))
    return scene
