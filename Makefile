.PHONY: check full

PYTHON ?= python

# Fast checks: lint, the host boundary and the diagram tests.
check:
	$(PYTHON) -m ruff check src tests scripts docsite
	$(PYTHON) -m pytest -q

# The wheel must carry every token file and icon pack.
full: check
	$(PYTHON) scripts/check_wheel.py
