---
description: Review a GitHub PR (pass its number or URL)
argument-hint: [pr-number | pr-url]
disable-model-invocation: true
---

# Code review

**Input**: $ARGUMENTS

No PR number or URL: ask for it. Your own uncommitted change goes through `review-loop`.

1. Gather the full PR diff with `gh pr view` and `gh pr diff`.
2. Review each file as the Code review policy in `CLAUDE.md` says: its order, its finding format, types and severities.
3. Check that new and changed code has tests.
4. Present the findings with line references, code examples and a proposed fix each. Change no code.
5. Draft the comments for the author:
   - Short, and enough for the author to see the issue and find the fix: what you see, the case, a proposed fix.
   - Sure (a clear bug, a security issue, broken logic): say it directly and with respect. "This looks like it would cause X -- would something like Y fix it?"
   - Likely, but the author may have context: ask it as a question. "Could this lead to ... in edge cases?"
   - Unsure: say so, and stay exact about what you see. "I may be missing context, but this looks like it could cause X -- does Y apply here?"
   - Invite another approach when you propose one. No "feel free to ignore".
6. The owner confirms the comments before you post them.
