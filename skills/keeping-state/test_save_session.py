import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import save_session

ID = "0a1b2c3d-1111-4222-8333-444455556666"
NAMES = {f"GIT_{who}_{what}": "bird@example.com" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, text=True).stdout.strip()


class SaveSession(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.project = self.home / "projects" / "C--work-birds"
        self.ratchet = self.home / "birds" / ".ratchet"
        self.copies = self.ratchet / "sessions"
        self.project.mkdir(parents=True)
        self.copies.mkdir(parents=True)
        git(self.copies, "init", "-q", "-b", "ratchet-sessions")
        self.env = {**os.environ, **NAMES, "CLAUDE_CONFIG_DIR": str(self.home), "CLAUDE_CODE_SESSION_ID": ID}

    def write(self, name, data):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def run_script(self, *args, running=ID):
        env = {**self.env, "CLAUDE_CODE_SESSION_ID": running}
        return subprocess.run([sys.executable, save_session.__file__, *map(str, args)], env=env, capture_output=True, text=True)

    def joined(self, name):
        return b"".join(gzip.decompress(part.read_bytes()) for part in sorted(self.copies.glob(f"{name}.*.gz")))

    def test_the_copy_is_the_same_as_the_original_and_committed(self):
        files = {f"{ID}.jsonl": '{"text": "a robin — red"}\n{"half a li'.encode(),
                 f"{ID}/subagents/workflows/wf_1/agent-a1.jsonl": b'{"text": "three birds"}\r\n',
                 f"{ID}/tool-results/bird.png": bytes(range(256)),
                 f"{ID}/tool-results/empty.txt": b""}
        for name, data in files.items():
            self.write(name, data)
        done = self.run_script(self.ratchet)
        self.assertEqual((done.returncode, done.stdout.startswith("saved: ")), (0, True), done.stderr)
        self.assertEqual({name: self.joined(name) for name in files}, files)
        self.assertEqual(set(git(self.copies, "ls-files").split("\n")), {f"{name}.000.gz" for name in files})
        self.assertEqual(git(self.copies, "status", "--porcelain"), "")

    def test_a_growing_session_changes_only_its_last_part(self):
        lines = [b"line %d of the birds\n" % n for n in range(9)]
        with mock.patch.dict(os.environ, self.env), mock.patch.multiple(save_session, PART=50, LONGEST_LINE=30):
            for count in range(1, 10):
                self.write(f"{ID}.jsonl", b"".join(lines[:count])[:-3] if count % 2 else b"".join(lines[:count]))
                save_session.save(self.copies, ID)
                self.assertEqual(self.joined(f"{ID}.jsonl"), (self.project / f"{ID}.jsonl").read_bytes())
                self.assertLessEqual(len(git(self.copies, "show", "--name-only", "--format=", "HEAD").split("\n")), 2)
        self.assertGreater(len(list(self.copies.glob("*.gz"))), 2)

    def test_a_file_without_line_ends_is_cut_too(self):
        self.write(f"{ID}/tool-results/a.bin", b"x" * 500)
        self.write(f"{ID}.jsonl", b"one\n")
        with mock.patch.dict(os.environ, self.env), mock.patch.multiple(save_session, PART=50, LONGEST_LINE=30):
            save_session.save(self.copies, ID)
        self.assertEqual(self.joined(f"{ID}/tool-results/a.bin"), b"x" * 500)
        self.assertEqual(len(list((self.copies / ID / "tool-results").iterdir())), 7)

    def test_lines_that_come_during_a_save_are_in_the_next_one(self):
        path, hide = self.project / f"{ID}.jsonl", save_session.mask

        def slow(text):
            with path.open("ab") as file:
                file.write(b"a bird comes while the save runs\n")
            return hide(text)

        path.write_bytes(b"robin\n" * 20)
        with mock.patch.dict(os.environ, self.env), mock.patch.multiple(save_session, PART=50, LONGEST_LINE=40):
            for _ in range(5):
                with mock.patch.object(save_session, "mask", slow):
                    save_session.save(self.copies, ID)
            save_session.save(self.copies, ID)
        self.assertEqual(self.joined(f"{ID}.jsonl"), path.read_bytes())

    def test_a_file_that_changed_in_the_middle_or_became_shorter(self):
        self.write(f"{ID}.jsonl", b"one\n")
        with mock.patch.dict(os.environ, self.env), mock.patch.multiple(save_session, PART=50, LONGEST_LINE=30):
            for data in (b"robin\n" * 60, b"wren \n" + b"robin\n" * 59, b"robin\n" * 9):
                self.write(f"{ID}/tool-results/a.txt", data)
                save_session.save(self.copies, ID)
                self.assertEqual(self.joined(f"{ID}/tool-results/a.txt"), data)
                self.assertEqual(git(self.copies, "status", "--porcelain"), "")

    def test_a_very_long_path(self):
        name = f"{ID}/subagents/{'a' * 120}/{'b' * 120}.jsonl"
        path = save_session.whole(self.project / name)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"a far bird\n")
        self.write(f"{ID}.jsonl", b"one\n")
        self.assertEqual(self.run_script(self.ratchet, "--push").returncode, 0)
        self.assertEqual(git(self.copies, "-c", "core.longpaths=true", "ls-files", f"{ID}/*"), f"{name}.000.gz")
        shutil.rmtree(save_session.whole(self.home / "projects"))
        shutil.rmtree(save_session.whole(self.copies / ID))

    def test_inside_a_git_hook_of_another_repository(self):
        other = self.home / "code"
        git(self.home, "init", "-q", str(other))
        self.write(f"{ID}.jsonl", b"one\n")
        self.env.update(GIT_DIR=str(other / ".git"), GIT_INDEX_FILE=str(other / ".git" / "index"))
        self.assertEqual(self.run_script(self.ratchet).returncode, 0)
        self.assertEqual(git(self.copies, "ls-files"), f"{ID}.jsonl.000.gz")
        self.assertEqual(git(other, "status", "--porcelain"), "")

    def test_two_computers_push_to_one_branch(self):
        far, second = self.home / "far.git", self.home / "wrens" / ".ratchet"
        git(self.home, "init", "-q", "--bare", str(far))
        git(self.copies, "remote", "add", "origin", str(far))
        for agent in ("agent-1", "agent-2", "agent-3"):
            self.write(f"{agent}.jsonl", agent.encode())
        self.assertIn("pushed", self.run_script(self.ratchet, "agent-1", "--push").stdout)
        git(self.home, "init", "-q", "-b", "ratchet-sessions", str(second / "sessions"))  # set up without a look at the remote
        git(second / "sessions", "remote", "add", "origin", str(far))
        self.assertIn("pushed", self.run_script(second, "agent-2", "--push").stdout)
        done = self.run_script(self.ratchet, "agent-3", "--push")
        self.assertEqual((done.returncode, done.stdout.split("\n")[1]), (0, "pushed"), done.stderr)
        self.assertEqual(git(far, "ls-tree", "--name-only", "ratchet-sessions").split("\n"), [f"agent-{n}.jsonl.000.gz" for n in (1, 2, 3)])
        self.assertTrue((self.copies / "agent-2.jsonl.000.gz").exists())

        self.write("agent-1.jsonl", b"the same session, longer")
        self.assertIn("pushed", self.run_script(self.ratchet, "agent-1", "--push").stdout)
        self.write("agent-1.jsonl", b"the same session, changed on the other computer")
        done = self.run_script(second, "agent-1", "--push")
        self.assertEqual((done.returncode, done.stderr.startswith("not pushed: ")), (1, True), done.stderr)
        self.write("agent-2.jsonl", b"a later save still works")
        self.assertEqual(self.run_script(second, "agent-2").returncode, 0)
        self.assertEqual(git(second / "sessions", "status", "--porcelain"), "")

    def test_nothing_new_is_saved_too_and_a_save_by_id_works(self):
        self.write(f"{ID}.jsonl", b"one\n")
        first = self.run_script(self.ratchet, ID, running="another")
        again = self.run_script(self.ratchet, ID, running="another")
        self.assertEqual((first.returncode, again.returncode, again.stdout), (0, 0, first.stdout), again.stderr)

    def test_it_says_not_saved(self):
        self.write(f"{ID}.jsonl", b"one\n")
        for args, running in (((self.ratchet,), ""), ((self.ratchet, "*"), ID), ((self.ratchet, "unknown"), ID), ((self.ratchet / "nowhere",), ID)):
            with self.subTest(args):
                done = self.run_script(*args, running=running)
                self.assertEqual((done.returncode, done.stderr.startswith("not saved: ")), (1, True), done.stderr)

    def test_without_its_own_repository_nothing_goes_into_the_records(self):
        records = self.home / "robins" / ".ratchet"
        (records / "sessions").mkdir(parents=True)
        git(records, "init", "-q")
        self.write(f"{ID}.jsonl", b"one\n")
        done = self.run_script(records)
        self.assertEqual((done.returncode, done.stderr.startswith("not saved: ")), (1, True), done.stderr)
        (records / "sessions" / ".git").mkdir()
        done = self.run_script(records)
        self.assertEqual((done.returncode, done.stderr.startswith("not saved: ")), (1, True), done.stderr)
        self.assertEqual(git(records, "ls-files"), "")
        self.assertIn("does not have any commits", subprocess.run(["git", "-C", str(records), "log"], capture_output=True, text=True).stderr)

    def test_push(self):
        far = self.home / "far.git"
        self.write(f"{ID}.jsonl", b"one\n")
        self.assertIn("no remote", self.run_script(self.ratchet, "--push").stdout)
        git(self.copies, "remote", "add", "origin", str(far))
        done = self.run_script(self.ratchet, "--push")
        self.assertEqual((done.returncode, done.stdout.startswith("saved: "), done.stderr.startswith("not pushed: ")), (1, True, True), done.stderr)
        git(self.home, "init", "-q", "--bare", str(far))
        done = self.run_script(self.ratchet, "--push")
        self.assertEqual((done.returncode, done.stdout.split("\n")[1]), (0, "pushed"), done.stderr)
        self.assertEqual(git(far, "rev-parse", "ratchet-sessions"), git(self.copies, "rev-parse", "HEAD"))

    def test_a_push_from_another_branch_goes_to_the_sessions_branch(self):
        far = self.home / "far.git"
        git(self.home, "init", "-q", "--bare", str(far))
        git(self.copies, "remote", "add", "origin", str(far))
        self.write(f"{ID}.jsonl", b"one\n")
        self.run_script(self.ratchet, "--push")
        git(self.copies, "checkout", "-q", "--detach")
        self.write(f"{ID}.jsonl", b"one\ntwo\n")
        self.assertIn("pushed", self.run_script(self.ratchet, "--push").stdout)
        self.assertEqual(git(far, "rev-parse", "ratchet-sessions"), git(self.copies, "rev-parse", "HEAD"))

    def test_files_that_the_user_ignores_are_saved_too(self):
        (self.home / "ignore").write_text("*.gz\ntool-results/\n")
        git(self.copies, "config", "core.excludesFile", str(self.home / "ignore"))
        self.write(f"{ID}.jsonl", b"one\n")
        self.write(f"{ID}/tool-results/a.txt", b"two\n")
        self.assertEqual(self.run_script(self.ratchet).returncode, 0)
        self.assertEqual(git(self.copies, "ls-files").split("\n"), [f"{ID}.jsonl.000.gz", f"{ID}/tool-results/a.txt.000.gz"])

    def test_agents_that_save_and_push_at_the_same_time(self):
        far = self.home / "far.git"
        git(self.home, "init", "-q", "--bare", str(far))
        git(self.copies, "remote", "add", "origin", str(far))
        agents = [f"agent-{n}" for n in range(6)]
        for agent in agents:
            self.write(f"{agent}.jsonl", agent.encode())
        running = [subprocess.Popen([sys.executable, save_session.__file__, str(self.ratchet), agent, "--push"], env=self.env,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for agent in agents]
        for process in running:
            out, err = process.communicate()
            self.assertEqual((process.returncode, out.split("\n")[1:2]), (0, ["pushed"]), err)
        self.assertEqual(git(far, "ls-tree", "--name-only", "ratchet-sessions").split("\n"), [f"{agent}.jsonl.000.gz" for agent in agents])

    def test_a_known_key_and_a_labelled_value_are_hidden(self):
        for words in ("ghp_" + "a1B2" * 9, "ATATT3x" + "a1B2" * 9, "ab_" + "a1B2" * 10 + "a1B", "DB_PASSWORD=Harbor!4821", '{"api_key": "Falcon-77312"}', "the first line\nghp_" + "a1B2" * 9):
            with self.subTest(words):
                hidden = save_session.mask(json.dumps(words))
                self.assertIn("<masked>", json.loads(hidden))
                self.assertNotRegex(hidden, "a1B2|4821|77312")

    def test_other_text_stays(self):
        for words in ("test_password_reset: FAILED", "token = make(conn, name)", f"session {ID}", json.dumps("about the token:\n12345678 birds")):
            with self.subTest(words):
                self.assertEqual(save_session.mask(words), words)


if __name__ == "__main__":
    unittest.main()
