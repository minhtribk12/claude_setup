#!/usr/bin/env python3
"""PreToolUse guard for Bash: commands that cannot be undone, the live setup and secret files.

Reads the hook JSON on stdin.

Asks the owner (permissionDecision "ask"), in every permission mode:
- `rm -r`, or `find ... -delete` without a name filter, on a critical path: the
  filesystem root and the two levels below it (except in /tmp and /dev/shm),
  the home directory, its parents and its direct children, the working
  directory and its parents, the root of a git repository, or a `.git`
  directory; also on a path the guard cannot resolve (`rm -rf "$DIR"`,
  `xargs rm -rf`), and `rm <dir>/*` when <dir> is critical
- disk tools: mkfs, fdisk, sfdisk, parted, wipefs, and `dd`, `tee` or a
  redirect writing to a disk device
- SQL that destroys data through a database client: DROP DATABASE, SCHEMA or
  TABLE, TRUNCATE, DELETE without WHERE; also `dropdb`

Blocks (exit 2):
- a download run as a program: `curl ... | sh`, `bash <(curl ...)`,
  `sh -c "$(curl ...)"`, `curl ... | python3 -`
- a command that is not read-only and names the live `~/.claude/settings.json`
  or `~/.claude/hooks`, or redirects into them. cat, grep, diff, ls pass.
- a command that reads a secret file named in the deny rules of settings.json
  (`.env`, `./secrets`, `~/.ssh`, ...). Listing, creating or deleting one passes.

Git commands belong to git_guard.py and the ask rules in settings.json.
"""

from __future__ import annotations

import os
import re
import sys
from fnmatch import fnmatchcase

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from shellparse import (
    HOME,
    SHELLS,
    Command,
    ask,
    block,
    changed_paths,
    expand_path,
    expand_variables,
    only_reads,
    redirections,
    run_guard,
    simple_commands,
    split_arguments,
    with_directories,
)

DISK_TOOLS = {"fdisk", "sfdisk", "parted", "wipefs"}
DISK_DEVICE = re.compile(r"^/dev/(sd|hd|vd|xvd|nvme|mmcblk|disk|dm-|md|loop|mapper/)")
REDIRECT = re.compile(r"^\d*>{1,2}(.*)$")
DATABASE_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "mongosh", "mongo", "clickhouse-client",
                    "duckdb", "bq", "snowsql"}  # fmt: skip
SQL_SOURCES = DATABASE_CLIENTS | {"echo", "printf", "cat"}
SQL_COMMENT = re.compile(r"--\s[^\n]*")
DESTROYS_DATA = re.compile(
    r"\bdrop\s+(database|schema|table)\b|\btruncate\s|\bdropDatabase\s*\(|\bdelete\s+from\s+[\w.\"`]+\s*(;|$)",
    re.IGNORECASE,
)
DOWNLOADERS = {"curl", "wget", "http", "https", "aria2c"}
STDIN_INTERPRETERS = {"python", "node", "perl", "ruby", "php", "pwsh", "deno", "bun"}
VERSIONED_PYTHON = re.compile(r"python[\d.]+$")
STDIN_NAMES = {"-", "/dev/stdin"}
NAME_TESTS = {"-name", "-iname", "-path", "-ipath", "-regex", "-iregex"}
MATCHES_EVERYTHING = {"*", "*.*", ".*"}
SCRATCH_ROOTS = {"/tmp", "/dev/shm"}
LIVE_SETUP = os.path.join(HOME, ".claude")
# The deny rules of settings.json, below the home directory.
SECRET_FOLDERS = (".ssh", ".gnupg", ".aws", ".config/gh", ".kube")
SECRET_FILES = (".git-credentials", ".netrc", ".npmrc", ".pypirc", ".docker/config.json")
ENV_EXAMPLES = {".env.example", ".env.sample", ".env.template"}
# Programs that take a path without showing what the file holds.
NAMES_ONLY = {"ls", "stat", "test", "[", "[[", "cd", "pushd", "mkdir", "touch", "chmod", "chown", "rm", "rmdir",
              "echo", "printf", "for", "tee", "ssh", "ssh-keygen", "ssh-add"}  # fmt: skip
GIT_SHOWS_CONTENT = {"diff", "show", "blame", "grep", "cat-file"}
GREPS = {"grep", "egrep", "fgrep", "rg"}
GREP_VALUE_OPTIONS = {"-e", "-f", "-A", "-B", "-C", "-m", "-g", "-t"}
COPIERS = {"cp", "mv", "ln", "install", "rsync"}  # the last operand is the destination
READS_ITSELF = {"--env-file", "--kubeconfig"}  # the program loads the file for its own use


def pairs(words: list[str]) -> list[tuple[str, str]]:
    """Each word with the word after it."""
    return [(words[index], words[index + 1]) for index in range(len(words) - 1)]


