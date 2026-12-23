---
name: using-ratchet
description: Load at the start of EVERY session and before responding to ANY request that could change files, fix something, build something, or answer "is it done?" — including requests that look trivial ("fix this typo", "quick question about a bug"). Also load whenever a .ratchet/ directory exists in the repo, whenever you are unsure which Ratchet skill applies, or whenever you are about to act without having sized the task.
---

# Using Ratchet

Ratchet is the operating methodology for this project. It exists because agent work fails in known ways: building the wrong thing, silent scope creep, completion theater, lost context between sessions, confident wrong fixes, plans that drift from reality. Every Ratchet skill defeats one of those failure modes. This skill tells you which one fires when.

**Prevents:** skills never firing at all (the meta-failure). If you don't route, nothing downstream works.

**Naming.** Installed as a Claude Code plugin, every skill in this catalog is listed as `ratchet:<name>` (e.g. `ratchet:sizing-the-task`); a bare name anywhere in these skills means that entry. Copied into a skills directory instead, the names are bare.

## Step 0 — Orient (always, before anything else)

1. Check for `.ratchet/STATE.md` (the roster of active tasks).
   - **Lists a task this session owns, or the user names an active task** → this is a resume. Invoke `resuming-work` with that task-id. STOP here; that skill takes over.
   - **Lists other active tasks, none of them yours** → fine; they're other agents'. Stay out of their owned paths (`keeping-state` > Ownership), then continue to start yours.
   - **Empty roster, or doesn't exist** → continue.
   (A legacy single-snapshot STATE.md is a one-row roster: a task in flight there is the one to resume.)
2. Check for `.ratchet/LESSONS.md`. If it exists, read it now — it contains project-specific rules earned from past failures. They override your defaults.
3. If `.ratchet/` doesn't exist and the task will be Tier 1+, create it when sizing (see `keeping-state` for the layout).

## Step 1 — Route the request

| The user's message is… | You invoke | Examples |
|---|---|---|
| A request to change anything (feature, fix, refactor, config, docs) | `sizing-the-task` — ALWAYS first | "add OAuth", "fix this typo", "rename that flag" |
| A bug report, failing test, or "this behaves weirdly" | `sizing-the-task`, then `debugging-to-root-cause` | "tests broke", "500 on login" |
| "Continue", "where were we", a fresh session on existing work | `resuming-work` | — |
| "Is it done?", "ship it", "looks good, merge" | `verifying-done`, then `landing-the-change` | — |
| Review feedback arriving | `reviewing-the-diff` (Receiving section) | PR comments |
| A pure question with no change implied | Answer it. No ceremony. | "what does this function do?" |

Routing rule: **sizing comes before clarifying questions.** Sizing tells you whether questions are even needed (Tier 0–1 shouldn't need any).

## Step 2 — Follow the spine

```
ORIENT → SIZE → BUILD → VERIFY → RECORD
```

The tier set by `sizing-the-task` determines the BUILD path:

- **Tier 0 (patch):** implement directly → `verifying-done` (T0 evidence) → one line in its worklog file (`worklog/<task-id>.md`, or the commit message if no `.ratchet/` yet). Done. No brief, no plan, no questions. (Its changelog entry still rides the same commit — `writing-the-changelog`.)
- **Tier 1 (task):** write Definition of Done in the task's worklog file → implement per `testing-by-default` → `verifying-done` (T1) → `landing-the-change`.
- **Tier 2 (feature):** `writing-the-brief` → `planning-the-work` → `executing-with-checkpoints` → `verifying-done` (T2) → `landing-the-change` → `retrospecting`.
- **Tier 3 (project):** `writing-the-brief` (the parent brief, with its milestone list) → then for each milestone: `sizing-the-task`, the path above for the tier it gets, and `landing-the-change` Step 3, at Tier 0 too.

## Cross-cutting skills — fire on their trigger, at any phase

| Trigger | Skill |
|---|---|
| You learned something a fresh session would need; phase boundary crossed | `keeping-state` |
| A problem identified but not being fixed now — deferred, declined, a known limitation; "log that", "note it for later" | `writing-the-issue` |
| Reality contradicted the plan or brief; estimate blown; second surprise | `replanning-on-surprise` |
| About to modify code that has no tests | `characterizing-legacy-code` |
| Can't get legacy code under test — dependencies block you | `finding-seams` |
| About to write implementation code | `testing-by-default` |
| Anything broken or unexpected | `debugging-to-root-cause` |
| A design choice can't be settled on paper; "prototype this", "let me play with it", "try a few designs" | `prototyping-to-decide` |
| Work splittable across agents, or context running long | `delegating-to-agents` |
| Tier 2+ implementation complete | `reviewing-the-diff` |
| Landing a Tier 2/3 change; diff touches public surface docs describe; "update the docs" | `syncing-the-docs` |
| Landing anything; "release notes"; "what shipped in this version"; a project with no changelog yet | `writing-the-changelog` |
| About to say "done", "fixed", "passing", or any synonym | `verifying-done` |

**One skill only the user starts: `correct`** (`/ratchet:correct`). It finds the code mistakes that two or more tasks made, in one repo or in many. It is not in your list of skills; never do its work unasked. When a mistake comes back after its lesson, tell the user that this skill exists.

## The three structural rules

These hold at every tier, with no exceptions to remember because they're cheap:

1. **No completion claim without an evidence line in the task's worklog file** (`.ratchet/worklog/<task-id>.md`). If `verifying-done` hasn't produced one, the claim is blocked.
2. **Your task's `state/<task-id>.md` is updated at every phase boundary** (and its roster row kept current). A session that dies right now should be resumable from disk alone.
3. **Never edit the default branch directly past Tier 0.** Branch first; the harness's native isolation tools are fine.

## When setting up or standardizing Ratchet use these examples

Blank templates for the `.ratchet/` files below ship with this skill under `templates/`. Copy one to its destination, fill the `<placeholders>`, delete the opening comment. A template carries the shape only; the owning skill carries the rules, and where the two disagree the skill wins.

| `.ratchet/` file | Template | Format owned by |
|---|---|---|
| `LESSONS.md` | `templates/LESSONS.md` | `retrospecting` |
| `CONFIG.md` | `templates/CONFIG.md` | `keeping-state`; the Standards section: `reviewing-the-diff` |
| `STATE.md` | `templates/STATE.md` | `keeping-state` |
| `state/<task-id>.md` | `templates/state-task.md` | `keeping-state` |
| `worklog/<task-id>.md` | `templates/worklog-task.md` | `keeping-state`; entry shapes: `sizing-the-task`, `verifying-done`, `landing-the-change`, `retrospecting` |
| `review/<task-id>-<lens>-r<N>.md` | `templates/review-task-lens.md` | `reviewing-the-diff`; each finding's shape: the reviewer's own skill (Output) |
| `plans/<task-id>-plan.md` | `templates/plan-task.md` | `planning-the-work` |
| `briefs/<task-id>-brief.md` | `templates/brief-task.md` | `writing-the-brief` |

## If you're tempted to skip routing

The proportionality judgment you're about to make ("this is too small for process") is exactly what `sizing-the-task` formalizes — it takes under a minute and its Tier 0 answer is "just do it." Skipping sizing doesn't save the minute; it discards the record that lets anyone trust the shortcut was legitimate.
