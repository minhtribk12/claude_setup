#!/usr/bin/env python3
"""PreToolUse guard for Bash: git commands. Reads the hook JSON on stdin.

Blocks (exit 2):
- commit, push, merge, cherry-pick, rebase or am that skips git hooks: the
  no-verify flag, `commit -n`, core.hooksPath set through `-c`,
  `--config-env` or GIT_CONFIG_* variables, the variables SKIP, HUSKY=0 and
  PRE_COMMIT_ALLOW_NO_CONFIG, or an alias that carries the flag
- turning the hooks off: `pre-commit uninstall`, or a command that changes a
  file under `.git/hooks` (rm, mv, chmod -x, truncate, a redirect)

Asks the owner (permissionDecision "ask"), wherever the flag sits:
- history: merge (except `merge --squash` on a feature branch), branch or tag
  delete, `update-ref -d`, `filter-branch`, `reflog expire`, `add --force`,
  a broad add (`add .`, `add -A`, `add *`, `add ..`), `config core.hooksPath`
- main and master: a commit, pull, cherry-pick, revert, am or a reset that
  moves the branch while on one of them, or on a branch the guard cannot
  read (`cd "$REPO" && git commit`); `checkout -B`, `switch -C` and
  `branch -f` that move one of them from any branch
- discarding work: `reset --hard`, `restore`, `checkout` with -f or a path,
  `switch --discard-changes`, `clean -f`, `stash drop` and `stash clear`,
  `rm -r` on everything, `worktree remove --force`
- push and rebase in a form the ask rules in settings.json do not match
  (`git -C dir push`, `sudo git push`, `sh -c 'git push'`). The plain forms
  belong to those ask rules.

Everything else passes: status, diff, log, add, checkout <branch>, commit on a feature branch.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shellparse import (
    ASSIGNMENT,
    Command,
    UnparsedError,
    ask,
    block,
    changed_paths,
    expand_path,
    has_long_flag,
    run_guard,
    simple_commands,
    split_arguments,
    with_directories,
)

SKIPS_HOOKS = {"commit", "push", "merge", "cherry-pick", "rebase", "am"}
HOOKS_PATH = "core.hookspath"
SKIP_FLAG = "--no-verify"
# Variables that make pre-commit or husky skip hooks.
HOOK_SWITCHES = re.compile(r"SKIP=.+|HUSKY=0$|PRE_COMMIT_ALLOW_NO_CONFIG=")
PROTECTED_BRANCHES = {"main", "master"}
ADDS_COMMITS = {"commit", "pull", "cherry-pick", "revert", "am"}
FORCE_CREATE = {"-B", "-C", "--force-create"}
GLOBAL_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
VALUE_OPTIONS = {
    "commit": {"-m", "-F", "-C", "-c", "-t", "--message", "--file", "--author", "--date", "--reuse-message",
               "--reedit-message", "--fixup", "--squash", "--template", "--cleanup", "--trailer"},
    "push": {"-o", "--push-option", "--repo", "--receive-pack", "--exec"},
    "merge": {"-m", "-F", "-s", "-X", "--message", "--file", "--strategy", "--strategy-option", "--into-name"},
    "rebase": {"-x", "-s", "-X", "--onto", "--exec", "--strategy", "--strategy-option"},
    "checkout": {"-b", "-B", "--orphan"},
    "switch": {"-c", "-C", "--orphan"},
    "restore": {"-s", "--source"},
}  # fmt: skip
ATTACHED_OPTIONS = {"commit": "uS"}  # -uno, -S<keyid>: the rest of the cluster is the value
BROAD_PARTS = {".", "..", "*", "**"}
NEW_BRANCH_OPTIONS = {"-b", "-B", "-c", "-C", "--orphan"}


@dataclass
class GitCall:
    global_options: list[str]
    assignments: list[str]
    subcommand: str
    arguments: list[str]
    flags: list[str]
    positionals: list[str]
    directory: str | None  # None when the line moved somewhere the guard cannot follow
    git_dir: str | None  # GIT_DIR or --git-dir, as written


def expand_alias(subcommand: str, global_options: list[str]) -> list[str]:
    """The words that `-c alias.<name>=<words>` puts in place of the subcommand."""
    prefix = f"alias.{subcommand}=".lower()
    alias = next((option[len(prefix) :] for option in global_options if option.lower().startswith(prefix)), "")
    if alias.startswith("!"):
        if SKIP_FLAG[:9] in alias:
            block("a git alias must not skip git hooks. Fix the failing check instead.")
        raise UnparsedError("git runs a shell alias the guard cannot read")
    return alias.split() or [subcommand]


def parse_git(command: Command, cwd: str | None, exported: list[str]) -> GitCall | None:
    """Read `git [global options] <subcommand> [arguments]`. None when the command is not git."""
    program_is_variable = command.words[0].startswith(("$", "\x00")) and len(command.words) > 1
    if command.name != "git" and not (program_is_variable and command.words[1] in SKIPS_HOOKS):
        return None
    words, i, global_options, directory = command.words, 1, [], cwd
    assignments = [*exported, *command.assignments]
    git_dir = next((a.partition("=")[2] for a in reversed(assignments) if a.startswith("GIT_DIR=")), None)
    while i < len(words) and words[i].startswith("-"):
        option, _, value = words[i].partition("=")
        global_options.append(words[i])
        if words[i] in GLOBAL_OPTIONS_WITH_VALUE and i + 1 < len(words):
            i += 1
            value = words[i]
            global_options.append(value)
        if option == "-C":
            directory = expand_path(value, directory)
        elif option == "--git-dir":
            git_dir = value
        i += 1
    if i >= len(words):
        return None
    words = [*expand_alias(words[i], global_options), *words[i + 1 :]]
    subcommand = "add" if words[0] == "stage" else words[0]
    arguments = words[1:]
    flags, positionals = split_arguments(
        arguments, VALUE_OPTIONS.get(subcommand, set()), ATTACHED_OPTIONS.get(subcommand, "")
    )
    return GitCall(global_options, assignments, subcommand, arguments, flags, positionals, directory, git_dir)


def git_directory(directory: str) -> str | None:
    """The git directory of the repository holding `directory`. None when it is not in a repository."""
    path = directory
    while True:
        git_path = os.path.join(path, ".git")
        if os.path.isfile(git_path):  # linked worktree: the file points at the real git directory
            with open(git_path, encoding="utf-8") as handle:
                git_path = os.path.join(path, handle.read().partition("gitdir:")[2].strip())
        if os.path.isfile(os.path.join(git_path, "HEAD")):
            return git_path
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent


def current_branch(call: GitCall) -> str | None:
    """Branch the call works on. Empty when detached or not a repository, None when the guard cannot tell."""
    if call.git_dir is not None:
        git_dir = expand_path(call.git_dir, call.directory)
    elif call.directory is None or not os.path.isdir(call.directory):
        return None
    else:
        git_dir = git_directory(call.directory)
        if git_dir is None:
            return ""
    if git_dir is None or not os.path.isfile(os.path.join(git_dir, "HEAD")):
        return None
    with open(os.path.join(git_dir, "HEAD"), encoding="utf-8") as handle:
        return handle.read().strip().partition("ref: refs/heads/")[2]


def branch_after(call: GitCall) -> str:
    """The branch that `checkout` or `switch` moves to, so a later commit in the same line is judged on it."""
    if call.subcommand not in {"checkout", "switch"}:
        return ""
    for index, argument in enumerate(call.arguments[:-1]):
        if argument in NEW_BRANCH_OPTIONS:
            return call.arguments[index + 1]
    return call.positionals[0] if len(call.positionals) == 1 else ""


def names_path(call: GitCall, word: str) -> bool:
    """True when `word` is a file or folder in the directory of the call."""
    known = call.directory is not None and "\x00" not in word
    return known and os.path.lexists(os.path.join(call.directory or "", word))


def is_branch(call: GitCall, name: str) -> bool:
    """True when a local branch has that name. Asks git; only reached when the name is also a path."""
    command = ["git", "show-ref", "--verify", "--quiet", f"refs/heads/{name}"]
    try:
        return subprocess.run(command, cwd=call.directory, capture_output=True, check=False, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def is_broad(path: str) -> bool:
    """True for a path that takes in everything: `.`, `..`, `*`, `*/`, `**`, `:/`."""
    return path in {":/", ":"} or all(part in BROAD_PARTS for part in path.split("/") if part)


def skips_hooks(call: GitCall) -> bool:
    if call.subcommand == "config":  # an alias that carries the flag skips hooks each time it is used
        sets_alias = any(value.lower().startswith("alias.") for value in call.positionals)
        return sets_alias and any(SKIP_FLAG[:9] in value for value in call.positionals)
    if call.subcommand not in SKIPS_HOOKS:
        return False
    flag = has_long_flag(call.flags, SKIP_FLAG, 9) or (call.subcommand == "commit" and "-n" in call.flags)
    switched_off = any(HOOK_SWITCHES.match(assignment) for assignment in call.assignments)
    settings = [*call.global_options, *call.assignments]
    return flag or switched_off or any(HOOKS_PATH in setting.lower() for setting in settings)


def disables_hooks(command: Command, directory: str | None) -> bool:
    """True for `pre-commit uninstall` and for a command that changes a file under `.git/hooks`."""
    if command.name == "pre-commit":
        return "uninstall" in command.words[1:]
    if command.name == "chmod" and any(re.match(r"[ugoa]*\+", word) for word in command.words[1:]):
        return False  # adding a permission turns a hook on
    paths = (expand_path(word, directory or "/") for word in changed_paths(command))
    return any(path and "/.git/hooks/" in path + "/" for path in paths)


def discards_work(call: GitCall) -> bool:
    """True when the command throws away uncommitted changes or a stash."""
    flags, subcommand, positionals = set(call.flags), call.subcommand, call.positionals
    if subcommand == "reset":
        return has_long_flag(call.flags, "--hard", 4)
    if subcommand == "restore":
        return not flags & {"--staged", "-S"} or bool(flags & {"--worktree", "-W"})
    if subcommand == "checkout":
        names_a_path = any(p == "." or names_path(call, p) for p in positionals)
        if bool(flags & {"-f", "--force", "-p", "--patch"}) or "--" in call.arguments:
            return True
        # A name that is both a folder and a local branch switches to the branch.
        return names_a_path and not (len(positionals) == 1 and is_branch(call, positionals[0]))
    if subcommand == "switch":
        return bool(flags & {"-f", "--force", "--discard-changes"})
    if subcommand == "clean":
        return bool(flags & {"-f", "--force"}) and not flags & {"-n", "--dry-run"}
    if subcommand == "rm":
        return "-r" in flags and "--cached" not in flags and any(is_broad(path) for path in positionals)
    if subcommand == "worktree":
        return positionals[:1] == ["remove"] and bool(flags & {"-f", "--force"})
    return subcommand == "stash" and positionals[:1] in (["drop"], ["clear"])


def moves_branch(call: GitCall) -> bool:
    """True for `reset <commit>`, which moves the branch. `reset [<commit>] <paths>` only unstages."""
    target = call.positionals[0] if len(call.positionals) == 1 and "--" not in call.arguments else ""
    return bool(target) and target not in {"HEAD", "@"} and not names_path(call, target)


def adds_broadly(call: GitCall) -> bool:
    """Staging everything at once breaks "stage files by path"; -u takes tracked files only."""
    flags = set(call.flags)
    everything = "-A" in flags or has_long_flag(call.flags, "--all", 3) or any(map(is_broad, call.positionals))
    forced = "-f" in flags or has_long_flag(call.flags, "--force", 3)
    return forced or (everything and not flags & {"-u", "--update"})


def changes_history(call: GitCall, branch: str | None) -> bool:
    """True for the history changes the owner approves (src/CLAUDE.md, "Git and PRs")."""
    flags, subcommand, positionals = set(call.flags), call.subcommand, call.positionals
    on_protected = branch is None or branch in PROTECTED_BRANCHES
    if subcommand == "merge":
        squash_on_feature_branch = "--squash" in flags and branch and branch not in PROTECTED_BRANCHES
        return not squash_on_feature_branch
    if subcommand in ADDS_COMMITS:
        return on_protected
    if subcommand == "reset":
        return on_protected and moves_branch(call)
    if subcommand in {"checkout", "switch"}:
        pairs = zip(call.arguments, call.arguments[1:])
        return any(option in FORCE_CREATE and value in PROTECTED_BRANCHES for option, value in pairs)
    if subcommand == "branch":
        deletes = bool(flags & {"-d", "-D"}) or has_long_flag(call.flags, "--delete", 5)
        return deletes or bool(flags & {"-f", "--force"} and PROTECTED_BRANCHES & set(positionals[:1]))
    if subcommand in {"tag", "update-ref"}:
        return bool(flags & {"-d", "--delete"})
    if subcommand == "add":
        return adds_broadly(call)
    if subcommand == "config":
        keys = [index for index, value in enumerate(positionals) if value.lower() == HOOKS_PATH]
        return bool(keys) and (len(positionals) > keys[0] + 1 or bool(flags & {"--unset", "--add"}))
    return subcommand == "filter-branch" or (subcommand == "reflog" and positionals[:1] in (["expire"], ["delete"]))


def question_for(call: GitCall, branch: str | None) -> str:
    where = ""
    if call.subcommand in ADDS_COMMITS | {"merge", "reset"}:
        where = " on a branch the guard cannot read" if branch is None else f" on {branch}" if branch else ""
    return f"git {call.subcommand}{where} needs the owner's approval"


def check(text: str, cwd: str) -> None:
    question = ""
    moved_to: dict[str | None, str | None] = {}
    exported: list[str] = []
    for command, directory in with_directories(simple_commands(text), cwd):
        if command.name == "export":
            exported.extend(word for word in command.words[1:] if ASSIGNMENT.match(word))
        call = parse_git(command, directory, exported)
        if call is None:
            if disables_hooks(command, directory):
                block(f"{command.name} would turn git hooks off. Fix the failing check instead.")
            continue
        if skips_hooks(call):
            block(f"git {call.subcommand} must not skip git hooks. Fix the failing check instead.")
        branch = moved_to.get(call.directory) or current_branch(call)
        moved_to[call.directory] = branch_after(call) or branch
        # A plain `git push ...` or `git rebase ...` is matched by the ask rules in settings.json.
        seen_by_ask_rules = command.plain and not call.global_options and command.words[0] == "git"
        needs_owner = (
            discards_work(call)
            or changes_history(call, branch)
            or (call.subcommand in {"push", "rebase"} and not seen_by_ask_rules)
        )
        if needs_owner and not question:
            question = question_for(call, branch)
    if question:
        ask(question)


if __name__ == "__main__":
    run_guard(check)
