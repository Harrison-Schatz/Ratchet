import base64
import json
import os
import random
import re
import string
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path

import save_session

SCRIPT = Path(save_session.__file__)
ID = "0a1b2c3d-1111-4222-8333-444455556666"
PNG = base64.b64encode(b"\x89PNG first picture").decode()
OTHER_PNG = base64.b64encode(b"\x89PNG second picture").decode()


def entry(kind, content, **more):
    return {"type": kind, "timestamp": "2026-06-09T12:00:00.000Z", "cwd": "C:/work/birds", "message": {"content": content}, **more}


def text(words):
    return {"type": "text", "text": words}


def call(number, name, **given):
    return {"type": "tool_use", "id": f"toolu_{number}", "name": name, "input": given}


def result(number, content, **more):
    return {"type": "tool_result", "tool_use_id": f"toolu_{number}", "content": content, **more}


def picture(data=PNG):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}}


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.project = self.home / "projects" / "C--work-birds"
        self.project.mkdir(parents=True)
        self.ratchet = self.home / "birds" / ".ratchet"
        self.ratchet.mkdir(parents=True)

    def session(self, *entries, name=f"{ID}.jsonl"):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(e) + "\n" for e in entries), "utf-8")

    def run_script(self, *args, running=ID):
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(self.home), "CLAUDE_CODE_SESSION_ID": running}
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True, encoding="utf-8")

    def save(self, *entries):
        if entries:
            self.session(*entries)
        done = self.run_script(str(self.ratchet))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.said = done.stdout
        self.folder, = (self.ratchet / "sessions").iterdir()
        return (self.folder / "session.md").read_text("utf-8")

    def assert_not_saved(self, done, why):
        self.assertEqual(done.returncode, 1)
        self.assertIn("not saved: ", done.stdout)
        self.assertIn(why, done.stdout)
        self.assertEqual(done.stderr, "")
        self.assertFalse((self.ratchet / "sessions").exists())


