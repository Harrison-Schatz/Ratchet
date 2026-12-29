"""Save a Claude Code session in .ratchet/sessions/: its text, its helper agents' sessions and its screenshots.

usage: python save_session.py <.ratchet folder> [session id]      without an id: the session that runs this command

Hides only keys in a well-known format and values like PASSWORD=...; anything else stays readable.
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


KEY = re.compile(r"\bAT(?:ATT|CTT|BB)[\w\-=]{16,}|\b(?:gh[pousr]|github_pat)_\w{20,}|\bsk-[\w\-]{20,}|\bxox[a-z]-[\w\-]{10,}"
                 r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\beyJ[\w\-]{8,}\.[\w\-]{8,}[\w.\-]*"
                 r"|(?:\b|(?<=\\[a-z]))[a-z]{2}_(?=[\w\-]*\d)(?=[\w\-]*[A-Z])[\w\-]{43}(?![\w\-])")
LABELLED = re.compile(r"(?i)((?:password|passwd|secret|token|api_?key)[\\\"']{0,4}[ \t]*[:=][ \t]*[\\\"']{0,4})(?=[^\s\"']*\d)[^\s\"'\\]{8,}")


def mask(text):
    return LABELLED.sub(r"\1<masked>", KEY.sub("<masked>", text))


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
            self.entries.append((local(when), who, mask(words.strip())))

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
        return ": " + mask(json.loads(helper.with_suffix(".meta.json").read_text("utf-8"))["description"])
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

    def written(title, text):
        entries = (f"[{when}] {who}\n{words}" for when, who, words in text.entries)
        return ("\n\n".join([title, *entries]) + "\n").encode("utf-8", "backslashreplace")

    folder = ratchet / "sessions" / f"{date}-{session}"
    names = "".join(f"\n- helpers/{path.stem}.md{described(path)}" for path in helpers)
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
