"""Print each Critical and Important finding in the review records of all repos in this folder, one line for each."""
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SEVERITY = r"(Critical|Important|Minor)"
ID = r"[A-Z][\w-]*\d"
SEVERITY_HEADING = re.compile(rf"[#*\s]*{SEVERITY}(?: findings)?[\W\d]*$", re.I)
SEVERITY_ITEM = re.compile(
    rf"(?:\d+[.)]|[-*#])\W*(?:(?:{ID}|Finding \d+)\W*)?(?:\d+[.)]\s*)?{SEVERITY}(?:[\s—:,|*)-]|\.\s)+(.+)", re.I)
TABLE_ROW = re.compile(rf"\|[^|]*\|[^|]*\b{SEVERITY}\b[^|]*\|\s*(.+)", re.I)
FORMS = [re.compile(form) for form in (
    r"#{3,4}", r"\d+[.)]", r"[-*]?\s*\*\*", rf"r?{ID}[.:]\s", rf"[-*]\s*{ID}\W", r"[-*]\s*`?[\w./-]+\.[a-z0-9]{2,5}\b")]
PLAIN_BULLET = re.compile(r"[-*]\s")
NONE = re.compile(r"\W*none\b(?! of)", re.I)


@dataclass
class Finding:
    line: int
    severity: str
    title: str
    why: str = ""


def read(text):
    found, current, heading, section_form = [], None, None, None
    for number, line in enumerate(text.splitlines(), 1):
        form = next((f for f in FORMS if f.match(line)), None)
        if match := SEVERITY_HEADING.match(line):
            heading, current, section_form = match[1].title(), None, None
            continue
        if match := SEVERITY_ITEM.match(line) or TABLE_ROW.match(line):
            severity, title = match[1].title(), match[2]
        elif heading and (form and form == section_form if current else form or PLAIN_BULLET.match(line)):
            severity, title, section_form = heading, line, form
        elif re.match(r"#{1,3} ", line):
            heading = current = None
            continue
        else:
            if current and "→ disposition:" not in line:
                current.why = f"{current.why} {line.strip()}".strip()
            continue
        current = None if NONE.match(title) else Finding(number, severity, title.strip("-*# "))
        if current:
            found.append(current)
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    records = sorted(Path().glob("*/.ratchet/review/*.md"))
    if not records:
        sys.exit(f"no review files in the repos of {Path.cwd()}")
    total = 0
    for record in records:
        serious = [f for f in read(record.read_text("utf-8", "replace")) if f.severity in ("Critical", "Important")]
        total += len(serious)
        if serious:
            print(record.as_posix())
        for f in serious:
            print(f"  {f.line} {f.severity[0]} {f.title[:210]} ~ {f.why[:110]}")
    print(f"{total} findings, {len(records)} review files, {len({r.parts[-4] for r in records})} repos")


if __name__ == "__main__":
    main()