class TheText(Case):
    def test_it_holds_messages_commands_and_results_in_order(self):
        saved = self.save(
            entry("user", "Name the bird"),
            entry("assistant", [{"type": "thinking", "thinking": "A robin?"}, text("I look first."), call(1, "Bash", command="ls birds\ncat robin.txt")]),
            entry("user", [result(1, "robin.txt — a red one")]),
            entry("assistant", [text("It is a robin.")]))
        places = [saved.index(words) for words in (
            "] USER\nName the bird", "] THINKING\nA robin?", "] AGENT\nI look first.", "] CALL Bash\ncommand: ls birds\ncat robin.txt",
            "] RESULT Bash\nrobin.txt — a red one", "] AGENT\nIt is a robin.")]
        self.assertEqual(places, sorted(places))

    def test_the_folder_has_the_date_and_the_id(self):
        self.save(entry("user", "Name the bird"))
        self.assertRegex(self.folder.name, rf"^2026-06-\d\d-{ID}$")
        self.assertIn(self.folder.name, self.said)

    def test_a_message_typed_while_the_agent_works_is_there(self):
        saved = self.save(entry("user", "Name the bird"),
                          {"type": "attachment", "timestamp": "2026-06-09T12:01:00.000Z",
                           "attachment": {"type": "queued_command", "prompt": [text("No, the blue one"), picture()]}})
        self.assertIn("] USER\nNo, the blue one\n![screenshot](images/", saved)

    def test_text_that_claude_code_adds_as_a_message_is_there(self):
        saved = self.save(entry("user", "Go"), entry("user", "The helper says: 3 birds", isMeta=True),
                          entry("user", "The story so far", isCompactSummary=True))
        self.assertIn("] ADDED\nThe helper says: 3 birds", saved)
        self.assertIn("] SUMMARY\nThe story so far", saved)

    def test_a_failed_command_says_so(self):
        saved = self.save(entry("assistant", [call(1, "Bash", command="false")]), entry("user", [result(1, "Exit code 1", is_error=True)]))
        self.assertIn("] RESULT Bash (error)\nExit code 1", saved)

    def test_a_result_that_claude_code_cut_is_complete(self):
        output = self.project / ID / "tool-results" / "b7jz.txt"
        output.parent.mkdir(parents=True)
        output.write_text("bird 1\nbird 2\nbird 900", "utf-8")
        saved = self.save(entry("assistant", [call(1, "Bash", command="cat birds")]),
                          entry("user", [result(1, f"<persisted-output>\nOutput too large. Full output saved to: {output}\n\nPreview:\nbird 1")]))
        self.assertIn("bird 900", saved)

    def test_a_block_of_an_unknown_type_is_written_as_it_is(self):
        self.assertIn('{"type": "song", "notes": "la la"}', self.save(entry("assistant", [{"type": "song", "notes": "la la"}])))

    def test_a_pdf_is_named_and_not_copied(self):
        pdf = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": "JVBERi0x"}}
        saved = self.save(entry("user", [text("Read this"), pdf]))
        self.assertIn("[application/pdf, not copied]", saved)
        self.assertNotIn("JVBERi0x", saved)

    def test_a_line_separator_inside_a_message_does_not_split_it(self):
        self.project.joinpath(f"{ID}.jsonl").write_text(json.dumps(entry("user", "red\u2028blue"), ensure_ascii=False) + "\n", "utf-8")
        self.assertIn("red\u2028blue", self.save())

    def test_half_a_last_line_does_not_stop_it(self):
        self.session(entry("user", "Name the bird"))
        with open(self.project / f"{ID}.jsonl", "a", encoding="utf-8") as file:
            file.write('{"type": "assistant", "message": {"content": [{"ty')
        self.assertIn("Name the bird", self.save())

    def test_nothing_is_lost_when_one_part_is_odd(self):
        self.session(entry("user", "Name the bird"))
        with open(self.project / f"{ID}.jsonl", "a", encoding="utf-8") as file:
            file.write('{"type": "user", "message": {"content": "half a li\n')
            file.write(json.dumps(entry("user", [text("before"), picture("abc"), text("after")])) + "\n")
            file.write(json.dumps({**entry("user", "An odd time"), "timestamp": "yesterday"}) + "\n")
            file.write(json.dumps(entry("user", "Half an emoji \ud83d")) + "\n")
        saved = self.save()
        for words in ("half a li", "before\n[a screenshot that cannot be read]\nafter", "[yesterday] USER\nAn odd time", "Half an emoji \\ud83d"):
            self.assertIn(words, saved)

    def test_a_call_without_input_and_a_result_without_output_are_there(self):
        saved = self.save(entry("assistant", [call(1, "TaskList")]), entry("user", [result(1, "")]))
        self.assertIn("] CALL TaskList\n(no input)", saved)
        self.assertIn("] RESULT TaskList\n(no output)", saved)


class ThePicturesAndTheHelpers(Case):
    def test_each_picture_is_a_file_and_the_text_links_it(self):
        saved = self.save(entry("user", [picture()]), entry("assistant", [call(1, "Read", file_path="b.png")]),
                          entry("user", [result(1, [text("two pictures"), picture(), picture(OTHER_PNG)])]))
        links = re.findall(r"!\[screenshot\]\((images/[0-9a-f]+\.png)\)", saved)
        self.assertEqual(len(links), 3)
        self.assertEqual({(self.folder / link).read_bytes() for link in links}, {b"\x89PNG first picture", b"\x89PNG second picture"})
        self.assertEqual(len(list((self.folder / "images").iterdir())), 2)

    def test_each_helper_has_a_file_and_the_text_names_it(self):
        self.session(entry("user", "Count the red birds"), entry("user", [picture()]), name=f"{ID}/subagents/agent-a11aa972f43a0d31b.jsonl")
        (self.project / ID / "subagents" / "agent-a11aa972f43a0d31b.meta.json").write_text('{"description": "Count birds"}', "utf-8")
        self.session(entry("user", "Count the blue birds"), name=f"{ID}/subagents/workflows/wf_1/agent-b22.jsonl")
        saved = self.save(entry("user", "Count"), entry("user", [result(1, "agentId: a11aa972f43a0d31b")]))
        self.assertIn("- helpers/agent-a11aa972f43a0d31b.md: Count birds\n", saved)
        self.assertIn("- helpers/agent-b22.md\n", saved)
        self.assertIn("agentId: a11aa972f43a0d31b", saved)
        helper = (self.folder / "helpers" / "agent-a11aa972f43a0d31b.md").read_text("utf-8")
        self.assertIn("Count the red birds", helper)
        self.assertTrue((self.folder / "helpers" / re.search(r"\((\.\./images/.+?)\)", helper)[1]).is_file())

    def test_a_picture_after_a_word_like_password_keeps_its_link(self):
        for words in ("It asks for a password", "Here is the secret:", "I typed the API key"):
            with self.subTest(words):
                self.assertIn(f"{words}\n![screenshot](images/", self.save(entry("user", [text(words), picture()])))


