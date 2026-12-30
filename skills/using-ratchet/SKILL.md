---
name: using-ratchet
description: Load at the start of EVERY session and before responding to ANY request that could change files, fix something, build something, or answer "is it done?" — including requests that look trivial ("fix this typo", "quick question about a bug"). Also load whenever a .ratchet/ directory exists in the repo, whenever you are unsure which Ratchet skill applies, or whenever you are about to act without having sized the task.
---

# Using Ratchet

Know what was asked, prove what was done, and keep the truth on disk in `.ratchet/`, because the conversation will not survive. How you do the work in between is yours. This skill says which skill comes next.

**Prevents:** skills never firing at all. Installed as a plugin, a skill named here is `ratchet:<name>`.

## 1. Orient

Read `.ratchet/STATE.md` (the active tasks) and `.ratchet/LESSONS.md` (this project's rules; they override your defaults), if they exist.

- A task there is yours, or the user names one → `resuming-work` takes over. Stop here.
- Other tasks belong to other agents: stay out of their owned paths (`keeping-state`) and go on.
- `.ratchet/CONFIG.md` says `Session copy: on` → read `keeping-state` > The session copy before you write a record: you type less, name your session in the state file, and save it with each commit.

## 2. Route

| The user's message is… | Go to |
|---|---|
| A request to change anything: feature, fix, refactor, config, docs | `sizing-the-task`, always first |
| A bug, a failing test, "this behaves weirdly" | `sizing-the-task`, then `debugging-to-root-cause` |
| "Continue", "where were we" | `resuming-work` |
| "Is it done?", "ship it", "merge" | `verifying-done`, then `landing-the-change` |
| Review feedback | `reviewing-the-diff`, Motion B |
| A question that changes nothing | Answer it |

Size before you ask a clarifying question, and even for a typo: it takes under a minute.

## 3. Follow the tier

- **Tier 0 (patch):** make the change → `verifying-done` → changelog entry (`writing-the-changelog`) and the task's close (`keeping-state`) in the same commit.
- **Tier 1 (task):** Definition of Done in the worklog → build as `testing-by-default` says → `verifying-done` → `landing-the-change`.
- **Tier 2 (feature):** `writing-the-brief` → `planning-the-work` (plan and build) → `reviewing-the-diff` → `verifying-done` → `landing-the-change` → `retrospecting`.
- **Tier 3 (project):** `writing-the-brief` with a milestone list → each milestone sized, run at its own tier, and closed with `landing-the-change` Step 3, at Tier 0 too.

## At any point

- Something breaks or behaves in a way you cannot explain → `debugging-to-root-cause`
- The plan or the brief turns out wrong, or the user changes direction → `replanning-on-surprise`
- You are about to change code that has no tests → `characterizing-legacy-code`; it cannot be tested → `finding-seams`
- A design choice needs something to look at or try → `prototyping-to-decide`
- A problem will not be fixed now → `writing-the-issue`
- Work splits across agents → `delegating-to-agents`
- The user wants the session copy on → `keeping-state` > The session copy
- "Update the docs" → `syncing-the-docs`; "what shipped?", release notes → `writing-the-changelog`

Only the user starts `correct` (`/ratchet:correct`). When a mistake comes back after its lesson, tell the user that it exists: it finds the code mistakes that two or more tasks made.

## Three rules, at every tier

1. **No claim of "done" without evidence** in the task's worklog, from `verifying-done`.
2. **The task's state file is current** at every phase change and with every working commit, and its roster row at every phase change. A new session must be able to go on from disk alone.
3. **Past Tier 0, never work on the default branch.** Branch first.

Blank `.ratchet/` files are in this skill's `templates/`; each one names the skill that owns its format.
