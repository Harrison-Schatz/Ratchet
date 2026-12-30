<!-- Template for .ratchet/state/<task-id>.md. Format owned by `keeping-state` (state/<task-id>.md — the per-task snapshot).
     If this file and that skill disagree, the skill wins.
     Delete this comment when you copy. -->
# Task state: <task-id>
updated: <YYYY-MM-DD HH:MM>
owner: <person or agent name>
tier: <0 | 1 | 2 | 3>
phase: <sizing | briefing | planning | executing | verifying | landing | retro | done>
branch: <branch name>
owned paths: <repo-relative glob>, <repo-relative glob>
worktree: <checkout path>                      <!-- optional: separate checkout -->
stack: <running-env label, host:port or url>   <!-- optional: dev environment -->
sessions:                                      <!-- only with `Session copy: on`: one line for each session that worked on the task -->
- <session id> | <YYYY-MM-DD HH:MM> to <now | HH:MM, with the date if it is another day> | <what it did>
PR: <url>                                      <!-- optional: once opened -->

## Done                                        <!-- not at Tier 0 -->
- <piece that is committed and proven>

## Left                                        <!-- not at Tier 0 -->
- <piece that is not>

## Next action
<one imperative sentence a stranger could execute>

## Blocked on
<nothing | the specific question + who can answer it>

## Pointers
parent:  .ratchet/briefs/<task-id>-brief.md   <!-- Tier 3 only -->
brief:   .ratchet/briefs/<task-id>-brief.md   <!-- Tier 2 and 3 only -->
plan:    .ratchet/plans/<task-id>-plan.md     <!-- Tier 2 and 3 only -->
worklog: .ratchet/worklog/<task-id>.md
review:  .ratchet/review/<task-id>-*.md
