"""Shared code for the guard hooks: read the hook input and split a shell command line.

The guards judge real invocations, not text. A command line is split into simple
commands (program plus arguments) so that a flag inside a quoted message, a search
pattern or a heredoc body is never mistaken for a flag of the program.

A shape the parser cannot follow raises UnparsedError, and the guard then asks the owner.
"""

from __future__ import annotations

import itertools
import json
import os
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish"}
KEYWORDS = {"{", "}", "!", "if", "then", "else", "elif", "do", "while", "until"}
# Wrapper -> the option letters of that wrapper whose value is the next word.
WRAPPERS = {
    "timeout": "sk", "time": "", "nice": "n", "nohup": "", "stdbuf": "ioe", "command": "", "builtin": "",
    "sudo": "ugpCDRTUh", "doas": "uC", "env": "uCS", "exec": "a", "xargs": "nIPLdsE",
}  # fmt: skip
# Wrappers a permission rule also looks through (permissions.md, "Wrappers").
RULE_WRAPPERS = {"timeout", "time", "nice", "nohup", "stdbuf", "command", "builtin"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
DURATION = re.compile(r"^\d+(\.\d+)?[smhd]?$")
REDIRECT = re.compile(r"^(?:\d*|&)(<>|>>|>|<)(.*)$")
VARIABLE = re.compile(r"\$(?:\{(\w+)(?:[-:?+=][^}]*)?\}|(\w+))")
HOME = os.path.expanduser("~")
# Programs that read the files they are given and never change them.
READ_ONLY = {"cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg", "diff", "cmp", "ls", "stat",
             "file", "wc", "du", "sha256sum", "sha1sum", "md5sum", "jq", "test", "[", "[[", "cd", "pushd", "echo",
             "printf", "realpath", "readlink"}  # fmt: skip
FIND_ACTIONS = ("-delete", "-exec", "-ok", "-fprint", "-fls")
MAX_SCRIPT_NESTING = 3  # sh -c inside sh -c
MAX_SCAN_NESTING = 40  # $( inside $(


class UnparsedError(Exception):
    """The command line has a shape the parser does not follow."""


@dataclass
class Command:
    """One simple command: its words, the pipeline it belongs to, and how it was written."""

    words: list[str]
    pipeline: int
    # Placeholder word -> the commands inside that $(...), `...` or <(...).
    substitutions: dict[str, list[Command]] = field(default_factory=dict)
    assignments: list[str] = field(default_factory=list)
    stdin_text: str = ""  # heredoc bodies
    # False when a permission rule may not see this command as written: its first
    # word is quoted, or it sits behind sudo/env/xargs or inside `sh -c` text.
    plain: bool = True

    @property
    def name(self) -> str:
        return os.path.basename(self.words[0]) if self.words else ""

    def substituted(self, word: str) -> list[Command]:
        """The commands of the substitution that `word` starts with, if any."""
        return next((inner for mark, inner in self.substitutions.items() if word.startswith(mark)), [])


class _Level:
    """One nesting level of the scan: the command and the word being read."""

    def __init__(self, counter: Iterator[int], commands: list[Command], pipeline: int) -> None:
        self.counter = counter
        self.commands = commands
        self.current = Command([], pipeline)
        self.word: list[str] | None = None
        self.found: list[Command] = []
        self.heredocs: list[tuple[str, bool, Command]] = []

    def add(self, piece: str, quoted: bool = False) -> None:
        if self.word is None:
            self.word = []
            if quoted and not self.current.words:
                self.current.plain = False
        self.word.append(piece)

    def end_word(self) -> None:
        if self.word is not None:
            self.current.words.append("".join(self.word))
            self.word = None

    def end_command(self, same_pipeline: bool = False) -> None:
        self.end_word()
        if self.current.words:
            self.commands.append(self.current)
            self.found.append(self.current)
        self.current = Command([], self.current.pipeline if same_pipeline else next(self.counter))


class _Scanner:
    def __init__(self, text: str, counter: Iterator[int]) -> None:
        self.text = text
        self.size = len(text)
        self.counter = counter
        self.commands: list[Command] = []
        self.depth = 0

    def scan(self, start: int = 0, closer: str = "", pipeline: int | None = None) -> tuple[int, list[Command]]:
        """Scan from `start` to `closer` (or the end). Return the next index and the commands found."""
        self.depth += 1
        if self.depth > MAX_SCAN_NESTING:
            raise UnparsedError("the command is nested too deeply to check")
        level = _Level(self.counter, self.commands, next(self.counter) if pipeline is None else pipeline)
        i = start
        while i < self.size and not (closer and self.text[i] == closer):
            for handler in (self._quote, self._substitution, self._layout, self._operator):
                after = handler(level, i)
                if after is not None:
                    i = after
                    break
            else:
                level.add(self.text[i])
                i += 1
        level.end_command()
        self.depth -= 1
        return min(i + 1, self.size), level.found

    def _following(self, i: int) -> str:
        return self.text[i + 1] if i + 1 < self.size else ""

    def _quote(self, level: _Level, i: int) -> int | None:
        char = self.text[i]
        if char == "\\":
            if self._following(i) != "\n":  # backslash-newline joins two lines
                level.add(self._following(i), quoted=True)
            return i + 2
        if char == "$" and self._following(i) == "'":  # $'...' keeps backslash escapes
            return self._escaped_until(level, i + 2, "'")
        if char == "'":
            end = self.text.find("'", i + 1)
            end = self.size if end == -1 else end
            level.add(self.text[i + 1 : end], quoted=True)
            return end + 1
        if char == '"':
            return self._escaped_until(level, i + 1, '"')
        return None

    def _escaped_until(self, level: _Level, i: int, closer: str) -> int:
        """Read a quoted string in which a backslash escapes the next character."""
        level.add("", quoted=True)
        while i < self.size and self.text[i] != closer:
            if self.text[i] == "\\" and i + 1 < self.size:
                level.add(self.text[i + 1])
                i += 2
            elif closer == '"' and self.text.startswith("$(", i):
                i = self._substitute(level, i + 2, ")")
            elif closer == '"' and self.text[i] == "`":
                i = self._substitute(level, i + 1, "`")
            else:
                level.add(self.text[i])
                i += 1
        return i + 1

    def _substitute(self, level: _Level, start: int, closer: str) -> int:
        """Scan a command substitution and leave a placeholder for it in the current word."""
        after, inner = self.scan(start, closer)
        placeholder = f"\x00{len(level.current.substitutions)}\x00"
        level.current.substitutions[placeholder] = inner
        level.add(placeholder)
        return after

    def _substitution(self, level: _Level, i: int) -> int | None:
        char = self.text[i]
        if char in "$<>" and self._following(i) == "(":
            return self._substitute(level, i + 2, ")")
        if char == "`":
            return self._substitute(level, i + 1, "`")
        return None

    def _layout(self, level: _Level, i: int) -> int | None:
        char = self.text[i]
        if char == "#" and level.word is None:
            end = self.text.find("\n", i)
            return self.size if end == -1 else end
        if char in " \t\r":
            level.end_word()
            return i + 1
        if char == "\n":
            level.end_command()
            return self._heredoc_bodies(level, i + 1)
        if self.text.startswith("<<<", i):  # here-string: the next word is the input
            level.end_word()
            level.add("<<<")
            level.end_word()
            return i + 3
        if self.text.startswith("<<", i):
            return self._heredoc_start(level, i)
        return None

    def _heredoc_start(self, level: _Level, i: int) -> int:
        strip_tabs = self.text.startswith("<<-", i)
        i += 3 if strip_tabs else 2
        while i < self.size and self.text[i] in " \t":
            i += 1
        end = i
        while end < self.size and self.text[end] not in " \t\n;&|()<>":
            end += 1
        level.heredocs.append((self.text[i:end].replace("'", "").replace('"', "").replace("\\", ""), strip_tabs,
                               level.current))  # fmt: skip
        return end

    def _heredoc_bodies(self, level: _Level, i: int) -> int:
        """Keep each pending heredoc body as its command's input, so it is never read as commands."""
        for delimiter, strip_tabs, owner in level.heredocs:
            body: list[str] = []
            while i < self.size:
                end = self.text.find("\n", i)
                end = self.size if end == -1 else end
                line, i = self.text[i:end], min(end + 1, self.size)
                if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                    break
                body.append(line)
            owner.stdin_text += "\n".join(body) + "\n"
        level.heredocs = []
        return i

    def _operator(self, level: _Level, i: int) -> int | None:
        char, following = self.text[i], self._following(i)
        if char == "&" and (following == ">" or (i > 0 and self.text[i - 1] in "<>")):
            return None  # part of a redirection such as 2>&1
        if char == "|" and following != "|":
            level.end_command(same_pipeline=True)
            return i + (2 if following == "&" else 1)
        if char in ";&|)":
            level.end_command()
            return i + (2 if following == char and char in "&|" else 1)
        if char == "(":
            level.end_word()
            # `cmd | ( sh )`: a subshell that starts a pipeline stage stays in that pipeline.
            pipeline = None if level.current.words else level.current.pipeline
            level.end_command(same_pipeline=True)
            return self.scan(i + 1, ")", pipeline)[0]
        return None


def _strip_prefixes(command: Command) -> None:
    """Drop leading keywords, variable assignments and wrappers such as `sudo -u x` or `timeout 30`."""
    words, i = command.words, 0
    while i < len(words):
        name = os.path.basename(words[i])
        if ASSIGNMENT.match(words[i]):
            command.assignments.append(words[i])
            i += 1
        elif words[i] in KEYWORDS:
            i += 1
        elif name in WRAPPERS:
            command.plain = command.plain and name in RULE_WRAPPERS
            i += 1
            while i < len(words):
                word = words[i]
                if ASSIGNMENT.match(word):
                    command.assignments.append(word)
                elif word.startswith("-"):
                    command.plain = False  # the docs show rules looking through `timeout 30`, not through options
                    if len(word) == 2 and word[1] in WRAPPERS[name]:
                        i += 1  # skip the option's value too
                elif not (name == "timeout" and DURATION.match(word)):
                    break
                i += 1
        else:
            break
    command.words = words[i:]


def _inner_script(command: Command) -> str | None:
    """Return the script text of `sh -c '<text>'`, `sh <<EOF` or `eval <text>`, if this command is one."""
    if command.name == "eval":
        return " ".join(command.words[1:])
    if command.name in SHELLS:
        for index, word in enumerate(command.words[1:-1], start=1):
            if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", word):
                return command.words[index + 1]
        return command.stdin_text or None
    return None


def simple_commands(text: str, _counter: Iterator[int] | None = None, _depth: int = 0) -> list[Command]:
    """Every simple command in `text`, in order, including those inside `sh -c` and `eval` text."""
    counter = _counter or itertools.count()
    scanner = _Scanner(text, counter)
    scanner.scan()
    result: list[Command] = []
    for command in scanner.commands:
        _strip_prefixes(command)
        if not command.words:
            continue
        result.append(command)
        script = _inner_script(command)
        if not script:
            continue
        if _depth >= MAX_SCRIPT_NESTING or script.startswith("$"):
            raise UnparsedError(f"{command.name} runs text the guard cannot read")
        for inner in simple_commands(script, counter, _depth + 1):
            inner.plain = False
            result.append(inner)
    return result


def redirections(words: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Split words into (arguments, files read through `<`, files written through `>`)."""
    arguments: list[str] = []
    reads: list[str] = []
    writes: list[str] = []
    pending: list[str] | None = None  # the list that takes the next word, after a bare `>` or `<`
    for word in words:
        match = None if word == "<<<" else REDIRECT.match(word)
        if pending is not None:
            pending.append(word)
            pending = None
        elif match is None:
            arguments.append(word)
        elif not re.fullmatch(r"&(\d+|-)", match.group(2)):  # 2>&1 names no file
            files = reads if match.group(1) == "<" else writes
            target = match.group(2).lstrip("&|")
            if target:
                files.append(target)
            else:
                pending = files
    return arguments, reads, writes


def only_reads(command: Command) -> bool:
    """True for a program that reads its file arguments and cannot change them as written."""
    arguments = command.words[1:]
    if command.name == "find":
        return not any(argument.startswith(FIND_ACTIONS) for argument in arguments)
    if command.name == "sed":  # -i, -ni, -i.bak and --in-place edit the file
        return not any(re.match(r"-[a-zA-Z]*i|--in-place", argument) for argument in arguments)
    return command.name in READ_ONLY


def changed_paths(command: Command) -> list[str]:
    """Words that may name a file the command changes: redirect targets, and every argument unless it only reads."""
    arguments, _, writes = redirections(command.words)
    return writes if only_reads(command) else [*writes, *arguments[1:]]


def expand_variables(word: str, directory: str | None) -> str:
    """Replace `~` and the variables the guard knows: HOME, PWD and, when set, TMPDIR. Others stay as written."""
    known = {"HOME": HOME, "PWD": directory, "TMPDIR": os.environ.get("TMPDIR")}
    word = VARIABLE.sub(lambda match: known.get(match.group(1) or match.group(2)) or match.group(0), word)
    return HOME + word[1:] if word == "~" or word.startswith("~/") else word


def expand_path(word: str, directory: str | None) -> str | None:
    """Absolute path that a word names. None when it holds something the guard cannot expand."""
    word = expand_variables(word, directory)
    unknown = "$" in word or "\x00" in word or word.startswith("~") or not word
    if unknown or (directory is None and not os.path.isabs(word)):
        return None
    return os.path.normpath(os.path.join(directory or "/", word))


def with_directories(commands: list[Command], cwd: str) -> Iterator[tuple[Command, str | None]]:
    """Pair each command with the directory it runs in, following earlier `cd` and `pushd` commands.

    The directory is None once the line moves somewhere the guard cannot follow, such as `cd "$REPO"`.
    """
    directory: str | None = cwd
    pushed: list[str | None] = []
    for command in commands:
        if command.name == "pushd":
            pushed.append(directory)
        if command.name in {"cd", "pushd"}:
            targets = [word for word in redirections(command.words[1:])[0] if word == "-" or not word.startswith("-")]
            if len(targets) == 1:
                directory = None if targets[0] == "-" else expand_path(targets[0], directory)
            elif not targets:
                directory = HOME if command.name == "cd" else None
        elif command.name == "popd":
            directory = pushed.pop() if pushed else None
        yield command, directory


def split_arguments(
    arguments: list[str], value_options: set[str], attached_options: str = ""
) -> tuple[list[str], list[str]]:
    """Split arguments into flags (`-x`, `--long`) and positionals.

    `value_options` lists the options whose next word is a value, so that value
    is not read as a flag. A cluster such as `-am` is split into `-a`, `-m`.
    `attached_options` are letters whose value is the rest of the cluster (`-uno`).
    """
    flags: list[str] = []
    positionals: list[str] = []
    skip = False
    for index, argument in enumerate(arguments):
        if skip:
            skip = False
        elif argument == "--":
            positionals.extend(arguments[index + 1 :])
            break
        elif argument.startswith("--"):
            flags.append(argument.split("=", 1)[0])
            skip = argument in value_options
        elif argument.startswith("-") and len(argument) > 1:
            for position, letter in enumerate(argument[1:], start=1):
                flags.append("-" + letter)
                if "-" + letter in value_options:
                    skip = position == len(argument) - 1
                    break
                if letter in attached_options:
                    break
        else:
            positionals.append(argument)
    return flags, positionals


def has_long_flag(flags: list[str], option: str, shortest: int) -> bool:
    """True when a flag is `option` or a prefix of it at least `shortest` long (git accepts prefixes)."""
    return any(len(flag) >= shortest and option.startswith(flag) for flag in flags)


def read_bash_command() -> tuple[str, str]:
    """Return (command, cwd) from the PreToolUse JSON on stdin. Exit 0 when the call is not Bash."""
    try:
        data = json.load(sys.stdin)
    except ValueError:
        block("cannot read the hook input")
    if not isinstance(data, dict) or data.get("tool_name") != "Bash":
        sys.exit(0)
    tool_input = data.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str):
        sys.exit(0)
    cwd = data.get("cwd")
    return command, cwd if isinstance(cwd, str) and cwd else os.getcwd()


def block(reason: str) -> None:
    """Refuse the tool call: exit 2 with the reason on stderr (hooks.md, "Exit code 2")."""
    sys.stderr.write(f"Blocked: {reason}\n")
    sys.exit(2)


def ask(reason: str) -> None:
    """Send the tool call to the owner's permission prompt (hooks.md, "PreToolUse decision control")."""
    decision = {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}
    sys.stdout.write(json.dumps({"hookSpecificOutput": decision}) + "\n")
    sys.exit(0)


def run_guard(check: Callable[[str, str], None]) -> None:
    """Run a guard on the hook input. Anything the guard cannot judge becomes a question, never a crash."""
    text, cwd = read_bash_command()
    try:
        check(text, cwd)
    except UnparsedError as error:
        ask(str(error))
    except Exception as error:  # noqa: BLE001 - a guard bug must not block or silently pass a command
        ask(f"the guard could not check this command ({type(error).__name__})")
