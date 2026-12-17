---
name: plan-review
description: Review an implementation plan from four angles (scope, design, developer experience, engineering), fix its obvious gaps in the plan file and bring only taste and scope decisions to the owner. Use after writing a plan with superpowers:writing-plans and before asking for approval, and when the owner asks whether a plan is ready.
---

# Plan review

Run the four angles yourself. Exception: a plan you wrote that touches security, money or data loss goes to one fresh `architect` agent (model `opus`) with the plan path, the requirements and section 2; continue at step 3 with its gaps.

## 1. Read

- Read the plan, the owner's requirements (the plan's goals, or `~/claude-tasks/<repo>_<task-name>.md`) and the code the plan names.
- That code is absent: say so in the result and mark each check command `unverified`.
- Check: you can name the plan task that serves each requirement.

## 2. Ask each question

Answer each with pass, a gap that names the plan line, or "does not apply" with the reason. Engineering goes last: earlier fixes change it.

Scope:

1. Does every task trace to a requirement the owner stated, and does the plan say what is out of scope?
2. Does every requirement have a task and a check that can fail?
3. Does the codebase, the standard library or an installed dependency already do what a task builds? Grep first.
4. Would a smaller plan pass the same done checklist: fewer files, no new dependency?

Design:

1. Does each new file have one job and a place that fits the repo's layout?
2. Does core logic stay free of database, network and framework imports?
3. Does every new abstraction, option or config key have a second real use today?
4. Does a new layer or dependency direction have a decision record in `decisions/`?
5. Where a user or script sees the change (screen, CLI output, API response), answer each line; "the plan does not say" is a gap:
   - Empty result: what is shown?
   - Failure: what is shown, and does it say what failed and what to do?
   - Slow: what is shown meanwhile?

Developer experience:

1. Does each task give the file path, the deliverable and a check command with its expected result?
2. Could an agent that never saw this chat do each task from the plan alone: no "as discussed", no undefined term?
3. Do the checks pass after each task in the order given, and do parallel tasks own separate files?
4. Does a changed signature, command or config key list every caller to change, and say whether existing use keeps working?
5. Do new flags, commands and keys follow the repo's existing names and defaults?

Engineering:

1. Does each behaviour change have a test task that names the failing case?
2. Does each call to a database, API or model say what happens when it fails?
3. Are the edge cases named with expected results: empty, zero, the limit, two at once?
4. Does a hot path, or a loop over large data, have a time budget or a benchmark step?
5. Can a step that deletes or migrates data be undone, and does a step that costs money carry a cost alert?

- Check: every question has an answer, and every gap names a plan line.

## 3. Sort the gaps

Take the first row that matches.

| The gap | Label |
|---|---|
| The requirements and `CLAUDE.md` allow one answer: a missing test task, a vague check, an abstraction with one use, a task the owner put out of scope | Obvious |
| Two reasonable answers, a change to what the owner asked for, added or removed scope, added cost | Owner's decision |
| The owner's stated direction looks wrong | Owner's decision: leave the plan as it is and say what you saw |

- Check: each gap has a label.

## 4. Fix the obvious gaps

- Edit the plan file. Keep a one-line note per edit: the task and what changed.
- Check: reading the plan again, each obvious gap passes its question.

## 5. Ask the owner

- Put the owner's decisions in as few AskUserQuestion calls as the tool allows, each with the reason for the recommended answer.
- Until answered, write `Pending owner: <question>` inside each task that depends on a decision, and no assumed answer.
- Apply the answers to the plan.
- Check: no question has an answer already in the requirements or `CLAUDE.md`.

## 6. Result

One screen, in this shape:

<example>
| Angle | Result |
|---|---|
| Scope | Gap: task 4 serves no requirement (removed) |
| Design | Pass |
| Developer experience | Gap: task 2 check was "works" (now `pytest tests/test_cli.py -k json` exits 0) |
| Engineering | Gap: no test for the empty report (task 5 added) |

Changed in the plan: 3 edits, listed above.
Unverified: `cli.py` is absent; no check command was run.
You decide: 1. JSON totals as numbers or formatted text? Recommended: numbers.
</example>

- Check: four angle rows, each plan edit, each open decision and each unverified check listed; nothing implemented.
