VENV    = .venv
PY      = $(VENV)/bin/python
PIP     = $(VENV)/bin/pip
MAIN    = a_maze_ing.py
CONFIG  = config.txt
EXCLUDE = --exclude=$(VENV),build,dist

.PHONY: install run debug clean lint lint-strict build

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install flake8 mypy build

run:
	$(PY) $(MAIN) $(CONFIG)

debug:
	$(PY) -m pdb $(MAIN) $(CONFIG)

clean:
	find . -type d -name "__pycache__" -not -path "./$(VENV)/*" -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache build dist *.egg-info

lint:
	$(VENV)/bin/flake8 . $(EXCLUDE)
	$(VENV)/bin/mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(VENV)/bin/flake8 . $(EXCLUDE)
	$(VENV)/bin/mypy . --strict

build:
	$(PY) -m build --wheel --outdir .