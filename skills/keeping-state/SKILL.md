---
name: keeping-state
description: Use whenever something worth surviving the session is learned or decided — a sizing, a decision, a surprise, evidence, a blocker — and at every phase boundary (sized → briefed → planned → executing → verifying → done) and with every working commit during a build. Also use when creating the .ratchet/ directory for the first time, or when unsure what belongs in STATE.md vs the worklog vs LESSONS.md vs CONFIG.md.
---

# Keeping State

The conversation is volatile memory; `.ratchet/` is disk. Anything a fresh session would need gets written down *at the moment it's known* — not at the end, because the end is what a dying session never reaches.

**Prevents:** failure mode #5 (context loss between sessions). Everything `resuming-work` does depends on what this skill wrote.

## The layout

```
.ratchet/
├── STATE.md        # ROSTER — index of all active tasks (one row each). Overwritten.
├── state/          # <task-id>.md — one per task: its full snapshot, kept after the task closes
├── worklog/        # <task-id>.md — one append-only journal per task
├── sessions/       # copies of Claude Code's own session files, in a git repository of its own on the branch `ratchet-sessions`; only with `Session copy: on` (see The session copy)
├── review/         # <task-id>-<lens>-r<N>.md — one file per reviewer run: its findings, verbatim + disposition
├── LESSONS.md      # project rules earned from retrospectives (see retrospecting)
├── MISTAKES.md     # code mistakes that two or more tasks made, with the user's decision on each fix; one file for all repos in a folder (see correct)
├── CONFIG.md       # project settings the user approved; Standards: which review standards the project follows (see reviewing-the-diff); `Plan: thorough` if the user chose it (see planning-the-work); `Session copy: on` if the user chose it (see The session copy)
├── briefs/         # <task-id>-brief.md; a Tier 2 milestone's: <task-id>-m<N>-brief.md
├── plans/          # <task-id>-plan.md; a Tier 2 milestone's: <task-id>-m<N>-plan.md
└── issues/         # #N records — problems found while developing the application and not fixed now (writing-the-issue); README.md pins the status vocabulary, or points at the project's own tracker/corpus
```

**No file under `.ratchet/` is ever deleted,** by any skill or at any phase. Closing a task takes its row off the roster; every file it wrote stays where it is.

Task id: `YYYY-MM-DD-<slug>` (date the task started). Add `.ratchet/` to version control — state that isn't pushed dies with the laptop. (If the user objects, gitignore it and say the durability guarantee is now local-only.)

Blank templates for every file above except `issues/` (`writing-the-issue` owns that record) and `MISTAKES.md` (`correct` owns it) ship with `using-ratchet` (its `templates/` folder).

## What goes where — the only rule you need

