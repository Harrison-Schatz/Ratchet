"""Copy a Claude Code session to .ratchet/sessions/ and commit it there, on the branch ratchet-sessions.

usage: python save_session.py <.ratchet folder> [session id] [--push]      without an id: the session that runs this command

It copies the session's file and its folder with the helper agents and long results. Each file is cut in gzipped parts of about 5 MB,
<name>.000.gz, <name>.001.gz, and so on. A session only grows at its end, so a save writes only its last part again, and no part
reaches the 100 MB that git hosts refuse. The parts, joined, are the original, except that keys in a few well-known formats and
values like PASSWORD=... are hidden.
"""
import gzip
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PART, LONGEST_LINE = 5_000_000, 45_000_000
# In these files a new line is written as \n, so a key can follow the letter n.
KEY = re.compile(r"(?:\b|(?<=\\[nrt]))(?:(?:AT(?:ATT|CTT|BB)|gh[pousr]_|github_pat_|sk-|xox[a-z]-|AKIA|ASIA|eyJ(?=[\w\-]+\.))[\w\-=.]{16,}"
                 r"|[a-z]{2}_(?=[\w\-]*\d)(?=[\w\-]*[A-Z])[\w\-]{43}(?![\w\-]))")
LABELLED = re.compile(r"(?i)((?:password|passwd|secret|token|api_?key)(?:\\?[\"']){0,2}[ \t]*[:=][ \t]*(?:\\?[\"']){0,2})(?=[^\s\"']*\d)[^\s\"'\\]{8,}")


def mask(text):
    return LABELLED.sub(r"\1<masked>", KEY.sub("<masked>", text))


def copy_file(source, copy):
    def part(number):
        return copy.with_name(f"{copy.name}.{number:03}.gz")

    changed = source.stat().st_mtime_ns
    if part(0).exists() and part(0).stat().st_mtime_ns == changed:
        return
    copy.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as file:
        number = 0
        while (data := file.read(PART) + file.readline(LONGEST_LINE)) or number == 0:
            if not part(number + 1).exists():
                words = mask(data.decode("utf-8", "surrogateescape"))
                part(number).write_bytes(gzip.compress(words.encode("utf-8", "surrogateescape"), 6, mtime=0))
            number += 1
    os.utime(part(0), ns=(changed, changed))


def git(folder, *args):
    for _ in range(120):
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode == 0:
            return done.stdout.strip()
        if not re.search("lock|already running", done.stderr):
            break
        time.sleep(0.5)  # another agent saves in this folder
    raise OSError(f"git {args[0]}: {(done.stderr or done.stdout).strip()}")


def save(ratchet, session):
    projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    source = next(projects.glob(f"*/{session}.jsonl"), None) if re.fullmatch(r"[\w\-]+", session) else None
    if not source:
        raise OSError(f"no session file for '{session}' in {projects}")
    copies = ratchet / "sessions"
    if not (copies / ".git").exists():
        raise OSError(f"{copies} is not a git repository of its own (keeping-state > The session copy > Turn it on)")
    for path in [source, *(path for path in source.with_suffix("").rglob("*") if path.is_file())]:
        copy_file(path, copies / path.relative_to(source.parent))
    mine = "--", f"{session}[./]*"
    git(copies, "add", *mine)
    if git(copies, "status", "--porcelain", *mine):
        git(copies, "commit", "-q", "-m", f"session {session}", *mine)
    return f"saved: sessions/{session}.jsonl"


def push(copies):
    if not git(copies, "remote"):
        return "no remote, so the copy is only on this computer"
    git(copies, "gc", "-q")
    git(copies, "push", "-q", "origin", "HEAD")
    return "pushed"


if __name__ == "__main__":
    words = [word for word in sys.argv[1:] if word != "--push"]
    try:
        print(save(Path(words[0]), words[1] if len(words) > 1 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")))
    except OSError as error:
        sys.exit(f"not saved: {error}")
    if "--push" in sys.argv:
        try:
            print(push(Path(words[0]) / "sessions"))
        except OSError as error:
            sys.exit(f"not pushed: {error}")
