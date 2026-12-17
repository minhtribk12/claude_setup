# Tools this setup needs

Checked on this computer on 2026-12-13 with `command -v <tool>` and the version command shown.

## Command-line tools

| Tool | Used by | Check | Found here |
|---|---|---|---|
| `claude` | Everything. `onFailure` in `settings.json` needs v2.1.295 or later | `claude --version` | 2.1.346 |
| `python3` | `hooks/git_guard.py`, `hooks/destructive_guard.py`, `checks/` (standard library only, 3.9 or later) | `python3 --version` | 3.11.7 |
| `git` | The Git rules in `CLAUDE.md`; `checks/test_hooks.py` builds two test repositories | `git --version` | 2.43.0 |
| `gh` | Pull requests and review replies | `gh --version` | 2.63.2 |
| `uv` | Python environments (`uv sync`, `uv add`) | `uv --version` | 0.10.9 |
| `ruff` | Lint and format (`rules/python.md`, repo template) | `ruff --version` | 0.15.10 |
| `mypy` | Type check | `mypy --version` | 1.8.0 |
| `pytest` | Tests | `pytest --version` | 8.4.2 |
| `pre-commit` | Repo template checks | `pre-commit --version` | 4.5.1 |
| `node` | Image export in the `diagram-design` plugin only | `node --version` | v20.20.0 |
| `bash` | The `superpowers` plugin's SessionStart hook (`run-hook.cmd`) | `bash --version` | present |

## No longer needed

| Tool | Why |
|---|---|
| `dot` (graphviz) | Diagrams moved to the `diagram-design` plugin. Installed here (2.43.0); the `Bash(dot *)` allow rule is removed |
| `jq` | The guards parse JSON in Python. Installed here (1.6), not required |
| `block-no-verify` (npm) | Replaced by `hooks/git_guard.py` |

## Only if Bash sandboxing is turned on

| Tool | Check | Found here |
|---|---|---|
| `bwrap` (bubblewrap) | `bwrap --version` | 0.9.0 |
| `socat` | `command -v socat` | missing |

## MCP servers

| Server | Where it is set | Decision | Why |
|---|---|---|---|
| `atlassian` | `~/.claude.json`, user scope (HTTP, `https://mcp.atlassian.com/v2/mcp`) | Keep | Jira tickets feed commit subjects and `TODO(<ticket>)`. On a new computer: `claude mcp add --scope user --transport http atlassian https://mcp.atlassian.com/v2/mcp`. The old `mcpServers` block in `settings.json` was not the server in use and is removed |
| Gmail, Google Calendar, Google Drive, Slack, Microsoft 365, Claude Docs | The claude.ai account, not `settings.json` | Owner decides | Their tool names load in every session. To turn all off in Claude Code: `"disableClaudeAiConnectors": true` |
| `claude-in-chrome`, `claude-artifacts`, `easel`, `ide` | Built in or from the app | Leave | Not controlled by this setup |

## Plugins

| Plugin | State | Needs |
|---|---|---|
| `superpowers` | on | `bash` |
| `diagram-design` | on | `node` for image export only |
| `frontend-design`, `ui-ux-pro-max`, `i-have-adhd` | off | Turn on with `/plugin` when wanted |
