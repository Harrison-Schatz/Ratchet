# Changelog

Newest first. Grouped by Added / Changed / Removed / Fixed; each release dated ISO 8601.

## 0.13.0 — 2026-12-30

### Changed
- With `Session copy: on`, the saved sessions now go to a git branch of their own, `ratchet-sessions`; before, they went in with the task records. (#23)
- The agent now saves its session with each commit, and pushes the branch when the task is finished or waits for you; before, it saved only at the start and the end of a task. (#23)
- With `Session copy: on`, each task's state file must now say which sessions worked on it, when, and what they did, and the agent cannot close the task without that; before, it held only the session's id. (#23)
- If you already turned the setting on, no session is saved until you set up the new branch; the skill `keeping-state` has the steps under "Turn it on". (#23)
- Until then, the agent writes each command and its result in the task's log again, as it does with the setting off. (#23)

### Fixed
- A session of any length can now be pushed, because each file is cut in parts of about 5 MB; before, a very long one could pass the 100 MB limit of GitHub and Bitbucket, and then every later push failed. (#23)
- On Windows, results of helper agents with a path of 260 characters or more are now saved too; before, they were left out without a word. (#23)

## 0.12.0 — 2026-12-29

### Added
- In Claude Code, a small script can now copy each session's own file, and those of its helper agents, to `.ratchet/sessions/` when a task starts and when it ends. (#22)
- It is off until you put `Session copy: on` in `.ratchet/CONFIG.md`, because everyone who can read the repository can then read the whole conversation; the skill `keeping-state` says what to check first. (#22)
- A password in the conversation stays readable in the copy, because the script hides only a few key formats and values like `PASSWORD=...`. (#22)
- The copies are compressed, but a long session still adds tens of megabytes to the repository. (#22)
- With the setting on, the agent now leaves its commands and their results out of the task log, because the saved session holds them; only the result of the final check, and tests that failed before it began, still go in. (#22)
- With the setting on, an agent that resumes a task now first saves the session that stopped, and reads how it ended. (#22)

## 0.11.0 — 2026-12-28

### Added
- You can now ask for a thorough plan, with every step written out, and the agent waits for your approval before it builds. If the approach or the goal changes later, it asks you again; a small change to how one piece is built is only noted in the plan. To get one for every feature, put `Plan: thorough` in `.ratchet/CONFIG.md`. (#21)

### Changed
- The plan for a feature is now about a page: the approach, the risks, and how each acceptance check will be proven. Before, the agent wrote out every step in advance. (#21)
- During a build, the agent now saves a list of what is done and what is left, together with what comes next, in the same step as each working commit. Before, it saved a step number such as "3 of 7" and what comes next, and only after the commit. Tasks that you started with an older version can still be resumed. (#21)
- When you change direction in the middle of a build, the agent now updates the brief and the plan with what you said before it goes on. (#21)
- `using-ratchet`, the skill that every session loads first, is about half as long. (#21)

### Removed
- The skill `executing-with-checkpoints` is gone, so an agent no longer has to follow a fixed loop for each step of a build. The rules that still matter are now in `planning-the-work`. (#21)

## 0.10.0 — 2026-12-28

### Changed
- Every task now gets a state file and a row in the list of active tasks before the first edit, however small the task is, and the state file names the source files that the task will change, so that agents who work at the same time stay out of each other's way. Before, only the two larger task sizes had them. (#20)
- The first task in a repository now creates the `.ratchet/` folder, even if it only fixes a typo, and the proof that the change works goes in the task's log there. Before, a change of the smallest size did not create the folder, and that proof went in the commit message. (#20)

### Fixed
- After a build, the agent is now told to run the review first and the final check second. Before, one skill gave the opposite order, although the final check needs a finished review. (#20)
- An agent that has to wait for your answer now writes its question in the task's own state file, where the next session looks for it. Before, two skills sent the question to `STATE.md`, which only lists the active tasks. (#20)
- A small task that is picked up again in a new session now continues from its state file. Before, a small task left no state file to continue from. (#20)

## 0.9.0 — 2026-12-23

### Added
- Ratchet now has a new command, `/ratchet:correct`: it reads the review records of every repository in one folder, finds the code mistakes that two or more tasks made, and recommends a fix for each. (#19)
- Only a person can start `/ratchet:correct`, not an agent. (#19)
- Your decision on each mistake is now kept in one file for all repositories in the folder: `MISTAKES.md`, in the `.ratchet/` folder of the repository where you first ran the command. The next run reads it and reports each mistake that came back after its fix. (#19)

## 0.8.0 — 2026-12-22

### Added
- After an agent creates a pull request, a second agent that does not know the product now reads its title, its description and its changelog entry, and reports each line that it misunderstands or has to guess at (`zero-context-review`). (#18)
- The first agent now fixes those lines before the merge, and a new agent reads the text once more if one of them was in the title, the changelog entry, the opening section or a note to users. (#18)
- A project can turn this reading off with the line `PR text reading: off` in `.ratchet/CONFIG.md`; it is on by default, for changes of every size. (#18)

### Changed
- The rules for writing a changelog now ask for present tense with "now"; before, they asked for past tense, which did not show whether a line told the old behavior or the new one. (#18)
- A changelog line about changed or fixed behavior now also has to say what the product did before, if the change makes no sense without it. (#18)

## 0.7.1 — 2026-12-16

### Changed
- A finished task's state file now stays in `.ratchet/state/`, marked `phase: done`, instead of being archived or deleted; no file under `.ratchet/` is ever deleted. (#17)
- The brief template's `parent:` line now says to delete it in a brief that is not a milestone's. (#17)

## 0.7.0 — 2026-12-16

### Added
- Every milestone of a Tier 3 task is now sized in writing before work starts on it, and runs at the tier it gets; a task already in flight starts with its next milestone. (#16)
- A milestone too big for Tier 2 is now split into siblings in the parent brief's list, so a Tier 3 task never nests inside another. (#16)
- A user can now give a standing approval for briefs, which skips the wait but not the writing. (#16)
- A resumed session now closes out a milestone whose pull request merged while it was away before starting the next one. (#16)

### Changed
- A Tier 2 milestone now gets a full brief and plan in files of its own (`<task-id>-m<N>-brief.md`, `<task-id>-m<N>-plan.md`) in place of the "brief-lite", with the parent checks it serves quoted word for word. (#16)
- A Tier 3 task now closes only when every acceptance check in its parent brief is demonstrated, not just every milestone's gate. (#16)
- The fresh-eyes reviewer of a milestone now also gets the parent checks it cites, and reports any the milestone's brief narrowed. (#16)

## 0.6.0 — 2026-12-14

### Changed
- A session with no subagent available now stops at review with the task marked blocked (every lens run is a dispatched subagent). (#15)
- Each reviewer run now writes its own record, `.ratchet/review/<task-id>-<lens>-r<N>.md`. (#15)
- A skipped lens's skip line moved from its review record to the task's worklog. (#15)

## 0.5.0 — 2026-11-10

### Added
- Review lenses became project standards: a project records the optional standards it follows in a new `.ratchet/CONFIG.md`, which an agent changes only on the user's approval (template in `using-ratchet`). (#14)

### Changed
- `no-comments-review` and `vsa-review` stopped running by default; a project upgrading from 0.4.0 gets them back by opting in when its next Tier 2 review asks (`ponytail-review` stays on; `fresh-eyes-review` is required). (#14)
- A lens whose every finding in a round was declined for one project-wide reason now prompts the review to offer turning its standard off. (#14)

## 0.4.0 — 2026-11-06

### Added
- `vsa-review` joined the review as a fourth lens, checking that new code lands in its vertical slice, imports nothing across slice boundaries, and flags two slices that keep changing together (failure mode 13, structural drift). (#13)

### Changed
- `reviewing-the-diff` dispatches four lenses, skips the new one by rule when every touched file is on its floor, and triages its verdicts: a misplaced unit or cross-slice import must be fixed before landing; a boundary finding becomes a follow-up issue. (#13)

## 0.3.0 — 2026-10-19

### Added
- `no-comments-review` joined the review as a third lens, reading every comment and suppression in a Tier 2+ diff as a claim the code must back (failure mode 12, constraints held by prose). (#12)

### Changed
- `reviewing-the-diff` skips the new lens by rule when a diff adds no comments or suppressions. (#12)
- The review record template carries only the round header and the disposition line; each lens's finding shape lives in its own skill, so adding or removing a lens no longer touches the template. (#12)
- METHODOLOGY's review divergence reads as one orchestrated review with one record per reviewer, whatever the lens count. (#12)

## 0.2.0 — 2026-09-30

### Added
- `using-ratchet` ships blank templates for seven `.ratchet/` files under `skills/using-ratchet/templates/` (LESSONS, roster, per-task state, worklog, review, plan, brief); a project copies one instead of transcribing the format out of six skills. (#11)

## 0.1.0 — 2026-09-22

First versioned release; the plugin manifest needs a version and the changelog now dates one.

### Added
- The repo installs as a Claude Code plugin: `.claude-plugin/plugin.json` + `marketplace.json`, so `claude plugin marketplace add Harrison-Schatz/Ratchet` and `claude plugin install ratchet@ratchet` replace hand-copying `skills/`, and installed skills list under the `ratchet` source instead of the user's own. `.gitattributes` forces LF so a plugin clone on an `autocrlf=true` machine cannot break `SKILL.md` frontmatter parsing. README "Getting started" documents both paths. (#10)
- `.ratchet/issues/` joins the state layout as the default home for problems found while developing the application, with `issues/README.md` pointing at a project's own tracker or corpus when one exists (`keeping-state`, `writing-the-issue`, README). (#8)

### Changed
- `resuming-work`, `executing-with-checkpoints`, `replanning-on-surprise`, `planning-the-work`, and `landing-the-change` now name the per-task state file for "Next action", phase, and blocked-on checks (the roster has no such fields since the per-task split). (#7)
- `ponytail-review` folded its "When NOT to be lazy" section into the floor list, dropping language-specific test advice and hardware-specific examples that contradicted `testing-by-default`. (#7)
- `debugging-to-root-cause` Step 2 states the evidence constraint (fix at the origin) instead of a technique catalog. (#7)
- `writing-the-changelog`, `resuming-work`, and `retrospecting` express length as outcome rather than word or sentence counts. (#7)
- `writing-the-issue` chooses between two homes — the project's existing tracker or corpus, else `.ratchet/issues/` — and no longer treats a worklog line as a record. (#8)
- `characterizing-legacy-code` Step 3 asks for captured output instead of the assert-a-wrong-value ritual, matching the child methodology's `characterizing-the-behavior`. (#8)
- `keeping-state` gains a backward-compatibility note: an older `.ratchet/` without `issues/`, or a project with an existing corpus, gets a pointer README on the first record; nothing moves. (#8)
- `delegating-to-agents` briefs the coexistence clauses (scratch dir, which checkout, one suite runner per shared environment, no unreproduced reds) and sweeps for stray files before the checkpoint. (#9)
- `reviewing-the-diff` briefs both lenses on a seam that has no caller by design, and reads both records in full before applying either. (#9)
- `verifying-done` keeps a layout or styling claim at "expected, pending visual" until a person or a browser observed the build, and adds two Hard rules: prose is a claim too, and a proof gate must be able to fail. (#9)
- `landing-the-change` treats landing on a moving base as a loop ending on a green run for the latest commit, and re-reads the project's landing contracts as of the current base before writing the entry. (#9)
- `fresh-eyes-review` Checklist 2 (Quality) gains a Deletions check: the inputs that fed removed code — a parameter, a config key, a payload field — are named as orphans or as deliberate. (#9)
- `testing-by-default` adds the declared-populated-proof row: a schema or invariant change is run against a realistic snapshot, and the record says what it could have failed on. (#9)
- README's skill-shape paragraph now says a step edit re-reads the `description` and Rationalization table for a surviving contradiction. (#9)

### Removed
- Migration-relative and authoring-note phrasing in `keeping-state`, `landing-the-change`, and `syncing-the-docs`. (#7)
