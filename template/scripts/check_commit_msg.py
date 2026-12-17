"""Reject a commit message that credits or names an AI assistant. Usage: check_commit_msg.py FILE"""

import re
import sys
from pathlib import Path

# File and folder names are allowed: "docs: update CLAUDE.md" is an ordinary subject.
ALLOWED_NAMES = re.compile(r"\bCLAUDE(\.local)?\.md\b|(?<!\w)\.claude\b(/\S*)?")
CREDIT_VERB = r"(generated|written|created|authored|produced|made|assisted)"
FORBIDDEN = re.compile(
    # A credit trailer, whoever it names.
    r"^\s*(co-authored|assisted|generated)-by\s*:"
    r"|\b(claude|anthropic)\b"
    r"|\bAI[\s-]+assistant"
    # A line that opens with the credit, whatever tool it names.
    r"|^\W*generated\s+(with|by)\b"
    # The credit inside a line counts only when it names AI: "generated with matplotlib" is fine.
    rf"|\b{CREDIT_VERB}\s+(with|by)\s+((an?|the)\s+)?(AI|LLM)\b",
    re.IGNORECASE,
)
# Below this line a verbose commit shows the diff, which is not part of the message.
SCISSORS = "# ------------------------ >8 ------------------------"


def main(message_file: str) -> int:
    text = Path(message_file).read_text(encoding="utf-8", errors="replace")
    lines = text.split(SCISSORS)[0].splitlines()
    # Lines starting with "#" are git's own hints, not part of the message.
    failures = [
        line
        for line in lines
        if not line.startswith("#") and FORBIDDEN.search(ALLOWED_NAMES.sub("", line))
    ]
    if failures:
        sys.stderr.write("Remove from the commit message:\n" + "\n".join(failures) + "\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
