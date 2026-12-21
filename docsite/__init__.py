"""The DiagramForge documentation site, on the common template of the forge sites.

It lives outside the ``diagramforge`` package because it uses CoreForge and DesignForge, which the
package never imports (``tests/test_host_boundary.py``). Run it from the repository root::

    python -m docsite fetch-project   # the Project pages' facts (GitHub, registry, roadmap)
    python -m docsite build           # _docsite/: pages, _quarto.yml, theme, redirects
    python -m docsite check           # every link of the generated pages resolves
    quarto render _docsite            # the site, in _docsite/_site
"""
