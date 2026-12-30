# Ratchet

**Evidence-gated progress that survives interruption.**

Ratchet is a software development methodology for coding agents, packaged as 26 composable skills. A ratchet moves freely forward and never slips back: each click is a verified step, and the pawl that holds it is *evidence on disk* — not the agent's memory, not the conversation, not a confident claim.

It is built on two observations:

1. **Agent-driven projects fail in predictable ways** — building the wrong thing, silent scope creep, completion theater, lost context between sessions, confident wrong fixes, plans that quietly drift from reality.
2. **The conversation is the worst possible place to keep the truth.** Sessions die, context compacts, and the next agent starts cold. Anything that matters must live on disk.

Every skill in this catalog exists to defeat a *named* failure mode. A skill that prevented nothing was deleted.

---

## How it works in 30 seconds

Every task — typo to subsystem — walks the same five beats. Only the middle inflates.

```
ORIENT → SIZE → BUILD (tier-scaled) → VERIFY → RECORD
```

A **typo fix** costs ~30 seconds of sizing, one fresh verification command, and a commit. No questions, no design doc, no ceremony.

A **new feature touching auth** is forced to Tier 2: a confirmed brief with observable acceptance checks, a short plan, a build that saves its state with every working commit, an independent review (with a second reviewer pass on the auth files), an evidence-gated "done," and a retrospective that writes lessons the next session will load.

The difference between those two paths is decided by **rules, not vibes** — and a "small" task that reveals itself to be large escalates mid-flight for the cost of one log entry.

## Why another methodology?

Most agent process frameworks have one pipeline and one speed. In practice that means heavyweight ceremony gets applied to one-line fixes until the agent (or the human) starts skipping steps — unpredictably, and usually the wrong ones. Ratchet's bet is different:

| Problem with one-speed process | Ratchet's answer |
| --- | --- |
| A config change pays the same tax as a subsystem | **Four tiers** with objective sizing criteria; ceremony must pay rent |
| Crash mid-task loses everything the agent knew | **`.ratchet/STATE.md`** — a fresh session resumes by *reading*, not reconstructing |
| Plans rot the moment reality disagrees | **Plans are hypotheses** with a change log and a defined replan protocol |
| "Done!" without proof | **Structural gate**: no completion claim without a freshly-run command and its output on record |
| Legacy code with no tests gets apologies, not workflows | **Brownfield is first-class**: characterization tests and a six-move seam catalog |
| The same project-specific mistake, every session | **`LESSONS.md`**: retrospectives write `when / rule / because` entries every future session loads |

## The failure modes

Each maps to a concrete, checkable mechanism — never a value statement. The full table with mechanisms is in [METHODOLOGY.md](METHODOLOGY.md).

1. Building the wrong thing
2. Silent scope creep
3. Completion theater
4. Untested happy path
5. Context loss between sessions
6. Confident wrong fixes
7. Plans that drift from reality
8. Breaking legacy code
9. Mis-sized process
10. Repeating project-specific mistakes
11. Documentation drift
12. Constraints held by prose
13. Structural drift
14. Insider text

## The tiers

| | Tier 0 — Patch | Tier 1 — Task | Tier 2 — Feature | Tier 3 — Project |
| --- | --- | --- | --- | --- |
| **Looks like** | typo, rename, config tweak | one subsystem, ≤~5 files, unambiguous | new components, ambiguity, new deps, or any risk surface* | multi-session, needs decomposition |
| **Process** | just do it | Definition of Done → test-first → gate | brief → short plan → build → review → gate → land (docs + retro in parallel) | parent brief with a milestone list → each milestone sized, then run at its own tier |
| **Human gates** | none | none | brief approval; plan approval if you ask for thorough plans; merge | parent brief and milestone list; each Tier 2 milestone's brief; merges |

\* **Risk surfaces** (any one forces minimum Tier 2): auth/authz, payments, data migration or deletion, secrets, concurrency primitives, public API contracts.

## The state directory

Everything a fresh session needs lives in `.ratchet/` at the repo root:

