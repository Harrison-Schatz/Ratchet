---
name: reviewing-the-diff
description: Use when Tier 2/3 implementation is complete (before the final verifying-done gate), when any change touches a risk surface (auth, payments, data migration, secrets, concurrency, public APIs), or when review feedback ARRIVES from a human or tool and you're deciding what to do with it. Also use when the user wants a project to follow, or stop following, a review standard ("turn off the VSA lens", "we don't do slices here"). One skill, two motions: running a review, and receiving one.
---

# Reviewing the Diff

Review is a fresh set of eyes on the diff before it becomes permanent. Each review lens checks the diff against one **standard**: the standard defines the lens, and the lens guides the review. Ratchet runs the lens of **every standard the project follows over the same diff, concurrently**, then triages them into one list. Lenses, not ceremonial passes: each asks a question the others structurally cannot. Risk, not ritual, decides depth.

| Standard | Lens — its question | Default |
|---|---|---|
| **Built as briefed** — the diff builds what the brief asked, and builds it well | `fresh-eyes-review` — is this the right thing, built well? | required |
| **Least code** — nothing exists that a lower rung already covers | `ponytail-review` — should any of it exist at all? | on |
| **Enforced claims** — a constraint lives in a test, type or check, not in a comment | `no-comments-review` — what does it claim about itself that nothing checks? | off |
| **Vertical slices** — code lives with the code it changes with | `vsa-review` — does it live with the code it changes with? | off |
| **Plain to outsiders** — a reader who does not know the product can tell what each line of the PR title, PR body and changelog entry describes | `zero-context-review` — can an outsider tell what this line describes? | on |

**`zero-context-review` never runs here.** It reads the text about the change, and that text exists only once the PR does: `landing-the-change` (Step 2) dispatches it, limits its readings and handles its findings. "Every lens" below means the lenses of the other four standards; only the question which standards apply (Step 1) covers all five.

A project records the optional standards it follows in `.ratchet/CONFIG.md` > Standards; this table alone sets which standards are required and what each defaults to.

This skill orchestrates; the reviewers' own instructions live in their own skills.

**Prevents:** failure mode #2 (scope creep caught at the exit), #1's late echo (intent misses caught before merge), and — in the receiving motion — wrong "fixes" applied to satisfy a reviewer.

## Motion A — Running a review (Tier 2+, or any risk surface)

### Step 1 — Dispatch the reviewers, in parallel

**First, settle which standards apply.** Read `.ratchet/CONFIG.md` > Standards.

- **An optional standard with no row** — no CONFIG.md yet, or a standard newer than the file → before dispatch, ask the user which of the unlisted standards the project follows, naming each with its definition and default from the table above. On approval, write one row per answer, starting the file from `using-ratchet`'s `templates/CONFIG.md` if it is new. No user this session → the defaults apply to this round, nothing is written, and the worklog says `standards: defaults, unconfirmed — ask at the next review`.
- **A required standard runs** whatever its row says. A row turning one off is ignored, and you tell the user.
- **A standard that is off** → its lens is not dispatched. Write `<lens>: skipped — standard off (CONFIG.md, <date>)` in the worklog — or, off by default with no row, `<lens>: skipped — standard off (default, unconfirmed)`.
- **The user names a lens** ("VSA review this") → it runs this round whatever its standard's status, and the row stays as it is.

**Every lens run is a dispatched subagent.** No session runs a lens itself: not over a diff it wrote, not over anyone else's. **No subagent available → no lens runs and the task stops here.** Mark it `blocked` in its state file and worklog (`keeping-state`), naming the lenses not run and the `BASE..HEAD` they owe; tell the user; start neither `verifying-done` nor `landing-the-change`. Only a session that can dispatch subagents unblocks it. A lens asked for by name with no task behind it gets the same answer: say you cannot review here, and why.

Then one subagent per lens whose standard is on (per `delegating-to-agents`), same `BASE..HEAD`, at the same time:

