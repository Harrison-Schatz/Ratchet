"""Save a Claude Code session in .ratchet/sessions/: its text, its helper agents' sessions and its screenshots.

usage: python save_session.py <.ratchet folder> [session id]      without an id: the session that runs this command

Hides the secrets that it can recognize: a password with its label, a known key format, a long random string.
It cannot recognize a password that stands alone, or anything in a screenshot.
Leaves out what Claude Code adds around the conversation: hook results, tool lists, reminders, settings.
"""
import base64
import datetime
import hashlib
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path


class NotSaved(Exception):
    pass


# ---- the mask

# SECRET_NAME, COOKIE_PREFIX and the like name something; they do not hold a secret.
TAIL = r"(?![\w\-]{0,40}(?:name|header|prefix|file|path)\b)[\w\-]{0,40}"
LABEL = (r"(?:pass(?:word|wd|phrase|code)|(?<=[_\-\"'&?;$])(?!(?<=proxy_)pass[\s\"'])pass(?![a-z])|\bpass(?=\s*=)"
         r"|(?-i:\bpass)(?=:\s*[\"'])|(?m:^[ \t]*)(?-i:pass)(?=:[ \t])|\bpw(?=\s*[:=])|pwd|secret|credentials?|connection[_\- ]?string"
         r"|(?:api|access|private|signing|encryption|account)[_\- ]?key)" + TAIL)
TOKEN_LABEL = r"(?:token|cookie|authorization|auth(?!or))" + TAIL
ANY_LABEL = r"(?:token|cookie|auth(?!or)|bearer|basic|session|key(?!board|word))" + TAIL

CLOSE = r"[?\"'`*\\\]>]{0,20}"
SET = (r"(?:\s*\[[^\]\n]{1,30}\]){0,3}\s*(?::\s*str(?:ing)?\s*=|:=|=>|[!=]={1,2}|[:=→])[*_]*\s*"
       r"(?:(?:[|>][+\-]?|```\w*)[ \t]*\n\s*)?(?:[bfrun@](?=[\"'`]))?[\[(]?")
OPEN = r"[\"'`*\\(]{0,20}"
# In quotes: to the closing quote, which has as many backslashes as the opening one. Without: to the next space or quote.
QUOTED = r"(?P<esc>\\{0,15})(?P<quote>[\"'`])((?:(?!(?<!\\)(?P=esc)(?P=quote))[^\n]){4,200})(?=(?<!\\)(?P=esc)(?P=quote))"
START = r"(?!!\[screenshot\]|<masked|(?<=[\"'`])[,;:)\]}])"
PIECE = r"(?:[^\s\"'`;,<>|)\\]|(?:[;,>|)\\]|<(?!/))+(?=[^\s\"'`;,<>|)\\]))"
SECRET = rf"(?:{QUOTED}|{OPEN}({START}{PIECE}{{4,}}))"

KNOWN_FORMAT = re.compile(
    r"\bAT(?:ATT|CTT|BB)[\w\-=]{16,}"
    r"|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_\w{20,}|\bglpat-[\w\-]{20,}"
    r"|\bsk-[\w\-]{20,}|\bhf_[A-Za-z0-9]{30,}"
    r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|\bAIza[\w\-]{30,}|\bGOCSPX-[\w\-]{20,}|\bya29\.[\w\-]{20,}"
    r"|\bxox[abeprs]-[A-Za-z0-9\-]{10,}|\bhooks\.slack\.com/services/[\w/]+"
    r"|\b[srp]k_(?:live|test)_\w{16,}|\bwhsec_\w{20,}|\bpk_\d+_\w{20,}|\bpat-\w{2,4}-[0-9a-f\-]{36}"
    r"|\bnpm_\w{30,}|\bpypi-[\w\-]{50,}|\bSG\.[\w\-]{16,}\.[\w\-]{16,}|\bshpat_\w{32}|\bdapi[0-9a-f]{32}"
    r"|8Q~[\w~.\-]{30,}|\b[a-z2-7]{52}\b"
    r"|\beyJ[\w\-]{8,}\.[\w\-]{8,}(?:\.[\w\-]*)?")