class WhenItRuns(Case):
    def test_a_second_save_adds_the_new_part(self):
        self.save(entry("user", "Name the bird"))
        saved = self.save(entry("user", "Name the bird"), entry("assistant", [text("A robin.")]))
        self.assertIn("A robin.", saved)

    def test_it_saves_another_session_by_its_id(self):
        self.session(entry("user", "Name the bird"))
        done = self.run_script(str(self.ratchet), ID, running="another")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(len(list((self.ratchet / "sessions").glob(f"*{ID}/session.md"))), 1)

    def test_it_says_not_saved(self):
        self.assert_not_saved(self.run_script(str(self.ratchet)), f"no session file for {ID}")
        self.assert_not_saved(self.run_script(str(self.ratchet), running=""), "no session id")
        self.assert_not_saved(self.run_script(str(self.ratchet), "*"), "no session id")
        self.session({"type": "mode", "mode": "default"}, {"kind": "a new format"})
        self.assert_not_saved(self.run_script(str(self.ratchet)), "no messages")
        self.assert_not_saved(self.run_script(str(self.ratchet / "nowhere")), "no folder")

    def test_calls_without_any_result_are_a_format_that_it_does_not_know(self):
        self.session(entry("user", "Go"), *[entry("assistant", [call(n, "Bash", command="ls")]) for n in range(5)])
        self.assert_not_saved(self.run_script(str(self.ratchet)), "no results")

    def test_a_helper_whose_first_calls_still_run_does_not_stop_it(self):
        self.session(entry("user", "Go"), entry("assistant", [call(1, "Bash", command="ls")]), entry("user", [result(1, "a.txt")]))
        self.session(entry("user", "Go"), *[entry("assistant", [call(n, "Bash", command="ls")]) for n in range(5)], name=f"{ID}/subagents/agent-a1.jsonl")
        self.assertIn("1 helper agents", (self.save(), self.said)[1])

    def test_a_helper_in_a_format_that_it_does_not_know_is_not_saved(self):
        self.session(entry("user", "Go"))
        self.session(*[{"kind": "a new format"}] * 5, name=f"{ID}/subagents/agent-a1.jsonl")
        self.assert_not_saved(self.run_script(str(self.ratchet)), "no messages")

    def test_a_folder_that_it_cannot_write_is_not_saved(self):
        self.session(entry("user", "Go"))
        (self.ratchet / "sessions").write_text("a file in the way")
        done = self.run_script(str(self.ratchet))
        self.assertEqual((done.returncode, done.stderr), (1, ""))
        self.assertIn("not saved: ", done.stdout)


pick = random.Random(20261229)
LETTERS = string.ascii_letters + string.digits
HEX = "0123456789abcdef"


def chars(count, of=LETTERS):
    return "".join(pick.choice(of) for _ in range(count))


def person():
    """a password that a person made up"""
    word = pick.choice(["Winter", "Harbor", "Copper", "Maple", "Falcon", "Garden", "Rocket", "Silver"])
    return word + pick.choice(["", "!", "-", "#"]) + str(pick.randint(100, 9999)) + pick.choice(["", "!", "$", "?"])


def strong(symbols="!#%^*-_"):
    return chars(pick.randint(14, 22), LETTERS + symbols)


def every_symbol():
    return strong(string.punctuation)


def no_quote():
    return strong("!#$%^&*-_=+;<>@,.?|()[]{}~")


def base_64(count):
    return base64.b64encode(bytes(pick.randrange(256) for _ in range(count))).decode()


