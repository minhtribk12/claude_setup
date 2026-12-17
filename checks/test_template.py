"""Drive the template's Stop hook and scripts in a temporary copy. Exit 0 when every case passes.

Usage: python3 checks/test_template.py [TEMPLATE_DIR]
Standard library only. Hook cases use a stub Makefile, so they need git and make only.
Cases that run the real `make check` are skipped when its tools are not importable.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else REPO / "template"
TOOLS = ("ruff", "mypy", "pytest", "pytest_cov", "pytest_socket")
HAVE_TOOLS = all(importlib.util.find_spec(name) for name in TOOLS)
# Tools installed beside this interpreter are found by make.
ENV = {**os.environ, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
# The stub check fails when any file under src/ or tests/ holds the marker.
STUB_MAKEFILE = 'check:\n\t@echo run >> "$$COUNT_FILE"\n\t@! grep -rqs MAKE_FAIL src tests\n'
LOCK_PROBE = (
    "import fcntl, sys\n"
    "try:\n"
    "    fcntl.flock(open(sys.argv[1], 'a'), fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
    "except BlockingIOError:\n"
    "    sys.exit(0)\n"
    "sys.exit(1)\n"
)
Result = subprocess.CompletedProcess[str]
results: list[tuple[str, str, str]] = []


def run(args: list[str], cwd: Path, stdin: str = "", env: dict[str, str] | None = None) -> Result:
    return subprocess.run(
        args, cwd=cwd, input=stdin, env=env or ENV, capture_output=True, text=True, check=False
    )


def git(root: Path, *args: str) -> Result:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    return run(["git", *identity, *args], root)


def save(root: Path, message: str = "chore: save") -> None:
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--message", message)


def new_repo(tmp: Path, name: str, stub: bool = True, commit: bool = True) -> Path:
    root = tmp / name
    shutil.copytree(TEMPLATE, root, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".*_cache"))
    if stub:
        (root / "Makefile").write_text(STUB_MAKEFILE)
    git(root, "init", "--quiet")
    if commit:
        save(root)
    return root


def hook(root: Path, cwd: Path | None = None, active: bool = False, **env: str) -> Result:
    payload = {"hook_event_name": "Stop", "cwd": str(cwd or root), "stop_hook_active": active}
    counter = str(root / ".git" / "make-runs")
    script = str(root / ".claude" / "hooks" / "stop_check.py")
    return run(
        [sys.executable, script], root, json.dumps(payload), {**ENV, "COUNT_FILE": counter, **env}
    )


def make_runs(root: Path) -> int:
    counter = root / ".git" / "make-runs"
    return len(counter.read_text().splitlines()) if counter.exists() else 0


def script(root: Path, name: str, *args: str) -> Result:
    return run([sys.executable, str(root / "scripts" / name), *args], root)


def case(name: str, needs_tools: bool = False) -> Callable[[Callable[[Path], None]], None]:
    def register(body: Callable[[Path], None]) -> None:
        if needs_tools and not HAVE_TOOLS:
            results.append(("skip", name, f"needs {', '.join(TOOLS)} importable"))
            return
        with tempfile.TemporaryDirectory() as tmp:
            try:
                body(Path(tmp))
                results.append(("ok", name, ""))
            except AssertionError as error:
                results.append(("FAIL", name, str(error)[:300]))

    return register


def expect(result: Result, code: int, text: str = "") -> None:
    output = result.stdout + result.stderr
    assert result.returncode == code, f"exit {result.returncode}, want {code}: {output[-200:]}"
    assert text in output, f"missing {text!r} in: {output[-200:]}"


# Stop hook, with the stub Makefile


@case("F1 hook: committed failing check on a clean tree blocks")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    (root / "tests" / "test_bad.py").write_text("MAKE_FAIL\n")
    save(root)
    expect(hook(root), 2, "make check")


@case("F1 hook: clean passing tree is checked once per commit")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    expect(hook(root), 0)
    expect(hook(root), 0)
    assert make_runs(root) == 1, f"make ran {make_runs(root)} times, want 1"
    (root / "src" / "package_name" / "more.py").write_text("X = 1\n")
    save(root)
    expect(hook(root), 0)
    assert make_runs(root) == 2, f"make ran {make_runs(root)} times after a commit, want 2"


@case("F2 hook: awkward untracked files do not crash it")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    data = root / "data"
    data.mkdir()
    (data / "café 文件.txt").write_text("x")
    (data / "broken_link").symlink_to(data / "missing")
    (data / "dir_link").symlink_to(root / "src")
    (data / "unreadable.bin").write_text("x")
    (data / "unreadable.bin").chmod(0)
    git(root, "init", "--quiet", str(data / "nested_repo"))
    save(data / "nested_repo")
    (data / "nested_repo" / "file.txt").write_text("x")
    save(data / "nested_repo")
    expect(hook(root), 0)


@case("F2 hook: unreadable input blocks with a reason instead of exit 1")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    result = run([sys.executable, str(root / ".claude" / "hooks" / "stop_check.py")], root, "not json")
    expect(result, 2, "stop_check")


@case("F3 hook: zero commits, a staged content change is checked again")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", commit=False)
    git(root, "add", "--all")
    expect(hook(root), 0)
    (root / "tests" / "test_example.py").write_text("MAKE_FAIL\n")
    git(root, "add", "--all")
    expect(hook(root), 2, "make check")


@case("F5 hook: a session inside a worktree is checked in that worktree")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    tree = tmp / "tree"
    git(root, "worktree", "add", "--quiet", str(tree))
    (tree / "tests" / "test_bad.py").write_text("MAKE_FAIL\n")
    expect(hook(root), 0)
    expect(hook(root, cwd=tree), 2, "make check")


@case("F5 hook: a cwd in another repo falls back to the hook's own repo")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    other = new_repo(tmp, "other")
    (other / "tests" / "test_bad.py").write_text("MAKE_FAIL\n")
    expect(hook(root, cwd=other), 0)


@case("hook: stop_hook_active lets the stop through")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    (root / "tests" / "test_bad.py").write_text("MAKE_FAIL\n")
    expect(hook(root, active=True), 0)


@case("F18 hook: stray root file blocks by name, todo.md does not")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    (root / "todo.md").write_text("- T-001 first\n")
    expect(hook(root), 0)
    (root / "scratch_notes.txt").write_text("x")
    blocked = hook(root)
    expect(blocked, 2, "scratch_notes.txt")
    expect(blocked, 2, "principles/layout.md")


@case("F14 hook: a changed untracked file is checked again")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    target = root / "tests" / "test_new.py"
    target.write_text("X = 1\n")
    expect(hook(root), 0)
    target.write_text("X = 1\nMAKE_FAIL\n")
    expect(hook(root), 2, "make check")


@case("hook: not a git repo exits 0 with a note")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    shutil.rmtree(root / ".git")
    expect(hook(root, GIT_CEILING_DIRECTORIES=str(tmp)), 0, "not a git repo")


@case("F19 hook: make missing blocks with a clear message")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    tools = tmp / "bin"
    tools.mkdir()
    (tools / "git").symlink_to(shutil.which("git") or "git")
    expect(hook(root, PATH=str(tools)), 2, "make")


@case("F13 hook: holds a lock in the git dir while make check runs")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    (root / "probe.py").write_text(LOCK_PROBE)
    (root / ".git" / "info" / "exclude").write_text("probe.py\n")
    probe = f"check:\n\t@{sys.executable} probe.py \"$$(ls .git/*.lock)\"\n"
    (root / "Makefile").write_text(probe)
    expect(hook(root), 0)


# scripts/check_todo.py


def todo_code(root: Path, line: str) -> int:
    (root / "sample.py").write_text(line + "\n")
    return script(root, "check_todo.py", "sample.py").returncode


@case("F9 to-do check: accepts only the ticket form")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    accepted = ["# TODO(PROJ-12): later", "# TODO(T-007): later", "# TODO(ABC1-12): later"]
    accepted += ['TITLE = "todo list app"', "todo_items = []"]
    rejected = ["# TODO: later", "# todo: later", "# Todo(ABC-1): later", "# FIXME later"]
    rejected += ["# fixme: later", "# HACK around it", "# XXX", '"""TODO: in a docstring."""']
    wrong = [line for line in accepted if todo_code(root, line) != 0]
    wrong += [line for line in rejected if todo_code(root, line) != 1]
    assert not wrong, f"wrong verdict for: {wrong}"


@case("F8 to-do check: with no arguments scans the repo, markdown excluded")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    expect(script(root, "check_todo.py"), 0)
    (root / "docs" / "notes.md").write_text("TODO: prose is not checked\n")
    expect(script(root, "check_todo.py"), 0)
    (root / "src" / "package_name" / "later.py").write_text("# TODO: later\n")
    expect(script(root, "check_todo.py"), 1, "later.py:1")


@case("F8 make check runs the to-do check")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    assert "check_todo.py" in (root / "Makefile").read_text(), "Makefile does not call check_todo.py"


# scripts/check_commit_msg.py


def message_code(root: Path, text: str | bytes) -> int:
    data = text if isinstance(text, bytes) else text.encode()
    (root / "MSG").write_bytes(data)
    return script(root, "check_commit_msg.py", "MSG").returncode


@case("F7 commit message: names of files and folders pass, credit is rejected")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r")
    scissors = "# ------------------------ >8 ------------------------\n"
    accepted: list[str | bytes] = [
        "docs: update CLAUDE.md\n",
        "chore: add .claude/ to gitignore\n",
        "fix(hooks): stop_check in .claude/hooks reads the cwd\n",
        "feat(core): add clamp\n\n- limits a value to a range\n",
        "feat: x\n# Claude wrote this hint line\n",
        f"feat: x\n{scissors}diff --git a/x b/x\n+written with Claude\n",
        b"feat: caf\xe9 in latin-1\n",
        "feat(ai): add model client\n",
        "feat: add AI model client\n",
        "docs: add a chart generated with matplotlib\n",
        "fix: read src/.claude/settings.json once\n",
    ]
    rejected: list[str | bytes] = [
        "feat: x, written with Claude\n",
        "feat: x\n\nGenerated with Claude Code\n",
        "feat: x\n\nhttps://claude.ai/code/session_1\n",
        "feat: x for Anthropic\n",
        "feat: x by an AI assistant\n",
        "feat: x\n\nCo-Authored-By: A <a@b.c>\n",
        "feat: x\n\n  co-authored-by : A <a@b.c>\n",
        "feat: x\n\nGenerated with AI\n",
        "feat: x\n\n* Generated with [Some Tool](https://example.com)\n",
        "feat: x\n\nGenerated by a code tool\n",
        "feat: x, written by an LLM\n",
        "feat: x made with AI\n",
        "feat: x by an AI-assistant\n",
        "feat: x\n\nAssisted-by: A <a@b.c>\n",
        "feat: x\n\nhttps://www.claude.ai/code/session_1\n",
    ]
    wrong = [text for text in accepted if message_code(root, text) != 0]
    wrong += [text for text in rejected if message_code(root, text) != 1]
    assert not wrong, f"wrong verdict for: {wrong}"


# Where the repo rules live

# Text that sends a reader to CLAUDE.md for a rule or the layout.
RULES_IN_CLAUDE_MD = re.compile(r'(rules?|layout|files go"?) in `?CLAUDE\.md')


@case("rules: CLAUDE.md holds no repo rule and no @ import; principles/ holds them")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    claude = (root / "CLAUDE.md").read_text()
    assert "principles/" in claude, "CLAUDE.md does not point to principles/"
    assert "@" not in claude, "CLAUDE.md has an @ import, which loads the file in every session"
    moved = ("Where new files go", "What may import what", "Imports", "GLOSSARY.md", "ALLOWED_TOP_LEVEL")
    kept = [text for text in moved if text in claude]
    assert not kept, f"CLAUDE.md still holds: {kept}"
    layout = (root / "principles" / "layout.md").read_text()
    lost = [text for text in moved if text not in layout]
    assert not lost, f"principles/layout.md lacks: {lost}"
    assert (root / "principles" / "coding-principles.md").exists(), "coding-principles.md is gone"
    stale = [
        str(path.relative_to(root))
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.parts
        if RULES_IN_CLAUDE_MD.search(path.read_text(errors="replace"))
    ]
    assert not stale, f"still points to rules in CLAUDE.md: {stale}"


# Configuration


@case("F6 F11 F17 config: venv tools first, hook timeout set, PGH004 selected")
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    assert "$(CURDIR)/.venv/bin" in (root / "Makefile").read_text(), "Makefile PATH lacks .venv/bin"
    assert ".venv/bin/mypy" in (root / ".pre-commit-config.yaml").read_text(), "mypy hook not in .venv"
    settings = json.loads((root / ".claude" / "settings.json").read_text())
    assert "timeout" in settings["hooks"]["Stop"][0]["hooks"][0], "Stop hook has no timeout"
    assert '"PGH004"' in (root / "pyproject.toml").read_text(), "PGH004 not selected"
    ci = (root / ".github" / "workflows" / "ci.yml").read_text()
    assert "--upgrade pip setuptools" in ci, "CI does not upgrade pip and setuptools (F10)"


# The real `make check`


@case("real: fresh copy passes make check", needs_tools=True)
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    expect(run(["make", "check"], root), 0)


@case("F8 real: a bare to-do fails make check", needs_tools=True)
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    (root / "src" / "package_name" / "later.py").write_text('"""Later."""\n\n# TODO: later\n')
    expect(run(["make", "check"], root), 2, "later.py:3")


@case("F19 real: an unformatted Python block in markdown does not fail make check", needs_tools=True)
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    (root / "docs" / "notes.md").write_text("# Notes\n\n```python\nx   =  [1,2 ,3]\n```\n")
    expect(run(["make", "check"], root), 0)


@case("F1 real: committed failing test blocks the stop with the test output", needs_tools=True)
def _(tmp: Path) -> None:
    root = new_repo(tmp, "r", stub=False)
    (root / "tests" / "test_bad.py").write_text("def test_bad() -> None:\n    assert 1 + 1 == 3\n")
    save(root)
    expect(hook(root), 2, "test_bad")


def main() -> int:
    for status, name, detail in results:
        sys.stdout.write(f"{status:4} {name}{': ' + detail if detail else ''}\n")
    counts = {status: sum(1 for row in results if row[0] == status) for status in ("ok", "FAIL", "skip")}
    sys.stdout.write(
        f"{len(results)} cases: {counts['ok']} passed, {counts['FAIL']} failed, {counts['skip']} skipped\n"
    )
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
