"""The documentation-site pages: every complete YAML example is drawn above its source."""

from __future__ import annotations

import base64
import re
from pathlib import Path

from diagramforge import sitepages

ROOT = Path(__file__).resolve().parents[1]

EXAMPLE = """# Guide

```yaml
type: c4-context
title: "Loans"
alt: "A member uses the loans system."
elements:
  - {id: member, kind: person, label: "Member", at: [0, 0]}
  - {id: loans, kind: system, label: "Loans system", at: [0, 1]}
relations:
  - {from: member, to: loans, label: "Borrows"}
```

```yaml
layout: {direction: TB}
```
"""


def test_a_complete_example_is_drawn_above_its_source():
    page = sitepages.draw_examples(EXAMPLE)
    assert page.count('<figure class="diagram-example">') == 1
    assert page.index("<figure") < page.index("```yaml\ntype: c4-context")
    assert 'alt="A member uses the loans system."' in page
    data = re.search(r'src="data:image/svg\+xml;base64,([^"]+)"', page).group(1)
    assert base64.b64decode(data).decode("utf-8").lstrip().startswith(("<svg", "<?xml"))
    assert "```yaml\nlayout: {direction: TB}\n```" in page


EMBEDDED = """## Steps

````markdown
```diagram
type: steps
title: Three steps
alt: Plan, build, check.
items:
  - label: Plan
  - label: Build
  - label: Check
```
````
"""


def test_a_diagram_block_shown_inside_a_markdown_fence_is_drawn_above_it():
    page = sitepages.draw_examples(EMBEDDED)
    assert page.count('<figure class="diagram-example">') == 1
    assert page.index("<figure") < page.index("````markdown")
    assert 'alt="Plan, build, check."' in page


def test_every_infographic_example_is_drawn():
    text = (ROOT / "docs/packs/infographic.md").read_text(encoding="utf-8")
    assert sitepages.draw_examples(text).count('<figure class="diagram-example">') == text.count("```diagram\n")


def test_example_sources_lists_every_complete_example_in_page_order():
    sources = sitepages.example_sources(EXAMPLE + EMBEDDED)
    assert [s.splitlines()[0] for s in sources] == ["type: c4-context", "type: steps"]


def test_a_site_can_show_the_drawing_and_its_source_its_own_way():
    seen = []

    def render(img, source, block, kind):
        seen.append((kind, source))
        return f"[{kind}]\n"

    page = sitepages.draw_examples(EXAMPLE, render)
    assert page.startswith("# Guide\n\n[yaml]\n") and "```yaml\ntype: c4-context" not in page
    assert seen[0][1].startswith("type: c4-context") and len(seen) == 1
    assert sitepages.image(seen[0][1]).startswith('<img src="data:image/svg+xml;base64,')
