---
name: gsd-phase
description: Use when building one phase of an approved roadmap, when an approved design is too large to plan and build in one piece, or when the owner asks for GSD or a phase loop.
---

# GSD phase loop

One phase is a thin slice that runs end to end, on its own branch. In BMAD terms a phase is a story and its tasks are its build plan. The roadmap file holds each phase's status. `<run>` is the run folder of `orchestrate`. No roadmap yet: start `product-owner` for it, and the owner approves it.

For each phase of the roadmap:

1. Discuss: ask the owner what this phase still leaves open. Save the answers in the task note.
2. Plan: start `product-owner` for the phase plan, saved in `plans/`. Inputs: the roadmap, the requirements, the design pages, the test strategy, the task note, the source root. Run `plan-review`. The owner approves the plan.
3. Execute: run `orchestrate` on the plan. From here to step 4 the main session reads no source file.
4. Verify: start `test-architect` in mode `gate`. Inputs: the phase plan, the requirements, the test strategy, the source and test roots, the base commit of the phase. Output: `<run>/gate<round>.md`, new every round.
   - A phase with screens: also start `ux-designer` in mode `review` on the built interface, with the phase plan and the output `<run>/screens<round>.md`. The worse of the two verdicts applies, and both files are review paths.
   - The third `FAIL` on one phase: stop and ask the owner.
   - `FAIL` otherwise: start `product-owner` on the plan, with the gate file as the review path, to add one fix task per High finding. A finding it rejects: ask the owner. Tell the owner the fix tasks in one line; go to step 3.
   - `CONCERNS`: the owner decides which findings to fix now; those go as in `FAIL`.
   - `PASS`, or `CONCERNS` with nothing left to fix now: show the owner the phase working, with the demo the roadmap names.
5. Ship: the owner approves the merge. In the roadmap, set the phase's status to done and change nothing else. Each finding left open becomes a roadmap item, through `product-owner` with the gate file as the review path, or is dropped with the owner's reason. Record the decisions made in the task note.

## Rules

- A phase that does not end in something the owner can see working is cut the wrong way: change the roadmap.
- A finding that changes a requirement or the design goes back to the role that owns that document (`bmad-team`).
- Before the context fills, save the task note with `handoff` and stop. A new session resumes from the note and the roadmap alone.
