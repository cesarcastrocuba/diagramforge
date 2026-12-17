# Source of these fixtures

`ch01-ea-purpose.dot` and `ch02-operating-models.dot` are copied unchanged from the Enterprise
Architecture Handbook (`cesarcastrocuba/handbook-enterprise-architecture`, `assets/diagrams/src/`),
by the same author, licensed CC BY-SA 4.0. The tests use them to prove that the `classic` style
composes exactly what that book's manifest froze (`styled_source_sha256`).

`reveal.dot` is written for the tests of `diagramforge.reveal`; `reveal.svg` is that source drawn
by `diagramforge.graphviz.svg` (Graphviz 2.43, `transparent` style), so the tests need no Graphviz.
