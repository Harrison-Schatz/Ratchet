"""Save a Claude Code session in .ratchet/sessions/: its text, its helper agents' sessions and its screenshots.

usage: python save_session.py <.ratchet folder> [session id]      without an id: the session that runs this command

Hides the secrets that it can recognize. It cannot recognize a password that stands alone, or anything in a screenshot.
Leaves out what Claude Code adds around the conversation: hook results, tool lists, reminders, settings.
"""
import base64
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path


class NotSaved(Exception):
    pass


# ---- the mask

LABEL = (r"(?:pass(?:word|wd|phrase|code)|pwd|secret|credentials?|connection[_\- ]?string"
         r"|(?:api|access|private|signing|encryption)[_\- ]?key)[\w\-]{0,40}")
TOKEN_LABEL = r"(?:token|cookie|authorization|auth(?!or))[\w\-]{0,40}"
ANY_LABEL = r"(?:token|cookie|auth(?!or)|bearer|basic|session|key)[\w\-]{0,40}"
CLOSE = r"[\"'`*\\\]>]*"
SET = r"\s*(?::=|=>|[:=])\s*"
OPEN = r"[\"'`*\\(]*"
VALUE = r"(?:[^\s\"'`\\,;<>|)]|[,|)](?=[^\s\"'`\\,;<>|)]))"

KNOWN_FORMAT = re.compile(
    r"\bAT(?:ATT|CTT|BB)[\w\-=]{16,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}"
    r"|\bsk-[\w\-]{20,}"
    r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|\bAIza[\w\-]{30,}"
    r"|\bxox[abeprs]-[A-Za-z0-9\-]{10,}"
    r"|8Q~[\w~.\-]{30,}"
    r"|\beyJ[\w\-]{8,}\.[\w\-]{8,}(?:\.[\w\-]*)?")
PRIVATE_KEY = re.compile(r"-----BEGIN[ A-Z]*PRIVATE KEY-----.*?(?:-----END[ A-Z]*PRIVATE KEY-----|\Z)", re.S)
# Each of these has the label in group 1 and the secret in group 2.
IN_A_URL = re.compile(r"(?i)(\b[a-z][a-z0-9+.\-]{1,20}://[^\s:/@\"'<>]{0,80}:)([^\s@\"'<>]{1,300})(?=@)")
IN_A_QUERY = re.compile(r"(?i)([?&](?:sig|signature|token|key|api_?key|code|secret|password|access_token)=)([^&\s\"'<>]{6,})")
IN_AN_OPTION = re.compile(r"(\s-u\s+[\"']?[^\s:\"']{1,80}:|\bsshpass\s+-p\s*[\"']?)([^\s\"']{3,})")
IN_A_HEADER = re.compile(r"(?i)(\b(?:bearer|basic)\s+)([A-Za-z0-9+/._\-=]{16,})")
IN_QUOTES = re.compile(rf"(?i)({LABEL}{CLOSE}(?:{SET}|\s+)\\*(?P<quote>[\"'`]))((?:(?!(?P=quote))[^\n\\]){{4,200}})(?=\\*(?P=quote))")
AFTER_A_LABEL = re.compile(rf"(?i)({LABEL}{CLOSE}{SET}{OPEN}|<[\w:]*{LABEL}>|--[\w\-]*?{LABEL}\s+{OPEN}(?!--))({VALUE}{{4,}})")
IN_A_SENTENCE = re.compile(rf"(?i)({LABEL}{CLOSE}(?:\s+(?:is|was))?\s+{OPEN})({VALUE}{{4,}})")
AFTER_A_TOKEN_LABEL = re.compile(rf"(?i)({TOKEN_LABEL}{CLOSE}{SET}{OPEN})({VALUE}{{8,}})")
NEAR_ANY_LABEL = re.compile(rf"(?i)({ANY_LABEL}{CLOSE}(?:{SET}|\s+){OPEN})({VALUE}{{8,}})")
LONG = re.compile(r"[\w+=~%\-]{16,}")
LONG_BASE64 = re.compile(r"(?<![\w+/])[A-Za-z0-9+/]{40,}={0,2}")


def has_letters_and_digits(value):
    return any(c.isdigit() for c in value) and any(c.isalpha() for c in value)


