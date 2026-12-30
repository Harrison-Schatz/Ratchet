import gzip
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import save_session

ID = "0a1b2c3d-1111-4222-8333-444455556666"


class SaveSession(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.project = self.home / "projects" / "C--work-birds"
        self.ratchet = self.home / "birds" / ".ratchet"
        self.copies = self.ratchet / "sessions"
        self.project.mkdir(parents=True)
        self.ratchet.mkdir(parents=True)

    def write(self, name, data):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def run_script(self, *args, running=ID):
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(self.home), "CLAUDE_CODE_SESSION_ID": running}
        return subprocess.run([sys.executable, save_session.__file__, *map(str, args)], env=env, capture_output=True, text=True)

    def test_the_copy_is_the_same_as_the_original(self):
        files = {f"{ID}.jsonl": '{"text": "a robin — red"}\n{"half a li'.encode(),
                 f"{ID}/subagents/workflows/wf_1/agent-a1.jsonl": b'{"text": "three birds"}\r\n',
                 f"{ID}/tool-results/bird.png": bytes(range(256))}
        for name, data in files.items():
            self.write(name, data)
        done = self.run_script(self.ratchet)
        self.assertEqual((done.returncode, done.stdout.startswith("saved: ")), (0, True), done.stderr)
        self.assertEqual({p.relative_to(self.copies).as_posix(): gzip.decompress(p.read_bytes()) for p in self.copies.rglob("*") if p.is_file()},
                         {f"{name}.gz": data for name, data in files.items()})

    def test_a_second_save_and_a_save_by_id_hold_the_new_part(self):
        self.write(f"{ID}.jsonl", b"one\n")
        self.run_script(self.ratchet)
        self.write(f"{ID}.jsonl", b"one\ntwo\n")
        self.run_script(self.ratchet, ID, running="another")
        self.assertEqual(gzip.decompress((self.copies / f"{ID}.jsonl.gz").read_bytes()), b"one\ntwo\n")

    def test_it_says_not_saved(self):
        self.write(f"{ID}.jsonl", b"one\n")
        for args, running in (((self.ratchet,), ""), ((self.ratchet, "*"), ID), ((self.ratchet, "unknown"), ID), ((self.ratchet / "nowhere",), ID)):
            with self.subTest(args):
                done = self.run_script(*args, running=running)
                self.assertEqual((done.returncode, done.stderr.startswith("not saved: ")), (1, True), done.stderr)
        self.copies.write_text("a file in the way")
        self.assertIn("not saved: ", self.run_script(self.ratchet).stderr)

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