PRIVATE_KEY = re.compile(r"-----BEGIN[ A-Z]*PRIVATE KEY-----(?=.{0,200}?[A-Za-z0-9+/]{40}).*?(?:-----END[ A-Z]*PRIVATE KEY-----|\Z)", re.S)
LONG = re.compile(r"[\w+=~%\-]{16,}")
LONG_BASE64 = re.compile(r"(?<![\w+/])[A-Za-z0-9+/]{40,}={0,2}")
HARMLESS = re.compile(r"(?i)(?:pass(?:ed)?|fail(?:ed|ure)?|errors?|ok|skip(?:ped)?|xfail|xpass|true|false|null|none|undefined"
                      r"|required|optional|missing|invalid|empty|string|SecretStr|\d+/\d+)\W*")
COMMIT = re.compile(r"\W?[0-9a-f]{7,12}\W*")
NAME = re.compile(r"[a-z][a-z0-9]*(?:[._\-][a-z][a-z0-9]*)+(?:[_\-]\d{1,2})?")


def has_letters_and_digits(value):
    return any(c.isdigit() for c in value) and any(c.isalpha() for c in value)


def is_restless(value, share=0.25):
    """Random text changes often between digits, small and capital letters. Words, paths and dates do not."""
    kinds = ["digit" if c.isdigit() else "small" if c.islower() else "capital" for c in value if c.isalnum()]
    return sum(a != b for a, b in zip(kinds, kinds[1:])) >= share * (len(kinds) - 1)


def looks_random(value, share=0.25):
    return has_letters_and_digits(value) and is_restless(value, share)


def is_no_word(value):
    return not re.fullmatch(r"[A-Za-z'\-]+[.:!?]*", value)


def always(value):
    return True


# (pattern whose last group is the secret, which values it takes). The narrow ones come first.
LABELLED = [(re.compile(pattern), takes) for pattern, takes in (
    (r"(?i)\b[a-z][a-z0-9+.\-]{1,20}://[^\s:/\"'<>]{0,80}:(?!\d{1,5}/)([^\s\"'`]{1,300})(?=@[^\s@/])", always),
    (r"(?i)[?&](?:sig|signature|token|key|api_?key|code|secret|password|access_token)=([^&\s\"'<>]{6,})", always),
    (r"\s(?:-u|--user)[\s=]+[\"']?[^\s:\"']{1,80}:(?!\d+\b)([^\s\"']{3,})", always),
    (r"\bcurl\b[^|;]{0,300}?\s-u\s*[\"']?[^\s\"']{1,80}?:([^\s\"']{3,})", always),
    (r"\b(?:mysql\w*|mariadb)\s[^\n|;]{0,200}?\s-p[\"']?([^\s\"']{3,})", always),
    (r"\b(?:docker login|sqlcmd|bcp|redis-cli|az login|sshpass)\b[^\n|;]{0,200}?\s-[pPa]\s*[\"']?([^\s\"']{3,})", always),
    (rf"(?i)ConvertTo-SecureString\s+(?:-(?:String|AsPlainText|Force)\s+)*{QUOTED}", always),
    (rf"(?i)\b(?:auth\s*=\s*|HTTPBasicAuth|NetworkCredential)\(\s*[\"'][^\"'\n]*[\"']\s*,\s*{QUOTED}", always),
    (r"(?i)\b(?:bearer|basic)\s+([A-Za-z0-9+/._\-=]{16,})", has_letters_and_digits),
    (rf"(?i){LABEL}[^\n]{{0,80}}?\.(?:fill|type|pressSequentially|send_keys)\(\s*{QUOTED}", always),
    (rf"(?i){LABEL}[\"'`\])]+\s*,\s*{QUOTED}", is_no_word),
    (rf"(?i){LABEL}(?:[^{{}}]{{0,60}}\{{)?[^{{}}]{{0,120}}?\b(?:value|text|default)[\"'\\]*\s*[:=]\s*{SECRET}", always),
    (rf"(?i)(?:set|check|verify|hash)_?{LABEL}\(\s*{QUOTED}", always),
    (rf"(?i){LABEL}[^\n|;]{{0,120}}?\s(?:--body|--value|-b)[\s=]+{SECRET}", always),
    (rf"(?i){LABEL}[^\"\n]{{0,80}}\?[\"\\]+\s*=\s*{QUOTED}", lambda v: is_no_word(v) and (" " not in v or has_letters_and_digits(v))),
    (rf"(?i){LABEL}{CLOSE}\s*[:=][ \t]*[*`]*[\w.@\-]{{2,40}}`?[ \t]+/[ \t]+{SECRET}", is_no_word),
    (rf"(?i){LABEL}[*`]*\s*(?:\([^()\n]{{1,40}}\)|for\s[^\n:=]{{1,40}}?)[*`]*\s*(?::|\bis\b)[*`]*[ \t]*{SECRET}", is_no_word),
    (rf"(?i){LABEL}{CLOSE}(?:{SET}|\s+(?:(?:is|was)\s+)?){QUOTED}", always),
    (rf"(?im)^[ \t+\-]{{0,40}}(?:(?:export|set|env|arg)\s+|\d+[\s→]+)?[\w.\-$:]{{0,60}}?{LABEL}[ \t]*[:=][ \t]*(?!{QUOTED}){START}(\S{{4,}})", always),
    (rf"(?i)(?:{LABEL}{CLOSE}{SET}|<[\w:]*{LABEL}>){SECRET}", always),
    (rf"(?i)(?<![\w\-])--?[\w\-]{{0,40}}?{LABEL}\s+(?!--|-[a-z]+(?:[\s=]|$))[\"'`(]*{START}([^\s\"'`]{{4,}})", always),
    (rf"(?i){LABEL}[*`_]*(?:[ \t]+\|[ \t]+|[ \t]*</t[dh]>\s*<t[dh][^>]*>){SECRET}", is_no_word),
    (rf"(?i){LABEL}{CLOSE}(?:\s+(?:for\s+\S+\s+)?(?:is|was|are|should be|(?:changed|set|reset)\s+to)(?:\s+now)?:?\s+|[ \t]+(?!--|-[a-z]+(?:[\s=]|$)))(?![}})\]]){SECRET}", is_no_word),
    (rf"(?i){TOKEN_LABEL}{CLOSE}{SET}{OPEN}({START}{PIECE}{{8,}})", lambda v: has_letters_and_digits(v) or len(v) >= 20 and is_restless(v)),
    (rf"(?i){ANY_LABEL}{CLOSE}(?:\s*(?:=>|[:=])\s*|[ \t]+){OPEN}({START}{PIECE}{{8,}})", lambda v: looks_random(v) and not COMMIT.fullmatch(v)),
)]


