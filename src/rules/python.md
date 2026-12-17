---
paths:
  - "**/*.py"
---

# Python

Only what the linter cannot check. Names, type hints, `print()` and function size are in the repo's `ruff` and `mypy` config.

- Booleans start with `is_`, `has_`, `should_` or `can_`.
- Abbreviate only `db`, `url`, `id`, `config`, `spec`, `col`, `df`.
- Frozen Pydantic models and frozen dataclasses for data passed between components.
- Log with f-strings and the context tags `stage_tag` and `process_tag`.
- Where `Any` is unavoidable, validate it into a precise type at once.
- Accept abstract types as inputs (`Sequence`, `Mapping`); return concrete ones.
