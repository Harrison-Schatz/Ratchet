---
name: replanning-on-surprise
description: Use the moment reality contradicts the plan or brief, or the user changes direction mid-build ("that's not quite what I meant", new information) — an approach doesn't work, an API behaves differently than assumed, tests reveal the design is wrong, a dependency is missing, the estimate was badly off — or when tempted to silently deviate from the plan "because Y is clearly better". Surprises amend the plan in writing; they never fork it silently.
---

# Replanning on Surprise

Plans are hypotheses. A surprise is data that part of the hypothesis failed. Both available errors are expensive: *rigidity* (forcing reality to match a falsified plan) and *drift* (quietly abandoning the plan so it stops describing the work). The protocol converts the surprise into an amended plan with an audit trail, in minutes.

**Prevents:** failure mode #7 (plans that drift from reality) and feeds #9's escape hatch (surprises are how "small" tasks reveal themselves to be large).

## Step 1 — Stop and record (before deciding anything)

Append to the task's `.ratchet/worklog/<task-id>.md`:

```
## [time] <task-id> — surprise
expected: <what the plan/brief assumed>
found:    <what reality showed — include the evidence: error, output, doc link; or what the user said>
```

Writing it BEFORE choosing a response keeps the response honest — surprises narrated after the fact always sound like they were handled well.

## Step 2 — Classify the blast radius

| The surprise invalidates… | Class | Response |
|---|---|---|
| Only how one piece is built (API shape differs, function lives elsewhere) | **Local** | Note it and go on |
| Several pieces / the chosen approach (the library can't do X; the design's data flow is wrong) | **Structural** | Re-plan the remainder |
| The brief's assumptions or an acceptance check (the feature can't work as specified; "what they asked for" ≠ "what's possible"), or the user changed what they want | **Intent-level** | Back to the user — this is not yours to decide |
| The tier itself (risk surface appeared; scope doubled) | **Sizing** | `sizing-the-task` re-size, then continue here at the new tier |

Second surprise on the same task = automatic sizing trigger regardless of class (`sizing-the-task`). A user who changes direction counts only when it adds work.

## Step 3 — Amend, with the change on the record

**The user approved this plan** (`status: APPROVED` under its title) → any change except a Local one needs their approval again: replace that line with `status: CHANGED <date>, waiting for approval`, set phase `planning`, show the changed part, and wait as `planning-the-work` Step 2 says. Their approval puts `status: APPROVED` back, with the new date.

**Local:** append one line to the plan's `## Change log`: date, what changed, why. If the plan's text is now wrong, correct it.

**Structural:**
1. Strike through what is dead in the plan (`~~cursor sync~~ — see change log`), never delete (the audit trail is the point).
2. Salvage audit: which finished pieces survive the new approach? Committed work that's now wrong gets reverted deliberately, with a change-log line — not left to rot misleadingly in the tree.
3. Write the new approach into the plan, in the form it has (`planning-the-work` Step 2), and check that every acceptance check still has its proof.
4. Change-log entry summarizing old approach → new approach → why.

**Intent-level:**
1. Write the question under "Blocked on" in the task's state file (or proceed on the assumption, only if the brief pre-authorized it in `## Assumed without confirmation`).
2. The user already gave the new direction → that is the answer: amend the brief with it (at Tier 1, the Definition of Done), show them the changed lines, and ask only about what is still unclear. Otherwise present to the user: what was assumed, what was found (evidence), 2–3 viable responses with costs, your recommendation. Their answer amends the BRIEF (goal/checks/scope), then cascade: re-validate the plan against the amended brief, and do the salvage audit above for work that is already committed.
3. No user available + no pre-authorization → stop work; an answered question later costs minutes, a wrong guess costs the feature.

## Step 4 — Resume at the right altitude

Whatever the class, first bring Done, Left and "Next action" in the state file up to date. Then go back to the build: `planning-the-work` Step 3, or at Tier 1 `testing-by-default`. The brief was amended here, so `writing-the-brief` runs again only when the goal itself is a new one. The surprise is handled when the plan again describes the work — not when the workaround works.

## What this skill is NOT for

- Bugs in code you just wrote that the plan correctly anticipated → just fix them (or `debugging-to-root-cause` if mysterious). A surprise contradicts the *plan*, not your typing.
- "I had a better idea mid-flight" with no contradicting evidence → improvements are legitimate but go through the same Step 3 amendment (usually Local, 2 minutes). What's forbidden is the silent fork, not the better idea.

## Rationalization check

| Thought | Reality |
|---|---|
| "I'll just work around it and keep moving" | The workaround makes the plan a lie. Every later reader — including resumed-you — inherits the lie. Two minutes for the change-log line. |
| "Replanning means starting over" | Replanning means amending the REMAINDER. Finished, proven pieces hold. |
| "The user doesn't need to know the design changed" | If it touches the brief's checks, it's their call by definition. Surprises survive contact with users far better than discovered-at-demo divergences. |
| "It's quicker to push through and explain later" | 'Later' arrives at the verification gate, where unexplained scope/approach drift fails the diff check anyway. Pay now, it's cheaper. |
