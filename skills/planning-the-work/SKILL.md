---
name: planning-the-work
description: Use when a Tier 2 brief is approved and it is time to plan and build it — "make a plan", "go ahead", "start implementing" — or when you are handed an outside spec for multi-step work. Also use when the user wants to see and approve a thorough plan, for one task or for every task.
---

# Planning the Work

The brief says what and why. The plan says how, in as few lines as the work needs. The build is yours to run. Only a plan that the user approved binds you: `replanning-on-surprise` is the one way to change it.

**Prevents:** failure mode #7 (plans that drift from reality) and #5 (a dead session that takes the build with it).

## Step 1 — Set up, once per task or milestone

1. **Branch.** Not on the task's branch yet → `git switch -c <task-id>` (a milestone: `<task-id>-m<N>`) from the up-to-date default branch, or the isolation that the project or the harness has. Then read the branch name in `git status -sb`: a failed switch leaves you on the default branch. Write the name in the state file and the roster row.
2. **Baseline.** Run the test suite and log the result; `verifying-done` compares against it. Tests already failing → log which ones, and ask the user whether to fix them first, unless LESSONS.md answers it. No test suite → log `baseline: no test infrastructure`; a minimal test runner is the first piece of the build.
3. **Untested code** that you will change → `characterizing-legacy-code` comes before the change.

## Step 2 — Plan

Save it as `.ratchet/plans/<task-id>-plan.md` (a milestone's: `<task-id>-m<N>-plan.md`, with the milestone's own brief on its `Brief:` line), and write its path in the state file. No finished code in it.

```markdown
# Plan: <title>
Brief: .ratchet/briefs/<task-id>-brief.md

## Approach
<the main pieces, in order, with the files or areas each one touches>

## Risks
<what could prove this approach wrong; check that first>

## Proof
<each acceptance check in the brief → the test or command that will show it>

## Change log
<empty at first; `replanning-on-surprise` adds to it>
```

- **Short (default):** the plan above, within a page. Show the user its path and a short summary, and start building. Do not wait.
- **Thorough:** when `.ratchet/CONFIG.md` says `Plan: thorough`, or the user asks for it on this task. Add `## Steps`: for each step its result, files, approach, kind of test (`testing-by-default`), and the command that proves it; say which steps can run in parallel. **Show it and wait for the user's approval,** then write `status: APPROVED <date> by <who>` under the title. Nobody there to approve → mark the task `blocked` and stop.

The user's word on this task beats the file. They want thorough plans every time → offer to add the line to CONFIG.md.

A design decision that the brief left open → back to `writing-the-brief`. More work than one session can hold → `sizing-the-task`.

## Step 3 — Build

**Start:** set phase `executing` in the state file and the roster row, and write Left and Next action in the state file. Test as `testing-by-default` says. Work that splits into independent parts → `delegating-to-agents`.

- **Commit each piece as soon as it works, and save with it:** the evidence in the worklog (not with the short log: `keeping-state`), and Done, Left and Next action in the state file (`keeping-state`). With `Session copy: on`, run the save after the commit. Keep pieces small: a crash costs what is not committed.
- **Keep going.** Do not ask whether to continue. Stop only when:
  - only the user can answer → write the question under "Blocked on", ask, stop;
  - the brief or the plan turns out wrong, or the user changes direction → `replanning-on-surprise`;
  - a sizing trigger fires → `sizing-the-task`.
- **A choice that the brief and an approved plan leave open is yours.** Make it, log it as a `decision`, go on.

## Step 4 — Hand off

Everything built → set "Next action" to "Run `reviewing-the-diff`" and run it; the phase stays `executing` until the review is finished. Then phase `verifying` and `verifying-done`, then `landing-the-change`.