def is_an_id(value, keep):
    return re.sub(r"^(?:\w+=)?(?:agent-|\d{4}-\d\d-\d\d-)?", "", value.strip(".,:;)")) in keep


def forms(secret):
    """What to hide in the whole session after this secret was seen once. Not a name in the code, a path or a short word."""
    for value in {secret, re.split(r"[;,<>|)\\&]", secret)[0]}:
        value = value.strip(".:,")
        if (len(value) >= 8 and has_letters_and_digits(value) and not re.search(r"\\|\s|://", value) and not NAME.fullmatch(value)
                and not COMMIT.fullmatch(value) and (is_restless(value) or not re.search(r"[(){}\[\]/]|^\$", value))):
            yield from (value, urllib.parse.quote(value, safe="", errors="replace"), json.dumps(value)[1:-1])


def mask_labelled(text, keep=frozenset()):
    """The text without the secrets that have a label or a known format, and the ones to hide in the whole session."""
    found = set()

    def hide(match, takes):
        secret = match[match.lastindex]
        start, end = (place - match.start() for place in match.span(match.lastindex))
        if not takes(secret) or HARMLESS.fullmatch(secret) or is_an_id(secret, keep):
            return match[0]
        after = match.end(match.lastindex)
        if re.match(r"\(?[0-9a-f]{7,12}[\])].?$", secret + match.string[after:after + 1]):  # git commit prints [branch 9ff5c9c]
            return match[0]
        if re.fullmatch(r"[A-Z]?[a-z']+[.:!?]*", secret) and re.search(r"[:=]\s*\n\s*$", match[0][:start]):  # the next line begins with a word
            return match[0]
        found.update(forms(secret))
        return match[0][:start] + "<masked>" + match[0][end:]

    text = PRIVATE_KEY.sub("<masked private key>", text)
    text = KNOWN_FORMAT.sub("<masked>", text)
    for pattern, takes in LABELLED:
        text = pattern.sub(lambda match: hide(match, takes), text)
    return text, found