def is_restless(value, share=0.25):
    """Random text changes often between digits, small and capital letters. Words, paths and dates do not."""
    kinds = ["digit" if c.isdigit() else "small" if c.islower() else "capital" for c in value if c.isalnum()]
    return sum(a != b for a, b in zip(kinds, kinds[1:])) >= share * (len(kinds) - 1)


def looks_random(value, share=0.25):
    return has_letters_and_digits(value) and is_restless(value, share)


def is_a_word(value):
    return re.fullmatch(r"[A-Za-z'\-]+[.:!?]*", value) is not None


# (pattern, group of the secret, which values it takes)
LABELLED = (
    (IN_A_URL, 2, lambda v: True),
    (IN_A_QUERY, 2, lambda v: True),
    (IN_AN_OPTION, 2, lambda v: True),
    (IN_A_HEADER, 2, has_letters_and_digits),
    (IN_QUOTES, 3, lambda v: True),
    (AFTER_A_LABEL, 2, lambda v: True),
    (IN_A_SENTENCE, 2, lambda v: not is_a_word(v)),
    (AFTER_A_TOKEN_LABEL, 2, lambda v: has_letters_and_digits(v) or len(v) >= 20 and is_restless(v)),
    (NEAR_ANY_LABEL, 2, looks_random),
)


def mask_labelled(text, keep=frozenset()):
    """The text without the secrets that have a label or a known format, and the ones to hide in the whole session."""
    found = set()

    def hide(match, group, takes):
        secret = match[group]
        if not takes(secret) or secret in keep:
            return match[0]
        if len(secret.strip(".:")) >= 8 and has_letters_and_digits(secret) and not re.search(r"[/(\s]", secret):
            found.add(secret.strip(".:"))
        return match[1] + "<masked>"

    text = PRIVATE_KEY.sub("<masked private key>", text)
    text = KNOWN_FORMAT.sub("<masked>", text)
    for pattern, group, takes in LABELLED:
        text = pattern.sub(lambda match: hide(match, group, takes), text)
    return text, found


def mask_rest(text, secrets, keep=frozenset()):
    for secret in sorted(secrets, key=len, reverse=True):
        text = text.replace(secret, "<masked>")
    text = LONG_BASE64.sub(lambda m: m[0][:8] + "..." if looks_random(m[0], 0.45) else m[0], text)
    return LONG.sub(lambda m: m[0][:8] + "..." if looks_random(m[0]) and m[0] not in keep else m[0], text)


# ---- the session file

class Text:
    """One session file, the main one or a helper's, as a list of (time, who, words)."""

    def __init__(self, path, outputs, images, to_images):
        self.outputs, self.images, self.to_images = outputs, images, to_images
        self.entries, self.names, self.calls, self.results, self.cwd = [], {}, 0, 0, ""
        for line in path.read_text("utf-8", "replace").split("\n"):
            try:
                self.read(json.loads(line))
            except ValueError:
                continue  # the last line, while Claude Code writes it

    def read(self, entry):
        if not isinstance(entry, dict):
            return
        when, kind, message = entry.get("timestamp") or "", entry.get("type"), entry.get("message")
        self.cwd = self.cwd or entry.get("cwd") or ""
        if kind in ("user", "assistant") and isinstance(message, dict):
            who = ("AGENT" if kind == "assistant" else "SUMMARY" if entry.get("isCompactSummary")
                   else "ADDED" if entry.get("isMeta") else "USER")
            self.add_blocks(when, who, message.get("content"))
        elif kind == "attachment" and (entry.get("attachment") or {}).get("type") == "queued_command":
            self.add_blocks(when, "USER", entry["attachment"].get("prompt"))
        elif kind == "system" and entry.get("content"):
            self.add(when, "SYSTEM", self.words(entry["content"]))

    def add_blocks(self, when, who, content):
        plain = []
        for block in content if isinstance(content, list) else [content]:
            kind = block.get("type") if isinstance(block, dict) else None
            if kind in ("tool_use", "tool_result", "thinking"):
                self.add(when, who, "\n".join(plain))
                plain = []
            if kind == "tool_use":
                self.calls += 1
                self.names[block.get("id")] = block.get("name")
                given = block.get("input")
                given = given.items() if isinstance(given, dict) else [("input", given)]
                self.add(when, f"CALL {block.get('name')}", "\n".join(
                    f"{name}: {value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}" for name, value in given))
            elif kind == "tool_result":
                self.results += 1
                name = self.names.get(block.get("tool_use_id"), "?")
                self.add(when, f"RESULT {name}{' (error)' if block.get('is_error') else ''}", self.complete(self.words(block.get("content"))))
            elif kind == "thinking":
                self.add(when, "THINKING", block.get("thinking") or "")
            else:
                plain.append(self.words(block))
        self.add(when, who, "\n".join(plain))

    def add(self, when, who, words):
        if words.strip():
            self.entries.append((local(when), who, words.strip()))

    def words(self, content):
        if content is None or isinstance(content, str):
            return content or ""
        if isinstance(content, list):
            return "\n".join(map(self.words, content))
        source = content.get("source")
        if content.get("type") == "text":
            return content.get("text") or ""
        if isinstance(source, dict) and source.get("data"):
            return self.picture(source) if content.get("type") == "image" else f"[{source.get('media_type')}, not copied]"
        return json.dumps(content, ensure_ascii=False)

    def picture(self, source):
        data = base64.b64decode(source["data"])
        name = f"{hashlib.sha256(data).hexdigest()[:12]}.{re.sub(r'.*/|[^a-z0-9]', '', source.get('media_type') or 'png')}"
        self.images[name] = data
        return f"![screenshot]({self.to_images}{name})"

    def complete(self, words):
        """Claude Code cuts a long result and keeps the full one in a file."""
        for name in dict.fromkeys(re.findall(r"saved to:? .*?tool-results[\\/]+([\w.\-]+\.txt)", words)):
            if (self.outputs / name).is_file():
                words += f"\n\nThe full output, {name}:\n{(self.outputs / name).read_text('utf-8', 'replace')}"
        return words


