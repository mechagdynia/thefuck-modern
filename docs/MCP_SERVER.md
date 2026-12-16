# thefuck-modern MCP server reference

`thefuck-mcp` is a stdio [Model Context Protocol](https://modelcontextprotocol.io/)
server built on [FastMCP](https://gofastmcp.com/) that exposes thefuck's
deterministic rule engine as tools for AI coding agents.

Design principles:

- **Read-only by construction** — tools only match rules in-process on the
  strings they are given. They never spawn, re-run or probe anything on the
  host (verified by `tests/test_mcp_server.py::TestNoReExecutionGuarantee`).
- **Token-lean** — every tool returns compact JSON, capped suggestion
  counts and no verbose prose.
- **Fail-closed** — tokens extracted from hostile command output that fail
  the allowlists in [`thefuck/validation.py`](../thefuck/validation.py)
  suppress the suggestion entirely.
- **Honest** — `explain_failure` abstains when no rule matches instead of
  inventing an explanation.

## Running the server

| method | command |
|--------|---------|
| pip | `pip install 'thefuck-modern[mcp]'` then `thefuck-mcp` |
| uvx | `uvx --from 'thefuck-modern[mcp]' thefuck-mcp` |
| Docker | `docker build -t thefuck-modern:local .` then `docker run -i --rm thefuck-modern:local` |

Without the `[mcp]` extra the `thefuck-mcp` script exits with a clear,
actionable error instead of a traceback.

The server communicates over **stdio** using JSON-RPC 2.0. Server info is
reported as `{"name": "thefuck", "version": "4.2.10"}`.

## Client configuration

Claude Code:

```bash
claude mcp add thefuck -- thefuck-mcp
```

Claude Desktop / Cursor / Zoo Code (`claude_desktop_config.json`,
`~/.cursor/mcp.json`, Zoo Code MCP settings — pick one):

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "thefuck-mcp"
    }
  }
}
```

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "uvx",
      "args": ["--from", "thefuck-modern[mcp]", "thefuck-mcp"]
    }
  }
}
```

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "thefuck-modern:local"]
    }
  }
}
```

## Input limits (all tools)

| parameter | limit | handling |
|-----------|-------|----------|
| `command` | 4 000 chars | truncated |
| `output` | 8 000 chars | truncated |
| `exit_code` | bounded int | clamped to `[-1, 2^31-1]`, invalid values ignored |
| all strings | — | ANSI escape sequences stripped |

All tools are annotated `readOnlyHint: true`,
`openWorldHint: false`, `destructiveHint: false` — no side effects, no
network, no filesystem writes.

---

## Tool reference

### `fix_shell_command`

Returns the best corrected command plus up to 3 alternatives.

**Arguments**

| name | type | required | description |
|------|------|----------|-------------|
| `command` | string | yes | the failed command text |
| `output` | string | no | the command's error output (stderr) |
| `exit_code` | integer | no | the command's exit status |

**Example request**

```json
{
  "name": "fix_shell_command",
  "arguments": {
    "command": "git brunch",
    "output": "git: 'brunch' is not a git command.",
    "exit_code": 1
  }
}
```

**Example response** (`content[0].text`, JSON-encoded)

```json
{
  "corrected": {
    "command": "git branch",
    "rule": "git_not_command",
    "priority": 10,
    "is_destructive": false,
    "risk_reason": null
  },
  "all": [
    { "command": "git branch", "rule": "git_not_command", "priority": 10, "is_destructive": false, "risk_reason": null },
    { "command": "git brunch", "rule": null, "priority": 100000, "is_destructive": false, "risk_reason": null }
  ],
  "source": "thefuck-rules"
}
```

`corrected` is `null` when nothing matched. `is_destructive: true` means
the wrapper-aware classifier in [`thefuck/safety.py`](../thefuck/safety.py)
flagged the suggestion (e.g. `rm -rf`, `mkfs`, system-path redirects) —
agents should require human review in that case.

### `check_known_patterns`

Cheap pre-flight check: which deterministic rules would fire?

**Arguments**

| name | type | required | description |
|------|------|----------|-------------|
| `command` | string | yes | the failed command text |
| `output` | string | no | the command's error output |

**Example request**

```json
{
  "name": "check_known_patterns",
  "arguments": {
    "command": "apt-get instal vim",
    "output": "E: Invalid operation instal"
  }
}
```

**Example response**

```json
{
  "matches": ["apt_invalid_operation"],
  "suggestions": ["apt-get install vim"],
  "source": "thefuck-rules"
}
```

Returns at most 5 rule matches and 3 suggestions.

### `explain_failure`

Deterministic diagnosis. Names the rule that matched and the error
fragment it reacted to; **abstains** when nothing matches rather than
generating a plausible-sounding explanation.

**Arguments**

| name | type | required | description |
|------|------|----------|-------------|
| `command` | string | yes | the failed command text |
| `output` | string | no | the command's error output |

**Example request**

```json
{
  "name": "explain_failure",
  "arguments": {
    "command": "git push origin main",
    "output": "error: src refspec main does not match any"
  }
}
```

**Example response (matched)**

```json
{
  "explained": true,
  "rule": "git_push_without_commits",
  "diagnosis": "The deterministic rule `git_push_without_commits` matched this command and its error output; the suggestions below are what the rule recommends. Nothing was executed.",
  "error_excerpt": "error: src refspec main does not match any",
  "suggestions": ["git push -u origin main"],
  "source": "thefuck-rules"
}
```

**Example response (no match — abstention)**

```json
{
  "explained": false,
  "rule": null,
  "diagnosis": "No deterministic rule matched this command and its error output; thefuck abstains rather than guessing.",
  "error_excerpt": null,
  "suggestions": [],
  "source": "thefuck-rules"
}
```

---

## Safety architecture (deep-dive)

### Fail-closed validation — `thefuck/validation.py`

Every token a rule extracts from `command.output` (branch names, remotes,
package names, file paths, ...) must pass a strict allowlist before it can
appear in a suggestion:

- `is_safe_ref` — refs/branches/remotes: `^[A-Za-z0-9][A-Za-z0-9._/@+-]*$`
- `is_safe_option` — CLI options: leading `-`/`--` plus a safe body
- `is_safe_path` — paths without metacharacters

Any token containing shell metacharacters (`;`, `$`, backticks, quotes,
...) **suppresses the suggestion entirely**. So poisoned output like

```
error: src refspec main;touch /tmp/PWNED does not match any
```

yields no suggestion at all, while benign refs still suggest correctly.

### Destructive classification — `thefuck/safety.py`

`classify(script)` unwraps known wrappers (`sudo`, `doas`, `env`, `nice`,
`timeout`, `gtimeout`, `watch`, `xargs`, ...) — including value-consuming
options like `sudo -u root` and bare durations like `timeout 10` — then
flags destructive commands: `rm -rf /`, `mkfs`, `dd of=/dev/...`,
`chmod -R 777 /`, redirects into system directories (`> /etc/...`), and
more. The CLI refuses to auto-accept (`-y`/`--yeah`) a destructive
correction unless `--force-destructive` is passed; MCP clients get the
verdict as `is_destructive`/`risk_reason` on each suggestion.

### No re-execution guarantee

The tools receive the failed command as **text** and only perform
in-process rule matching. Nothing is ever spawned. This is enforced by
construction (no subprocess imports in the MCP path) and locked in by
tests that mock `Popen` and assert it is never called.

### Rule cache

Rule discovery is memoized per process
(`thefuck/corrector.py: get_rules()`), cutting warm MCP call latency ~4x
(measured: 11.9 ms -> 3.0 ms p50).