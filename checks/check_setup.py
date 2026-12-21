"""Check the form of the staged setup. Exit 0 when every check passes.

Usage: python3 checks/check_setup.py
Checks form only (size, frontmatter, JSON, names). Whether an agent follows
the files is measured after the sync, not here.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
TEMPLATE = ROOT / "template"
MAX_CLAUDE_LINES = 200
MAX_SKILL_LINES = 500
MAX_DESCRIPTION_CHARS = 1536
EMPHASIS = re.compile(r"\b(NEVER|ALWAYS|MUST|CRITICAL|IMPORTANT|PROACTIVELY|IMMEDIATELY)\b")
# Files written for this setup. Third-party files kept unchanged are exempt.
OWN_SKILLS = ("review-loop", "plan-review", "handoff", "orchestrate", "deep-review", "design-component", "design-review", "grilling", "propose-fix", "requirement-review", "bmad-team", "gsd-phase")
BACKTICKED_NAME = re.compile(r"`([a-z][a-z0-9-]*(?::[a-z0-9-]+)?)`")
# Backticked words in src/CLAUDE.md that are git words or sample text, not skills.
NOT_SKILLS = frozenset({"status", "diff", "log", "branch", "add", "commit", "rebase", "push", "merge", "main", "master", "abc123", "file:line"})
# Skills named in src/CLAUDE.md that live in another repo and are linked into ~/.claude/skills.
EXTERNAL_SKILLS = frozenset({"evaluate"})
AGENT_NAME = re.compile(r"`((?:[a-z]+-)*(?:reviewer|worker|validator|optimizer|architect|manager|owner|designer)|analyst|planner)`")


def frontmatter(path: Path) -> dict[str, str] | None:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fields: dict[str, str] = {}
    key = ""
    for line in text[4:end].splitlines():
        match = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip().strip("\"'")
        elif key and line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def own_files() -> list[Path]:
    files = [SRC / "CLAUDE.md", *sorted((SRC / "rules").glob("*.md")), *sorted((SRC / "output-styles").glob("*.md"))]
    files += [SRC / "skills" / name / "SKILL.md" for name in OWN_SKILLS]
    files += [SRC / "skills" / "orchestrate" / "ledger.md"]
    files += [*sorted((SRC / "agents").glob("*.md")), *sorted((SRC / "commands").glob("*.md"))]
    files += [TEMPLATE / "CLAUDE.md"]
    return files


def check_own_files(errors: list[str]) -> None:
    for path in own_files():
        if not path.exists():
            errors.append(f"missing: {path.relative_to(ROOT)}")
            continue
        text = path.read_text(encoding="utf-8")
        for word in sorted(set(EMPHASIS.findall(text))):
            errors.append(f"{path.relative_to(ROOT)}: emphasis capital '{word}'")
    claude_lines = len((SRC / "CLAUDE.md").read_text(encoding="utf-8").splitlines())
    if claude_lines > MAX_CLAUDE_LINES:
        errors.append(f"src/CLAUDE.md: {claude_lines} lines, limit {MAX_CLAUDE_LINES}")


def check_plain_scalars(errors: list[str]) -> None:
    """A value with ': ' in it is quoted, so a strict YAML parser reads it too."""
    paths = [*(SRC / "skills").glob("*/SKILL.md"), *(SRC / "agents").glob("*.md"), *(SRC / "commands").glob("*.md"), *(SRC / "output-styles").glob("*.md")]
    for path in sorted(paths):
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            continue
        for line in text[4 : text.find("\n---", 4)].splitlines():
            match = re.match(r"^[A-Za-z_-]+:\s+(.*)$", line)
            if match and ": " in match.group(1) and match.group(1)[0] not in "\"'[{":
                errors.append(f"{path.relative_to(ROOT)}: quote the value that holds ': ' ({line[:40]}...)")


def check_frontmatter(errors: list[str]) -> None:
    check_plain_scalars(errors)
    for path in sorted((SRC / "skills").glob("*/SKILL.md")):
        fields = frontmatter(path)
        rel = path.relative_to(ROOT)
        if fields is None or not fields.get("description"):
            errors.append(f"{rel}: frontmatter needs a description")
            continue
        if len(fields["description"]) > MAX_DESCRIPTION_CHARS:
            errors.append(f"{rel}: description over {MAX_DESCRIPTION_CHARS} characters")
        if path.parent.name in OWN_SKILLS and len(path.read_text(encoding="utf-8").splitlines()) >= MAX_SKILL_LINES:
            errors.append(f"{rel}: {MAX_SKILL_LINES} lines or more")
    for path in sorted((SRC / "agents").glob("*.md")):
        fields = frontmatter(path)
        if fields is None or not fields.get("name") or not fields.get("description"):
            errors.append(f"{path.relative_to(ROOT)}: frontmatter needs name and description")
    for path in sorted((SRC / "rules").glob("*.md")):
        if "paths:" not in path.read_text(encoding="utf-8").split("\n---", 1)[0]:
            errors.append(f"{path.relative_to(ROOT)}: frontmatter needs paths")


def load_json(path: Path, errors: list[str]) -> dict[str, object]:
    if not path.exists():
        errors.append(f"missing: {path.relative_to(ROOT)}")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        errors.append(f"{path.relative_to(ROOT)}: invalid JSON ({error})")
        return {}
    return data if isinstance(data, dict) else {}


def check_named_skills(settings: dict[str, object], errors: list[str]) -> None:
    text = (SRC / "CLAUDE.md").read_text(encoding="utf-8")
    plugins = settings.get("enabledPlugins")
    enabled = {key.split("@")[0] for key, on in plugins.items() if on} if isinstance(plugins, dict) else set()
    for name in sorted(set(BACKTICKED_NAME.findall(text)) - NOT_SKILLS):
        if ":" in name:
            if name.split(":")[0] not in enabled:
                errors.append(f"src/CLAUDE.md names `{name}` but its plugin is not enabled in src/settings.json")
        elif name not in enabled and name not in EXTERNAL_SKILLS and not (SRC / "skills" / name / "SKILL.md").exists():
            errors.append(f"src/CLAUDE.md names `{name}` but it is not in src/skills/, EXTERNAL_SKILLS or an enabled plugin")


def check_named_agents(errors: list[str]) -> None:
    paths = [SRC / "CLAUDE.md", *(SRC / "skills").glob("*/*.md"), *(SRC / "agents").glob("*.md"), *(SRC / "commands").glob("*.md")]
    for path in sorted(paths):
        for name in sorted(set(AGENT_NAME.findall(path.read_text(encoding="utf-8")))):
            if not (SRC / "agents" / f"{name}.md").exists():
                errors.append(f"{path.relative_to(ROOT)} names agent `{name}` but src/agents/{name}.md is missing")


def main() -> int:
    errors: list[str] = []
    check_own_files(errors)
    check_frontmatter(errors)
    settings = load_json(SRC / "settings.json", errors)
    load_json(TEMPLATE / ".claude" / "settings.json", errors)
    check_named_skills(settings, errors)
    check_named_agents(errors)
    for line in errors:
        sys.stdout.write(f"FAIL {line}\n")
    sys.stdout.write(f"{len(errors)} problem(s)\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
