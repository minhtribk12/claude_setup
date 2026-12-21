---
name: review-loop
description: "Review a finished diff in rounds until it is clean: a fresh reviewer agent each round, every finding fixed or answered with a reason. Use when a diff is ready and its checks pass, before asking to merge it, or when the owner asks for a review of your own change. Use this in place of superpowers:requesting-code-review."
---

# Review loop

Merge and push nothing. Commit fixes only if the diff under review was committed.

## 1. Prepare

- Requirements: the done checklist in the plan or in `~/claude-tasks/<repo>_<task-name>.md`; else the check stated at the start of the task; else ask the owner.
- Review folder: the one the caller names; else `review/<repo>_<branch>/` in the session scratchpad, `/` in the branch written as `-`.
- Write `git diff <base>` to `diff.patch` there, next to an empty `rejected.md`. `<base>` is the commit the change started from; the working tree is included.
- Run the repo's check command: tests, lint, type check.
- Check: the patch is not empty and the checks exit 0.

## 2. Pick the reviewer

Take the first row that matches the diff.

| The diff touches | Agent | Model |
|---|---|---|
| Login or permissions, secrets, input from users, money, deleting or migrating data | `security-reviewer` | `opus` |
| Threads, async code, locks, queues, state shared between processes | the language reviewer from the last row | `opus` |
| A new layer, a module boundary, the direction of a dependency | `architect` | `opus` |
| A hot path, or a loop or query over large data | `performance-optimizer` | `sonnet` |
| Anything else | `python-reviewer` for `.py`, `typescript-reviewer` for `.ts`, `.tsx`, `.js` and `.jsx`, otherwise `code-reviewer` | `sonnet` |

- Check: the owner has the row, the agent and the model in one line.

## 3. Run one round

Start that agent with the Agent tool (`subagent_type`, `model`): a new agent every round, no fork, no message to an earlier reviewer. Its prompt:

<example>
Review round <N>. Diff: <path to diff.patch>. Repo: <path>. Requirements: <checklist path or text>.
Change no file.

1. Read the diff and the code it touches. Check that each requirement is implemented and tested.
2. <path to rejected.md> lists findings already decided. Raise one again only with a new concrete case.
3. Write each finding as the Code review policy in CLAUDE.md says: its format, types and severities, and a concrete case for each.
4. End with the count per severity and what you could not check. Nothing found: list what you checked.
</example>

- Check: the reply gives a count per severity. A finding with no concrete case is rejected with that reason.

## 4. Fix or answer every finding

| The finding is | Do |
|---|---|
| Real | Confirm it in the code. A Bug: write the failing test first. Change only the lines the finding names |
| False | Reject it with the case from the code that proves it wrong |
| Intended | Reject it, naming the requirement or decision record it follows |
| Unclear whether intended | Ask the owner that one question; continue with the rest |

- Append each rejection to `rejected.md`: the finding, its `file:line`, the reason. "Too much work" is not a reason.
- Run the check command again and rewrite `diff.patch` as in step 1.
- Check: every finding of the round is fixed or rejected, and the checks exit 0.

## 5. Next round or stop

- No Critical, High or Medium finding in the round: step 6.
- Otherwise step 3 again; step 2 first when the fixes moved the diff into another row.
- Round 5 still returned one: stop and ask the owner: more rounds, accept what is left, or change the approach.
- Check: you can state the last round's count per severity.

## 6. Report

- Rounds: the number run, with the agent and model of each.
- Fixed: each finding and where.
- Rejected: each finding and its reason, or "none".
- Checks: each command with its output.
- Not checked: what the reviewers could not check.
- Not done: nothing was merged or pushed.
- Check: every finding from every round appears once, under Fixed or Rejected.
