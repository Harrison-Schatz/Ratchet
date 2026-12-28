<!-- Template for .ratchet/plans/<task-id>-plan.md. Format owned by `planning-the-work` (Step 2 — Plan).
     If this file and that skill disagree, the skill wins.
     Delete this comment when you copy. -->
# Plan: <title>                    <!-- task-id matches the brief -->
Brief: .ratchet/briefs/<task-id>-brief.md

## Approach
<the main pieces, in order, with the files or areas each one touches>

## Risks
<what could prove this approach wrong; check that first>

## Proof
<each acceptance check in the brief → the test or command that will show it>

## Change log
<empty at first; replanning-on-surprise adds to it>

<!-- Thorough plan only: add `status: APPROVED <YYYY-MM-DD> by <who>` under the title, and before the change log a "## Steps" section, one block per step:
### Step <n>: <the result that exists when the step is done>
- Files: `<path>` (<create | modify>)
- Approach: <2-4 sentences, no finished code>
- Test: <test-first | characterize-first | spike-then-stabilize, per testing-by-default>
- Prove it: <command and the result that counts as pass>
-->
