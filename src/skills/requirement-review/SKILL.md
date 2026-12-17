---
name: requirement-review
description: "Work out what a repository delivers and what it still lacks for production. Finds every feature per user persona from the code, derives functional and non-functional requirements for each against industry benchmarks, flags requirements that conflict, and grades the current code against every requirement in a gap report. Use before a major release, during product planning, after inheriting a codebase, when writing a tender, listing or compliance document, or before a compliance audit."
origin: custom
---

# Requirement review

This skill reports. It changes no code.

## Arguments

| Argument | Effect |
|---|---|
| none | Every persona, every requirement type |
| A persona, such as `developer` | That persona only |
| A requirement type, such as `security` | Only requirements of that type |
| `--quick` | Stop after step 3: requirements and conflicts, no grading |
| `--update` | Skip steps 1 to 3. Take the feature matrix, requirements and conflicts, with their decisions, from the latest report in `requirements/`, run step 4 again, write a new dated report. No earlier report: say so and stop |

Arguments combine: `developer --quick`.

## 1. Find personas and features

- Read: `README`, `CLAUDE.md`, `docs/`; route definitions in any framework; UI pages; CLI entry points and scripts; API specs; admin routes; SDK or client packages; infrastructure files; test names.
- A feature counts when executable code delivers it. A feature that only a doc or a comment claims is listed with status "Documented only".
- A large repo: split the reading between two agents, one for routes and API specs, one for UI, CLI and docs.

| Signal in the code | Persona |
|---|---|
| Public API endpoints, SDK, API docs | Developer |
| Login, registration, dashboard | Customer |
| Admin routes, user management, metrics | Admin |
| CLI scripts, ingestion, deployment | Data engineer or DevOps |
| Billing, subscription, marketplace | Business |
| Health checks, monitoring, alerts | On-call engineer |

<example>
| Feature | Persona | Entry point | UI page | Status | Evidence |
|---|---|---|---|---|---|
| Create resource | Developer | `POST /api/resources` | `/dashboard` | Active | `api/resources.py:41` |
| Ingest data | Data engineer | `scripts/ingest.py` | none | CLI | `scripts/ingest.py:12` |
</example>

- Check: every row has `file:line` evidence, and every persona has at least one feature.

## 2. Derive requirements

Start one agent per persona, in one message. Each gets its rows of the feature matrix, the tables below and the format.

Functional requirements, per feature:

- What the persona can create, read, change, delete and search.
- Lifecycle: how it starts, the valid state changes, how it ends or expires, what happens on error.
- Integration: what it depends on, what depends on it, which external systems it calls.

Non-functional requirements, per feature, where the attribute applies:

| Attribute | Benchmark to hold the feature to |
|---|---|
| Performance | API p95 under 500 ms, p99 under 2 s; stated throughput and cold-start time |
| Scalability | Scales horizontally, no single-instance bottleneck; stated limits for concurrent users and data volume |
| Reliability | 99.9% uptime; timeouts, retries, circuit breakers and a degraded mode |
| Security | OWASP Top 10; authentication, authorization, input validation, encryption |
| Observability | Structured logs, metrics, distributed tracing, dashboards, alerts |
| Maintainability | Cyclomatic complexity under 30; test coverage over 80%; documentation |
| Compliance | The regulations that apply (GDPR, SOC 2, ISO 27001, HIPAA, PCI-DSS, sector rules); residency and retention |
| Usability | First value in under 5 minutes; clear error messages; self-service docs |

<example>
### REQ-014: Reject oversized uploads
- **Feature:** Create resource
- **Persona:** Developer
- **Type:** Security
- **Priority:** Must-Have
- **Description:** The API rejects a request body over 10 MB with status 413.
- **Acceptance criteria:**
  - [ ] A 10.1 MB body returns 413 and is not stored
- **Reference:** OWASP API4:2023
</example>

- Priority is Must-Have (needed for launch), Should-Have or Nice-to-Have (a later version). Write only the requirements that matter at the product's current stage; a list in the hundreds is too long to act on.
- When the agents return, merge their lists and number the requirements `REQ-001` onward yourself; agents do not assign ids.
- Check: every requirement is testable, has a priority and names its feature; every feature has functional and non-functional requirements; no id repeats.

