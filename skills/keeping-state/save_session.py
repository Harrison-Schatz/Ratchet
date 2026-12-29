"""Copy a Claude Code session to .ratchet/sessions/: its file, and its folder with the helper agents and long results.

usage: python save_session.py <.ratchet folder> [session id]      without an id: the session that runs this command

The copy is the original, except that keys in a few well-known formats and values like PASSWORD=... are hidden.
"""
import os
import re
import sys
from pathlib import Path

KEY = re.compile(r"\bAT(?:ATT|CTT|BB)[\w\-=]{16,}|\b(?:gh[pousr]|github_pat)_\w{20,}|\bsk-[\w\-]{20,}|\bxox[a-z]-[\w\-]{10,}"
                 r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|\beyJ[\w\-]{8,}\.[\w\-]{8,}[\w.\-]*"
                 r"|(?:\b|(?<=\\[a-z]))[a-z]{2}_(?=[\w\-]*\d)(?=[\w\-]*[A-Z])[\w\-]{43}(?![\w\-])")
LABELLED = re.compile(r"(?i)((?:password|passwd|secret|token|api_?key)[\\\"']{0,4}[ \t]*[:=][ \t]*[\\\"']{0,4})(?=[^\s\"']*\d)[^\s\"'\\]{8,}")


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
        copy = ratchet / "sessions" / path.relative_to(source.parent)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(mask(path.read_bytes().decode("utf-8", "surrogateescape")).encode("utf-8", "surrogateescape"))
    return f"saved: sessions/{session}.jsonl and {len(files) - 1} files in sessions/{session}/"


if __name__ == "__main__":
    try:
        print(save(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")))
    except OSError as error:
        sys.exit(f"not saved: {error}")
