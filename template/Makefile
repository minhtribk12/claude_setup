.PHONY: check fix

# The tools in .venv come first, so the pinned versions run whatever else is on PATH.
export PATH := $(CURDIR)/.venv/bin:$(PATH)

# One recipe line per tool: make stops at the first that fails.
check:
	ruff check .
	ruff format --check .
	python3 scripts/check_todo.py
	mypy
	pytest --cov

fix:
	ruff check --fix .
	ruff format .
