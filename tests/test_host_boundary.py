"""DiagramForge stands alone: it imports no forge, and only ``host`` speaks for its caller."""

from __future__ import annotations

import ast
import json
from datetime import datetime
from pathlib import Path

import pytest

from diagramforge import host

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "diagramforge"
FORGES = ("docforge", "handbookforge", "designforge", "coreforge", "mediaforge")
HOST_NAMES = {"builtin_data", "current_tokens", "finalize_pdf", "load_tokens", "platform_data"}


def _imports(path: Path) -> list[tuple[str, list[str]]]:
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.append((node.module, [alias.name for alias in node.names]))
        elif isinstance(node, ast.Import):
            found.extend((alias.name, []) for alias in node.names)
    return found


def test_no_module_imports_a_forge():
    offenders = [
        f"{path.relative_to(PACKAGE)}: {module}"
        for path in PACKAGE.rglob("*.py")
        for module, _ in _imports(path)
        if module.split(".")[0] in FORGES
    ]
    assert offenders == []


def test_host_answers_reach_modules_only_through_host():
    """A module that needs tokens or PDF properties imports them from ``diagramforge.host``."""
    for path in PACKAGE.rglob("*.py"):
        if path.name == "host.py":
            continue
        for module, names in _imports(path):
            if module == "diagramforge" and HOST_NAMES & set(names):
                pytest.fail(f"{path.relative_to(PACKAGE)} takes host names from the package root")


def test_standalone_tokens_are_packaged():
    tokens = host.current_tokens()
    assert {"classic", "outline", "dataflow", "swimlane"} <= set(tokens.diagram)
    assert tokens.type.text_family
    assert tokens.color_value("heading").startswith("#")
    assert host.builtin_data()["type"]["pptx_family"]
    assert host.platform_data()["diagram"] == tokens.diagram


def test_a_brand_patch_overrides_the_default(tmp_path):
    brand = tmp_path / "brand.json"
    brand.write_text(json.dumps({"diagram": {"outline": {"stroke": "#123456"}}}), encoding="utf-8")
    assert host.load_tokens(brand).diagram["outline"]["stroke"] == "#123456"
    assert host.load_tokens().diagram["outline"].get("stroke") != "#123456"


def test_a_caller_installs_its_own_host():
    marker = host.Tokens({**host.platform_data(), "diagram": {"outline": {"fill": "#ABCDEF"}}})
    custom = host.Host(
        current_tokens=lambda: marker,
        load_tokens=host.default_host().load_tokens,
        builtin_data=host.builtin_data,
        platform_data=host.platform_data,
        finalize_pdf=lambda path, **kwargs: 7,
    )
    with host.use_host(custom):
        assert host.current_tokens() is marker
        assert host.finalize_pdf(Path("x.pdf"), title="t", author="a", date=datetime(2026, 1, 1)) == 7
    assert host.current_tokens() is not marker
    host.set_host(custom)
    try:
        assert host.current_tokens() is marker
    finally:
        host.set_host(None)
    assert host.current_tokens() is not marker


class _Point:
    def __init__(self, name, value, factory):
        self.name, self.value, self._factory = name, value, factory

    def load(self):
        return self._factory


def _rediscover(monkeypatch, points):
    monkeypatch.setattr(host, "entry_points", lambda group: points if group == host.ENTRY_POINT_GROUP else [])
    monkeypatch.setattr(host, "_discovered", host._UNSEARCHED)


def test_an_installed_host_is_found_by_entry_point(monkeypatch):
    marker = host.Tokens({**host.platform_data(), "diagram": {"outline": {"fill": "#FEDCBA"}}})
    found = host.Host(
        current_tokens=lambda: marker,
        load_tokens=lambda path=None: marker,
        builtin_data=host.builtin_data,
        platform_data=host.platform_data,
        finalize_pdf=lambda path, **kwargs: 0,
    )
    _rediscover(monkeypatch, [_Point("caller", "caller.module:host", lambda: found)])
    assert host.current_tokens() is marker
    assert host.load_tokens() is marker


def test_two_entry_points_are_an_error(monkeypatch):
    _rediscover(
        monkeypatch,
        [_Point("a", "a:host", host.default_host), _Point("b", "b:host", host.default_host)],
    )
    with pytest.raises(RuntimeError, match="several"):
        host.current_tokens()


def test_no_entry_point_means_standalone(monkeypatch):
    _rediscover(monkeypatch, [])
    assert host.current_tokens().diagram == host.default_host().current_tokens().diagram


def test_packaged_tokens_path_names_the_shipped_files():
    import json

    from diagramforge.host import builtin_data, packaged_tokens_path

    assert json.loads(packaged_tokens_path().read_text(encoding="utf-8")) == builtin_data()
    assert packaged_tokens_path("platform.json").is_file()
