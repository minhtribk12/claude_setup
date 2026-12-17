# Layout of this repo

Where files go and what may import what. Fill every `<placeholder>`. The owner confirms every edit.

## Where new files go

- Code: `src/<package>/<layer>/<module>.py`. Its tests: `tests/test_<module>.py`.
- Design doc: copy `docs/design/TEMPLATE.md`. Decision record: copy `decisions/0000-template.md` to the next number.
- Plan: `plans/YYYY-MM-DD-name.md`.
- Check run by pre-commit: `scripts/`.
- Data: <`data/`, what it holds, tracked in git or not; or delete this line>.
- Words with a meaning specific to this repo: `GLOSSARY.md`. Add a term at its first use.
- A new top-level folder or root file: add it to `ALLOWED_TOP_LEVEL` in `.claude/hooks/stop_check.py`, or the Stop hook reports it as stray.

## What may import what

- `src/<package>/<core>/`: <the logic>. Imports the standard library and itself only.
- `src/<package>/<adapters>/`: <database, network, framework code>. Imports `<core>`.
- `src/<package>/<entry point>`: <CLI or API>. Wires adapters to `<core>`.
