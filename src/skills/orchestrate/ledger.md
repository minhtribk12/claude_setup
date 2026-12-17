## Ledger

- Plan: `plans/<file>.md`
- Branch: `<name>`. Run base: `<sha>`
- Run folder: `~/claude-tasks/<repo>_<task-name>.run/`
- Estimate: `<n>` tasks, about `<3n + 4>` agents. Agents started: 0

| Task | Serves (done-checklist item) | Depends on | Status | Commit | Verdict | Rounds | Note |
|---|---|---|---|---|---|---|---|
| T1 | 1 | - | todo | | | 0 | |

- Task: `T<id>` for a plan task, `R<N>` for the fixes of review round N.
- Status: `todo`, `running`, `done` or `blocked`.
- Verdict: the latest file, named `T<id>.r<round>.verdict.md`. The first verdict is `r0`.
- Rounds: fix rounds after the first verdict.

## Decisions

- `<date>` T`<id>`: what was decided - why - cost if wrong