- **Will a fresh session need it to act correctly *right now*?** → the task's `state/<task-id>.md` (and its roster row in STATE.md)
- **Findings from a review round?** → one file per reviewer run, `review/<task-id>-<lens>-r<N>.md` (the reviewer writes it; survives the task's close)
- **Might anyone need to know it happened?** → the task's `worklog/<task-id>.md`
- **Should every future session change behavior because of it?** → LESSONS.md (via `retrospecting` — don't write it directly mid-task)
- **A project-wide setting the user decides?** → CONFIG.md. Ask first, naming the setting and the exact change; write it only on the user's approval.

## STATE.md — the roster (overwrite when the set of active tasks changes)

STATE.md is an INDEX of active tasks, not one task's snapshot. One row per active task;
the row's details live in `state/<task-id>.md`. Multiple active tasks are normal — two
agents in parallel, or one person juggling two threads.

Projects may add coordination columns to the roster — e.g. a claim on a shared,
collision-prone resource (the next version number, a port, a migration slot) that a
landing task has reserved. The project's own docs define the semantics; agents keep
their row's value current and respect other rows' claims.

```markdown
# Ratchet State — Roster
updated: 2026-06-09 15:42

## Active tasks
| task-id | owner | tier | phase | branch | state file | worklog |
|---|---|---|---|---|---|---|
| 2026-06-09-oauth-login | alice | 2 | executing | 2026-06-09-oauth-login | .ratchet/state/2026-06-09-oauth-login.md | .ratchet/worklog/2026-06-09-oauth-login.md |
```

### Durable records

A problem you are not fixing now — work deferred, a review finding declined, a known
limitation accepted — does not belong in the roster or a state file, both of which get
overwritten. It gets a durable record in `.ratchet/issues/` — or in the project's own tracker or
corpus when `.ratchet/issues/README.md` points there: **`writing-the-issue`** owns the choice and the format.

## state/<task-id>.md — the per-task snapshot (overwrite at every phase boundary and with every working commit)

One file per task, written ONLY by that task's owner:

```markdown
# Task state: 2026-06-09-oauth-login
updated: 2026-06-09 15:42
owner: alice
tier: 2
phase: executing          # sizing|briefing|planning|executing|verifying|landing|retro|done
branch: 2026-06-09-oauth-login
owned paths: src/auth/**, tests/auth/**
sessions:                 # only with `Session copy: on` (The session copy)
- 7c1f0a52-3d1e-4b7a-9a55-0c4be2f7d810 | 2026-06-09 14:30 to now | login route, callback, token refresh

## Done
- login route, callback, session cookie

## Left
- token refresh
- logout

## Next action
Build token refresh; Google's refresh endpoint returns 204, not 200 (worklog 15:30).

## Blocked on
(nothing | the specific question + who can answer it)

## Pointers
brief:   .ratchet/briefs/2026-06-09-oauth-login-brief.md
plan:    .ratchet/plans/2026-06-09-oauth-login-plan.md
worklog: .ratchet/worklog/2026-06-09-oauth-login.md
review:  .ratchet/review/2026-06-09-oauth-login-*.md
```

At Tier 0 and 1, the file has no `brief:` or `plan:` line; at Tier 0, no Done or Left either.

**Done** lists the pieces that are committed and proven, **Left** the rest. Save both with the commit, not after it. In a Tier 3 task they are the current milestone's.

On a Tier 3 task, `tier:` stays 3 whatever the current milestone's tier, `parent:` points at the parent brief, and `brief:` and `plan:` at the current milestone's files.

"Next action" is the most important line in the system: ONE imperative sentence a stranger could execute. "Continue working" is a violation; the one in the example above is the standard. A task with no work left does not sit idle-in-place — it LANDS: its row leaves the roster and its state file stays, marked `phase: done` (see `landing-the-change`). An empty roster means nothing is active.

## Ownership — stay in your lane

Each active task's state file lists its **owned paths** (and branch). Binding on every agent:

- Claim a task — a roster row + a `state/<task-id>.md` — before editing anything.
- Edit ONLY the paths/branch your task owns. Never edit, commit, or reset paths or a
  branch owned by another active task; find drift there → report it, don't fix it.
- Two active tasks must not own overlapping write-sets. If work needs the same files,
  it's one task (sequential), not two concurrent ones.

Agents usually share one working copy and branch space, so these rules are what keep
parallel work from clobbering — any project's LESSONS.md will reinforce them with its
own past collisions.

## Backward compatibility

An older roster or state file may count steps (`step: 3 of 7`). `3 of 7` means that the plan's first three steps are finished, `0 of 7` that the build has not begun (`planning-the-work` Step 1). Write Done and Left at the next save; an old roster column stays, with `-` in it.

An older `.ratchet/` may hold a single-snapshot `STATE.md` (one `## Current task`, no
`state/` dir). Treat it as a one-row roster: resume or land that task normally; on the
next state write, split it into `STATE.md` (roster) + `state/<task-id>.md`. No flag day.

Likewise, an older `.ratchet/` may hold a single append-only `WORKLOG.md` and no `worklog/`
dir. Treat it as legacy history: read it when resuming, leave it in place, and put NEW work in
`worklog/<task-id>.md` going forward. No flag day.

An older `.ratchet/` may have no `issues/`, or the project may already keep issue records
somewhere else (a repo-root `issues/`, a tracker). On the first `writing-the-issue` call, create
`.ratchet/issues/README.md` pointing at the existing corpus; nothing moves. No flag day.

## worklog/<task-id>.md — append-only per-task entries

Each active task appends to its OWN `.ratchet/worklog/<task-id>.md` (born when the task is sized, or on
first write). The dated, task-id'd header on every entry keeps it self-identifying. A landed task's
worklog file is its permanent record; the roster simply stops listing the task as active.

```markdown
## [2026-06-09 15:30] 2026-06-09-oauth-login — surprise
Google's refresh endpoint returns 204 with empty body, not the 200+JSON the plan
assumed. Plan amended (see its change log).
```

Entry types: `sizing`, `decision`, `surprise`, `evidence`, `escalation`, `blocked`, `done`, `retro`. Keep entries to 1–4 lines; link to files rather than pasting them. **Evidence entries must contain the actual command and a verbatim result summary** — they are what `verifying-done` audits.

## The session copy

Claude Code already records each command and its output. With the line `Session copy: on` in CONFIG.md, a script saves that record in `.ratchet/sessions/`, and you type only what it does not show clearly: the why.

| Log | When | You type |
|---|---|---|
| **Full** | the line is missing or says `off`, or the last save of your own session did not say `saved` | every entry in this file |
| **Short** | the line says `on`, and the last save of your own session said `saved` | every entry except `evidence`; of those only the gate line, and at the baseline the names of the tests that already fail, or `none` |

**This holds also where another skill asks for `evidence`:** a working commit, a review fix, a docs sync. Run the proof as always; the copy holds the command and its output. It does not hold your thinking: an option that you rejected, and why, is lost if your `decision` entry does not name it. The cause of a bug is a `decision` entry: the cause, the fix, its commit. The gate line says what passed, on which commit, and where the runs are (Tier 0 has no gate line; its `done` line has the proof):

```markdown
## [2026-06-09 17:10] 2026-06-09-oauth-login — evidence (gate, T2)
passed @ 4be2f7d: suite, lint, scope, checks 1-5; runs: sessions/7c1f0a52-3d1e-4b7a-9a55-0c4be2f7d810.jsonl, 16:58 to 17:09
```

**Name the session, always.** A later agent finds your work only through the `sessions:` lines of the state file; without them, `verifying-done` does not pass. When you claim or resume a task, or go on with it after a stop, add a line at the end, before you change anything: your session id (`echo $CLAUDE_CODE_SESSION_ID`, in PowerShell `$env:CLAUDE_CODE_SESSION_ID`), the local date and time, `to now`, and what you will do. Whenever you stop, put the time in place of `now` (`to 17:15`; on another day with its date), and write what the session did: `login route and callback, review round 1`.

**Save with each commit:** right after you name the session, which shows that it works; after each working commit, once your records are committed too; and after your last record, whenever you stop. That last one gets `--push`, which also brings in the sessions that other computers pushed. Push your records then too, if they have a remote: nobody finds a session without the state file that names it.

```bash
python "<folder of this file>/save_session.py" "<path of .ratchet>"            # python3 where there is no python; when you stop, add --push
```

It copies Claude Code's file `<session id>.jsonl` (the conversation with each command and result) and the folder `<session id>/` (the helper agents and the long results), and commits them in `sessions/`, a git repository of its own on the branch `ratchet-sessions`. To save another session, add its id after the path. The first save of a long session can take minutes, so give the command 10; later ones take seconds.

- `saved: …` → go on.
- `not pushed: …` → the copy is safe on this computer. Go on, and tell the user what git said.
- Anything else for your own session, also no Python → the full log, from now until a save works again, and first the evidence entries that you left out.

**When you must read a session:** you resume its task → the end of the last one (`resuming-work` Step 1). You need to know something about finished or earlier work, and the records do not say it → the session on the `sessions:` line that covers it, as below. Never answer such a question from memory or by guessing.

**Find something in a session.** It can hold hundreds of megabytes, and one line can hold a whole file or screenshot, so do not print it. Give your question, the session id, the time, the path of `sessions/` and this paragraph to a helper agent on Sonnet (a smaller model misses details, a larger one finds hardly more). It searches with a small script and answers with the lines word for word and their times. A file is cut in gzipped parts, `<session id>.jsonl.000.gz`, `.001.gz`, …: unzip them in this order and join them. Not in `sessions/` → another computer made it: save your own session with `--push` first, which brings it in. Each line is one JSON object; skip a line that does not parse. Take only the types `user` and `assistant` (`message.content`: a text, or a list with `text`, `tool_use` and `tool_result` parts) and `attachment` (`attachment.prompt`: what the user typed while the agent worked). `timestamp` is UTC; the records have local time. While the session is still on this computer, the same file in one piece is in `~/.claude/projects/`.

**Turn it on** only when the user asks for it or agrees. Always say this first: everyone who can read the repo that gets the branch can then read the whole conversation, and a password in it stays readable: the script hides only a few key formats and values like `PASSWORD=...`. So the repo must be private. A long session adds tens of megabytes to it, and a normal clone downloads them too. Then:

1. Make the repository in `sessions/`. The address is the one of the repo that holds `.ratchet/`, or another private repo. No remote → leave the second line out; the copies stay on this computer.
   ```bash
   git init -b ratchet-sessions "<path of .ratchet>/sessions"
   git -C "<path of .ratchet>/sessions" remote add origin <address>
   ```
   The remote already has the branch (a second computer) → instead `git clone -c core.longpaths=true --single-branch -b ratchet-sessions <address> "<path of .ratchet>/sessions"`.
2. Add `/sessions/` as the last line of `.ratchet/.gitignore`.
3. In each clone of that repo that you have, the code and the records, keep the sessions out of a fetch: `git config --add remote.origin.fetch '^refs/heads/ratchet-sessions'`.
4. Write `Session copy: on (<date>, <who>)` in CONFIG.md, commit both files with your records, and push them.
5. Save your session with `--push`. It must say `saved` and `pushed`, or that there is no remote.

## When to write (checklist)

("worklog" below = the task's `.ratchet/worklog/<task-id>.md`.)

| Moment | Write |
|---|---|
| Task sized | roster row + `state/<task-id>.md`, at every tier; worklog `sizing` (Tier 1: the DoD; Tier 0: no entry yet) |
| Milestone sized or split | worklog `sizing (M<N>)` or `escalation (M<N>)`; task state file: phase, pointers, next action |
| Brief approved / plan written | task state file + roster row: phase change; the brief's or plan's path in the state file |
| Build started | task state file + roster row: phase, branch; in the state file also Left and next action |
| Working commit during a build | worklog `evidence` (full log only); task state file: Done, Left, next action; with `Session copy: on`, then the save |
| Task claimed or resumed, with `Session copy: on` | your line under `sessions:` in the state file, then the first save (The session copy) |
| You stop (closed, blocked, waiting for a merge), with `Session copy: on` | the end and the result on your `sessions:` line, then the save with `--push` |
| Non-obvious choice made | worklog `decision` (one line: what + why) |
| Reality contradicted an assumption | worklog `surprise` (then `replanning-on-surprise`) |
| Waiting on the user | task state file `blocked` + worklog `blocked` |
| Finding triaged | its `→ disposition:` line in the review record that holds it, `review/<task-id>-<lens>-r<N>.md` (mechanics: `reviewing-the-diff`) |
| Gate passed, change landed | worklog `done`; row leaves roster; task state file: phase `done`, and it stays. A milestone: `landing-the-change` Step 3 |

Tier 0 writes only the first and last rows above; with `Session copy: on`, the first with its `sessions:` line, the last with the end of that line, and then one save with `--push`; its one worklog entry is the `done` line, with its evidence. When it lands as a direct commit, the close rides in that same commit, so no file names the SHA. A Tier 0 milestone also gets its sizing entry and state file updates, and `landing-the-change` Step 3 replaces the close: the Tier 3 task stays open while milestones are left. A Tier 0 change that lands through a PR also gets the record of its text reading, if one runs (`landing-the-change` Step 2).

## Rationalization check

| Thought | Reality |
|---|---|
| "I'll remember it" | You are the one entity here guaranteed not to. |
| "I'll write it all up at the end" | Sessions die mid-task. That's the one scenario state exists for. |
| "This is a lot of writing" | Per event it's 1–4 lines, ~30 seconds. The alternative is a future session re-deriving it at full cost — or getting it wrong. |
