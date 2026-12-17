# Python repo template

Quality rules enforced by tools. Copy it to start a repo.

## Start

1. `cp -r template/ <repo> && cd <repo>`
2. Rename `package_name` (the folder in `src/`, the name in `pyproject.toml`, the import in `tests/`). Replace this file.
3. Fill every `<placeholder>`: `CLAUDE.md`, `principles/layout.md`, `pyproject.toml`, `src/package_name/__init__.py`.
4. `git init && python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"`
5. `pre-commit install`, then `make check`. Both exit 0 on a fresh copy.
6. `git switch -c chore/initial-setup`, then the first commit. `git init` gives `master`; the global rules ask before a commit there.

- The environment lives at `.venv/`: `make check` and the mypy hook take their tools from there.
- The Stop hook runs once you accept the workspace trust dialog. Its timeout is 300 seconds, so a turn never waits longer; a suite slower than that is not enforced by the hook, only by CI.
- Repo rules live in `principles/`, never in `CLAUDE.md`: `layout.md` holds file places and import direction, `coding-principles.md` the rules a bug paid for. Claude reads the folder before changing code.
- Public repo: add `CLAUDE.md` and `.claude/` to `.gitignore`.
- Import direction is not checked. When the rule in `principles/layout.md` is first broken, add `import-linter` to the dev dependencies with one `layers` contract, and `lint-imports` to `make check`.

## What enforces what

| Tool | Where | Enforces |
|---|---|---|
| ruff | `pyproject.toml` | Names, type hints, no `print()`, at most 40 statements and 10 branches per function, no commented-out code, no blind `except`, no secret or string-built SQL in code, format of `.py` files |
| mypy | `pyproject.toml` | Strict types on `src/`, `tests/` and `scripts/` |
| pytest, coverage | `pyproject.toml` | Tests pass with the network blocked; coverage 80% or more |
| `make check` | `Makefile` | All of the above, and every to-do marker in the form `TODO(KEY-123): ` |
| pre-commit | `.pre-commit-config.yaml` | ruff, mypy, the to-do form, gitleaks secret scan, commit message without assistant credit |
| CI | `.github/workflows/ci.yml` | `make check`, gitleaks on the history, `pip-audit` |
| Stop hook | `.claude/hooks/stop_check.py` | Sends Claude back to work once per turn when `make check` fails or an untracked file sits outside the top-level layout. It does not stop a second attempt; CI is the hard gate |
