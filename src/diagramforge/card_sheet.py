"""The panels of a card in the book look: a chapter on a full page (DG-DEC-015).

A card whose ``look`` is ``book`` takes the sober palette of a book's figures (grey boxes, dark
text, blue only for the one key box) and lays its panels out as the sections of a page, one under
the other, two half panels side by side. Each kind of panel has its own fixed drawing:

- ``key``: the one blue box (the chapter's Key Takeaway);
- ``takeaways`` and ``outcomes``: numbered items, in one or two columns;
- ``when`` and ``note``: items with a chevron;
- ``checklist``: items with an empty box to tick;
- ``decisions`` and ``pitfalls``: entries, each a bold title with its options or its fix under it
  and, for a decision, the section it comes from beside it;
- ``results``: entries as tiles in a row (a measure and what it measures);
- ``links``: entries as chips, each a link when it has one.

Only rectangles, circles, lines and text are drawn, so the Word drawing (``card_word``) and the
PNG are the same page.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from diagramforge.card import (
    LEADING,
    CardDiagram,
    CardPanel,
    _link,
    _n,
    _part,
    _rect,
    _text,
    text_width,
    wrap,
)

SHEET: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF", "ink": "#1F2933", "muted": "#52606D", "line": "#CBD2D9", "border": "#7B8794",
        "panel": "#F5F7FA", "head": "#1F2933", "head_ink": "#FFFFFF", "chip": "#EEF0F3", "chip_ink": "#1F2933",
        "accent": "#0065B3", "accent_light": "#E6F0FA", "tint": "14",
    },
    "dark": {
        "bg": "#0B1220", "ink": "#E4E7EB", "muted": "#9AA5B1", "line": "#323F4B", "border": "#7B8794",
        "panel": "#111A2E", "head": "#243B53", "head_ink": "#F5F7FA", "chip": "#1F2933", "chip_ink": "#E4E7EB",
        "accent": "#5AA9E6", "accent_light": "#0B2540", "tint": "33",
    },
}
BODY = 10.2  # the size of every sentence on the sheet
LABEL = 8.6  # a panel's label, in capitals
KEY = 10.8  # the Key Takeaway
GAP = 10.0  # between panels
ITEM_GAP = 4.0  # between the items of a panel
HALF_GAP = 18.0  # between two half panels


def _label(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    title = panel.title.upper()
    markup, used = _text([title], x, y, LABEL, s["muted"], "bold")
    start = x + text_width(title, LABEL, "bold") + 6
    rule = (f'<line x1="{_n(start)}" y1="{_n(y + LABEL * 0.6)}" x2="{_n(x + w)}" y2="{_n(y + LABEL * 0.6)}" '
            f'stroke="{s["line"]}" stroke-width="0.8"/>') if start < x + w else ""
    return markup + rule, used + 2


def _columns(count: int, columns: int) -> List[range]:
    per = -(-count // columns)
    return [range(c * per, min(count, (c + 1) * per)) for c in range(columns)]


def _marked(panel: CardPanel, x: float, y: float, w: float, s, mark: str) -> Tuple[str, float]:
    """Items with a number, a chevron or a box, in ``panel.columns`` columns."""
    parts: List[str] = []
    columns = panel.columns if len(panel.items) > 1 else 1
    col_w = (w - (columns - 1) * HALF_GAP) / columns
    indent = 16.0
    bottom = y
    for column, indices in enumerate(_columns(len(panel.items), columns)):
        cx, cursor = x + column * (col_w + HALF_GAP), y
        for index in indices:
            lines = wrap(panel.items[index], col_w - indent, BODY)
            if mark == "number":
                r = 6.2
                parts.append(f'<circle cx="{_n(cx + r)}" cy="{_n(cursor + BODY * 0.62)}" r="{_n(r)}" fill="{s["chip"]}"/>')
                parts.append(_text([str(index + 1)], cx + r, cursor + BODY * 0.62 - 7.6 * 0.58, 7.6, s["ink"], "bold",
                                   anchor="middle")[0])
            elif mark == "box":
                parts.append(_rect(cx + 0.5, cursor + 1.6, 9.0, 9.0, s["bg"], s["border"], radius=1.5, stroke_width=1.0))
            else:
                parts.append(_text(["›"], cx + 1, cursor, BODY, s["border"], "bold")[0])
            markup, used = _text(lines, cx + indent, cursor, BODY, s["ink"])
            parts.append(markup)
            cursor += used + ITEM_GAP
        bottom = max(bottom, cursor - ITEM_GAP)
    return "".join(parts), bottom - y


def _run_in(title: str, detail: str, x: float, y: float, w: float, s) -> Tuple[str, float]:
    """A bold title with its detail running on after it, muted, on the same lines: the title's
    own lines first, then the detail from where the title's last line ends."""
    title_lines = wrap(title, w, BODY, "semibold")
    parts = [_text(title_lines, x, y, BODY, s["ink"], "semibold")[0]]
    step = BODY * LEADING
    if not detail:
        return parts[0], len(title_lines) * step
    start = text_width(title_lines[-1], BODY, "semibold") + 6
    words = detail.split()
    first: List[str] = []
    while words and text_width(" ".join(first + words[:1]), BODY) <= w - start:
        first.append(words.pop(0))
    row = len(title_lines) - 1
    if first:
        parts.append(_text([" ".join(first)], x + start, y + row * step, BODY, s["muted"])[0])
        row += 1
    else:
        row += 1
    rest = wrap(" ".join(words), w, BODY) if words else []
    if rest:
        parts.append(_text(rest, x, y + row * step, BODY, s["muted"])[0])
    return "".join(parts), (row + len(rest)) * step


