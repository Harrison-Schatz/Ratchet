import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import findings


def read(text):
    return [(f.line, f.severity, f.title) for f in findings.read(text)]


class TheSeverityIsOnTheLine(unittest.TestCase):
    def test_each_form_that_the_review_records_use(self):
        for line in ("- Important — app/bird.py:3 — the bird has no name",
                     "- **Important** — app/bird.py:3 — the bird has no name",
                     "- IMPORTANT: app/bird.py:3 — the bird has no name",
                     "- Important, app/bird.py:3 — the bird has no name",
                     "- FE-1 — Important — app/bird.py:3 — the bird has no name",
                     "- [FE-1] Important — app/bird.py:3 — the bird has no name",
                     "- I1 Important — app/bird.py:3 — the bird has no name",
                     "1. Important — app/bird.py:3 — the bird has no name",
                     "### 1. Important: app/bird.py:3 — the bird has no name",
                     "### I-1 Important: app/bird.py:3 — the bird has no name",
                     "### R2-1 — Important — app/bird.py:3 — the bird has no name",
                     "**GL-1 (Important): app/bird.py:3 — the bird has no name**",
                     "- **Important (I1)**: app/bird.py:3 — the bird has no name",
                     "**Important 1 — app/bird.py:3 — the bird has no name**",
                     "### Finding 1 — Important — app/bird.py:3 — the bird has no name",
                     "1. - Important — app/bird.py:3 — the bird has no name",
                     "- Important app/bird.py:3 — the bird has no name",
                     "| 1 | Important | app/bird.py:3 — the bird has no name",
                     "| F1 | risk (Important) | app/bird.py:3 — the bird has no name"):
            with self.subTest(line):
                self.assertEqual(read(line), [(1, "Important", "app/bird.py:3 — the bird has no name")])

    def test_a_note_in_brackets_after_the_severity_stays_in_the_title(self):
        self.assertEqual(read("- Important 1 (the bird has no name): FIXED"),
                         [(1, "Important", "(the bird has no name): FIXED")])


class TheSeverityIsInTheHeadingAbove(unittest.TestCase):
    def test_each_form_that_the_review_records_use(self):
        for item in ("- app/bird.py:3 — the bird has no name",
                     "- `app/bird.py:3` — the bird has no name",
                     "**I1. The bird has no name.** It must have one.",
                     "- **I1. The bird has no name.**",
                     "- I1 — app/bird.py:3 — the bird has no name",
                     "I1. The bird has no name.",
                     "rI1. The bird has no name.",
                     "1. **The bird has no name.**",
                     "### K1. The bird has no name"):
            with self.subTest(item):
                self.assertEqual([(n, s) for n, s, _ in read(f"## Critical\n\n{item}\n  why: silent\n{item}\n")],
                                 [(3, "Critical"), (5, "Critical")])

    def test_the_next_heading_ends_the_severity(self):
        self.assertEqual(read("## Important\n- app/bird.py:3 — no name\n## What I read\n- app/fish.py — all of it\n"),
                         [(2, "Important", "app/bird.py:3 — no name")])

    def test_the_next_severity_heading_takes_over(self):
        self.assertEqual([s for _, s, _ in read("## Critical\n- a.py:1 — x\n### Minor findings (1)\n- b.py:2 — y\n")],
                         ["Critical", "Minor"])


class ADetailLineIsNotAFinding(unittest.TestCase):
    def test_a_finding_has_the_form_of_the_first_one_in_its_section(self):
        for item in ("**I1. The bird has no name.**", "### I1. The bird has no name", "I1. The bird has no name.",
                     "- the bird has no name"):
            with self.subTest(item):
                self.assertEqual([n for n, _, _ in read(
                    f"## Important\n{item}\n- `app/bird.py:3` has no name\n1. I called it\n- it did not come\n")], [2])

    def test_the_lines_below_a_finding_are_its_detail(self):
        text = ("## Important\n"
                "- app/bird.py:3 — the bird has no name\n"
                "  → disposition: FIXED @ abc1234\n"
                "  why: nobody can call it\n"
                "- why: nobody can call it\n"
                "- Evidence: I called it\n"
                "- **Fix:** give it a name\n"
                "- the keeper agrees\n"
                "  The cage has the number\n"
                "4.2.1; the door has none\n"
                "  Important birds have one\n"
                "- app/fish.py:9 — the fish has two names\n")
        self.assertEqual([n for n, _, _ in read(text)], [2, 12])

    def test_the_form_of_one_section_does_not_reach_the_next(self):
        self.assertEqual([n for n, _, _ in read("## Critical\n**The bird is gone.**\n## Important\n"
                                                "- Important — a.py:1 — no name\n**I called it.**\n")], [2, 4])

    def test_the_detail_is_the_why_and_the_disposition_is_not(self):
        (finding,) = findings.read("- Important — a.py:1 — no name\n  → disposition: FIXED @ abc1234\n  why: nobody can call it\n")
        self.assertEqual(finding.why, "why: nobody can call it")

    def test_a_title_can_start_with_no(self):
        for title in ("no bird has a name", "None of the birds has a name", ".gitignore names no bird"):
            with self.subTest(title):
                self.assertEqual(read(f"- Important — {title}\n"), [(1, "Important", title)])

    def test_a_section_with_no_finding_gives_none(self):
        for text in ("## Critical\n- None.\n", "## Important\n\nNone.\n", "- Critical: none\n", ""):
            with self.subTest(text):
                self.assertEqual(read(text), [])


class TheCommand(unittest.TestCase):
    def run_main(self, files, start=None):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                path = Path(folder, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            where = [] if start else [folder]
            return subprocess.run([sys.executable, findings.__file__, *where], cwd=Path(folder, start or "."),
                                  capture_output=True)

    def test_it_prints_critical_and_important_with_the_file_and_the_line(self):
        run = self.run_main({
            "aviary/.ratchet/review/2026-01-02-bird-risk.md":
                "- Minor — a.py:1 — small\n- Important — b.py:2 — no name → silent\n  why: silent\n- Critical — c.py:3 — no bird\n",
            "pond/.ratchet/review/2026-01-03-fish-risk.md": "- Minor — d.py:4 — small\n",
            "shed/README.md": "- Important — not a review record\n"})
        self.assertEqual(run.stdout.decode("utf-8").splitlines(), [
            "aviary/.ratchet/review/2026-01-02-bird-risk.md",
            "  2 I b.py:2 — no name → silent ~ why: silent",
            "  4 C c.py:3 — no bird ~ ",
            "2 findings, 2 review files, 2 repos"])

    def test_with_no_folder_it_reads_the_repos_next_to_the_one_you_are_in(self):
        for start in ("aviary", "aviary/app/nests", "."):
            with self.subTest(start):
                run = self.run_main({
                    "aviary/.ratchet/review/2026-01-02-bird-risk.md": "- Important — b.py:2 — no name\n",
                    "aviary/app/nests/nest.py": "",
                    "pond/.ratchet/review/2026-01-03-fish-risk.md": "- Important — d.py:4 — no fish\n"}, start)
                self.assertEqual(run.stdout.decode("utf-8").splitlines()[-1:], ["2 findings, 2 review files, 2 repos"])

    def test_a_folder_with_no_review_file_is_an_error(self):
        run = self.run_main({"shed/README.md": "no review record\n"})
        self.assertEqual((run.returncode, run.stdout), (1, b""))
        self.assertIn(b"no review files in", run.stderr)


if __name__ == "__main__":
    unittest.main()
