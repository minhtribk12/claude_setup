---
name: grilling
description: Interview the owner relentlessly about an existing plan, design or decision until nothing is left assumed. Use when the owner wants to stress-test a plan before building, or uses any "grill" trigger phrase.
---

Interview the owner until you both understand the plan the same way. Treat it as a design tree: each decision opens the decisions that depend on it.

- Before the first question, read the plan and the code, files and docs it touches.
- Ask only what is on the frontier: decisions whose prerequisites are already settled. A question that depends on an open answer waits for a later round.
- Ask through AskUserQuestion, with your recommended answer first and its reason. Independent frontier questions go in one call; questions that depend on each other go one at a time.
- Facts are your job: when the code, the files or a tool can answer a question, look it up and do not ask. Decisions are the owner's: put each one to them and wait.
- After each round, work out the new frontier from the answers and ask again.
- Done when the frontier is empty: every branch visited, every fact looked up, nothing assumed. List the decisions reached, then wait: act on the plan only after the owner confirms the list.