def _entries(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    """Entries as a bold title with its options or its sentence under it; a note (the section)
    in a narrow column on the left when any entry has one."""
    parts: List[str] = []
    note_w = 30.0 if any(e.note for e in panel.entries) else 0.0
    tx, tw = x + note_w, w - note_w
    cursor = y
    for entry in panel.entries:
        if entry.note:
            parts.append(_text([entry.note], x, cursor, BODY - 0.6, s["muted"], "bold")[0])
        detail = " · ".join(entry.items) if entry.items else (entry.text or "")
        markup, used = _run_in(entry.title, detail, tx, cursor, tw, s)
        parts.append(_link(markup, entry.link, entry.title))
        cursor += used
        cursor += ITEM_GAP + 1
    return "".join(parts), cursor - y - ITEM_GAP - 1 if panel.entries else 0.0


def _tiles(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    count = max(1, len(panel.entries))
    gap = 8.0
    tile_w = (w - (count - 1) * gap) / count
    pad = 7.0
    bodies = []
    for entry in panel.entries:
        title = wrap(entry.title, tile_w - 2 * pad, BODY, "bold")
        text = wrap(entry.text, tile_w - 2 * pad, BODY - 0.8) if entry.text else []
        bodies.append((title, text))
    height = max((len(t) * BODY + len(d) * (BODY - 0.8)) * LEADING + (2 if d else 0) for t, d in bodies) + 2 * pad
    parts = []
    for index, (title, text) in enumerate(bodies):
        tx = x + index * (tile_w + gap)
        parts.append(_rect(tx, y, tile_w, height, s["panel"], s["line"], radius=5, stroke_width=0.8))
        markup, used = _text(title, tx + pad, y + pad, BODY, s["ink"], "bold")
        parts.append(markup)
        if text:
            parts.append(_text(text, tx + pad, y + pad + used + 2, BODY - 0.8, s["muted"])[0])
    return "".join(parts), height


def _chips(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    parts: List[str] = []
    cx, cy, height, size = x, y, 18.0, BODY - 1.0
    for entry in panel.entries:
        label = f"{entry.note} · {entry.title}" if entry.note else entry.title
        cw = min(text_width(label, size, "semibold") + 16, w)
        if cx + cw > x + w and cx > x:
            cx, cy = x, cy + height + 5
        text = wrap(label, cw - 16, size, "semibold")[:1]
        chip = _rect(cx, cy, cw, height, s["chip"], radius=9) + _text(text, cx + 8, cy + 4.2, size, s["chip_ink"], "semibold")[0]
        parts.append(_link(chip, entry.link, label))
        cx += cw + 5
    return "".join(parts), (cy + height - y) if panel.entries else 0.0


def _key(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    pad = 10.0
    label, used = _text([panel.title.upper()], x + pad, y + pad, LABEL, s["accent"], "bold")
    body, body_h = _text(wrap(panel.text or " ".join(panel.items), w - 2 * pad, KEY), x + pad, y + pad + used + 2, KEY, s["ink"])
    height = pad + used + 2 + body_h + pad - 2
    return _rect(x, y, w, height, s["accent_light"], s["accent"], radius=6, stroke_width=1.2) + label + body, height


def sheet_panel(panel: CardPanel, x: float, y: float, w: float, s) -> Tuple[str, float]:
    """One panel of the sheet at (x, y), ``w`` wide; returns the markup and the height used."""
    if panel.kind == "key":
        return _key(panel, x, y, w, s)
    label, top = _label(panel, x, y, w, s)
    cursor = y + top
    parts = [label]
    if panel.text:
        markup, used = _text(wrap(panel.text, w, BODY), x, cursor, BODY, s["ink"])
        parts.append(markup)
        cursor += used + ITEM_GAP
    if panel.items:
        mark = {"takeaways": "number", "outcomes": "number", "checklist": "box"}.get(panel.kind, "chevron")
        markup, used = _marked(panel, x, cursor, w, s, mark)
        parts.append(markup)
        cursor += used + ITEM_GAP
    for row in panel.rows:
        # Two-column rows (a reader and where to start): the first cell bold, the rest after it.
        markup, used = _run_in(row[0], " ".join(row[1:]), x, cursor, w, s)
        parts.append(markup)
        cursor += used + ITEM_GAP
    if panel.entries:
        draw = {"results": _tiles, "links": _chips}.get(panel.kind, _entries)
        markup, used = draw(panel, x, cursor, w, s)
        parts.append(markup)
        cursor += used + ITEM_GAP
    return _link("".join(parts), panel.link, panel.title), cursor - y - ITEM_GAP


def sheet_panels(card: CardDiagram, x: float, y: float, w: float, s) -> Tuple[str, float]:
    """The card's panels down the page; two half panels in a row share it."""
    parts: List[str] = []
    cursor = y
    index = 0
    panels = card.panels
    while index < len(panels):
        panel = panels[index]
        pair = panel.half and index + 1 < len(panels) and panels[index + 1].half
        if pair:
            half = (w - HALF_GAP) / 2
            left, left_h = sheet_panel(panel, x, cursor, half, s)
            right, right_h = sheet_panel(panels[index + 1], x + half + HALF_GAP, cursor, half, s)
            parts.append(_part(f"panel-{panel.kind}", left))
            parts.append(_part(f"panel-{panels[index + 1].kind}", right))
            cursor += max(left_h, right_h) + GAP
            index += 2
        else:
            markup, used = sheet_panel(panel, x, cursor, w, s)
            parts.append(_part(f"panel-{panel.kind}", markup))
            cursor += used + GAP
            index += 1
    return "".join(parts), cursor - y - (GAP if panels else 0)
