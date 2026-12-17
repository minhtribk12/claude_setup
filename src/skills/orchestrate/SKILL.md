---
name: orchestrate
description: "Execute an approved plan with a fresh worker and a fresh validator per task, tracked in a ledger on disk, with one report at the end. Use when an approved plan has four or more tasks, or the work would not fit one session without compacting, or the owner asks for agents, a swarm or hands-off execution of a plan. Use this in place of superpowers:subagent-driven-development and superpowers:dispatching-parallel-agents."
---

# Orchestrate

- Edit no code. Read no diff and no file under the source or test folders: dispatch the task and let its worker reply `BLOCKED`.
- While an agent runs, wait. After the line of step 1, report once more, at step 8.
- Add one to "Agents started" for every agent you start or resume.

## 1. Decide whether to split

- Do the plan in this session when: it has fewer than 4 tasks; its tasks edit the same files; each task needs what the previous one learned, not only what it produced; or the tasks cannot be listed yet.
- Over 10 tasks of one shape (one file or one module each): tell the owner a dynamic workflow fits, with `task-worker` as the agent type. Use it only when asked.
- Check: one line to the owner with the choice, the reason, the task count `n` and the agents expected: workers, validators, fix rounds and reviewers, about `3n + 4`, labelled an estimate.

## 2. Open the run

- Inputs: the approved plan in `plans/`, its done checklist, and the task note `~/claude-tasks/<repo>_<task-name>.md`. Create the note when it is missing; `<task-name>` is the branch name without its type prefix.
- On `main` or `master`: create the feature branch first.
- Add the sections from [ledger.md](ledger.md) to the note: one row per plan task, `git rev-parse HEAD` as the run base.
- Run folder `<run>`: `~/claude-tasks/<repo>_<task-name>.run/`. Every file the run writes goes there: briefs, reports, verdicts, review files.
- The ledger already has rows: resume. Read it and `git log --oneline <run base>..HEAD`, then continue at the first `todo` row. A `running` row: treat it as a reply with no status line (step 5). A `blocked` row: leave it. Trust both over memory.
- Check: every plan task has a row, and every done-checklist item is in the Serves column of a row.

## 3. Test each task

| A task is atomic when | Otherwise |
|---|---|
| It has one deliverable, in one sentence, with no "and" joining two results | Split it |
| It names every file it may change, 5 or fewer | Split it |
| It has one check: a command and the result that means pass | Write the check from the done checklist |
| Everything it needs is named by path: the spec section, the files to read | Add the paths |
| It lists the tasks it depends on, with no cycle | Reorder |
| It shares no file with a task that could run at the same time | Add a dependency |

- A gap with one answer from the plan, the done checklist or `CLAUDE.md`: edit the plan file and add a Decisions line.
- A gap that changes what the owner asked for: step 7.
- Check: every task passes all six.

## 4. Dispatch

For each task whose dependencies are `done`:

1. Record `git rev-parse HEAD` as the task base.
2. Write the brief to `<run>/T<id>.brief.md`. The worker knows nothing else. "You rely on" copies the `Provides` lines from the replies of the tasks it depends on. "Check files" are test files that exist already, or "none".

<example>
# T3: slugify truncates at max_len

Repo: /path/to/repo, branch feat/textkit, base 4f2a9c1.
Serves: "slugify output is never longer than max_len" (done checklist item 2).
Read first: docs/spec.md section "Slugs"; src/textkit/slug.py.
You rely on: `normalize(text: str) -> str`, src/textkit/norm.py:12.
Files you may change: src/textkit/slug.py, tests/test_slug_unit.py.
New files allowed: none.
Check files, read only: tests/test_slug_acceptance.py.
Done when: `pytest tests/test_slug_acceptance.py -q` prints "5 passed" and exits 0.
Edge cases: empty text returns ""; max_len 0 returns ""; a cut never ends on "-".
Out of scope: word_count (T4).
Report to: /home/me/claude-tasks/textkit_slug.run/T3.report.md
</example>

3. Set the row to `running`.
4. Run its check. It passes already: note "already met", start no worker, and start the validator of step 5 with the report given as "none" and the task base as both commits.
5. Otherwise start a `task-worker` with the Agent tool. Its prompt is two lines: where the task fits, and the brief path. Pass `model: "opus"` for a task the plan marks high risk.

