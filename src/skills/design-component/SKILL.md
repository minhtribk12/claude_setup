---
name: design-component
description: Design a software component or architecture from its requirements, with the owner confirming each decision. Produces design docs with a requirements table, measurable quality targets, workflows, dataflows and data models, diagrams drawn with diagram-design, a traceability matrix and a passed design-review. Use for a new component, service, module or architecture, or to redesign an existing one, before a plan is written.
origin: custom
---

# Design component

Input: a requirements file, a component name, or an existing design folder. An existing folder: revise its docs in place, keeping its naming.

The owner decides: requirements, constraints, the shape of the interface, the document split, each doc's key decisions. Ask these with AskUserQuestion. You decide the rest and say what you chose. "Just do it" from the owner: take your recommended answer at every question, state each in one line, and still run step 7.

## 1. Read before asking

- Read the requirements, the parent architecture doc when there is one, the repo's `principles/` and `CLAUDE.md`, `decisions/`, and two existing designs or components of the same kind.
- Check: you can state how the neighbouring parts work today, what this component will touch, and the patterns it has to follow.

## 2. Confirm the ground

One round of AskUserQuestion, in as few calls as the tool allows. Ask only what step 1 left open:

- Identity: what the component is, in one sentence; our code, a managed service, or both.
- Requirements: "I found N functional requirements (FR-1 to FR-N). Is the list complete?" No list exists: draft one from what you read and ask the owner to correct it.
- Quality targets: a number for each aspect that applies (latency, throughput, availability and the others the Lifecycle in `CLAUDE.md` names).
- Constraints: where it runs (same host as other components, separate container, managed service, serverless), expected scale in concurrent users, how deep the design goes (configuration only, modules and interfaces, or ready to implement), and the one priority that wins a trade-off (simplicity for v1, performance, security, extensibility).
- Stack: "This uses <detected stack>. Correct?"
- A technology or pattern new to the repo: read its maker's current documentation first and bring what it changes into the question.
- Concerns: search current best practice for this component type and stack, check it against security, reliability, observability, scalability, data governance and operations, and list the main design concerns. Ask which matter most and which do not apply.
- Check: every requirement has an id, every target a number, and no constraint is your assumption.

## 3. Design the interface twice

Skip for a pure managed-service or infrastructure component.

- Show the owner the problem in a few lines: the constraints any interface has to meet and what it depends on.
- Start three `architect` agents in one message, each with the requirements, the constraints, the files to read and one instruction:
  1. Smallest interface: one to three entry points.
  2. Most flexible: many use cases and extension.
  3. Easiest for the most common caller: the default case is one call.
- Each returns: the interface (signatures, invariants, error modes), one usage example, what it hides, its trade-offs.
- Present the three one after another, then compare them in prose: how simple each interface is, general-purpose or specialised, how efficient its implementation can be, how much behaviour sits behind each interface, where a future change would land, how easy each is to call correctly and how hard to misuse. Recommend one, or a hybrid, with the reason.
- Ask the owner which shape to carry on.
- Check: the owner picked a shape.

## 4. Agree the documents

- Ask the split: one doc (simple component or managed service), two or three docs by concern, or one doc per module.
- With modules: show a table of module, what it owns, the FR ids it serves. Ask whether to add, remove or merge.
- Location: where the repo's `principles/` put design docs, else `docs/design/<component>/`, or the existing design folder given as input. Use the repo's design template when it has one. Without one: name the folder as sibling designs are named (such as `{NN}_{component}_design/`) and number the docs `{N}.{M}-{name}.md`. Diagrams go in `diagrams/` inside that folder.
- Show the file list and ask before creating anything.
- Check: the owner approved the split and the file list.

## 5. Write one doc at a time

Each doc opens as the Lifecycle in `CLAUDE.md` requires, then holds the sections that apply:

| Section | Holds |
|---|---|
| Requirements | Table: FR id, requirement, how this doc meets it |
| Modules | What each owns and what may import what |
| Interface | Endpoints or methods with input and output types |
| Workflows | One per main user action or system event: numbered steps through the modules, each step tagged with its FR ids |
| Dataflow | Table of each boundary crossed, the data that crosses it, the model that is the contract |
| Data models | Fields, types, defaults, validation. Models at an external boundary are strict and versioned; internal ones are immutable. In Python: Pydantic with `extra="forbid"` outside and `extra="allow"` inside, frozen as `rules/python.md` says. Each model names the workflow step that produces or reads it |
| Errors | Table: scenario, error type, recoverable or not, what the caller should do |
| Security | Authentication, authorization, encryption, input validation, secrets held in a vault |
| Deployment | Configuration keys, infrastructure, rollout and rollback |
| Monitoring | What is measured and what raises an alert |

Rules for the design itself, beyond the code principles in `CLAUDE.md`:

- Prefer a small interface that hides a lot. A module whose interface is nearly as large as its implementation gets merged into its caller.
- Make the correct call the obvious one and the dangerous one hard: required arguments, narrow types, no silent defaults.
- Keep state in external storage, not in process memory, unless a requirement says otherwise.
- Every module traces to at least one requirement.
- Storage paths come from one path-builder module.

| Component type | Emphasis |
|---|---|
| Our code | Modules, interface, workflows, errors, deployment |
| Managed service | Configuration as code, data classification, retention, access |
| Agent or LLM | Behaviour contract, prompt patterns, response schema, what happens when the model is wrong |
| Both | Each part by its own row |

Draw a diagram for every workflow and every dataflow with the `diagram-design` skill, and link it from the doc. Add, where they apply: a component overview, a state machine for anything with job or task states, an error flow. Arrows that carry data are labelled with the model name. Group modules by service, and tell apart callers, our code, external services, data stores and error paths.

After each doc, stop and ask:

<example>
I wrote `docs/design/ingest/1.1-api.md`. Key decisions:
1. Uploads go through a queue, because NFR-2 needs 200 files a minute and the parser is slow.
2. One `Job` model for all states, because three callers read it.
Agree with both? Any change before I write `1.2-worker.md`?
</example>

- Record each agreed decision that changes structure in `decisions/`.
- Check per doc: every section that applies is filled, every diagram is linked, the owner answered.

## 6. Trace the requirements

Add a matrix to the main doc:

| FR | Module | Workflow step | Data model | Diagram | Status |
|---|---|---|---|---|---|
| FR-1 | `parser` | WF1 step 3 | `Job` | `diagrams/wf1.html` | Covered |

- Check: every FR has a row. Tell the owner each one that is not covered.

## 7. Review

- Run the `design-review` skill on the design folder and show the owner its verdict and gaps.
- For each Critical or High gap: propose the fix, ask, apply it.
- Run `design-review` again. Repeat until no Critical or High gap is left; after 3 runs, ask the owner how to go on.
- Check: `validation-report.md` shows no Critical or High gap.

## 8. Link

- A parent architecture doc exists: ask, then add a link to the new design under the component's heading.
- Stop here. The plan and the code start after the owner approves the design.