def resolve_target(target: str, cwd: str | None) -> str | None:
    """Absolute path that a target names. None when the hook cannot tell which path it is."""
    while target.endswith(("/*", "/.")):  # `dir/*` empties the directory itself
        target = target[:-2] or "/"
    if target in {"*", ".*"}:
        target = "."
    target = expand_variables(target, cwd)
    unknown = re.search(r"[$\x00]|\{\}", target)
    if unknown and ".." not in target[unknown.start() :].split("/"):
        # An unknown variable is read as empty, its worst case: `build/$name` is judged as `build/`.
        target = target[: unknown.start()]
    return expand_path(target, cwd)


def is_critical(path: str, session_cwd: str, home: str) -> bool:
    def holds(inner: str) -> bool:
        return inner == path or inner.startswith(path.rstrip("/") + "/")

    near_home = holds(home) or os.path.dirname(path) == home
    near_root = path.count("/") <= 2 and os.path.dirname(path) not in SCRATCH_ROOTS
    repository = os.path.basename(path) == ".git" or os.path.exists(os.path.join(path, ".git"))
    return near_home or near_root or holds(session_cwd) or repository


def has_name_filter(find_arguments: list[str]) -> bool:
    return any(test in NAME_TESTS and pattern not in MATCHES_EVERYTHING for test, pattern in pairs(find_arguments))


def removal_targets(command: Command) -> list[str]:
    """Paths that `rm -r`, `rm <dir>/*`, or a `find` that deletes without a name filter, would remove."""
    arguments = redirections(command.words[1:])[0]
    if command.name == "rm":
        flags, targets = split_arguments(arguments, set())
        if {"-r", "-R", "--recursive"} & set(flags):
            return targets or ["{}"]  # no target: xargs supplies it, so the guard cannot tell
        return [target for target in targets if os.path.basename(target) in MATCHES_EVERYTHING]
    if command.name != "find":
        return []
    deletes = "-delete" in arguments or any(
        option in {"-exec", "-execdir", "-ok"} and os.path.basename(program) == "rm"
        for option, program in pairs(arguments)
    )
    if not deletes or has_name_filter(arguments):
        return []
    starts = list(arguments[: next((i for i, a in enumerate(arguments) if a[:1] in "-(!"), len(arguments))])
    return starts or ["."]


def removal_question(command: Command, directory: str | None, session_cwd: str, pipeline: list[Command]) -> str:
    """The question for the owner when the command would delete a critical or unknown path."""
    named_by_find = any(c.name == "find" and has_name_filter(c.words[1:]) for c in pipeline)
    for target in removal_targets(command):
        path = resolve_target(target, directory)
        if path is None and not named_by_find:
            return f"{command.name} would delete a path the guard cannot resolve"
        if path and is_critical(path, session_cwd, HOME):
            return f"{command.name} would delete a critical path: {path}"
    return ""


def writes_to_disk(command: Command) -> bool:
    name, arguments = command.name, command.words[1:]
    if name == "mkfs" or name.startswith("mkfs."):
        return True
    if name in DISK_TOOLS:
        return not {"-l", "--list"} & set(arguments)
    if name == "dd":
        return any(a.startswith("of=") and DISK_DEVICE.match(a[3:]) for a in arguments)
    if name == "tee" and any(DISK_DEVICE.match(a) for a in arguments):
        return True
    for word, following in pairs([*command.words, ""]):
        redirect = REDIRECT.match(word)
        if redirect and DISK_DEVICE.match(redirect.group(1) or following):
            return True
    return False


def destroys_data(pipeline: list[Command]) -> bool:
    if any(command.name == "dropdb" for command in pipeline):
        return True
    if not any(command.name in DATABASE_CLIENTS for command in pipeline):
        return False
    sql = "\n".join(" ".join(c.words) + "\n" + c.stdin_text for c in pipeline if c.name in SQL_SOURCES)
    return any(DESTROYS_DATA.search(statement) for statement in SQL_COMMENT.sub("", sql).splitlines())


def is_interpreter(name: str) -> bool:
    return name in STDIN_INTERPRETERS or bool(VERSIONED_PYTHON.match(name))


def reads_program_from_stdin(command: Command) -> bool:
    """True for `sh`, `bash -s`, `python3 -`, `source /dev/stdin`; False for `bash script.sh` and `bash -c ...`."""
    arguments = command.words[1:]
    if command.name in {"deno", "bun"} and arguments[:1] == ["run"]:
        arguments = arguments[1:]
    script = next((a for a in arguments if not a.startswith("-") or a in STDIN_NAMES), None)
    if command.name in {"source", "."}:
        return script in STDIN_NAMES
    if is_interpreter(command.name):
        code = next((text for option, text in pairs(arguments) if option in {"-c", "-e"}), None)
        if code is not None:  # `python3 -c` may parse piped data; it must not run it
            return "stdin" in code and bool(re.search(r"\b(exec|eval)\b", code))
        return script is None or script in STDIN_NAMES
    if command.name not in SHELLS:
        return False
    letters = "".join(a[1:] for a in arguments if a.startswith("-") and not a.startswith("--"))
    if "c" in letters:
        return arguments[-1].startswith("-")  # `xargs sh -c`: the piped text becomes the script
    return "s" in letters or script is None or script in STDIN_NAMES


