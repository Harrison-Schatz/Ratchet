---
name: correct
description: Finds the code mistakes that two or more tasks made, in the review records of all repos, and recommends one fix for each. Reports and stops; it builds no fix. Only a person starts it, with /ratchet:correct.
disable-model-invocation: true
---

# Correct

You answer one question: **which code mistakes did two or more tasks make, and what one change stops each of them?**
You report, then you stop. Each fix is its own task (`sizing-the-task`), in the repo that owns it, after approval is given.

**Prevents:** failure mode #10 (repeating project-specific mistakes) where the lesson did not stop the mistake. A retro sees one task in one repo, so it cannot see a repeat.

## The tiers

These are the tiers of a mistake, not the task tiers 0 to 3.

| Tier | When | Action |
|---|---|---|
| **Lesson** | One task made it, or no check can catch it | Keep the lesson |
| **Repo check** | Two or more tasks in one repo | Fix it in that repo |
| **Shared fix** | Two or more tasks, and they are in two or more repos or the faulty code is also in another repo | Fix it once in the code that the repos share, or add the same check to each repo |

The fix is the first of these that works: remove the chance (one shared function, one setting, one place that does it); a lint rule or a type; a test; the lesson.

## The rules

1. **A repeat has one cause.** Write one sentence, with no "or", that gives the cause of each mistake in the group. If you cannot write it, they are different mistakes. Split the group until each part has its sentence.
2. **Count tasks, not findings.** A task is the date and the name at the start of the file name. All its milestones (`-m1`, `-m2`), reviewers and rounds are one task. One feature that was copied to many repos is one task, also when a copy has a later date or another name. A record that two repos both hold counts one time.
3. **Name each cause, then the fix.** One fix can cover more than one cause. Do not join the causes to make the table short.
4. **A check must fail on two of the past mistakes.** In the report, say how; the fix task runs the proof. When the check lands, its lesson goes.
5. **Code mistakes only:** a wrong line in code, tests, schema, build files or CI files. The use of a line decides, not the type of its file: a line that a build, an install or a deploy reads is code, also in a document. Other text does not count (documents, plans, agent instructions), and a fault that a review found in a design, before the code, does not count. An agent's mistake with its tools does not count. A verdict of a style reviewer (`ponytail`, `no-comments`, `vsa`) or of the reader of the PR text (`zero-context`) does not count.

## Step 1: List

Find the folder that holds the repos. This Bash command prints it, from a repo, a subfolder or a git worktree. If you are in that folder already, do not run it.

```bash
cd "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/.." && pwd
```

Run each other command of this skill in that folder. Start each one with `cd "<that folder>" &&`, because the shell can go back to its first folder after a call. `findings.py` is in the folder of this file.

```bash
cd "<that folder>" && python "<folder of this file>/findings.py" > "<scratch folder>/findings.txt"
```

It gives each Critical (`C`) and Important (`I`) finding of each repo in the folder: the review file, then one line for each finding with its line number, the start of its title and the start of its reason. The last line gives the counts. If it finds no review files, ask where the repos are.

Then read `*/.ratchet/MISTAKES.md`, if there is one: the known mistakes and what an approver decided. For an approved row with no date in "fixed on", look for its fix on the main branch of each repo that the row names. When all of them have it, the date of the last one is "fixed on". You write it in the file at the end.

## Step 2: Read all of it

Read the whole file yourself, in parts. Do not search it by keyword, and do not give parts of it to other agents: only one reader who saw all of it can see a repeat.

While you read, keep a list of candidates in a scratch file: the cause in one sentence, and each place. Ask of each finding "what did the author not know or not do?", not "which feature is this?". The same cause has other words in each repo.

After the last part, go through the file one more time with the list. Look for the second case of each cause that has only one. Two tasks in one repo are a repeat, the same as ten tasks in six repos.

## Step 3: Check each candidate

Begin with the causes that have the most tasks. Finish every candidate: it goes in the table, or in "Not counted" with the reason why it is not a repeat. "Not finished" is no reason: split a group that has several causes, and check each part. Do all five steps for each cause that goes in the table.
The commands use `origin/HEAD`, the main branch of a repo. In a repo that does not have it, use its main branch by name, or, if nobody uses that one, the branch with the newest code. Name it in the report.

