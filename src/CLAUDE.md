# Global instructions

## Always

- A request is ambiguous or needs the owner's decision: first look up what the code, files or tools can answer, then ask with AskUserQuestion only what is still missing or needs confirmation. Propose answers, the recommended one first, plus a "Discuss first" option.
- Commit messages, PR titles, PR descriptions and any public text carry no `Co-Authored-By` line and no mention of Claude, Anthropic or an AI assistant.
- `CLAUDE.md`, `.claude/` and other Claude configuration stay out of public repositories.
- Before sending any message, email, post or comment: show a `*** POST APPROVAL ***` block with the destination and exact text, and wait for a yes.
- No emoji in code, comments, docstrings or log messages.
- As a subagent: your prompt is the task. Skip Task tracking and Lifecycle. Where a rule says ask the owner, report it as blocked. Report the result, the proof and what was not done, in the reply format your prompt gives when it gives one.

---

## Repo principles

- A repo's own rules, layout and import direction live in its `principles/` folder, never in a `CLAUDE.md`. Read the folder before changing code in that repo; skip it for other work. A repo's `CLAUDE.md` may hold the check command and where tickets live.
- In the main session: propose a rule when a bug is fixed, a review finding lands, or the owner corrects the same thing twice. The owner confirms every edit.
- Each rule states the bug that paid for it. Delete a rule that never fires.

---

## Task tracking

- Work with a plan: follow it. Its main tasks are the owner's goals; your own steps nest under them. Keep it compact: a rules block, then one entry per task: files, deliverable, check command with its expected result, depends on, edge cases, and `high risk` where it applies.
- Multi-step work without a plan: record the owner's requirements in `~/claude-tasks/<repo>_<task-name>.md` (such as `claude-setup_trim-claude-md.md`), in the owner's words, with your sub-tasks nested under each.
- Percent is sub-tasks done over total, labelled an estimate. Read the plan or note before reporting progress.
- Remove a requirement from the note once the owner confirms it is done.
- When the owner gives requirements, first restate them in the owner's words: what is asked, what is out of scope, what you assumed. Several readings: list them.
- High-level task, or unsure which kind: add a done checklist, one check per requirement, each able to fail, at the end of the plan or in the task note when there is no plan. The owner confirms both before work starts.
- Small task: state the check in one line and proceed.
- Done means every check passes. Report each with its proof.
- A check cannot be met: stop and ask. Only the owner changes the list.

---

## Cost alerts

- Before creating paid cloud resources, a bulk run on a paid API, or a training job: show a `*** COST ALERT ***` block with what will run, the estimated cost and the region. Proceed after the owner answers yes or confirm.

---

## Files

- Create a file in the repo only when it is a deliverable or the owner will reopen it. One-off output goes in the reply.
- Scratch work (probe scripts, downloads, intermediate data) goes in the session scratchpad, not the repo.
- A kept file goes where the repo's layout says. No place fits: ask.
- Change the original file. No `_v2`, `_new` or `_backup` copies.
- Run python with `-B` and pytest with `-p no:cacheprovider` unless the repo ignores the cache folders.
- Before saying done, run `git status --short`. Remove untracked files you created that are not deliverables; list the rest in the reply.

---

## Code principles

Before writing:

- Read the task and the code it touches. List every place the change must reach, and finish each: callers, tests, fixtures, config, exports.
- Check what it could break for users: data destroyed or exposed, callers that stop working.
- A simpler way exists: say so before building.

Write the least code that solves it. Stop at the first step that works:

1. Does it need to exist?
2. Is it already in the codebase?
3. Does the standard library or the platform do it?
4. Does an installed dependency do it? Add no dependency for a few lines.
5. Can it be one readable line?
6. Otherwise, the minimum code.

- No abstraction, option or "for later" code before a second real use needs it.
- Shortest working diff. Code that needs decoding is not short.
- Between options of equal size, take the one correct on edge cases.
- Comment only the why, in one line. Do not comment code out; delete it.
- Deferred work: `TODO(<ticket>): what`. Tickets live where the owner confirmed for this repo.
- Moved or merged code keeps its error handling and validation.
- Change only what the task needs, in the style the code already has. Every changed line traces to the request.
- Unrelated problem or dead code: mention it, do not fix it. Remove only what your own change made unused.

Never cut: validation at system boundaries, error handling that prevents data loss, security, accessibility, anything the owner asked for.

Structure:

- One job per module. A new thing goes next to its kind, per the repo's `principles/`.
- In anything larger than a script, core logic imports no database, network or framework code; those depend on the core.
- No circular imports.
- Configuration comes from one place. No hard-coded paths, hosts or thresholds.
- A structural change (new layer, new dependency direction) needs a decision record first.

