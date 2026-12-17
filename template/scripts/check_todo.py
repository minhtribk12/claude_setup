"""Reject a to-do marker that names no ticket.

Usage: check_todo.py [FILE...]. With no files it checks every file git knows, except markdown.
"""

import re
import subprocess
import sys
from pathlib import Path

TICKET = r"\([A-Z][A-Z0-9]*-\d+\): "
# Capital markers count anywhere; "todo" and "fixme" in any case count only after a "#",
# so a name like todo_items or a string like "todo list" passes.
MARKER = re.compile(
    rf"\b(?:FIXME|HACK|XXX|TODO(?!{TICKET}))\b"
    rf"|\x23.*?\b(?i:todo|fixme)\b(?!(?<=TODO){TICKET})"
)


def repo_files() -> list[str]:
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    return [path for path in listed.stdout.split("\0") if path and not path.endswith(".md")]


def bare_markers(path: Path) -> list[str]:
    # This file names the markers; a missing, binary or unreadable file has none to report.
    if path.resolve() == Path(__file__).resolve() or not path.is_file():
        return []
    try:
        data = path.read_bytes()
    except OSError:
        return []
    if b"\0" in data:
        return []
    lines = data.decode("utf-8", errors="replace").splitlines()
    return [f"{path}:{n}: {line.strip()}" for n, line in enumerate(lines, 1) if MARKER.search(line)]


def main(paths: list[str]) -> int:
    failures = [found for path in paths or repo_files() for found in bare_markers(Path(path))]
    if failures:
        sys.stderr.write("\n".join(failures) + "\nWrite it as: TODO(KEY-123): what\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
