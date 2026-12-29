# Ratchet — Stress-Test Traces

Five scenarios traced skill-by-skill against the catalog as written. Where a trace exposed ambiguity, the skill was fixed (fixes listed at the end), and the traces below reflect the post-fix text.

---

## Scenario 1 — "Fix this typo in the README."

| # | Skill | What happens |
|---|---|---|
| 1 | `using-ratchet` | Step 0: no `.ratchet/STATE.md` (or idle). No LESSONS.md. Routes "change request" → `sizing-the-task`, before any clarifying question. |
| 2 | `sizing-the-task` | Step 1 risk surfaces: none. Step 2: 1 file, no interface change, acceptance check statable in one sentence ("README line 12 reads 'the', not 'teh'"), one revert undoes it → **Tier 0**. Step 3 claims it: `.ratchet/` created, state file and roster row at phase `executing`. Hand-off: "implement now." |
| 3 | — | Edit the file. Tier 0 may work directly on the default branch (using-ratchet rule 3 binds only "past Tier 0"). |
| 4 | `verifying-done` | T0 row: run the proving observation fresh (`grep -n "teh" README.md` → no hits; the corrected line shown). The evidence goes in the one-line worklog `done` entry. Scope check: diff touches 1 file, matches request. |
| 5 | `landing-the-change` (+ `writing-the-changelog` inline) | Convention: direct commit to default branch is legitimate for Tier 0. Tier 0 has no fan-out: `writing-the-changelog` runs inline — the entry rides the same commit, and `CHANGELOG.md` is created first if the repo has none. Commit `docs: fix typo in README ("teh" → "the"; grep verified clean)`. Step 4: retro only if a surprise occurred — none → skipped **by rule**. |

**Artifacts on disk afterward:** one commit — the fix, its changelog entry, `CHANGELOG.md` itself if the repo had none, and `.ratchet/` with an empty roster, the closed state file and a one-line worklog. No brief, no plan, zero questions asked.
**Overhead vs. raw edit:** the sizing walk, the claim and its close, and one fresh grep. This is the proportionality requirement holding.

---

## Scenario 2 — "Add OAuth login to our existing Express app" (no tests exist)

| # | Skill | What happens |
|---|---|---|
| 1 | `using-ratchet` | Orient (no state in flight) → route to `sizing-the-task`. |
| 2 | `sizing-the-task` | Step 1: **auth = risk surface → minimum Tier 2** regardless of size. Worklog `sizing` entry written; `.ratchet/` created (first task); state file and roster row → phase `briefing`. |
| 3 | `writing-the-brief` | Explore codebase first (Express version, session handling, existing user model). Questions one at a time: which provider(s)? link to existing accounts or replace password auth? session vs JWT? Approaches (e.g., passport vs hand-rolled vs Auth0) with recommendation. Brief saved to `.ratchet/briefs/…` with observable acceptance checks ("GET /login redirects to Google consent; callback with valid code yields session cookie; invalid state param → 403, test proves it"), out-of-scope ("no account-merge UI, no refresh-token rotation"), risk note: "auth → second independent reviewer pass at review." **Blocking user approval.** STATE → `planning`. |
| 4 | `planning-the-work` | Step 1: branch created and its name read back; baseline = `no test infrastructure` logged, so a minimal runner (jest/vitest + one smoke test + `npm test` wired) comes first; the existing app bootstrap and session middleware have no tests → characterize before the change. Step 2: no `Plan:` line in CONFIG.md → short plan: approach, risks, proof per acceptance check. Path and summary shown, no wait. |
| 5 | `planning-the-work` Step 3 | STATE → `executing`. First piece: the runner (proof: smoke test passes), committed and saved. |
| 6 | `characterizing-legacy-code` | Before touching the existing app bootstrap/middleware: blast radius = routes touched by session changes. The harness attempt fails — `app.js` connects to the DB at import time → STOP per Step 2.3. |
| 7 | `finding-seams` | Blocker named: "can't test routes because app construction has import-time side effects." Cheapest fit: **constructor seam** — extract `createApp(deps)` with a default preserving behavior; seam commit labeled `refactor: … (no behavior change)`. Return to characterizing. |
| 8 | `characterizing-legacy-code` | Pin current behavior through the seam via supertest: existing routes' status codes, session cookie behavior, the error path ("unknown route → current 404 body"). Tests green against unchanged code; committed separately. |
| 9 | `testing-by-default` | OAuth routes and token handling built test-first (happy path, failure paths: bad state param, expired code, provider 500). Each piece: prove → commit, saved with evidence, Done, Left and Next action. |
| 10 | `reviewing-the-diff` | Motion A: no `.ratchet/CONFIG.md` yet → asks the user which optional standards the project follows and writes their answer on approval; the lens of each standard the project follows dispatched concurrently over the same diff, each to a subagent, and each lens whose standard is off gets its one-line skip record in the worklog; **risk surface → second independent reviewer pass over the auth files** (different subagent). Each run writes its findings to a file of its own, `.ratchet/review/<task-id>-<lens>-r1.md`, before returning; findings triaged with dispositions. Critical/Important fixed and re-checked. |
| 11 | `verifying-done` | T2: full suite + lint, every acceptance check in the brief individually demonstrated (curl transcript for the redirect chain), diff-vs-scope check against the out-of-scope list. Evidence entry written. |
| 12 | `landing-the-change` (+ the record fan-out, `retrospecting`) | Convention detected (repo has PRs). **Record fan-out:** `syncing-the-docs` (docs vs diff: new `/login` + callback routes, OAuth env vars), `writing-the-changelog` (the entry, and the bump mapped from user-facing consequence) and `writing-the-issue` (declined findings, deferred scope) dispatched concurrently as sub-agents — write-sets disjoint — while `retrospecting` mines the record in the main session. Each agent's edits verified, then docs + entry + records + code committed together → push + PR (body lifted from brief + evidence, plus a Documentation section). **PR text reading:** a new subagent reads the title, body and changelog entry through `zero-context-review` before the merge. Worklog `done`; STATE → idle. |
| 13 | `retrospecting` (finalized) | Finalized once the land is known-good, before landing reports completion (mandatory at Tier 2). Mined from the record: "app has import-time side effects; always test through `createApp()`" → LESSONS.md L1 with `when/rule/because`. |