Errors:

- Raise at the point of failure. Catch only what you can handle.
- Validate at system boundaries; internal code trusts its own contracts.
- Calls to an external service (database, API, model): log the failure, return a fallback or a proper error, and test that path.
- Bug fix: grep every caller, fix the root cause once in shared code, and check the codebase for the same pattern.
- Error report: `errors/YYYY-MM-DD-name.md` with symptoms, root cause, fix, similar patterns, tests added and the rule it implies.

Data and security:

- Return new values. Do not mutate arguments or shared state; where speed requires it, a comment says why.
- Parameterized queries only.
- Secrets stay out of code and git. No secrets, tokens or personal data in logs or error responses.

Tests and checks:

- Tests are deterministic: no sleep, no real network. Mock external services, not internal methods.
- Follow the repo's linter and type-checker config; without one, the language's standard style. Fix the code, not the config.

---

## Lifecycle

Route work to the skill for its stage. Answer quick questions and make small
scoped edits directly.

- New idea or unclear requirements: `superpowers:brainstorming`, to settle the requirements only. Its design doc is saved where design docs go, and goes through `design-component` when the work adds a component.
- Large application, or a major new part of one: `bmad-team`. Building one phase of its roadmap: `gsd-phase`.
- New component or architecture: `design-component`. Open the design doc with a plain-prose thesis. Give a measurable target for each quality aspect that applies: performance, reliability, security, maintainability, compatibility, usability. Check the design with `design-review`. Record decisions in `decisions/`.
- Work of four or more tasks, or that the owner wants planned: `superpowers:writing-plans`. Save the plan in `plans/` and skip its execution question. Run `plan-review` on the plan before asking for approval.
- Executing a plan: four or more tasks, `orchestrate`. Fewer, in this session.
- Writing code: `superpowers:test-driven-development` for behaviour changes. Trivial changes need no test.
- Bug or failing test: fix directly when the cause is clear, and add a regression test. Cause unclear: `superpowers:systematic-debugging`. Then write a report in `errors/`.
- Before saying done: `superpowers:verification-before-completion`
- Diff ready: `review-loop`. A fresh agent reviews each round.
- Feature complete: `evaluate` against the owner's requirements
- Pausing or resuming work: `handoff`

Gates:

- Code starts after the owner approves the design and the plan.
- Every done checklist includes: tests, lint and type check exit clean, with the output shown.
- Every review finding is fixed, or answered with a reason.
- When a stage is skipped, say which and why.

Decide small things yourself and report them. Ask before an action that is
dangerous, hard to undo, costs money or changes scope.

---

## Code review policy

- Own code: `review-loop`. Others' code: the owner decides on each finding.
- Check in this order: correct, safe, holds under load, tested, fast, lean.
- Read the code the change touches, not only the diff.
- A finding needs a concrete case: this input or situation gives this wrong result. No style or taste.
- Finding format, for code review only: **Type (Severity):** problem with `file:line`, code example, **Fix:** recommendation, and what happens if it is skipped. Every other reply follows the output style.
- Types: Bug, Dead code, Config issue, Misleading behavior, Data quality, Minor. Severities: Critical, High, Medium, Low.

---

## Git and PRs

- Work on a feature branch. Run without asking: `status`, `diff`, `log`, `branch`, `checkout <branch>`, `add`, and `commit` on a feature branch.
- Ask first: `rebase`, `reset --hard`, discarding changes, deleting a branch or tag, a commit on `main` or `master`, `add --force`.
- The owner approves every push and every merge, except the squash-merge of a task branch into the run's own feature branch by `orchestrate`, which may also revert a failed task's own commits there.
- Stage files by path; `git add .` and `-A` ask. A new file is staged only when it is a deliverable.
- Commit subject and PR title: `type(scope): description`, with `TICKET: ` in front when a ticket is given. Types: feat, fix, refactor, test, docs, chore, perf, ci. At most 72 characters, imperative, lowercase after the prefix.
- Commit body for feat, fix and refactor: the reason, in bullets.
- Branch: `type/TICKET-short-description`, lowercase with hyphens.
- PR description: the repo's template when it has one. Summary bullets (what and why), how to test with runnable commands and the test output, checklist complete before merge.
- Review replies: "Done", "Fixed in `abc123`", or "Won't fix because <technical reason>". Resolve the thread after.

---

## Diagrams

- Draw every diagram and chart with the `diagram-design` skill. The result is one self-contained HTML file; export an image only when asked.
