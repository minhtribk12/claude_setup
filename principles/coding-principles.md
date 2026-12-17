# Coding principles for this repo

Rules this repo paid for while building and testing agent setup files, hooks and checks. Each names the bug behind it. The owner confirms every edit. A rule that never fires is deleted.

| Rule | The bug that paid for it | Date |
|---|---|---|
| A guard parses the real command (program and its flags) and its tests include ordinary commands that must pass. | The live `block-no-verify` hook matched loose text and blocked a harmless search that only contained the words git and commit. | 2026-12-13 |
| Run a tool on a sample before a check relies on what the tool is said to do. | ruff `TD003` was expected to accept `TODO(KEY-123): text`; it rejects it, so the template needed its own check (`template/scripts/check_todo.py`). | 2026-12-13 |
| Test that a rules file loads in a session the owner starts, not in a child session started from inside another session. | Child sessions did not load the project `CLAUDE.md` or the rules, so a load test run that way proved nothing. | 2026-12-13 |
| Every hook has a test in `checks/` that shows it firing on a real hook input. | Two live hooks read a variable that does not exist, and one ended with exit 1; they did nothing for months. | 2026-12-13 |
| Test a gate with the failure committed, not only with it uncommitted. | The Stop hook returned early on a clean tree and let a committed failing test through. | 2026-12-13 |
| A guard that hits its own error blocks or asks; it never exits 1. | A hook crash exited 1, which does not block, so one odd file name turned the gate off. | 2026-12-13 |
| Next to every count, say how it was counted; recount before a decision rests on it. | Skill usage counts were doubled because each call was counted twice, and the keep-list was first drawn from them. | 2026-12-13 |
| A status column says what was done and checked on disk, not what was recommended. | A research table's "keep" was read as "built". | 2026-12-13 |
| A guard that cannot resolve a path asks; it never passes. | `rm -rf $PWD` passed the destructive guard, because the guard could not tell that the path was critical. | 2026-12-14 |
| A deny rule on a file tool gets a matching shell guard, with a test. | `Edit(~/.claude/settings.json)` and `Read(.env)` were denied, yet `cp x ~/.claude/settings.json` and `cat .env` passed in Bash. | 2026-12-14 |
| After every change to `src/` or `template/`, recount each document that states a count or a file name. | `setup_step.md` said `want 9` agents after `planner.md` was removed, and the change log still listed that file as kept. | 2026-12-14 |