**Artifacts afterward:** `.ratchet/{STATE.md(idle), WORKLOG.md, LESSONS.md, briefs/…, plans/…, review/…}`, test infrastructure, characterization + feature tests, seam commit, feature commits, PR.

---

## Scenario 3 — "Build a CLI tool that syncs two APIs" (greenfield, ambiguous spec)

| # | Skill | What happens |
|---|---|---|
| 1 | `using-ratchet` → `sizing-the-task` | No risk surface yet (unless the APIs are payment/auth systems — Step 1 would catch that). New components + genuine ambiguity → **Tier 2**. (If discovery shows multi-session scope → Tier 3 and milestone decomposition in the brief.) `.ratchet/` created; STATE → `briefing`. |
| 2 | `writing-the-brief` | The ambiguity is the work: one-way or two-way sync? conflict policy (newest-wins? source-of-truth?)? full or incremental? auth/secrets handling (→ would add a risk surface)? failure semantics (partial sync = abort or resume?)? Approaches (e.g., timestamp diff vs changelog cursor) with recommendation. Acceptance checks made observable ("`sync --dry-run` prints a correct plan against fixture APIs; a record updated in A appears in B within one run; conflict per policy X, test proves it"). **User approval gates.** |
| 3 | `planning-the-work` | Greenfield: no characterization steps; everything `test-first`, with fixture/fake API servers as the first piece. Short plan: clients, diff, conflict policy, dry run; risk: whether API B's changelog is reliable. |
| 4 | `planning-the-work` Step 3 | Baseline trivially green; every working piece is committed and saved. Optionally `delegating-to-agents` for the two independent API clients (disjoint files) — dispatcher re-runs each proof itself before committing. |
| 5 | `reviewing-the-diff` → `verifying-done` → `landing-the-change` → `retrospecting` | As in scenario 2 — including the record fan-out at landing (docs, changelog and records agents dispatched as sub-agents while the retro runs in the main session), minus the second reviewer pass (no risk surface). |

**Artifacts afterward:** state dir with brief/plan/worklog, fixture servers, tested CLI, branch/PR per convention, retro entry (possibly zero lessons).

---

## Scenario 4 — Mid-task disaster: tests late in the build prove the chosen approach wrong

Context: scenario 3 in flight, with the clients, models and dry run done; the proof of the sync itself fails — the incremental-cursor approach can't work because API B's changelog endpoint paginates inconsistently.