def local(when):
    return datetime.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M:%S") if when else ""


# ---- saving

def described(helper):
    try:
        return ": " + json.loads(helper.with_suffix(".meta.json").read_text("utf-8"))["description"]
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def save(ratchet, session):
    if not re.fullmatch(r"[\w\-]+", session):
        raise NotSaved("no session id")
    if not ratchet.is_dir():
        raise NotSaved(f"no folder {ratchet}")
    projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    source = next(projects.glob(f"*/{session}.jsonl"), None)
    if not source:
        raise NotSaved(f"no session file for {session} in {projects}")
    own, images = source.with_suffix(""), {}
    main = Text(source, own / "tool-results", images, "images/")
    if not main.entries:
        raise NotSaved(f"no messages found in {source}; did its format change?")
    if main.calls > 4 and not main.results:
        raise NotSaved(f"no results found in {source}; did its format change?")
    helpers = {path: Text(path, own / "tool-results", images, "../images/") for path in sorted((own / "subagents").rglob("agent-*.jsonl"))}

    keep = frozenset([session, *(p.stem for p in helpers), *(p.stem[len("agent-"):] for p in helpers)])

    secrets = set()
    for text in (main, *helpers.values()):
        for index, (when, who, words) in enumerate(text.entries):
            words, found = mask_labelled(words, keep)
            text.entries[index] = when, who, words
            secrets |= found

    def written(title, text):
        return "\n\n".join([title, *(f"[{when}] {who}\n{mask_rest(words, secrets, keep)}" for when, who, words in text.entries)]) + "\n"

    folder = ratchet / "sessions" / f"{next(when for when, _, _ in main.entries if when)[:10]}-{session}"
    names = "".join(f"\n- helpers/{path.stem}.md{mask_rest(mask_labelled(described(path))[0], secrets, keep)}" for path in helpers)
    files = {folder / "session.md": written(f"# Session {session}\n\nFolder: {main.cwd}\nHelper agents: {len(helpers)}{names}", main).encode("utf-8")}
    files.update({folder / "helpers" / f"{path.stem}.md": written(f"# Helper agent {path.stem} of session {session}", text).encode("utf-8")
                  for path, text in helpers.items()})
    files.update({folder / "images" / name: data for name, data in images.items()})
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return f"saved: sessions/{folder.name} ({len(main.entries)} entries, {len(helpers)} helper agents, {len(images)} screenshots)"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(save(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")))
    except Exception as error:  # whatever went wrong: the agent has to know that it must write the full log
        print(f"not saved: {error if isinstance(error, NotSaved) else repr(error)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
