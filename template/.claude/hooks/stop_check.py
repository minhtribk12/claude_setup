"""Stop hook: block the stop while `make check` fails or a stray file exists.

Exit 0 lets Claude stop. Exit 2 sends stderr back to Claude as the reason to continue.
"""

import fcntl
import hashlib
import json
import subprocess
import sys
from pathlib import Path

# Top-level names a file may sit under. Keep in step with `principles/layout.md`.
ALLOWED_TOP_LEVEL = (
    "src", "tests", "docs", "plans", "decisions", "errors", "principles", "scripts", "data",
    ".claude", ".github", ".gitignore", ".pre-commit-config.yaml",
    "CLAUDE.md", "GLOSSARY.md", "Makefile", "README.md", "pyproject.toml", "todo.md",
)  # fmt: skip
TAIL_LINES = 40
HOOK_REPO = Path(__file__).resolve().parents[2]
COMMON_DIR = ("rev-parse", "--path-format=absolute", "--git-common-dir")


def git(root: Path, *args: str) -> str | None:
    """Return the output of a git command, or None when it fails."""
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, errors="replace", check=False
    )
    return result.stdout if result.returncode == 0 else None


def find_root(cwd: str) -> Path:
    """Return the session's worktree when it belongs to this repo, else the hook's own repo."""
    if cwd and Path(cwd).is_dir():
        top = git(Path(cwd), "rev-parse", "--show-toplevel")
        if top and git(Path(cwd), *COMMON_DIR) == git(HOOK_REPO, *COMMON_DIR):
            return Path(top.strip())
    return HOOK_REPO


def tree_state(root: Path, untracked: list[str]) -> str:
    """Hash the commit and everything that differs from it, so each tree is checked once."""
    digest = hashlib.sha256()
    # HEAD fails before the first commit; the two diffs still cover staged and unstaged content.
    for args in (("rev-parse", "HEAD"), ("status", "--porcelain"), ("diff",), ("diff", "--cached")):
        digest.update((git(root, *args) or "").encode())
    for path in untracked:
        # Size and time, not content: a large or unreadable file must not slow or crash the hook.
        try:
            info = (root / path).lstat()
            digest.update(f"{path}:{info.st_size}:{info.st_mtime_ns}".encode())
        except OSError:
            digest.update(path.encode())
    return digest.hexdigest()


def run_check(root: Path, git_dir: Path) -> str | None:
    """Run `make check`; return the reason it failed, or None when it passed."""
    # The lock keeps two sessions in one tree from sharing the coverage file mid-run.
    with (git_dir / "claude-stop.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            check = subprocess.run(
                ["make", "check"],
                cwd=root, capture_output=True, text=True, errors="replace", check=False,
            )  # fmt: skip
        except FileNotFoundError:
            return "`make` is not installed, so `make check` cannot run. Tell the owner."
    if check.returncode == 0:
        return None
    tail = "\n".join((check.stdout + check.stderr).splitlines()[-TAIL_LINES:])
    return f"`make check` failed. Fix the cause, then finish.\n{tail}"


def main() -> int:
    hook_input = json.load(sys.stdin)
    # Claude Code sets this once a Stop hook has already continued the turn; blocking again loops.
    if hook_input.get("stop_hook_active"):
        return 0
    root = find_root(hook_input.get("cwd", ""))
    git_dir = git(root, "rev-parse", "--absolute-git-dir")
    if git_dir is None:
        sys.stdout.write("stop_check: not a git repo, checks skipped\n")
        return 0
    listed = git(root, "ls-files", "--others", "--exclude-standard", "-z") or ""
    untracked = [path for path in listed.split("\0") if path]
    # The stamp lives inside .git so it is never a stray file itself.
    stamp = Path(git_dir.strip()) / "claude-stop-pass"
    state = tree_state(root, untracked)
    if stamp.exists() and stamp.read_text() == state:
        return 0
    failure = run_check(root, Path(git_dir.strip()))
    stray = [path for path in untracked if Path(path).parts[0] not in ALLOWED_TOP_LEVEL]
    if failure is None and stray:
        failure = (
            "Untracked files outside the top-level layout in principles/layout.md:\n"
            + "\n".join(stray)
            + "\nMove each to its folder, delete it if you created it as scratch,"
            " or name it in your reply to the owner."
        )
    if failure is not None:
        sys.stderr.write(failure + "\n")
        return 2
    stamp.write_text(state)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception as error:  # noqa: BLE001 - a crash exits 1, which lets the stop through unchecked
        sys.stderr.write(f"stop_check could not run: {error!r}. Tell the owner.\n")
        code = 2
    sys.exit(code)
