---
name: propose-fix
description: Take an existing error or issue report from investigation to a chosen, tested fix. Reproduces the problem, compares fix options in a pros and cons table, lets the owner pick one, writes the fix plan into the report, implements it test-first after a second go-ahead, and records the result in the same report. Use when the owner points at a report in errors/ and asks how to fix it, or wants options before a fix is written.
origin: custom
---

# Propose fix

Input: the path to an issue report, usually in `errors/`. No report yet: write one in `errors/` with the symptoms, under the fields `CLAUDE.md` lists, and continue.

## 1. Read and reproduce

- Read the report: symptoms, root cause if stated, affected files, severity.
- Reproduce the symptom with one command you can run again: a failing test where a test can reach the bug, otherwise a script or request. Show the command and its output.
- Record one verdict: reproduced (with the failing code path), not reproducible, or not enough detail.
- Not reproducible or not enough detail: stop, say what you tried, and ask the owner for what is missing. Build no options for an unconfirmed issue.
- Check: the command fails on the reported symptom, not on a nearby one.

## 2. Investigate

- Read the affected files and follow the call chain from the entry point to the failure.
- The root cause is not stated or does not explain the reproduction: find it with `superpowers:systematic-debugging`.
- Grep for the same pattern elsewhere and list every location.
- Search by what the code does, not by the report's wording, for an existing implementation that already covers the problem. Read `errors/` and `decisions/` for an earlier fix or a recorded decision not to fix. Found: tell the owner where, and stop.
- Read the constraints: the repo's `CLAUDE.md`, `principles/`, `rules/`, `procedures/`, `decisions/`, the tests that cover the affected code and what they miss, and `git log` for the affected files.
- Check: you can name the failing line, every affected location, and the tests that exist for them.

## 3. First gate

Tell the owner in one paragraph: severity, reproduced or not, and whether it is worth fixing now. Ask go or no-go. Continue only on go.

## 4. Options

- Research best practice for this kind of issue before listing options: the library maker's guidance first, then other current sources. Cite each. Reuse the approach of a similar earlier fix in `errors/` or the git history when there is one.
- Find three to five fixes that differ in kind, at least: the smallest change, the root-cause fix, and a wider fix that also covers the similar locations. Fewer only when no third fix differs in kind; say so. Do not pad the list with variants.
- Show the findings in a few lines, then this table, then your recommendation with its reason, its trade-off and anything it needs first:

| | Option A: name | Option B: name | Option C: name |
|---|---|---|---|
| What it changes | | | |
| Complexity | low, medium, high | | |
| Files changed | count and paths | | |
| Fixes the root cause | yes, partly, no | | |
| Covers the similar locations | yes, no | | |
| Risk of regression | low, medium, high | | |
| New tests | count | | |
| Size | S, M, L, XL | | |
| Fits the repo's conventions | yes, partly, no | | |
| Pros | | | |
| Cons | | | |

- Ask with AskUserQuestion: the options, recommended first, plus "Other".
- Check: the owner chose.

## 5. Write the plan into the report

Append to the issue report:

<example>
## Fix Plan

**Selected approach:** Option B: validate the filter before the query
**Decision date:** 2026-12-13
**Rationale:** fixes the cause in shared code; A would leave two callers broken

### Implementation Steps
1. [ ] Reject unknown filter keys - `src/api/filters.py:40-58` - raise `FilterError` before building the query

### Tests Required
1. [ ] Unknown key returns 400 - `tests/test_filters.py`

### Similar Patterns to Fix
- [ ] `src/api/search.py:112` - same unchecked key

### Acceptance Criteria
- [ ] Every step and test above is done
- [ ] The reproduction command from step 1 passes
- [ ] The full suite passes with no regression
- [ ] The repo's check command exits clean
- [ ] Coverage of the changed modules is 80% or more
</example>

- Check: every step names a file with lines and the change; every test names its file.

## 6. Second gate

Ask with AskUserQuestion: "The fix plan is in `<report path>`. Implement it?"

| Answer | Then |
|---|---|
| Yes, as planned | Step 7 |
| Change the plan first | Wait for the changes, edit the plan in the report, ask again |
| Stop, I will implement it | Stop here |

## 7. Implement, test first

Read the Fix Plan again from the file. It is the whole scope: the listed tests, steps and similar locations, in the listed files, and nothing else.

1. Write the tests under "Tests Required". The reproduction from step 1 is the first. Run them and see them fail for the reported reason.
2. Apply the implementation steps and the similar-pattern fixes. Run the new tests, then the full suite.
3. Run the check command the repo's `CLAUDE.md` documents. Fix lint and format findings only in files the plan touches.

No commands documented, in a Python repo: run everything through `uv run`, never bare `python` or `pip`.

| Purpose | Command |
|---|---|
| One test file | `uv run pytest <test_file> -x -v` |
| Full suite | `uv run pytest tests/ --tb=short -q` |
| Lint and format | `uv run ruff check src/ tests/` and `uv run ruff format <files the plan touches>` |
| Coverage | `uv run pytest tests/ --cov=<module> --cov-report=term-missing` |

Stop and ask when either happens:

| Event | Do |
|---|---|
| The plan turns out to be wrong or not enough | Say what you found. Ask whether to change the plan or take another route. Do not widen the scope yourself |
| The fix causes a new problem | Write a new report in `errors/` with the fields `CLAUDE.md` lists, its severity, status Open and a link to this report. Give the owner its path. Ask: fix it now under a new plan, undo this fix and plan again, or leave the new report for later |

- Check: the new tests failed before the change and pass after it; the full suite and the check command exit clean, with the output shown.

## 8. Record the result

- Tick the boxes in the Fix Plan.
- Append to the report:

<example>
## Fix Applied

**Date:** 2026-12-13
**Status:** Fixed

### Files Changed
- `src/api/filters.py:40-58` - reject unknown filter keys

### Tests Added
- `tests/test_filters.py::test_unknown_key_returns_400` - the reported request

### Verification
- check command: `make check` exit 0
- tests: 214 passed
- coverage: 91% on `src/api/filters.py`
</example>

- Fill any error-report field from `CLAUDE.md` that the report still lacks, including the rule the bug implies.
- The reply lists the files changed, the tests added and the check output.
- Check: no box in the Fix Plan is open, or each open one has a reason beside it.
