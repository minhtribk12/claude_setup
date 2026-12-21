---
name: bmad-team
description: Use when starting a large application or a major new part of one, where the brief, requirements, screens, architecture, tests and tasks each need an owner before code is written. Also use when the owner asks for the team, the roles or BMAD.
---

# BMAD team

One role, one document. The main session talks to the owner and starts the agents. Review files go in the run folder, `~/claude-tasks/<repo>_<task-name>.run/`. Work smaller than a large application follows the Lifecycle in `CLAUDE.md`, not this skill.

| # | Role | Who writes | Document | Reviewers |
|---|---|---|---|---|
| 1 | Analyst | `analyst` | the brief | none |
| 2 | Product manager | `product-manager` | the requirements | `analyst`, `test-architect` |
| 3 | UX designer | `ux-designer` | the screens page | `product-manager` |
| 4 | Architect | the main session, with `design-component` | design pages, decision records | `test-architect`, `product-manager` |
| 5 | Test architect | `test-architect` | the test strategy | `architect` |
| 6 | Product owner | `product-owner` | the roadmap | `product-manager` |
| 7 | Senior engineer | `task-worker`, through `gsd-phase` | code and tests | inside `gsd-phase` |

## For each role, in order

1. Ask the owner what the role needs and cannot read from the documents above it. Save the answers in the task note.
2. Write. An agent's prompt: mode `write`, the input paths, the output path. In an existing codebase the inputs include the source root.
3. Start each reviewer in mode `review`, in parallel, each with its own output path, new every round, and from round 2 `rejected.md`: a finding in it is raised again only with a new case. `architect` has no Write tool: save its reply to a file.
4. A High or Critical finding goes back to the writer: the same agent in mode `write`, with the review paths. Append the findings it rejects, with its reasons, to `rejected.md` there. Then the reviewers run again, at most 3 rounds.
5. Draw one picture of the document with `diagram-design` (what, which step, where). Show the owner the picture, the document, its open questions and the findings left open. The owner approves before the next role starts.

## Rules

- A document goes where the repo's `principles/layout.md` puts it.
- A gap found later goes back to the role that owns that document: write the gap to a findings file, start that role in mode `write` with it as the review path, run steps 3 to 5 on the changed document, then step 3 on each later document that cites a changed ID. No role edits another role's document; `plan-review` may fix a plan as its own steps say.
- A role that does not apply, such as screens for an application with no interface, is skipped with the owner's yes.
- A step that is already done is not redone: start its reviewers on the existing document, from step 3.
- Before role 7 starts: every MVP requirement is in a roadmap phase, and the owner has approved roles 1 to 6.