- One writer per checkout: the next worker starts after the validator's verdict.
- Writers in parallel: only tasks with no shared file and no dependency between them, at most 4, each started with `isolation: "worktree"`. Its brief's Repo line says "your current directory" and gives the repo's setup command (such as `uv sync`). Take the worktree path and the task branch from the agent's result.
- After a `PASS` in a worktree: `git merge --squash` the task branch onto the feature branch, commit, and run the repo's check command. The merge conflicts or the check fails: `git merge --abort` or revert the squash commit, and treat it as a `FAIL` verdict for that task.
- Check: the row said `running` before the agent started.

## 5. Take the return

Read the worker's reply, not its report file.

| Reply | Do |
|---|---|
| `DONE` | Start a `task-validator`. Prompt: the brief path, the report path, the base and head commits, the verdict path `<run>/T<id>.r<round>.verdict.md` (`r0` first), and the worktree path when there is one |
| `BLOCKED` | Clean the checkout, read the report, then step 7 |
| Marked partial, or no status line | The task is too large. Clean the checkout, split the task in the plan and the ledger, and dispatch the parts fresh. Do not resume it |

- Clean the checkout: run `git status --short` and `git log --oneline <task base>..HEAD`. Commits: revert them as in the 4th `FAIL` row. Uncommitted files: `git stash -u`, and note the stash in the row. In a worktree: leave the task branch unmerged.
- Check: the row holds the commit.

## 6. Verdict and fix rounds

| Verdict | Do |
|---|---|
| `PASS` | Set the row to `done` with the verdict file. Copy open Medium and Low findings to the row's Note |
| 1st or 2nd `FAIL` | Fix round: resume the same worker with SendMessage: "Findings: `<verdict path>`. Fix them and update your report." An already-met task has no worker: start one with the brief and the verdict path |
| 3rd `FAIL` | Fix round 3: a fresh `task-worker` with `model: "opus"` and three paths: brief, report, verdict |
| 4th `FAIL` | `git revert --no-edit <task base>..HEAD` (in a worktree: leave the task branch unmerged), set the row to `blocked` with the open finding, go on with tasks that do not depend on it |
| No verdict line | Start one new `task-validator`. Again none: set the row to `blocked` |

- Every fix round ends with a new `task-validator`.
- Fix nothing yourself, and change no check so that it passes.
- Check: Rounds and Verdict in the row match the fix rounds run.

## 7. Decide or stop

| A blocked task or open question | Do |
|---|---|
| One answer follows from the plan, the done checklist or `CLAUDE.md` | Take it, add a Decisions line (what, why, cost if wrong), dispatch again |
| Anything else, including a done-checklist item that cannot be met or has to change | Set the row to `blocked` with the question and your recommended answer. Continue with the other tasks |

Stop and ask the owner, in as few AskUserQuestion calls as the tool allows, only when:

- a done-checklist item cannot be met or has to change and no other task can still run: run step 8 first and ask in its report;
- the next step cannot be undone or acts outside the repo: push, merge to a shared branch, deploy, deleting data, a migration, a message to people;
- the next step costs money (show the cost alert);
- "Agents started" passes twice the estimate.

- Check: each choice made without the owner has a Decisions line.

## 8. Close

1. Every row is `done` or `blocked`: run the repo's check command. It fails: add a task for the failing check and dispatch it; it cannot be scoped: step 7.
2. Continue the Lifecycle on `<run base>..HEAD`: `review-loop`, then `evaluate` against the done checklist. The review folder is `<run>/review/`, not the scratchpad.
   - In its step 4 you fix nothing. To confirm or reject a finding you may read the lines it cites.
   - Write the round's real findings to `<run>/review/r<N>.findings.md`. Add a ledger row `R<N>` and start one fresh `task-worker` with a brief that lists the files the findings name, and that file as its verdict path. Validate it as in step 6.
   - A skill that cannot be loaded: name it under Not done.
3. Reply with one report:
   - Done checklist: each item with pass or fail and its proof (command and output, or `file:line`).
   - Tasks: how many are done; each blocked task with its question and your recommended answer.
   - Decisions: the Decisions lines.
   - Agents: the count per role and model.
   - Not done, and why: the open findings from the ledger Notes, each with the reason it stays open; and that nothing was pushed or merged to a shared branch.
   - Left behind: each worktree, task branch and stash of the run (`git worktree list`, `git branch --list`, `git stash list`).
4. After the owner confirms the work is done: delete the run folder, and ask before removing what was left behind.

- Check: every done-checklist item appears in the report with proof or with the reason it is blocked.
