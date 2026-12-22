---
name: landing-the-change
description: Use when the verifying-done gate has passed and the work needs to become permanent — committing final state, merging, opening a PR, or handing off. Also use when the user says "ship it", "merge it", "open a PR", or asks what happens to the branch. Closes the loop: land, record, reset state, trigger the retro.
---

# Landing the Change

Verified work isn't finished until it's landed where the project expects it, the record says so, and the state file is clean for whoever comes next. This is mechanics, done carefully — the thinking already happened at the gate.

**Prevents:** failure mode #3's tail (work declared done but never actually integrated) and #5 (state left dirty, poisoning the next resume).

## Step 0 — Preconditions

- `verifying-done` passed at this tier, evidence entry in the worklog. Not the case → STOP, go there. This skill never re-argues the gate; it also never proceeds without it.
- Tier 2+: `reviewing-the-diff` resolved (Critical/Important closed).

## Step 1 — Determine the landing convention

In order of authority:
1. The user's explicit instruction for this task.
2. `.ratchet/LESSONS.md` / project docs (CONTRIBUTING, CLAUDE.md) stating the convention (PRs always? merge to develop? squash?).
3. Observable practice: `git log` shows merge commits vs. squashes; a remote with PRs implies PRs.
4. None of the above → ask ONE question: "Verified and ready: <task>. Merge to <default>, or open a PR?" (Tier 0 may land directly on the default branch per its sizing; everything else came from a branch.)

## Step 2 — Land it

**Tier 2/3 — fan out the record-keeping; keep only the retro yourself.** Four jobs run at a land. Three are diff-driven and auditable, the same profile as the review agents in `reviewing-the-diff`, so dispatch them **concurrently** as sub-agents (per `delegating-to-agents`) and spend your own context on the land instead:

