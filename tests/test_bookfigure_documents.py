"""The book look for documents (DG-DEC-016): colours only, meaning kept, geometry untouched."""

from diagramforge import build_scene, parse_diagram
from diagramforge.bookfigure import LOOK, document_scene

C4 = """
type: c4-container
title: Agent
elements:
  - {id: user, kind: person, label: Staff}
  - {id: app, kind: container, label: Orchestrator, technology: Python}
  - {id: ext, kind: system, label: Payments, external: true}
relations:
  - {from: user, to: app, label: Uses}
  - {from: app, to: ext, label: Calls}
"""

TREE = """
type: attack-tree
title: Get money
nodes:
  - {id: goal, label: "Get money through the agent"}
  - {id: split, label: "Split a refund", parent: goal, feasibility: high, mitigations: ["Limit on the order total"]}
  - {id: claim, label: "Claim a delay", parent: goal, feasibility: low, mitigations: ["Delivery status checked"]}
"""

def _scene(source):
    diagram = parse_diagram(source)
    return diagram, build_scene(diagram, caption=False)


def test_c4_boxes_turn_grey_and_keep_their_place():
    diagram, before = _scene(C4)
    places = [(b.x, b.y, b.w, b.h) for b in before.boxes]
    after = document_scene(_scene(C4)[1], diagram.type)
    assert [(b.x, b.y, b.w, b.h) for b in after.boxes] == places
    assert {b.fill for b in after.boxes} == {LOOK["panel"]}
    assert {b.text_color for b in after.boxes} == {LOOK["text"]}
    assert all(line.stroke == LOOK["border"] for line in after.lines)


def test_attack_tree_keeps_feasibility_colours_and_one_blue_goal():
    diagram, before = _scene(TREE)
    risk = {b.fill for b in before.boxes if b.kind == "attack-node" and b.stroke_width < 1.5}
    after = document_scene(before, diagram.type)
    assert risk <= {b.fill for b in after.boxes}
    blue = [b for b in after.boxes if b.fill == LOOK["accent_light"]]
    assert len(blue) == 1 and blue[0].stroke == LOOK["accent"]
    assert all(b.fill == LOOK["panel"] for b in after.boxes if b.kind == "attack-mitigation")


def test_types_whose_colours_are_data_are_left_alone():
    scene = _scene(C4)[1]
    fills = [b.fill for b in scene.boxes]
    assert [b.fill for b in document_scene(scene, "capability-map").boxes] == fills
