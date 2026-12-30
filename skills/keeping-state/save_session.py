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
import sqlite3
import subprocess
import sys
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

    now = source.stat()  # what comes after this moment is for the next save
    if part(0).exists() and part(0).stat().st_mtime_ns == now.st_mtime_ns:
        return
    copy.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as file:
        number = 0
        while file.tell() < now.st_size or number == 0:
            data = file.read(min(PART, now.st_size - file.tell()))
            data += file.readline(min(LONGEST_LINE, now.st_size - file.tell()))
            if not part(number + 1).exists():
                words = mask(data.decode("utf-8", "surrogateescape"))
                part(number).write_bytes(gzip.compress(words.encode("utf-8", "surrogateescape"), 6, mtime=0))
            number += 1
    os.utime(part(0), ns=(now.st_mtime_ns, now.st_mtime_ns))


def git(folder, *args):
    done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise OSError(f"git {args[0]}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def save(ratchet, session):
    projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    source = next(projects.glob(f"*/{session}.jsonl"), None) if re.fullmatch(r"[\w\-]+", session) else None
    if not source:
        raise OSError(f"no session file for '{session}' in {projects}")
    copies = ratchet / "sessions"
    for path in [source, *(path for path in source.with_suffix("").rglob("*") if path.is_file())]:
        copy_file(path, copies / path.relative_to(source.parent))
    mine = "--", f"{session}[./]*"
    git(copies, "add", *mine)
    if git(copies, "status", "--porcelain", *mine):
        git(copies, "-c", "gc.auto=300", "commit", "-q", "-m", f"session {session}", *mine)


def push(copies):
    try:
        git(copies, "push", "-q", "origin", "ratchet-sessions")
    except OSError:  # another computer has pushed
        git(copies, "pull", "-q", "--no-rebase", "--no-edit", "origin", "ratchet-sessions")
        git(copies, "push", "-q", "origin", "ratchet-sessions")


def main(ratchet, session):
    copies = ratchet / "sessions"
    if not (copies / ".git").is_dir():
        sys.exit(f"not saved: {copies} is not a git repository of its own (keeping-state > The session copy > Turn it on)")
    try:
        # One save at a time in this folder; the lock goes away with its process.
        lock = sqlite3.connect(copies / ".git" / "save_session.lock", timeout=500, isolation_level=None)
        lock.execute("BEGIN EXCLUSIVE")
        save(ratchet, session)
    except (OSError, sqlite3.Error) as error:
        sys.exit(f"not saved: {error}")
    print(f"saved: sessions/{session}.jsonl")
    if "--push" in sys.argv:
        try:
            if git(copies, "remote"):
                push(copies)
                print("pushed")
            else:
                print("no remote, so the copy is only on this computer")
        except OSError as error:
            sys.exit(f"not pushed: {error}")


if __name__ == "__main__":
    words = [word for word in sys.argv[1:] if word != "--push"]
    main(Path(words[0]), words[1] if len(words) > 1 else os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
