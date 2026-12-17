---
name: design-review
description: "Review a design or architecture document before code is written: requirement coverage, measurable quality targets, simplicity, agreement between the documents and with the existing code, and whether a developer could build from it without guessing. Use after writing or changing a design doc, when design-component finishes, and when the owner asks whether a design is ready."
origin: custom
---

# Design review

Input: the path to one design file or a design folder. The design docs are read-only here: report the fix, do not apply it.

When this session wrote the design: do step 2 yourself, then give steps 1 and 3 to one fresh `architect` agent with the path, this file and your step 2 notes. Continue at step 4 with its answers.

## 1. Read

- Read every doc and diagram under the path, the code the design names, and similar designs already in the repo.
- List the requirements: each functional requirement (FR) and each non-functional requirement (NFR) with its id. No ids in the doc: number them yourself and say so.
- Name the design type: REST API, agent or LLM, data pipeline, infrastructure, several services, machine learning, library.
- Check: you can state the requirement counts and which doc covers which part.

## 2. Check current practice

- For each technology the design depends on, read the maker's current documentation for the limits and defaults the design assumes (quotas, timeouts, versions, security defaults). Cite what you read.
- Search current best practice for the stack on security, error handling, observability, scalability and testing before you evaluate; do not rely on memory alone.
- Check: each claim you will use against the design has a source, or is labelled as your judgement.

## 3. Ask each question

Answer every question with pass, a gap, or "does not apply" with the reason. A gap names the file and section, a severity, and a fix the author can apply.

Requirements:

1. Is every FR assigned to a part of the design, exercised in a workflow, and given the data it needs?
2. Does every NFR have a number and a way to measure it?
3. Does the doc open with a plain-prose thesis, and give a measurable target for each quality aspect that applies, as the Lifecycle in `CLAUDE.md` asks?
4. Does every part of the design serve a requirement?

Simplicity and failure:

5. What is the simplest design that meets the stated requirements, and what does this one add beyond it? Each addition needs a requirement behind it.
6. Does each interface or abstraction have a second real use today?
7. Pick the most likely failure (a dependency is down, a request arrives twice, input is malformed) and trace it through the design. Does the doc say what happens?
8. Does the design say how it is deployed, configured, observed and rolled back?
9. Does the design address each production item below that applies, and the extra checks for its type? Each missing item is one gap.

| Area | Items |
|---|---|
| Security | Authentication, authorization, encryption, input validation, SSRF, injection, secrets |
| Reliability | Error handling, retries, circuit breaker, timeouts, graceful degradation |
| Observability | Logging, metrics, tracing, health checks, alerting |
| Scalability | Concurrency, resource limits, connection pooling, caching |
| Data | Validation, consistency, backup, retention, governance |
| Operations | Deployment, rollback, configuration, monitoring |
| Testing | Strategy, coverage target, test types |
| API | Versioning, pagination, error format, documentation |

| Design type | Extra checks |
|---|---|
| REST API | Versioning, pagination, rate limits, error format, OpenAPI docs |
| Agent or LLM | Prompt injection, token limits, structured output, behaviour contracts, behaviour when the model is wrong |
| Data pipeline | Idempotent steps, backpressure, dead-letter queue for failed records, monitoring |
| Infrastructure | Infrastructure as code, secrets, network isolation |
| Several services | Service discovery, circuit breaker, timeouts and retries, tracing across services |
| Machine learning | Model registry, experiment tracking, data drift, reproducibility |

Consistency:

10. Do names, types and enum values match across the docs and diagrams?
11. Is each data model defined once?
12. Does any dependency run in a circle or against the repo's stated import direction?
13. Does each claim about existing code hold when you read that code?
14. Does anything refer to a part that was renamed or removed?

Buildability:

15. Could a developer who never saw this chat build each part from the docs alone? Mark each part specified, vague or missing. "Standard approach", "as needed", "etc." and "TBD" are vague.
16. Does every input have a type, every output a model, and every error a class and a recovery?

- Check: 16 answers, and every gap has a location, a severity and a fix.

Severity: Critical for a security hole or data loss. High for anything that blocks production use or leaves an FR uncovered. Medium for what should be fixed before building. Low for the rest, and for a point you are unsure is a problem, with a note. A sound design gets few gaps: report what you found and nothing more.

## 4. Report

Verdict: "Needs work" with any Critical or High gap, "Pass with issues" with only Medium or Low, "Pass" with none.

<example>
# Design review - 2026-12-13

- Verdict: Needs work
- Reviewed: 4 docs, 2 diagrams. Requirements: 12 FR, 5 NFR. Type: REST API. Technologies: FastAPI, Postgres.

## Requirements coverage
| Kind | Total | Covered | Not covered |
|---|---|---|---|
| FR | 12 | 11 | FR-7 |
| NFR | 5 | 3 | NFR-2, NFR-4 (no number) |

## Gaps
| # | Question | Where | Gap | Severity | Fix |
|---|---|---|---|---|---|
| 1 | 7 | `2.1-api.md`, Errors | No behaviour when the queue is down | High | Add a row: return 503 with `Retry-After` |

## Fix order
(most severe first; a gap that another fix depends on goes before it)
1. Gap 1 ...
</example>

- A folder was reviewed: write the report to `validation-report.md` in that folder, replacing the earlier one.
- One file was reviewed: the report goes in the reply. Write a file only when `validation-report.md` already sits beside it.
- The reply gives the verdict, the coverage counts and the Critical and High gaps.
- Check: every gap in the table traces to a numbered question; the design docs are unchanged (in a git repo, `git status --short` shows only the report).
