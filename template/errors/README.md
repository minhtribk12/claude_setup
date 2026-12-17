# Error reports

One file per bug: `errors/YYYY-MM-DD-name.md`. Search this folder before debugging; the same bug class tends to return.

Each report has six fields:

| Field | Holds |
|---|---|
| Symptoms | What was seen: the error text, the command, the input |
| Root cause | The line or assumption that was wrong, with `file:line` |
| Fix | What changed, with the commit |
| Similar patterns | Where else the same mistake was looked for, and what was found |
| Tests added | The test that fails without the fix |
| The rule it implies | A line proposed for `principles/coding-principles.md`, or "none" |