```
.ratchet/
├── STATE.md      # roster of active tasks (one row each) — id, owner, tier, phase, branch, pointers to its state file and worklog
├── state/        # <task-id>.md — per-task snapshot (cold-resume detail), kept and marked done when the task closes
├── worklog/      # <task-id>.md — per-task append-only journal: sizings, decisions, surprises, evidence
├── sessions/     # only if you turn it on: a copy of each Claude Code session file, with its helper agents, on a git branch of its own
├── review/       # <task-id>-<lens>-r<N>.md — one file per reviewer run: findings verbatim, with every disposition
├── LESSONS.md    # project rules earned from retrospectives, loaded at every session start
├── MISTAKES.md   # code mistakes that two or more tasks made, with your decision on each fix — one file for all the repos in a folder
├── CONFIG.md     # project settings the user approved — which review standards the project follows, `Plan: thorough` if you want to approve a detailed plan for every feature, `PR text reading: off` if you want none, and `Session copy: on` if you want the sessions saved
├── briefs/       # confirmed intent: goals, observable acceptance checks, out-of-scope lists — one file per task, and one per Tier 2 milestone
├── plans/        # approach, risks, proof and a change log — one file per Tier 2 task or milestone
└── issues/       # problems found developing the application and not fixed now; README.md points at the project's own tracker when one exists
```

If the session dies mid-task, the cost is at most the piece that was not committed yet: the next agent reads STATE.md, verifies it against `git status` and the test suite (state is a *claim* until checked), reconciles, and continues.

**Save the session, type only the why (off by default, Claude Code only).** Claude Code already records each command and its output. With `Session copy: on` in `.ratchet/CONFIG.md`, a script copies that record to `.ratchet/sessions/` with each commit, and the agent types only decisions, surprises, causes and blockers in the worklog. The copies have a git branch of their own, `ratchet-sessions`, so they do not mix with your code or the other records, and each task's state file says which session did what, and when. Everyone who can read the repo can read the whole conversation, with any password in it: the script hides only a few key formats and values like `PASSWORD=...`. So the branch belongs in a private repo. A long session adds tens of megabytes to it, and a normal `git clone` downloads all branches; `git clone --single-branch` leaves them out. The rules: [`keeping-state`](skills/keeping-state/SKILL.md).

## The skill catalog

Load **`using-ratchet`** first — it routes every request and makes the rest predictable.

**The spine**
| Skill | Defeats |
| --- | --- |
| [`sizing-the-task`](skills/sizing-the-task/SKILL.md) | mis-sized process; the escalation escape hatch |
| [`writing-the-brief`](skills/writing-the-brief/SKILL.md) | building the wrong thing |
| [`planning-the-work`](skills/planning-the-work/SKILL.md) — the plan and the build | plans that drift; a crash that takes the build with it |
| [`reviewing-the-diff`](skills/reviewing-the-diff/SKILL.md) | scope creep; late intent misses |
| [`verifying-done`](skills/verifying-done/SKILL.md) | completion theater; scope creep at the exit |
| [`landing-the-change`](skills/landing-the-change/SKILL.md) | work declared done but never integrated |
| [`retrospecting`](skills/retrospecting/SKILL.md) | repeating project-specific mistakes |

**Cross-cutting**
| Skill | Defeats |
| --- | --- |
| [`keeping-state`](skills/keeping-state/SKILL.md) / [`resuming-work`](skills/resuming-work/SKILL.md) | context loss between sessions |
| [`replanning-on-surprise`](skills/replanning-on-surprise/SKILL.md) | plans that drift from reality |
| [`testing-by-default`](skills/testing-by-default/SKILL.md) | untested happy paths |
| [`characterizing-legacy-code`](skills/characterizing-legacy-code/SKILL.md) / [`finding-seams`](skills/finding-seams/SKILL.md) | breaking legacy code |
| [`debugging-to-root-cause`](skills/debugging-to-root-cause/SKILL.md) | confident wrong fixes |
| [`delegating-to-agents`](skills/delegating-to-agents/SKILL.md) | subagent completion theater |
| [`fresh-eyes-review`](skills/fresh-eyes-review/SKILL.md) | the author reviewing their own reasoning; intent misses; the “is it right” lens |
| [`ponytail-review`](skills/ponytail-review/SKILL.md) | over-engineering — scope creep at the code level; the delete-list lens |
| [`no-comments-review`](skills/no-comments-review/SKILL.md) | constraints held by prose — comments as unenforced rules, suppressions nobody can expire; the “what does it claim” lens |
| [`vsa-review`](skills/vsa-review/SKILL.md) | structural drift — code outside its slice, imports across slice boundaries, slices that change as one; the “where does it live” lens |
| [`zero-context-review`](skills/zero-context-review/SKILL.md) | insider text — a pull request or changelog that only its author can understand; the “can an outsider tell what this says” lens |
| [`prototyping-to-decide`](skills/prototyping-to-decide/SKILL.md) | guesses baked into briefs and plans |
| [`syncing-the-docs`](skills/syncing-the-docs/SKILL.md) | documentation drift |
| [`writing-the-changelog`](skills/writing-the-changelog/SKILL.md) | release notes that read like a commit dump |
| [`writing-the-issue`](skills/writing-the-issue/SKILL.md) | deferrals and declined findings that get re-discovered and re-argued |
| [`correct`](skills/correct/SKILL.md) — **only you can start it**, with `/ratchet:correct` | the same code mistake in two or more tasks, in one repo or in many, that a lesson did not stop |

