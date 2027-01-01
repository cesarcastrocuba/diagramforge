"""Relation labels beside their arrow (DG-DEC-017)."""

from diagramforge import build_scene, parse_diagram
from diagramforge import labelplace
from diagramforge.layout import line_label_rect, line_points

SOURCE = """
type: c4-container
elements:
  - {id: a, kind: container, label: Orders, at: [0, 0]}
  - {id: b, kind: container, label: Payments, at: [0, 1]}
  - {id: c, kind: database, label: Ledger, at: [1, 1]}
relations:
  - {from: a, to: b, label: Charges the card, technology: HTTPS}
  - {from: b, to: c, label: Writes entries}
"""


def _crosses_own_line(line):
    rect = line_label_rect(line)
    points = line_points(line)
    return any(labelplace._crosses(rect, (p, q), pad=0.0) for p, q in zip(points, points[1:]))


def test_labels_move_beside_their_line_and_lose_the_panel():
    scene = build_scene(parse_diagram(SOURCE))
    labelled = [line for line in scene.lines if line.label]
    beside = [line for line in labelled if line.label_beside]
    assert beside
    assert not any(_crosses_own_line(line) for line in beside)


def test_a_label_without_room_stays_on_its_line_with_its_panel():
    # The 70 pt run between two neighbouring containers has no room beside it.
    scene = build_scene(parse_diagram(SOURCE))
    short = next(line for line in scene.lines if line.target == "b")
    assert not short.label_beside
    assert _crosses_own_line(short)


def test_switching_off_restores_labels_on_the_line():
    labelplace.ENABLED = False
    try:
        scene = build_scene(parse_diagram(SOURCE))
    finally:
        labelplace.ENABLED = True
    assert not any(line.label_beside for line in scene.lines)
