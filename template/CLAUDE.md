# <Repo name>

<!-- Fill every <placeholder>. Repo rules go in principles/, never here. This comment is not sent to Claude. -->

<One sentence: what this repo does and for whom.>

## Check

- `make check`: lint, format check, type check, tests with 80% coverage. The Stop hook runs it when files changed.
- One test: `pytest tests/<file>.py::<test_name>`
- `make fix`: apply the formatter and the safe lint fixes.

## Tickets

- Tickets live in <Jira project `KEY`, or `todo.md` with ids like `T-007`>. Confirmed by the owner on <date>.

## Rules

- Read `principles/` before changing code: `layout.md` (where files go, what may import what), `coding-principles.md` (rules a bug paid for).