- **`syncing-the-docs`** — brief it with `BASE..HEAD`, the public-surface delta, and the doc set. Write-set: user-facing docs.
- **`writing-the-changelog`** — brief it with `BASE..HEAD`, where the current version lives, and any record number the entry should cite. It maps the bump itself (that is its Step 3; don't pre-decide it for them) — **except** where a project reserves numbers in the roster, which is outside its write-set, so hand it the reserved number. Write-set: the changelog and the version file.
- **`writing-the-issue`** — brief it with the review's declined findings, anything deferred out of scope, and which records this release resolved so it can flip their status. **Assign it the next free number** rather than letting it scan. Write-set: the durable records.
- **`retrospecting` — yourself, in the main session, never delegated.** It needs the friction you actually lived, not just what the worklog caught, and it writes `LESSONS.md`, which every session loads; that judgment isn't delegable. Mine and draft now, while the three run; finalize in Step 4 once the land is known-good.

**The four write-sets are disjoint — docs / changelog+version / records / `.ratchet/` — and that is the only reason this is safe to run at once.** State each agent's write-set and its bans in its brief — one stray edit outside a set can silently clobber another agent's exact-match `Edit`, or land against a file that moved underneath it. Two boundary rules ride every brief: the docs agent's factual-fix lane stops at the changelog and the version file (it reports those errors to you instead of editing or asking), and anything whose right home sits outside an agent's own set comes back in its report, as text, for you to place. None of the three commits, pushes, or writes the worklog or PR body — you do. Nothing else couples them: the number you assigned is enough for the entry to cite a record the issue agent is still writing.

As each returns, **verify its edits like the gate** (`delegating-to-agents` Step 3 — read the diff; real and in-scope? prose included, per `verifying-done`'s Hard rules) before they ride into the commit; a "done" report is a claim, not evidence. It all lands in the SAME commit as the code — a docs or changelog "fast follow" is a fast never — and a bumped version file that is read at runtime or asserted by a test re-runs the suite, because Step 0's gate never saw it. An agent with no real work → skip it rather than dispatching it to find nothing (never the changelog agent — an internal-only release still gets its entry).

(**Tier 0/1: no fan-out.** One entry and maybe one status flip is not worth three agents — run `writing-the-changelog` inline, and `writing-the-issue` when something was deferred or declined, or the change resolved a record whose status must flip. The entry is still mandatory; the fan-out is an economy, not the rule.)

**The base moves while you work — landing is a loop.** Fetch, merge the base, re-run the suite, push, and where CI runs verify its run by its own id (not a list view); repeat until the run on your LATEST commit is green. Re-read the project's landing contracts — changelog format, versioning rules, reserved numbers — as of that base before writing the entry and PR body; another landing may have changed them. A stale PR description is rewritten, never appended to.

**Common path (PR):**
```
git push -u origin <task-id>
gh pr create --title "<imperative summary>" --body "<goal + acceptance checks demonstrated + evidence summary + anything declared out of scope>"
```
The PR body is mostly written already — lift it from the brief and the gate's evidence entry. Tier 2+: link the brief/plan paths in the body.

**Then test the PR's text on a reader who does not know the product** — at every tier, right after the PR is created and before any merge; it can run while CI does. If the project follows the Plain to outsiders standard (`.ratchet/CONFIG.md`; no row → the default in `reviewing-the-diff`'s table, without asking), dispatch one subagent with `zero-context-review`. Standard off → only the skip line from `reviewing-the-diff` Step 1, in the worklog. No PR → no reading.

- **Send** the title, the body and the changelog entry, pasted word for word; one line on who uses the product; `BASE..HEAD`; and a record file with its header, `.ratchet/review/<task-id>-zero-context-review-pr<#>-r<N>.md`, where `r<N>` counts the readings of this PR. No `.ratchet/` (Tier 0) → no record file; the reader hands its findings back. NOT the brief, NOT what the change is for, NOT your narrative: each of them explains the text for the reader.
- **A `must pass` line failed → fix it, and a NEW subagent reads all three texts again.** Do not merge in between. Check each rewritten line against the diff: a clearer line can be a false one. Title and body: `gh pr edit`, no commit. Changelog: one commit, with the PR number if the entry cites it. A `reported only` line never holds the merge or causes a reading; fix it if it is free.
- **Two readings at most for one PR.** `must pass` lines that fail the second: fix each one once more, check it against the diff, and do not have it read again. Show the user the old line, what the reader understood and the new line, and move on. They no longer hold the merge.
- **Every failed line gets its `→ disposition:` line** (`reviewing-the-diff` Step 2). A title or body fix has no commit: `FIXED — PR text`. A line fixed after the second reading adds `, not read again`.
- **A `must pass` line reworded after its last reading** (the base moved, the body was rewritten) gets the second reading, if it is still unused. Both used → check the line against the diff, show it to the user, and move on; it does not hold the merge. Adding a reference number is not a rewording.
- **No subagent available, or two in a row returned no usable record** → write in the worklog and tell the user that the text was not tested, and move on. A reading with no usable record does not count; the next one keeps its number and takes the suffix `-retry`. Never read the text yourself: you know what every line means.
- **The user asked for this lens by name on a PR you are not landing, or with the standard off** → one reading. The findings go to the user; you edit nothing.

**Merge-locally path:** merge (or squash-merge per convention) into the base branch, re-run the suite on the merged result, push if a remote exists, delete the task branch.

**Hand-off path** (user will handle integration): push the branch, report its name and the evidence summary, leave the branch alone.

Whatever lands: never force-push shared branches; never delete work without the user's explicit confirmation (destructive ops get a typed go-ahead).

## Step 3 — Close the record

1. Worklog `done` entry (in the task's `.ratchet/worklog/<task-id>.md`): task id, what landed (merge SHA / PR URL), evidence pointer.
2. Remove this task's row from the roster (STATE.md). Its `.ratchet/state/<task-id>.md` stays where it is, like every file under `.ratchet/` (`keeping-state`): set `phase: done` with the merge SHA or PR URL, and "Next action", "Blocked on" and "owned paths" to `none`. The `done` entry from step 1 is the permanent landing record, so the roster needs no holding area for it. Do NOT flip a global idle while other tasks are active; only THIS task closes. **A landed milestone closes only itself:** head its entry `done (M<N>)`, and with others left in the parent brief's list, keep the row and the state file, drop the landed milestone's brief and plan from its pointers, and set phase `sizing` and "Next action" to "Size M<N> with `sizing-the-task`" for the next one in the list. With none left, the task passes the T3 gate in `verifying-done` before its row goes.
3. Uncommitted strays in the tree that aren't yours → leave them, mention them; yours → they should not exist (the scope check would have caught them — if one appears now, resolve it before closing).

## Step 4 — Finalize the retro

- **Tier 2/3:** `retrospecting` already started in Step 2, concurrent with the record agents (when it had lessons to mine). Finalize it here, now that the land is known-good — fold in any surprise the land itself produced (a CI fail or a conflict is retro material too), then write its worklog `retro` entry. Not optional. (Nothing to mine back in Step 2 → run it here from scratch.)
- **Tier 0/1:** invoke `retrospecting` only if something surprised you (any `surprise` entry in this task's worklog, or a lesson candidate you noticed). Zero surprises → skip it by rule; the task is closed.

## Stop conditions

- Merge conflicts with the base branch → resolve only if trivially mechanical; anything semantic re-runs the suite and, if behavior questions arise, goes back through `verifying-done` on the resolved result.
- CI fails on the PR after local gates passed → that's a `surprise` (environment differs from local); `debugging-to-root-cause`, and the lesson about the difference likely belongs in LESSONS.md.

## Rationalization check

| Thought | Reality |
|---|---|
| "Gate passed locally, skip re-testing the merge" | The merged tree is code nobody has run. One suite run; cheap; occasionally a lifesaver. |
| "I'll clean up STATE.md next session" | Next session might be a different agent reading a state file that lies. Thirty seconds, now. |
| "Retro later, while it's fresh → actually never" | Correct, that's why Step 4 fires it now, before this skill reports completion to the user. |
| "Docs, changelog, records, then retro, one after the other — simpler" | They're independent and all slow; sequential wastes the overlap. Dispatch the three agents, run the retro yourself, concurrently. |
