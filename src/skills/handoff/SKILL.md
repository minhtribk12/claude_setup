---
name: handoff
description: Save the state of the current task into its task note so a new session can continue it, or resume a task from that note. Use when the owner asks to save, hand off or stop for now, before a session with unfinished work ends, and when the owner asks to resume or continue an earlier task.
argument-hint: "[save|resume] [task-name]"
---

# Handoff

The handoff lives in the task note, `~/claude-tasks/<repo>_<task-name>.md`. Write no handoff file in the repo.

`<task-name>`: the name the owner gave, else the branch name without its type prefix (`feat/csv-export` gives `csv-export`).

## Save

1. Find the task note. None exists: create it with the owner's requirements in the owner's words.
2. Replace the note's `## Handoff` section; keep one, never a second. Write:
   - The output of `date '+%Y-%m-%d %H:%M %Z'`, and this line: "True when written. Check branches, commits and PRs before acting."
   - State: repo path, branch, worktree, `git log -1 --oneline`, `git status --short`.
   - Done: each finished sub-task with its proof (command and result).
   - Next: the one step to start with, exact enough to run.
   - Tried and failed: each approach and why.
   - Waiting on the owner: open questions.
   - Skills to load next.
   - Paths to the plan, decision records, error reports and diffs. Copy nothing from them.
   Check: an agent with only this note could start the Next step.
3. Write no secret, token or personal data. Check: `grep -inE "token|secret|password|api[_-]?key" <note>` shows no value, and `grep -cF '<value>' <note>` prints 0 for each secret value seen in the session.
4. Reply with the note path and the Next step.

## Resume

1. Pick the note: the task the owner named, else `ls -t ~/claude-tasks/` filtered to this repo. Several match: ask which.
2. Read the note and the files it points to. Load the skills it names.
3. Compare the saved state with `git status --short`, `git log -1 --oneline` and the current branch. Check: each difference is listed, or you can say there is none.
4. Reply: the task, the percent done, the Next step, the differences. A difference found: ask the owner before changing a file. None: continue with the Next step, or with `orchestrate` when the note holds a Ledger.
