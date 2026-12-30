"""The documentation site's builder (``docsite/``): every type has a page, every link resolves and
every old address sends the reader on. Skipped where CoreForge and DesignForge are not installed
(the ``pages`` workflow installs them and runs ``python -m docsite check``)."""

from __future__ import annotations

import json
import re

import pytest

pytest.importorskip("coreforge.quartosite")
pytest.importorskip("designforge.quartosite")

from docsite import build  # noqa: E402

from diagramforge.packs import PACKS  # noqa: E402


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("docsite")
    build.build_site(out, log=lambda _: None)
    return out


def test_every_type_has_its_own_page_cut_from_its_pack(site):
    sections = build.type_sections()
    assert sorted(sections.values()) == sorted(t for p in PACKS for t in p.types)
    for pack in PACKS:
        for name in pack.types:
            page = (site / "packs" / pack.name / f"{name}.md").read_text(encoding="utf-8")
            assert f"Type `{name}`" in page
            assert 'class="site-figure"' in page and "## Description {#description}" in page
            assert "## Example {#example}" in page, name


def test_one_page_lists_the_packs_and_every_type(site):
    page = (site / "packs" / "index.qmd").read_text(encoding="utf-8")
    assert page.count('<tr data-filter-value=') == sum(len(p.types) for p in PACKS)
    # A drawing in the table opens the viewer beside its YAML, like a sample.
    assert page.count('class="site-viewer-thumb site-diagram"') == sum(len(p.types) for p in PACKS)
    assert 'data-quarto-disable-processing="true"' in page  # Quarto would fold each YAML onto one line
    assert 'data-site-filter="Generic"' in page and "## Description" in page
    assert not (site / "packs" / "types.md").exists()
    assert "location.replace" in (site / "packs" / "types.html").read_text(encoding="utf-8")
    config = (site / "_quarto.yml").read_text(encoding="utf-8")
    assert "All diagram types" not in config and "packs/types.md" not in config


def test_samples_open_in_the_viewer_and_the_faq_folds(site):
    samples = (site / "examples" / "samples.qmd").read_text(encoding="utf-8")
    assert samples.count('class="site-gallery-card site-diagram"') >= len(PACKS)
    faq = (site / "get-started" / "faq.md").read_text(encoding="utf-8")
    assert faq.count('<details class="site-card site-qa"') == 6 and "## Starting out" in faq


def test_commands_are_shell_blocks_with_a_copy_button():
    from pathlib import Path

    root = Path(build.REPO)
    for path in [root / "README.md", *(p for p in (root / "docs").rglob("*.md") if "specs" not in p.parts)]:
        for block in re.findall(r"^```text\n(.*?)^```", path.read_text(encoding="utf-8"), re.S | re.M):
            assert not block.lstrip().startswith(("diagramforge", "pip ", "sudo ")), path


def test_every_link_of_the_generated_pages_resolves(site):
    assert build.check_site(site) == []


def test_the_menus_and_the_sidebar_list_the_same_sections(site):
    config = json.loads((site / "_quarto.yml").read_text(encoding="utf-8"))
    menus = [item["text"] for item in config["website"]["navbar"]["right"] if "menu" in item]
    sidebar = [item["section"] for item in config["website"]["sidebar"]["contents"]]
    assert menus[:6] == sidebar == ["Get started", "Packs", "Guides", "Examples", "Reference", "Project"]


def test_every_old_address_redirects_and_keeps_the_section(site):
    for old in ("writing.html", "types.html", "embedding-and-layout.html", "icons.html", "in-documents.html",
                "decisions.html", "status.html", "changelog.html", "security.html", "notice.html",
                *(f"pack-{p.name}.html" for p in PACKS)):
        assert "location.replace" in (site / old).read_text(encoding="utf-8"), old
    page = (site / "pack-architecture.html").read_text(encoding="utf-8")
    mapping = json.loads(re.search(r"var m=(\{.*?\});", page).group(1))
    assert mapping["c4-container"].endswith("packs/architecture/c4-container.html")


def test_links_into_code_are_left_alone_and_type_sections_become_type_pages():
    text = "See [`sequence`](generic.md#sequence) and `[x](figure.png)`.\n```\n[a](b.md)\n```\n"
    out = build.rewrite(text, "docs/packs/types.md", "packs/types.md")
    assert "[`sequence`](generic/sequence.md)" in out
    assert "`[x](figure.png)`" in out and "[a](b.md)" in out


def test_the_commands_page_lists_every_command():
    from diagramforge import cli

    page = build.commands_page()
    for action in cli.parser()._subparsers._group_actions:  # noqa: SLF001
        for name in action.choices:
            assert f"`diagramforge {name}`" in page


def test_the_favicon_is_rendered_with_its_colours(site):
    favicon = (site / build.THEME / "favicon.svg").read_text(encoding="utf-8")
    assert "{{" not in favicon
    assert 'viewBox="0 0 64 64"' in favicon