def mask_rest(text, secrets, keep=frozenset()):
    def cut(match, share=0.25):
        if not looks_random(match[0], share) or is_an_id(match[0], keep):
            return match[0]
        return "<masked>" if any(secret in match[0] for secret in secrets) else match[0][:8] + "..."

    text = LONG.sub(cut, LONG_BASE64.sub(lambda match: cut(match, 0.45), text))
    for secret in sorted(secrets, key=len, reverse=True):
        text = text.replace(secret, "<masked>")
    return text


# ---- the session file

class Text:
    """One session file, the main one or a helper's, as a list of (time, who, words)."""

    def __init__(self, path, outputs, images, to_images):
        self.outputs, self.images, self.to_images = outputs, images, to_images
        self.entries, self.names, self.results = [], {}, 0
        lines = path.read_text("utf-8", "replace").rstrip("\n").split("\n")
        for number, line in enumerate(lines, 1):
            try:
                entry = json.loads(line)
            except ValueError:
                if number < len(lines):  # the last line can be half-written: Claude Code is at work
                    self.add("", "UNREADABLE LINE", line)
                continue
            self.read(entry)
        if len(lines) > 4 and not self.entries:
            raise NotSaved(f"no messages found in {path}; did its format change?")

    def read(self, entry):
        if not isinstance(entry, dict):
            return
        when, kind, message = entry.get("timestamp") or "", entry.get("type"), entry.get("message")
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
                self.names[block.get("id")] = block.get("name")
                given = block.get("input")
                given = given.items() if isinstance(given, dict) else [("input", given)]
                self.add(when, f"CALL {block.get('name')}", "\n".join(
                    f"{name}: {value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}" for name, value in given) or "(no input)")
            elif kind == "tool_result":
                self.results += 1
                name = self.names.get(block.get("tool_use_id"), "?")
                self.add(when, f"RESULT {name}{' (error)' if block.get('is_error') else ''}",
                         self.complete(self.words(block.get("content"))).strip() or "(no output)")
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
        try:
            data = base64.b64decode(source["data"])
        except ValueError:
            return "[a screenshot that cannot be read]"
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
    try:
        return datetime.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return when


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
    date = next((when[:10] for when, _, _ in main.entries if re.match(r"\d{4}-\d\d-\d\d", when)), None)
    if not date:
        raise NotSaved(f"no messages found in {source}; did its format change?")
    helpers = {path: Text(path, own / "tool-results", images, "../images/") for path in sorted((own / "subagents").rglob("agent-*.jsonl"))}
    texts = (main, *helpers.values())
    if sum(len(text.names) for text in texts) > 4 and not any(text.results for text in texts):
        raise NotSaved(f"no results found in {source}; did its format change?")

    # Ids of sessions and helpers look like secrets, and a reader needs them.
    keep = {path.stem.replace("agent-", "", 1) for path in (*helpers, *projects.glob("*/*.jsonl"))}
    keep |= {folder.name[11:] for folder in ratchet.glob("sessions/*")}

    secrets = set()
    for text in texts:
        for index, (when, who, words) in enumerate(text.entries):
            words, found = mask_labelled(words, keep)
            text.entries[index] = when, who, words
            secrets |= found

    def written(title, text):
        entries = (f"[{when}] {who}\n{mask_rest(words, secrets, keep)}" for when, who, words in text.entries)
        return ("\n\n".join([title, *entries]) + "\n").encode("utf-8", "backslashreplace")

    folder = ratchet / "sessions" / f"{date}-{session}"
    names = "".join(f"\n- helpers/{path.stem}.md{mask_rest(mask_labelled(described(path))[0], secrets, keep)}" for path in helpers)
    files = {folder / "session.md": written(f"# Session {session}\n\nHelper agents: {len(helpers)}{names}", main)}
    files.update({folder / "helpers" / f"{path.stem}.md": written(f"# Helper agent {path.stem} of session {session}", text)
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
        print(f"not saved: {error if isinstance(error, (NotSaved, OSError)) else type(error).__name__}")  # another error can hold a secret
        sys.exit(1)


if __name__ == "__main__":
    main()