# Each secret here is invented by the test. {v} is its place in the line.
WITH_A_LABEL = {
    "env file": (strong, "DB_PASSWORD={v}"),
    "env file, hex": (lambda: chars(64, HEX), "SECRET_KEY={v}"),
    "JSON": (lambda: chars(40), '{{"access_token": "{v}", "expires_in": 3600}}'),
    "JSON in JSON": (strong, '{{\\"password\\": \\"{v}\\"}}'),
    "JSON, with spaces": (lambda: f"{person()}, {person()}", '{{"password": "{v}"}}'),
    "env file, with a comma": (lambda: f"{person()},{person()}", "DB_PASSWORD={v}"),
    "YAML": (person, "      POSTGRES_PASSWORD: {v}"),
    "PowerShell": (strong, "$env:PGPASSWORD = '{v}'"),
    "before a command": (person, "PGPASSWORD={v} psql -h db -U app -c 'select 1'"),
    "command option": (strong, "mytool login --user svc --password {v} --quiet"),
    "SQL": (person, "ALTER USER app WITH PASSWORD '{v}';"),
    "Windows connection string": (strong, "Server=sql01;Database=ops;User Id=svc;Password={v};Encrypt=true"),
    "database URL": (strong, "postgresql://app:{v}@db.internal:5432/app"),
    "curl -u": (lambda: chars(24), "curl -s -u svc:{v} https://example.invalid/api"),
    "link with a signature": (lambda: chars(43), "https://files.example.invalid/x.pdf?se=2027-01-01&sig={v}"),
    "login header": (lambda: chars(48), "Authorization: Bearer {v}"),
    "login header, basic": (lambda: base_64(30), "Authorization: Basic {v}"),
    "key header, UUID": (lambda: str(uuid.UUID(int=pick.getrandbits(128))), "x-api-key: {v}"),
    "cookie": (lambda: chars(43, LETTERS + "-_"), "Set-Cookie: session={v}; Path=/; HttpOnly"),
    "sentence": (person, "The admin password is {v} and it works on the test server."),
    "XML": (strong, "<Password>{v}</Password>"),
    "env file, every symbol": (every_symbol, "DB_PASSWORD={v}"),
    "env file, PASS": (every_symbol, "SMTP_PASS={v}"),
    "env file, as grep shows it": (every_symbol, ".env:12:DB_PASSWORD={v}"),
    "JSON, pass": (no_quote, '{{"user": "svc", "pass": "{v}"}}'),
    "JSON, a quote inside": (person, '{{"password": "Kd9\\\\"{v}"}}'),
    "JSON, name and value": (no_quote, '{{"name": "DB_PASSWORD", "value": "{v}"}}'),
    "YAML, name and value": (person, "- name: DB_PASSWORD\n  value: {v}"),
    "YAML, block": (person, "password: |\n  {v}"),
    "Terraform": (no_quote, 'variable "db_password" {{\n  type = string\n  default = "{v}"\n}}'),
    "command option, any symbol": (no_quote, "mytool login --password {v} --quiet"),
    "command option, short": (person, "mytool login --pass {v}"),
    "mysql": (person, "mysql -u root -p{v} ops"),
    "sqlcmd": (person, "sqlcmd -S sql01 -U svc -P {v} -Q 'select 1'"),
    "docker login": (person, "docker login -u svc -p {v} registry.example.invalid"),
    "curl --user": (person, "curl --user svc:{v} https://example.invalid"),
    "PowerShell, secure string": (no_quote, "$p = ConvertTo-SecureString '{v}' -AsPlainText -Force"),
    "PowerShell, set in the environment": (no_quote, "[Environment]::SetEnvironmentVariable('DB_PASSWORD', '{v}', 'User')"),
    "Python, default": (no_quote, "os.environ.get('DB_PASSWORD', '{v}')"),
    "Python, with a type": (no_quote, 'password: str = "{v}"'),
    "Python, bytes": (no_quote, 'SECRET_KEY = b"{v}"'),
    "Python, compared": (no_quote, 'assert password == "{v}"'),
    "Python, login pair": (no_quote, "requests.get(url, auth=('svc', '{v}'))"),
    "browser, typed": (person, "element: Password field\nref: e12\ntext: {v}"),
    "browser, form": (no_quote, '{{"name": "Password", "type": "textbox", "ref": "e5", "value": "{v}"}}'),
    "browser, code": (no_quote, "page.getByRole('textbox', {{ name: 'Password' }}).fill('{v}')"),
    "database URL, @ inside": (lambda: f"{person()}@{person()}", "postgresql://app:{v}@db.internal:5432/app"),
    "Markdown, bold": (person, "**Password:** {v}"),
    "Markdown, table row": (person, "| Password | {v} |"),
    "question and answer": (person, '"What is the test password?"="{v}"'),
    "sentence, for whom": (person, "the password for svc is now: {v}"),
    "sentence, for whom, longer": (person, "The password for the admin user is {v}"),
    "name in brackets": (person, "Password (admin): {v}"),
    "name and password": (person, "Test credentials: admin / {v}"),
    "sentence, changed": (person, "password changed to {v}"),
    "letters, on the next line": (lambda: chars(12, string.ascii_letters) + "aZ", "Password:\n{v}"),
    "question that goes on": (person, '"What password should I use for the test user?"="{v}"'),
    "JavaScript, pass": (no_quote, "auth: {{ user: 'svc', pass: '{v}' }}"),
    "YAML, pass": (person, "mail:\n  pass: {v}"),
    "SQL Server": (person, "CREATE LOGIN svc WITH PASSWORD = N'{v}'"),
    "PowerShell, secure string, options first": (no_quote, 'ConvertTo-SecureString -AsPlainText "{v}" -Force'),
    "secret store": (person, 'gh secret set DB_PASSWORD --body "{v}"'),
    "Python, set": (no_quote, "user.set_password('{v}')"),
}
KNOWN_FORMAT = {
    "Atlassian": (lambda: "ATATT3x" + chars(180, LETTERS + "-_") + "=" + chars(8, "0123456789ABCDEF"), "{v}"),
    "GitHub": (lambda: "ghp_" + chars(36), "{v}"),
    "Anthropic": (lambda: "sk-ant-api03-" + chars(90, LETTERS + "-_"), "{v}"),
    "Hugging Face": (lambda: "hf_" + chars(34, string.ascii_letters), "{v}"),
    "GitLab": (lambda: "glpat-" + chars(20), "{v}"),
    "Stripe": (lambda: "sk_live_" + chars(24), "{v}"),
    "ClickUp": (lambda: "pk_" + chars(8, string.digits) + "_" + chars(32, string.ascii_uppercase + string.digits), "{v}"),
    "HubSpot": (lambda: f"pat-na1-{uuid.UUID(int=pick.getrandbits(128))}", "{v}"),
    "Azure DevOps": (lambda: chars(52, string.ascii_lowercase + "234567"), "{v}"),
    "private key": (lambda: base_64(300), "-----BEGIN PRIVATE KEY-----\n{v}\n-----END PRIVATE KEY-----"),
}
LONG_AND_RANDOM = {
    "hex": (lambda: chars(64, HEX), "{v}"),
    "base64": (lambda: base_64(32), "{v}"),
    "32 characters": (lambda: chars(32), "{v}"),
}


