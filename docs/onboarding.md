# Onboarding

Your first day on DiagramForge: set up, run the checks, make a change and see it on the site.

## 1. Read the rules

[`AGENTS.md`](../AGENTS.md) sets the roles (Owner, Implementer, Reviewer) and the rules: DiagramForge
imports no forge, callers pin a released commit, a change to a golden SVG is announced, and no
build result is ever invented. [Contributing](../CONTRIBUTING.md) has the branch and pull request
conventions.

## 2. Set up and check

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,vision]"
make check PYTHON=.venv/bin/python     # ruff and the test suite
make full PYTHON=.venv/bin/python      # check, then the wheel's contents
```

PDF and PNG need Pango, Cairo and `pdftoppm`; the golden SVG files were drawn with the Liberation
fonts ([Troubleshooting](get-started/troubleshooting.md)).

## 3. Find your way

- [Architecture](architecture.md): the pipeline from YAML to a scene to every format.
- [Codebase guide](codebase-guide.md): which module does what, and where a change goes.
- [Writing a diagram](concepts/writing.md) and the [packs](packs/index.qmd): what users write.

## 4. Build this site

The site is built with Quarto from `docs/`, with the template that CoreForge and DesignForge share:

```bash
.venv/bin/pip install -r requirements-site.txt -r requirements-theme.txt
.venv/bin/python -m docsite fetch-project   # optional: releases, roadmap and registry facts
.venv/bin/python -m docsite build
.venv/bin/python -m docsite check
quarto render _docsite                      # opens as _docsite/_site/index.html
```

A new page goes under `docs/` and into its section in `docsite/build.py`. A pack page's `##`
sections become one page per type by themselves.

## 5. Where the work is

[Status](project/status.qmd) and [Roadmap](project/roadmap.qmd) say what is in progress and what
comes next; [Decisions](project/decisions.qmd) says why things are the way they are.