- **`fresh-eyes-review`** — "is this the right thing, built well?" Send the brief **verbatim**, the plan's step list + change log, and `BASE..HEAD`. For a milestone that is its own brief, plus the parent checks it cites and the milestone list, copied from the parent brief. **Deliberately withhold your session narrative** — a reviewer who heard you reason yourself into the bug will reason the same way straight past it. Hands back **ranked findings**.
- **`ponytail-review`** — "should any of this exist?", the lazy-senior-dev / minimalism lens. Send the diff, the decision ladder, and one line on what the change is for; NOT the brief's full text and NOT your narrative (intent context only softens its YAGNI rung). Hands back a **delete-list**.
- **`no-comments-review`** — "what does it claim about itself that nothing checks?", the comment-as-claim lens. Send `BASE..HEAD` and one line on what the change is for; NOT the brief and NOT your narrative (the author's reasons are exactly what a comment launders into the code). Hands back **verdicts** — KILL, ENCODE, SUPPRESSION, KEEP?. **Skip it by rule** when no hunk in `BASE..HEAD` adds, changes, or sits under a comment and the touched files hold no suppression: write `no-comments-review: skipped — no comment added, changed, or above a changed line in BASE..HEAD; no suppression in the <n> touched files` in the worklog, and dispatch nothing.
- **`vsa-review`** — "does this code live with the code it changes with?", the slice-placement lens. Send `BASE..HEAD` and one line on what the change is for; NOT the brief and NOT your narrative (placement is judged against the standard, not the author's reasons). Hands back **verdicts** — MOVE, CROSS, BOUNDARY — and a sweep block. **Skip it by rule** when every touched file is on the lens's own floor: write `vsa-review: skipped — <n> files, all floor` in the worklog, and dispatch nothing.

Give each reviewer run its own record file, and the header to open it with:
`.ratchet/review/<task-id>-<lens>-r<N>.md`

- `<lens>` — the reviewer's skill name; a reviewer with no skill takes the name you give it.
- `r<N>` — the review round on this task, `r1` first. Every run over the same `BASE..HEAD` shares that round's `r<N>`, whenever it is dispatched; a round over a diff that has changed since takes the next number.
- an optional `-<suffix>` after `r<N>`, for a run that is not a lens's plain run over the whole diff: `-r1-auth` (round 1's second pass over the auth files), `-r2-recheck` (a round 2 that re-checks round 1's fixes and nothing else).

List the task's record files and assign every name before dispatch, so no two runs share one.

```
## [YYYY-MM-DD HH:MM] <round label> (BASE..HEAD)
reviewer: <lens>
```

Each run creates its file and writes its findings there before returning; a reviewer handed a path that already exists stops and says so. Anything handed back unwritten, you write —
verbatim, into that run's file, before you triage. Write the round's `r<N>` beside each skip line.

Parallel-safe per `delegating-to-agents`: every lens reads the same diff and writes a record file no other run has; a lens that wrote outside its record is a failed delegation (`delegating-to-agents` Step 3) — one re-dispatch, failure named. A lens whose re-dispatch also fails is a lens not run: the stop above applies, and the do-it-yourself fallback in `delegating-to-agents` never covers a lens. Every lens feeds Step 2.

Every lens brief names any seam this diff adds with no caller BY DESIGN — consumer in another active task, or the next step — and why the caller cannot ship here; unnamed, it reads as dead code to every lens.

**Risk surfaces get a second, independent pass** — auth, payments, migrations, secrets, concurrency, public APIs. It is mandatory on those files and it comes from a different subagent or the user, per the brief's risk notes. `fresh-eyes-review` reports the surfaces it found precisely so you know what to order; a diff you *know* touches one doesn't wait for permission.

### Step 2 — Triage and resolve

Findings come back as **Critical** (breaks intent/data/security — blocks the gate), **Important** (fix before landing), **Minor** (note; fix if free, else worklog it — and when the *reason* for declining it will be re-litigated by someone who never had this session, it wants a durable record instead: `writing-the-issue`). Loop fixes → re-check the specific finding. All Critical/Important resolved → proceed to `verifying-done` (the gate re-runs the proofs; review approval is necessary, not sufficient). A pre-existing-mess note is not this task's burden — but a *recurring* one belongs in `retrospecting`, not in this diff.

**Ponytail's delete-list** merges into this same triage. Default each item to **Minor** — a simplification, not a defect. Escalate to **Important** when the diff introduced a new dependency or a new abstraction that a lower ladder rung (stdlib, native platform, an already-installed dep, or a one-liner) already covered: unnecessary surface area is a cost paid forever. Never **Critical** — removing over-engineering doesn't break intent, data, or security, and the floor (trust-boundary validation, data-loss, security, accessibility) is off ponytail's list by construction. Apply each item only after verifying it against the repo per Motion B — a reviewer that only deletes is as dangerous as one that only adds.

**No-comments' verdicts** merge into this same triage; the lens ranks nothing, so the severity is yours. **KILL** → **Minor**. **ENCODE** → **Important** when the constraint guards correctness, data, or a risk surface (an unenforced invariant is the failure-path test `verifying-done` already demands), else **Minor**; where the lens says the code may be the wrong side, write the deciding test now, and if it fails the finding is **Critical** under fresh-eyes' definition. Resolve an ENCODE at the lowest rung in scope, then delete the prose: a test or assertion inside the diff's own files is a review fix like any other, per `testing-by-default`; an encoding that changes a type other callers see, adds a dependency, or adds a CI check is offered to the user with its rung and cost; declined, deferred, or no user this session → the prose goes and at most the record reference stays on the line (`writing-the-issue` — the record carries the constraint and the proposed rung). An encoding that needs a shape beyond one test, type, or assertion is a plan amendment (`replanning-on-surprise`), not a review fix. **SUPPRESSION** → **Important**. **KEEP?** stands only with its checkable pointer, which you verify. Ambiguity resolves toward deletion, for KILL and KEEP? alike, and neither is ever **Critical** — a comment's absence breaks nothing; what a comment *hides* may, and that is the deciding test above.

**VSA's verdicts** merge into this same triage. **MOVE** and **CROSS** → **Important** when the project follows Vertical slices: a misplaced unit or a cross-slice import costs one move now and a migration later. On a run the user asked for by name with the standard off, they are **Minor** — advice the user asked for, not a gate. **BOUNDARY** never blocks this diff — its disposition is `ISSUE #<n>` (`writing-the-issue`; the record carries the two slices and the metric). None is ever **Critical** — placement breaks no intent, data, or security.

**A lens whose standard is optional and whose every finding this round was declined for one project-wide reason** (e.g. "SFCC fixes this location") reviews against a standard that may not fit the project. Ask the user whether to turn that standard off, naming the lens, the reason and the declined findings; only on approval does its CONFIG.md row go to `off`, with today's date, who approved, and that reason.

**Every finding gets a disposition, in the record.** This is your write, not the reviewer's:
as triage resolves each item, insert one line beneath it, editing nothing else in the file:

```
  → disposition: FIXED @ <commit> | DECLINED — <evidence> | ISSUE #<n> | DEFERRED — <worklog ref>
```

## Motion B — Receiving review feedback

1. **Read all of it before reacting to any of it** — every lens record, when more than one ran: one lens's replacement text can preserve the exact claim another falsified. Items often interlock; partial understanding produces wrong fixes.
2. **Verify each claim against the repo before implementing.** Reviewers (human, bot, or the checklists above) are sometimes wrong: check whether the suggestion breaks existing behavior, whether the current code is this way for a reason (git blame, comments, LESSONS.md), whether the "missing" feature is actually called anywhere.
3. Anything unclear → ask about ALL unclear items before implementing ANY item.
4. **Disagree technically when warranted**: state the evidence ("this path is unreachable because X; test Y pins it"), propose the alternative, let the author/user arbitrate. Implementing a change you believe is wrong, silently, is the worst available move.
5. No performative agreement — skip "great catch!"; the fix itself is the acknowledgment. Implement one item at a time, test each, then one evidence entry for the batch.
6. Feedback revealing a brief-level problem (reviewer expected different behavior than the brief specifies) → that's `replanning-on-surprise` (intent-level), not a code fix.

## Rationalization check

| Thought | Reality |
|---|---|
| "I just wrote it, I know it's right" | That's the disqualification, not the credential. |
| "No subagent here, so I'll review it carefully myself" | A careful self-review is still the author grading the author. Mark the task blocked and say so. |
| "Review will just slow down landing" | Tier 0/1 doesn't require this skill. Tier 2+ earned it by being big enough to be wrong in expensive ways. |
| "The reviewer is a bot, just do what it says" | Verified-then-applied beats applied-then-broken. Every suggestion gets checked against the repo first. |
| "I'll fix the minor stuff later" | Fine — "later" is a worklog line, not a memory. Unwritten laters don't exist. |
| "The findings are in the transcript" | The transcript is not disk, and it ends with this session. |
| "This lens is just noise on this project — skip it" | Then ask, and turn its standard off in CONFIG.md on approval. A lens skipped on your own call is a review that did not happen. |
