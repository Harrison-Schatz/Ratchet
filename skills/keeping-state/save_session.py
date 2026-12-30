"""Copy a Claude Code session to .ratchet/sessions/ and commit it there, on the branch ratchet-sessions.

usage: python save_session.py <.ratchet folder> [session id] [--push]      without an id: the session that runs this command

It copies the session's file and its folder with the helper agents and long results. Each file is cut in gzipped parts of about 5 MB,
<name>.000.gz, <name>.001.gz, and so on. A session grows at its end, so a save writes little more than its last part, and no part
reaches the 100 MB that git hosts refuse. The parts, joined, are the original, except that keys in a few well-known formats and
values like PASSWORD=... are hidden.
"""
import gzip
import os
import re
import sqlite3
import subprocess
import sys
import zlib
from pathlib import Path

PART, LONGEST_LINE = 5_000_000, 45_000_000
# In these files a new line is written as \n, so a key can follow the letter n.
KEY = re.compile(r"(?:\b|(?<=\\[nrt]))(?:(?:AT(?:ATT|CTT|BB)|gh[pousr]_|github_pat_|sk-|xox[a-z]-|AKIA|ASIA|eyJ(?=[\w\-]+\.))[\w\-=.]{16,}"
                 r"|[a-z]{2}_(?=[\w\-]*\d)(?=[\w\-]*[A-Z])[\w\-]{43}(?![\w\-]))")
LABELLED = re.compile(r"(?i)((?:password|passwd|secret|token|api_?key)(?:\\?[\"']){0,2}[ \t]*[:=][ \t]*(?:\\?[\"']){0,2})(?=[^\s\"']*\d)[^\s\"'\\]{8,}")


def mask(text):
    return LABELLED.sub(r"\1<masked>", KEY.sub("<masked>", text))


def whole(path):
    """Windows hides paths of 260 characters or more unless they start like this."""
    return Path("\\\\?\\" + os.path.abspath(path)) if os.name == "nt" else path


def files_in(folder):
    def stop(error):
        raise error

    for place, _, names in os.walk(folder, onerror=stop):
        yield from (Path(place) / name for name in names)


def copy_file(source, copy, spare):
    """Write the parts that differ. The time field in the header of each part holds a checksum of its original."""
    size = source.stat().st_size  # what comes later is for the next save
    copy.parent.mkdir(parents=True, exist_ok=True)
    number = 0
    with source.open("rb") as file:
        while file.tell() < size or number == 0:
            data = file.read(min(PART, size - file.tell()))
            data += file.readline(min(LONGEST_LINE, size - file.tell()))
            if not data and size:
                raise OSError(f"{source} became shorter during the save")
            part, checksum = copy.with_name(f"{copy.name}.{number:03}.gz"), zlib.crc32(data)
            if not part.exists() or part.read_bytes()[4:8] != checksum.to_bytes(4, "little"):
                words = mask(data.decode("utf-8", "surrogateescape"))
                spare.write_bytes(gzip.compress(words.encode("utf-8", "surrogateescape"), 6, mtime=checksum))
                os.replace(spare, part)
            number += 1
    while (part := copy.with_name(f"{copy.name}.{number:03}.gz")).exists():  # the file has become shorter
        part.unlink()
        number += 1


def git(copies, *args):
    # A git hook sets these for its own repository. And git's own clean-up may not run while another agent saves.
    env = {name: value for name, value in os.environ.items() if name not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR")}
    settings = "-c", "maintenance.auto=false", "-c", "gc.auto=0", "-c", "core.longpaths=true"
    done = subprocess.run(["git", f"--git-dir={copies / '.git'}", f"--work-tree={copies}", *settings, *args],
                          cwd=copies, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        raise OSError(f"git {args[0]}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def save(copies, session):
    projects = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    found = whole(projects).glob(f"*/{session}.jsonl") if re.fullmatch(r"[\w\-]+", session) else []
    source = max(found, key=lambda path: path.stat().st_mtime, default=None)
    if not source:
        raise OSError(f"no session file for '{session}' in {projects}")
    folder = source.with_suffix("")
    for path in [source, *(files_in(folder) if folder.is_dir() else [])]:
        copy_file(path, whole(copies) / path.relative_to(source.parent), copies / ".git" / "part.tmp")
    mine = "--", f"{session}[./]*"
    git(copies, "add", "-f", *mine)  # -f: also what the user's own ignore rules match
    if git(copies, "status", "--porcelain", *mine):
        git(copies, "commit", "-q", "-m", f"session {session}", *mine)


def push(copies):
    """First bring in what other computers have pushed."""
    if git(copies, "ls-remote", "--heads", "origin", "ratchet-sessions"):
        try:
            git(copies, "pull", "-q", "--no-rebase", "--no-edit", "--allow-unrelated-histories", "origin", "ratchet-sessions")
        except OSError:
            git(copies, "reset", "-q", "--merge")  # a half-finished merge would stop every later save
            raise
    git(copies, "gc", "-q")
    git(copies, "push", "-q", "origin", "HEAD:refs/heads/ratchet-sessions")


def main(copies, session):
    if not (copies / ".git").is_dir():
        sys.exit(f"not saved: {copies} is not a git repository of its own (keeping-state > The session copy > Turn it on)")
    try:
        # One save at a time in this folder; the lock goes away with its process.
        lock = sqlite3.connect(copies / ".git" / "save_session.lock", timeout=500, isolation_level=None)
        lock.execute("BEGIN EXCLUSIVE")
        save(copies, session)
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
    main(Path(words[0]).absolute() / "sessions", words[1] if len(words) > 1 else os.environ.get("CLAUDE_CODE_SESSION_ID", ""))