def readable(secret, saved):
    """The whole value is there, or more than 8 characters of it in a row."""
    return secret in saved or len(secret) > 12 and any(secret[i:i + 9] in saved for i in range(len(secret) - 8))


class TheMask(Case):
    def left(self, ways, each=40):
        planted = [(way, make(), line) for way, (make, line) in ways.items() for _ in range(each)]
        saved = self.save(*[entry("user", [result(1, f"The first bird\n{line.format(v=v)}\nThe last bird")]) for _, v, line in planted])
        self.assertEqual(saved.count("The first bird"), len(planted))
        return [(way, v) for way, v, _ in planted if readable(v, saved)]

    def test_a_secret_with_a_label_is_hidden(self):
        self.assertEqual(self.left(WITH_A_LABEL), [])

    def test_a_secret_with_a_known_format_is_hidden(self):
        self.assertEqual(self.left(KNOWN_FORMAT), [])

    def test_a_long_random_string_is_hidden(self):
        self.assertLess(len(self.left(LONG_AND_RANDOM)), 5)

    def test_a_secret_seen_once_with_a_label_is_hidden_in_every_file(self):
        self.session(entry("user", "Log in as admin with Harbor!4821 and open the page"), name=f"{ID}/subagents/agent-a1.jsonl")
        saved = self.save(entry("user", "PGPASSWORD=Harbor!4821 psql"), entry("assistant", [text("I typed Harbor!4821 there")]))
        self.assertNotIn("Harbor!4821", saved + (self.folder / "helpers" / "agent-a1.md").read_text("utf-8"))

    def test_a_secret_in_a_call_and_in_a_cut_result_is_hidden(self):
        output = self.project / ID / "tool-results" / "b7jz.txt"
        output.parent.mkdir(parents=True)
        output.write_text("API_KEY=Falcon-77312-Maple", "utf-8")
        saved = self.save(entry("assistant", [call(1, "Write", file_path=".env", content="DB_PASSWORD=Winter!9123\n")]),
                          entry("user", [result(1, f"Full output saved to: {output}\n")]))
        self.assertNotIn("Winter!9123", saved)
        self.assertNotIn("Falcon-77312-Maple", saved)

    def test_what_a_reader_needs_stays(self):
        for words in ("142 passed, 0 failed in 12.31s", "commit 9ff5c9c on main", "The password field is empty", "the token expires after 3600 seconds",
                      "app/features/health/test_token_expiry.py:31", "session: the first one of the day", "2026-06-09-oauth-login",
                      "def test_password_is_required(client):", "password reset works", "key findings: 3",
                      "test_password_reset: FAILED", "test_password_reset PASSED", "key: 9ff5c9c1ab", "session 5e0c7c1e",
                      "docker run --user 1000:1000 app", "http://localhost:5173/@vite/client", "grep -rE 'password|api_key2' src", "PASS: test_login_v2", "pass: 12, fail: 0",
                      "[2026-06-09-session-token 7b569ce] Add it", "[2026-06-09-secret-store 7b569ce] Add it", "password_tests: 12/12", "merged session-secret-store (7b569ce)", "GET /data with a token      -> HTTP/1.1 401 Unauthorized",
                      "def test_the_secret(monkeypatch):\n    monkeypatch.setenv(1)", "grep 'proxy_pass' app/nginx2.conf",
                      "if not password:\n    raise ValueError(1)",
                      "docker run -v \"$(pwd -W)\":/app app", "the line -----BEGIN PRIVATE KEY----- starts a key", "sku_k5ph2024 is red",
                      "proxy_pass http://127.0.0.1:8083;", "OAUTH2_PROXY_COOKIE_NAME: _shop_oauth2", 'SECRET_HEADER = "X-Shop-Proxy"'):
            with self.subTest(words):
                self.assertEqual(save_session.mask_rest(*save_session.mask_labelled(words)), words)

    def test_ids_of_sessions_and_helpers_stay(self):
        other = "9f8e7d6c-1234-4abc-9def-0123456789ab"
        self.session(entry("user", "Earlier"), name=f"{other}.jsonl")
        words = f"runs: sessions/2026-06-09-{ID}, 16:58\nsessions: {other}, {ID}\nsession={other}"
        self.assertIn(words, self.save(entry("user", words)))

    def test_a_name_in_the_code_is_not_hidden_everywhere(self):
        saved = self.save(entry("user", "test_password_v2=test_login_2"), entry("user", "later test_login_2 failed"))
        self.assertIn("later test_login_2 failed", saved)

    def test_a_password_with_brackets_is_hidden_everywhere(self):
        saved = self.save(entry("user", "DB_PASSWORD=Kd9(Lq82Zz)x7"), entry("user", "I typed Kd9(Lq82Zz)x7 there"))
        self.assertNotIn("Lq82Zz", saved)

    def test_an_odd_character_in_a_secret_does_not_stop_it_or_show_it(self):
        self.assertNotIn("Lq82Zz", self.save(entry("user", '{"password": "Kd92\ud83dLq82Zz"}')) + self.said)

    def test_a_secret_inside_a_longer_one_does_not_show_the_rest(self):
        saved = self.save(entry("user", "API_KEY=a8Kq2LzP9x"), entry("user", "then a8Kq2LzP9xWm4Tq1Zr5Vb came"))
        self.assertNotIn("Wm4Tq1Zr5Vb", saved)

    def test_a_very_long_line_does_not_stop_it(self):
        start = time.monotonic()
        self.save(entry("user", "-" * 100_000 + "\n" + "password" * 5_000 + "\n" + '"' * 100_000 + "\npassword " + "\\" * 40_000))
        self.assertLess(time.monotonic() - start, 20)


if __name__ == "__main__":
    unittest.main()
