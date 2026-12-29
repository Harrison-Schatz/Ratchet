"""Copy a Claude Code session to .ratchet/sessions/: its file, and its folder with the helper agents and long results.

usage: python save_session.py <.ratchet folder> [session id]      without an id: the session that runs this command

Each copy is gzipped, because git hosts refuse files over 100 MB. It is the original, except that keys in a few well-known formats and values like PASSWORD=... are hidden.
"""
import gzip
import os
import re
import sys
from pathlib import Path

# In these files a new line is written as \n, so a key can follow the letter n.
KEY = re.compile(r"(?:\b|(?<=\\[nrt]))(?:(?:AT(?:ATT|CTT|BB)|gh[pousr]_|github_pat_|sk-|xox[a-z]-|AKIA|ASIA|eyJ(?=[\w\-]+\.))[\w\-=.]{16,}"
                 r"|[a-z]{2}_(?=[\w\-]*\d)(?=[\w\-]*[A-Z])[\w\-]{43}(?![\w\-]))")
LABELLED = re.compile(r"(?i)((?:password|passwd|secret|token|api_?key)(?:\\?[\"']){0,2}[ \t]*[:=][ \t]*(?:\\?[\"']){0,2})(?=[^\s\"']*\d)[^\s\"'\\]{8,}")


def mask(text):
    return LABELLED.sub(r"\1<masked>", KEY.sub("<masked>", text))


def save(ratchet, session):
    projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    source = next(projects.glob(f"*/{session}.jsonl"), None) if re.fullmatch(r"[\w\-]+", session) else None
    if not source:
        raise OSError(f"no session file for '{session}' in {projects}")
    if not ratchet.is_dir():
        raise OSError(f"no folder {ratchet}")
    files = [source, *(path for path in source.with_suffix("").rglob("*") if path.is_file())]
    for path in files:
        copy = ratchet / "sessions" / f"{path.relative_to(source.parent)}.gz"
        copy.parent.mkdir(parents=True, exist_ok=True)
        words = mask(path.read_bytes().decode("utf-8", "surrogateescape"))
        copy.write_bytes(gzip.compress(words.encode("utf-8", "surrogateescape"), 6, mtime=0))
    return f"saved: sessions/{session}.jsonl.gz and {len(files) - 1} files in sessions/{session}/"


if __name__ == "__main__":
    try:
        print(save(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")))
    except OSError as error:
        sys.exit(f"not saved: {error}")
