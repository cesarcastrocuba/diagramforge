"""The documentation-site pages: every complete YAML example is drawn above its source."""

from __future__ import annotations

import base64
import re
import tomllib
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


def test_every_guide_example_draws_and_site_toml_lists_every_page(tmp_path):
    written = sitepages.write_pages(tmp_path, ROOT / "docs" / "diagrams")
    assert {p.name for p in written} == {p.name for p in (ROOT / "docs" / "diagrams").glob("*.md")}
    assert "diagram-example" in (tmp_path / "pack-architecture.md").read_text(encoding="utf-8")
    config = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
    sources = {page["source"] for page in config["pages"]}
    assert {f"docs/site/{p.name}" for p in written} <= sources
    assert all((ROOT / s).is_file() for s in sources if not s.startswith("docs/site/"))


def test_cli_writes_the_pages(tmp_path, capsys):
    assert sitepages.main([str(tmp_path), "--guides", str(ROOT / "docs" / "diagrams")]) == 0
    assert "sitepages: 9 page(s)" in capsys.readouterr().out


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
    text = (ROOT / "docs/diagrams/pack-infographic.md").read_text(encoding="utf-8")
    assert sitepages.draw_examples(text).count('<figure class="diagram-example">') == text.count("```diagram\n")
