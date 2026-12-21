# Word and PowerPoint

How a diagram is drawn in Word and PowerPoint and how it fits a page; how DiagramForge places the
elements when the YAML gives no positions is in [Layout and routing](../concepts/layout.md). Where a diagram goes inside a document (slides,
captions, landscape pages) is the host forge's job: DocForge's is in
[Diagrams in documents](in-documents.md).

## In presentations

`diagramforge.pptx` draws the scene with native PowerPoint shapes and connectors glued to the
boxes, scaled into the region the host gives it and centred. A relation that shares its pair
with another one keeps its offset scene geometry and is the one case where a connector is not
glued, so the pair stays visible as two lines. Given a slide region, the layout reports the
smallest text it would print there (`scene_slide_font_size`, the `smallest_text` of
`diagramforge report`).

## In Word

`diagramforge.docx` draws the same scene as native DrawingML shapes inside one inline group,
so the diagram flows with the text instead of floating over it and its caption
cannot drift away from it. Boxes are rounded rectangles, a database is a `can`,
a person's head is an ellipse, boundaries are dashed frames, and every relation
carries its label on a white text box. The drawing is scaled down to the section's
text width (page width minus margins), never up, keeping its aspect ratio; the
layout has already wrapped the lines, so Word does not re-wrap them.

Word only glues connectors inside a drawing canvas, so the arrows are not glued to
the boxes: they point at the right places, but they do not follow a box moved in
Word. The caption is a centred, italic paragraph under the drawing.

## Page orientation

A diagram wider than the three columns a portrait page prints cleanly is better on a page of its
own, turned sideways, than scaled down until its text is unreadable. `diagramforge.page` decides:
`auto` (the default) chooses landscape only for a diagram the portrait page would have to shrink
past the three-column measure, and only when the landscape page prints it larger. A diagram that
never raised `diagram_too_wide` stays on a portrait page. Force one or the other per diagram:

```yaml
type: c4-container
orientation: landscape   # auto, portrait or landscape

elements:
  - {id: a, kind: container, label: API, at: [0, 0]}
```

The same field works for every diagram type. `diagramforge layout` keeps it, so a frozen layout
still renders the way you saw it. The host turns the page: DocForge sets the heading and the
figure on a landscape page in PDF and in Word.