def download_into_shell(pipeline: list[Command]) -> bool:
    downloading = False
    for command in pipeline:
        if downloading and reads_program_from_stdin(command):
            return True
        downloading = downloading or command.name in DOWNLOADERS
        if command.name in SHELLS | {"eval", "source", "."}:
            # An argument that starts with a substitution, such as "$(curl ...)" or <(curl ...).
            if any(inner.name in DOWNLOADERS for word in command.words[1:] for inner in command.substituted(word)):
                return True
    return False


def is_live_setup(path: str) -> bool:
    """True for ~/.claude/settings.json and anything in ~/.claude/hooks, also when a wildcard names them."""
    if not path.startswith(LIVE_SETUP + "/"):
        return False
    first, _, rest = path[len(LIVE_SETUP) + 1 :].partition("/")
    return fnmatchcase("hooks", first) or (not rest and fnmatchcase("settings.json", first))


def edits_live_setup(command: Command, directory: str | None) -> bool:
    """True when a command that is not read-only names the live settings.json or hooks folder."""
    words = changed_paths(command)
    if is_interpreter(command.name) or command.name == "awk":  # code can hold the path anywhere in its text
        starts = ("~", "$HOME", "${HOME}", HOME)
        spellings = [f"{start}/.claude/{name}" for start in starts for name in ("settings.json", "hooks")]
        if any(spelling in word for word in words for spelling in spellings):
            return True
    paths = [expand_path(word.rpartition("=")[2], directory or "/") for word in words]
    if any(path and is_live_setup(path) for path in paths):
        return True
    # Writing into ~/.claude itself replaces them too: `cp -r src/hooks ~/.claude/`.
    names = {os.path.basename(word.rstrip("/")) for word in words}
    return LIVE_SETUP in paths and (command.name in {"rm", "mv", "rsync"} or bool(names & {"settings.json", "hooks"}))


def is_secret(path: str, session_cwd: str) -> bool:
    """True for a path that the deny rules of settings.json keep from being read."""
    name = os.path.basename(path)
    # fnmatchcase: a wildcard such as `.env*` or `.e*` that the shell would expand to `.env`.
    is_env = name.startswith(".env.") or fnmatchcase(".env", name) or fnmatchcase(".env.local", name)
    if is_env and name.startswith(".") and name not in ENV_EXAMPLES:
        return True
    folders = [os.path.join(session_cwd, "secrets"), *(os.path.join(HOME, folder) for folder in SECRET_FOLDERS)]
    inside = any(path == folder or path.startswith(folder + "/") for folder in folders)
    return inside or path in {os.path.join(HOME, name) for name in SECRET_FILES}


def read_words(command: Command) -> list[str]:
    """Words naming a file whose content the command may read or pass on."""
    arguments, reads, _ = redirections(command.words[1:])
    name = command.name
    shows_names = name in NAMES_ONLY or (name == "find" and only_reads(command))
    if shows_names or (name == "git" and not GIT_SHOWS_CONTENT & set(arguments)):
        return reads
    if name in GREPS:  # the first operand is the pattern, unless -e or -f gives it
        flags, operands = split_arguments(arguments, GREP_VALUE_OPTIONS)
        arguments = operands if {"-e", "-f"} & set(flags) else operands[1:]
    elif name in COPIERS:
        arguments = arguments[:-1]
    loaded = [word for option, word in pairs(["", *arguments]) if option not in READS_ITSELF]
    return [*reads, *(word for word in loaded if "://" not in word and word.partition("=")[0] not in READS_ITSELF)]


def secret_read(command: Command, directory: str | None, session_cwd: str) -> str:
    """The secret file that the command would read, or an empty string."""
    for word in read_words(command):
        candidates = [word, word.rpartition("=")[2].lstrip("@")]  # if=.env, --data=@.env
        if command.name == "git":
            candidates.append(word.rpartition(":")[2])  # HEAD:.env
        for candidate in candidates:
            path = expand_path(candidate, directory or "/")
            if path and is_secret(path, session_cwd):
                return path
    return ""


def check(text: str, cwd: str) -> None:
    commands = simple_commands(text)
    pipelines: dict[int, list[Command]] = {}
    for command in commands:
        pipelines.setdefault(command.pipeline, []).append(command)

    if any(download_into_shell(pipeline) for pipeline in pipelines.values()):
        block("a download is run as a program. Save the file, read it, then run it.")
    located = list(with_directories(commands, cwd))
    for command, directory in located:  # every block comes before the first question
        if edits_live_setup(command, directory):
            block(f"{command.name} is not read-only and names the live ~/.claude/settings.json or ~/.claude/hooks.")
        secret = secret_read(command, directory, cwd)
        if secret:
            block(f"{command.name} would read a secret file: {secret}")
    for command, directory in located:
        question = removal_question(command, directory, cwd, pipelines[command.pipeline])
        if question:
            ask(question)
        if writes_to_disk(command):
            ask(f"{command.name} writes to a disk or partition")
    if any(destroys_data(pipeline) for pipeline in pipelines.values()):
        ask("this command destroys data in a database")


if __name__ == "__main__":
    run_guard(check)