1. Open the full record of each finding, at its line. Remove the ones with another cause, and the ones that were declined because they are not true.
   When two repos have the fault in code that does the same job, find the commit that added the faulty line in each repo. It is the first one that this command gives, also when the file moved:
   ```bash
   MSYS_NO_PATHCONV=1 git -C <repo> log --reverse -S'<text of the faulty line>' --format='%h %ad %s%n%b' --date=short origin/HEAD
   ```
   Count one task only when its text says that the code came from the other repo ("ported from", "a copy of"). The name of a repo alone does not show a copy.
2. Search the Minor findings and the lessons for the same cause, with the words of more than one repo. A Minor finding counts. A lesson does not count, because lessons are copied between repos; but when it names a mistake of its own task that no review record holds, that mistake counts.
   ```bash
   grep -rniE "<words>" */.ratchet/review */.ratchet/LESSONS.md --exclude={*ponytail*,*no-comments*,*vsa-review*,*zero-context-review*} --exclude-dir=*no-comments*
   ```
3. Compare the dates. Mistakes after the lesson show that the lesson does not stop them.
4. Search the code of today in **every** repo, also in the repos that have no finding. Read the code around each match before you say that the fault is there. `MSYS_NO_PATHCONV=1` stops Git Bash from changing a pattern that starts with `/`. Read no `.env*` file.
   ```bash
   MSYS_NO_PATHCONV=1 git -C <repo> grep -nE "<pattern>" origin/HEAD -- ':!*.env*'
   ```
5. Look for an issue about the fault: `.ratchet/issues/`, the place that its `README.md` names, and each `issues/` folder in the code. A fault with an open issue is known, not new. A closed issue does not count: the fault came back. If the issue is declined, give its date and reason, and recommend no fix without a new case.

In `.ratchet/`, read only `review/`, `issues/`, `LESSONS.md` and `MISTAKES.md`. The other folders hold plans and opinions, not reviewed faults.

## Step 4: Report, then stop

1. **Came back:** each mistake that happened again after its "fixed on" date. Leave this out when there is none.
2. **The repeats:** one table, one row for each cause: number, cause, tier, tasks and repos, fix, and the state on the main branch today: **open**, **known** (open, and an issue holds it), **held** (the code already prevents a new one), **fixed by hand** (not in the code, but nothing prevents a new one) or **not clear** (you searched, and the code does not show it: say why). Put the open ones first. For a held row, the fix is the one that holds it. Give the same fix number to the causes that one fix covers.
3. **The proof of each row:** each task with `<repo>/.ratchet/review/<file>:<line>`, and "Minor" where it is; the two past mistakes that prove the fix (a check must fail on both), in every row, also a held one; the lesson and what came after it; where the fault is in the code today, or "not found".
4. **Repeats that no check can catch,** with the reason.
5. **Not counted:** the groups that looked like a repeat, and why they are not. Say if such a fault is still in the code, or that you did not search.
6. **Recommended now:** three fixes at most, with the reason for the order. A fault that is still in the code and a mistake that came after its lesson go first. Recommend no fix in a repo that your instructions or your memory put on hold.
7. **Limits:** what you did not read; what you read and did not run; the date of `origin/HEAD` in each repo; and that the script can miss a finding in a rare form.

Ask the approver which fixes to start. Then stop. Change no file in any repo before the answer.

## After the approver decides

Write one row for each cause in the `MISTAKES.md` that you read, and commit it like the other `.ratchet/` files. There is one file for all the repos: the first time, create it in the `.ratchet/` of the repo you started from (its main checkout, not a worktree), and say where it is.

| cause | tier | tasks | decision | decided on | fix, and each repo that gets it | fixed on |
|---|---|---|---|---|---|---|

Take the dates from `date`. "Fixed on" stays empty until the fix is on the main branch of each of these repos. A declined fix gets a row too, so that the next run does not ask again without a new case.