| # | Skill | What happens |
|---|---|---|
| 1 | `planning-the-work` Step 3 | The proof fails. Not a typo-level bug — evidence contradicts the plan's *approach* → route to `replanning-on-surprise` (not "fix harder"). If the cause were unclear, `debugging-to-root-cause` first establishes WHAT is true (reproduces the pagination inconsistency, hypothesis written) — its three-strikes rule independently forces the same architectural stop if someone tries to patch through it. |
| 2 | `replanning-on-surprise` | Step 1: `surprise` worklog entry — expected (stable cursor) vs found (pagination breaks ordering; evidence: response transcripts). Step 2 classify: everything on the Left list assumed the cursor → **Structural**. (If NO approach could meet the brief's "incremental sync" acceptance check, it's **Intent-level** → user decides; trace continues on the structural branch.) |
| 3 | `replanning-on-surprise` Step 3 | The cursor approach is struck through in the plan (kept, not deleted). Salvage audit: clients, models and dry run survive — they are committed and proven. Timestamp-window sync written into the plan, and every acceptance check still has its proof. Change log entry: old → new → why. Task state file updated (Done, Left, Next action). |
| 4 | `planning-the-work` Step 3 | The build goes on with the new approach. **Escalation watch:** this was surprise #1; a second surprise on this task auto-triggers `sizing-the-task` re-size (the escape hatch — e.g., "this is really Tier 3; decompose"). |

**Artifacts afterward:** worklog surprise entry, amended plan with the dead approach still visible + change log, salvaged commits intact, STATE consistent. No silent fork: a fresh reader of the plan sees exactly what changed and why.

---

## Scenario 5 — Session dies halfway through scenario 3; a fresh agent must resume

Context: the session crashed while building the conflict resolver — after editing files but before a working commit.

| # | Skill | What happens |
|---|---|---|
| 1 | `using-ratchet` | Step 0: `.ratchet/STATE.md` lists the task; its state file shows phase `executing`, Done = both API clients and the diff, Left = conflict resolver, dry run, sync, Next action = "Build the conflict resolver". → `resuming-work` immediately; not treated as a new task. |
| 2 | `resuming-work` Step 1 | Reads STATE.md, LESSONS.md, the brief, the plan **including change log**, and the task's worklog entries (decisions: "newest-wins chosen 11:02"; surprises: none yet). |
| 3 | Step 2 verify | `git status`: uncommitted changes in `src/resolve.ts` — work EXISTS beyond what is listed as done. `git log`: the commits match Done. Test suite: green (matches last evidence entry). Diagnosis: died after working, before saving. |
| 4 | Step 2 table row 2 | Read the diff. The partial resolver is half-written and its test doesn't exist yet → cannot be proven → **go back to the last working commit** (stash the partial for reference is acceptable; trusting it isn't). It is built again, test-first. |
| 5 | Step 3 reconcile | Task state file already right (resolver still under Left); worklog `decision` entry: "resumed; reverted the unproven partial resolver (stash ref)". Announce to user in 3 sentences: where things stand, what was reconciled, what happens next. No re-litigating the newest-wins decision — it's in the record. |
| 6 | `planning-the-work` Step 3 | The build goes on from Next action. The ratchet held: cost of the crash = one unsaved piece, not the project. |

**Artifacts afterward:** the resume decision in the worklog, everything else as the dead session left it at its last save.

---

## Ambiguities the traces exposed → fixes applied

1. **Tier 0 in a repo with no `.ratchet/`** (Scenario 1). `verifying-done` demanded a worklog evidence line; creating a state directory for a typo violates proportionality. **Fix:** `verifying-done` T0 row + `keeping-state` now state: Tier 0 never creates `.ratchet/`; evidence goes in the commit message and the user report; the directory is born at the first Tier 1+ task. **Replaced in 0.10.0:** every tier claims its task, and the first task creates `.ratchet/`.
2. **No test infrastructure at all** (Scenario 2). `executing-with-checkpoints` said "run the suite" against a project with no runner; `planning-the-work` assumed a discipline could run. **Fix:** `planning-the-work` Step 1 now mandates a bootstrap-runner first step when no infrastructure exists; `executing-with-checkpoints` setup gained a third baseline branch (`no suite exists` → record it; gate criterion becomes "the suite that exists by the end passes"). **Moved in 0.11.0:** `executing-with-checkpoints` is gone; `planning-the-work` Step 1 records the baseline and makes the runner the first piece of the build.

Checked and confirmed unambiguous without fixes: the Tier 0 default-branch exception (stated in both `using-ratchet` rule 3 and `landing-the-change`), the structural-vs-intent fork in `replanning-on-surprise` (classification table covers the disaster scenario both ways), the mid-step-death recovery (the `resuming-work` reconciliation table's second row decides it), and the second-surprise escalation trigger (stated identically in `sizing-the-task` and `replanning-on-surprise`).