## 3. Find conflicts

Read all requirements together, in this session. Look for pairs that cannot both hold: security against usability, performance against completeness, compliance against cost, scalability against simplicity, consistency against availability, scope against timeline.

A usual resolution, as a starting point for the recommendation:

| Conflict | Usual resolution |
|---|---|
| Security vs usability | By risk: strict for admins, optional for low-risk tiers |
| Performance vs completeness | Pagination and async work; accept a reduced result for speed |
| Compliance vs cost | One region first; expand when revenue justifies it |
| Scalability vs simplicity | Start simple and document where it stops scaling |
| Consistency vs availability | Eventual consistency with conflict resolution |
| Scope vs timeline | Ship the basic version, then iterate |

<example>
### CONFLICT-003: MFA and one-step signup
- **Requirements:** REQ-021 vs REQ-034
- **Type:** Security vs Usability
- **Description:** REQ-021 requires MFA for every account; REQ-034 requires signup in one step.
- **Option A:** MFA for all - slower signup
- **Option B:** No MFA at signup - weaker accounts
- **Option C:** MFA for admins, optional for others
- **Recommendation:** C, because admin accounts carry the risk
- **Decision:** ___
</example>

- The `Decision` line stays empty: the owner fills it.
- Check: every conflict names two requirement ids and a recommendation.

## 4. Grade the code

Skipped with `--quick`. Start one fresh agent per persona, in one message, with that persona's requirements only, plus the grades, method and format below.

| Grade | Means |
|---|---|
| [PASS] | Implemented, and a test proves the behaviour |
| [PARTIAL] | Implemented but incomplete or untested |
| [FAIL] | Missing or broken |
| [N/A] | Does not apply at the current scope, with the reason |

- Method: find the route or handler, read the implementation, then read the test. A test that exists is not proof: read what it asserts. For a non-functional requirement, find the mechanism in the code (timeout, cache, auth check, log call), not a statement in a doc.

| Type | Look in the code for |
|---|---|
| Performance | Timeouts, async use, caching, pagination |
| Security | Auth checks, input validation, secret handling, sanitized errors |
| Reliability | Circuit breakers, retries, fallbacks, health checks |
| Observability | Logging, metrics, tracing, structured errors |
| Maintainability | File sizes, test coverage, type annotations, documentation |
| Compliance | Data handling, retention, encryption, audit trail |
| Usability | Error messages, docs, onboarding flow |

- Unsure after reading: grade [PARTIAL] and write the question the owner would have to answer.

<example>
### REQ-014: Reject oversized uploads -- [PARTIAL]
- **Evidence:** `api/resources.py:58` checks `Content-Length`; no test
- **Gap:** A chunked upload has no length header and is not limited
- **Effort to fix:** S
- **Priority:** Must-Have
</example>

- Check: every requirement has a grade, and every [PASS] and [PARTIAL] cites `file:line` or a test name.

## 5. Write the report

- Path: `requirements/YYYY-MM-DD-requirement-review.md`. Only when the repo has no `requirements/` folder and its `principles/` name no place for reports: ask the owner where the report goes, proposing `requirements/`.

<example>
# Requirement review - 2026-12-13

## Executive summary
- Personas: 4. Features: 23. Requirements: 96 (58 functional, 38 non-functional)
- Conflicts: 5 (5 need a decision)
- Satisfaction: 52% PASS, 31% PARTIAL, 17% FAIL

## Satisfaction scorecard
| Persona | Features | Requirements | PASS | PARTIAL | FAIL |
|---|---|---|---|---|---|
| Developer | 9 | 41 | 24 | 11 | 6 |

## Feature matrix
## Requirements by persona
## Conflicts and decisions required
## Gap analysis
(FAIL first, then PARTIAL; Must-Have first within each)
## Recommended action plan
(gaps in the order to close them, with effort)
</example>

- Check: the scorecard totals equal the number of graded requirements.

## 6. Reply

The report path, the scorecard and the conflicts that need the owner's decision. Stop here.
