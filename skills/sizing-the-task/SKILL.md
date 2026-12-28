---
name: sizing-the-task
description: Use BEFORE starting any change request — feature, bugfix, refactor, config edit, doc change — no matter how small it looks, and BEFORE asking the user any clarifying question. Also use before starting each milestone of a Tier 3 task, and mid-task the moment an escalation trigger fires (more files than expected, a surprise, a risk surface appears, an acceptance check you can't write). Sizing decides how much process the task pays for.
---

# Sizing the Task

Assign the task a tier with objective criteria, so process weight is rule-governed instead of mood-governed. A typo fix and a new subsystem must not pay the same tax.

**Prevents:** failure mode #9 (mis-sized process — ceremony tax on small tasks, recklessness on big ones) and #2 (scope creep — the out-of-scope list starts here).

## Step 1 — Check the risk surfaces first

If the change touches ANY of these, the tier is **minimum 2**, regardless of size:

- auth / authz / session handling
- payments or anything money-adjacent
- data migration, deletion, or schema change
- secrets, keys, crypto
- concurrency primitives (locks, queues, shared state)
- public API contracts others depend on

## Step 2 — Walk the tier criteria top-down; first failure bumps you up

**Tier 0 — Patch.** ALL must hold:
- ≤ 2 files touched (your honest estimate)
- no interface, dependency, or behavior change beyond the literal request
- you can state the acceptance check in one sentence *without asking anyone* ("the README no longer says 'teh'")
- one `git revert` undoes it cleanly
- no risk surface

**Tier 1 — Task.** ALL must hold:
- one subsystem, ≤ ~5 files
- intent unambiguous: you can write the acceptance checks yourself and be confident the user would not be surprised by your interpretation
- no architectural decision, no new dependency
- no risk surface

**Tier 2 — Feature.** Any of: multiple subsystems, new components, new dependencies, genuine ambiguity (you'd be guessing at intent), or any risk surface.

**Tier 3 — Project.** The work cannot fit one session, or decomposes into multiple Tier 2 features.

When honestly unsure between two tiers, take the higher one — escalating later costs more than starting one tier up.

## Step 3 — Claim the task and record the sizing

At every tier, before any edit, write the task's `.ratchet/state/<task-id>.md` and its roster row in `.ratchet/STATE.md` (`keeping-state`; create `.ratchet/` if missing), with phase `executing` at Tier 0 and 1, `briefing` at Tier 2 and 3. Then the worklog:

- **Tier 0:** no entry before the work; the `done` line at the end covers it. (A milestone always gets its entry — see "Sizing a milestone".)
- **Tier 1:** append a **Definition of Done** to the task's `.ratchet/worklog/<task-id>.md`:
  ```
  ## [2026-06-09 14:30] 2026-06-09-rate-limit-fix — sizing
  Tier 1. Goal: <one sentence>.
  Done when: <1-3 observable checks, e.g. "requests over 100/min return 429; test proves it">
  Out of scope: <what you are explicitly NOT doing, e.g. "no per-user config, no dashboard">
  ```
- **Tier 2/3:** the same entry format.

## Step 4 — Hand off

- **Tier 0:** implement now. Then `verifying-done`.
- **Tier 1:** implement per `testing-by-default`. Then `verifying-done`.
- **Tier 2/3:** invoke `writing-the-brief`.

## Sizing a milestone

Each milestone of a Tier 3 task goes through Steps 1–4 on its own, right before work starts on it. From there to landing, the milestone's own tier, not the parent's 3, decides its process in every skill. It keeps the task's id, roster row and worklog, and "second surprise" means the second within the milestone.

- **Always in writing,** at every tier including 0: the three-line Step 3 entry, headed `— sizing (M<N>)`, in the task's worklog.
- **Never Tier 3.** A milestone that sizes Tier 3, now or mid-work, is split. Stop, log it as `— escalation (M<N>)` to Tier 3, naming the parts, replace it in the parent brief's `## Milestones` list with siblings that each ship alone, get the changed list approved (`writing-the-brief` Step 5), then size the first of them. A brief and plan it already had are rewritten to the first part's scope, and the brief is approved again. A milestone never has milestones of its own.
- **Numbers never move.** In a split, the first part keeps the number and each new part takes the next unused one. The order of the list, not the number, says what comes next: splitting M3 of M1–M5 gives M1, M2, M3, M6, M4, M5.

## Re-sizing mid-task (the escape hatch)

Re-run this skill IMMEDIATELY when any trigger fires:

| Trigger | Typical move |
|---|---|
| Actual files touched exceeds the tier's bound | up one tier |
| You discover a risk surface mid-change | to Tier 2 minimum |
| You cannot write an acceptance check without guessing intent | to Tier 2 (you need a brief) |
| Second surprise on the same task (see `replanning-on-surprise`) | up one tier |
| The "feature" turned out to be a rename | down, with a stated reason |

Escalation procedure: stop work, append a worklog entry (`— escalation`, old tier → new tier, the trigger), set the new tier, phase and "Next action" in the state file and the roster row to match (`keeping-state`; for a milestone, `tier:` stays 3), keep all work that survives, then enter the new tier's path where it makes sense (usually `writing-the-brief` — the brief can be written around work already done). De-escalation requires the same writes, with the reason in the entry. A milestone's entry is headed `— escalation (M<N>)`, and its move to Tier 3 is a split ("Sizing a milestone").

## Stop conditions

- You cannot determine the tier because you don't understand the request at all → ask ONE clarifying question, then re-run sizing.
- The user explicitly dictates a process level ("just patch it, skip the questions") → honor it, record their instruction in the worklog entry, and still run `verifying-done` (evidence is never waived).

## Rationalization check

| Thought | Reality |
|---|---|
| "Obviously Tier 0, why write anything" | The claim is all that Tier 0 writes up front; it keeps other agents off your files. Decide the tier, don't vibe it. |
| "Sizing is overhead" | It's five checkboxes. The overhead you fear is what sizing *prevents*. |
| "It's probably fine without the risk check" | The risk list is six bullets. Auth bugs ship exactly this way. |