Most SKILL.md files are 50–90 lines (`keeping-state` and `writing-the-changelog` run longer — one carries the state layout, the other the changelog entry format and its guards): pushy trigger description, numbered steps, explicit outputs and stop conditions, and a short rationalization table where the discipline needs armor. Depth lives in `references/` files loaded only when needed. Those restate each other — when you change a step, re-read the `description` and the table, where there is one, for a surviving contradiction; an agent that meets a new step and an old line resolves toward the old line. Blank `.ratchet/` file templates in `using-ratchet/templates/` mirror each owning skill's format block — change one, re-check the other.

## Getting started

The skills use the standard `SKILL.md` format (YAML frontmatter + body) and work with any agent harness that supports it (Claude Code and compatibles).

**Claude Code (plugin, recommended).** The repo is its own plugin marketplace:

```bash
claude plugin marketplace add Harrison-Schatz/Ratchet
claude plugin install ratchet@ratchet
```

Skills then list under the `ratchet` source (e.g. `ratchet:sizing-the-task`), and `claude plugin update ratchet@ratchet` pulls the latest release. Do not also copy `skills/` into `.claude/skills/`: the harness loads both and every skill costs its context twice. The companion [Ratchet-Testing](https://github.com/Harrison-Schatz/Ratchet-Testing) installs the same way.

**Any other harness.** Copy the `skills/` directories into its skills location. The repo checks out LF (`.gitattributes`); keep it that way — a CRLF `SKILL.md` whose description contains `": "` fails frontmatter parsing in some harnesses and the skill loses its trigger text.

Then, either way:

1. Ensure `using-ratchet` loads at session start — via your harness's session hook, or by listing it first in your project instructions (`CLAUDE.md`/`AGENTS.md`).
2. Work normally. The first task creates `.ratchet/` (blank templates for each file: `skills/using-ratchet/templates/`); commit it — state that isn't pushed dies with the laptop. The first Tier 2 review asks which optional review standards the project follows (the standards and their defaults: `reviewing-the-diff`) and records your answer in `.ratchet/CONFIG.md`.

There is deliberately **no dependency on hooks or tooling**: even if nothing is injected, `.ratchet/STATE.md` sitting in the repo root is discoverable by any agent that lists the directory. The methodology degrades gracefully instead of failing silently. Two things run a script and need Python 3.8 or newer: the skill `correct`, and the session copy if you turn it on. When that script cannot save, the agent types the full log.

## What Ratchet refuses to do

- **Interview you about a typo.** Tier 0 exists so the spine costs seconds when the task warrants seconds.
- **Write code twice.** Plans say the approach, the risks and the proof — never pre-written implementations.
- **Block on theatrical approval.** Human gates sit where decisions are irreversible or intent is unknowable — not at every phase boundary.
- **Moralize.** Gates are structural ("the claim requires the evidence line"), not rhetorical. Rules that matter are few, so they stay loud.
- **Depend on memory** — the agent's or the model's. Disk beats conversation.

## Provenance

Ratchet was designed by deeply studying [obra/superpowers](https://github.com/obra/superpowers), keeping what survived an adversarial critique (the verification gate, root-cause debugging, zero-context plan readability, fresh-context delegation, descriptions-as-triggers, progressive disclosure) and rebuilding the rest from first principles. The receipts are in this repo:

- [`METHODOLOGY.md`](METHODOLOGY.md) — the manifesto: failure modes, mechanisms, tiers, principles, and every divergence with its stated reason
- [`stress-tests.md`](stress-tests.md) — five scenarios traced skill-by-skill (typo fix, OAuth in an untested Express app, ambiguous greenfield CLI, mid-plan disaster, dead-session resume), including the ambiguities the traces exposed and the fixes applied

Every divergence from the original has a written reason. Every skill answers "which failure mode does this prevent?" If you can't predict which skill fires for a given request from METHODOLOGY.md and `using-ratchet` alone, that's a bug — file it.

## Repository layout

```
METHODOLOGY.md      # the one-page manifesto — start here
skills/             # the 26 skills (SKILL.md + optional references/; using-ratchet/templates/ holds blank .ratchet/ file templates;
                    # correct/ and keeping-state/ each hold a script and its tests: python -m unittest discover -s skills/correct, and the same with skills/keeping-state)
stress-tests.md     # the five dry-run traces
.claude-plugin/     # plugin + marketplace manifests (Claude Code install)
```

## License

MIT
