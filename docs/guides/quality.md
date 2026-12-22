# Quality report and checks

What `diagramforge check` reports about a diagram and what `diagramforge report` measures, so a
diagram can be checked in CI before it is published.

## Checks and notation warnings

`diagramforge check` also reports three notation warnings, for C4 and deployment diagrams
only. Warnings are printed but never fail the check (nor a host's build):

| Rule | When |
| --- | --- |
| `diagram_vague_label` | a relation label is a generic word such as "Uses", "Calls" or "Connects to" |
| `diagram_missing_description` | a person, system, container or component has no `description` |
| `diagram_missing_technology` | a container, component, database or queue has no `technology`, or a relation between two containers does |

A relation ends on the visible outline of the shape it touches, not on the
rectangle around it: the arrowhead of a line into a database stops on the curve
of its top, one into a circle on the circle, and one into a diamond on its edge.

```bash
# Render one diagram YAML file to out/payments.svg
diagramforge render diagrams/payments.yaml -o out/payments.svg

# Check a diagram file, or every block of a Markdown file; exits 1 on an error, 0 on warnings only
diagramforge check diagrams/payments.yaml notes/architecture.md
```

`check` reports diagram problems with their rule name (`diagram_syntax`,
`diagram_kind`, `diagram_duplicate_id`, `diagram_unknown_reference`,
`diagram_overlap`, `diagram_boundary_overlap`, `diagram_boundary_nesting`,
`diagram_self_relation`, `diagram_line_crosses_element`,
`diagram_line_hugs_element`, `diagram_text_overflow`,
`diagram_line_crossings` (an info count for the compact layout),
plus `diagram_node_cycle`, `diagram_node_parent` for deployment nodes and nested
boundaries, and `diagram_fragment` for sequence fragments). Relations between the
same pair of elements are offset so they do not overlap. A diagram wider than three grid
columns (660 pt, from `3*CELL_W + 2*GAP_X + 2*MARGIN`) is wider than a portrait page prints
cleanly. A host that prints pages decides what to do: DocForge gives such a diagram a landscape
page of its own (see [Word and PowerPoint](office.md#page-orientation)) and its
`validate` warns `diagram_too_wide` only when it is still too wide there.

## Quality report

`diagramforge report <file>` measures each diagram (each block of a Markdown file) and writes
nothing. It reports:

- the smallest text, on its slide region in a deck;
- crossing pairs;
- bends, in total and the most on one line;
- the total line length;
- pills hidden or shortened;
- the whitespace balance (the widest gap between tracks over the narrowest);
- the phase 16 steps taken.

`--json` prints the same data for CI, following the JSON Schema the package ships,
[`diagram-report.schema.json`](https://github.com/cesarcastrocuba/diagramforge/blob/main/src/diagramforge/schemas/diagram-report.schema.json)
(`diagramforge.report.REPORT_SCHEMA`). `--baseline <saved.json>` shows each metric's change
against an earlier report.

```bash
diagramforge report diagrams/payments.yaml --json > before.json
diagramforge report diagrams/payments.yaml --baseline before.json
```

