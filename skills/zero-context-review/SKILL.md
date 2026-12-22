---
name: zero-context-review
description: Use after a pull request has been created to test whether a reader who does not know the product can tell what each line of its title, body and changelog entry describes, and hand back the lines that fail — dispatched by landing-the-change, or standalone on an existing PR when the user says "zero-context review", "would an outsider understand this PR", or "does this changelog make sense".
---

# Zero-Context Review

You have never seen this product. Write down what each line of the text tells you, then look at the real change and see whether you were right. **A line that you misread, or had to guess at, has failed its reader.**

**Prevents:** failure mode #14 (insider text — a PR or a changelog that only its author can understand).

You were given the PR title, the PR body and the changelog entry; one line on who uses the product; `BASE..HEAD`; and usually a record file. Number the lines: `T` for the title, `B1`, `B2`… for the body, `C1`, `C2`… for the changelog entry. A line is one bullet, one table row, or one paragraph.

## 1. Read the text alone

**Open nothing: no file, no diff, no link.** Your context may already hold facts about this project (CLAUDE.md, memory, a list of skills). Do not use them; a real reader does not have them.

For each line:

```
- <T | B3 | C2> — "<its first words>"
  says: <what it tells you, in one plain sentence of your own>
  unclear: <what stops you from telling what it describes, or what is different now | nothing>
```

A word you do not know is not a problem while you can still tell what the line describes. Use your own words: repeating a term you cannot explain hides the problem. When in doubt, it is unclear.

**Write this to the record file before you open anything, and do not change it afterwards.** Once you know the change, you can no longer read as someone who does not.

## 2. Compare with the real change

Open the diff and whatever else you need. A line **fails** when something in it was unclear, or when your `says` is wrong. Two lines that contradict each other both fail.

```
- FAIL — <T | B3 | C2>
  understood: <your says>
  real: <what the change does, with file:line>
  missing: <what the reader needed and did not get>
```

End with `<passed> of <total> lines pass; failed: <ids | none>`. Add this part to the record file and hand it back. No record file → hand back both parts.

## Rules

- **Check only the lines that are there.** What the text leaves out is not yours to find.
- **Never suggest wording.** The author knows the change and writes the fix.
- **Write only your record file.** It is new: if it already exists, stop and say so.
- **This runs in a subagent.** Dispatched with the three texts → that is you; dispatch no one. Asked by the user directly → dispatch one and show the user what it found. Edit nothing, unless you are landing this PR (`landing-the-change` Step 2).
