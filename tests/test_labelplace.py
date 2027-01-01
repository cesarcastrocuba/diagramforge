"""Relation labels beside their arrow (DG-DEC-017)."""

from diagramforge import build_scene, parse_diagram, scene_to_svg
from diagramforge import labelplace
from diagramforge.layout import Scene, SceneFrame, SceneLine, SceneText, line_label_rect, line_points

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
    # A canvas too small for the label beside the line: it keeps its place and panel.
    line = SceneLine(x1=10.0, y1=20.0, x2=90.0, y2=20.0,
                     label=(SceneText("A label wider than the drawing", 8.0),))
    scene = labelplace.place_beside(Scene(width=100.0, height=40.0, lines=[line]))
    assert not scene.lines[0].label_beside
    assert _crosses_own_line(scene.lines[0])


def test_the_placement_is_deterministic():
    first = scene_to_svg(build_scene(parse_diagram(SOURCE)))
    assert all(scene_to_svg(build_scene(parse_diagram(SOURCE))) == first for _ in range(3))


def test_a_frame_name_clear_of_every_line_loses_its_panel():
    frame = SceneFrame(id="f", label="Platform", x=10.0, y=10.0, w=200.0, h=100.0)
    scene = labelplace.place_beside(Scene(width=240.0, height=140.0, frames=[frame],
                                          lines=[SceneLine(x1=0.0, y1=0.0, x2=1.0, y2=0.0,
                                                           label=(SceneText("x", 8.0),))]))
    assert scene.frames[0].label_fill == "none"


def test_switching_off_restores_labels_on_the_line():
    labelplace.ENABLED = False
    try:
        scene = build_scene(parse_diagram(SOURCE))
    finally:
        labelplace.ENABLED = True
    assert not any(line.label_beside for line in scene.lines)
