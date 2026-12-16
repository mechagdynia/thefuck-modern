# -*- coding: utf-8 -*-
"""`thefuck-mcp`: lightweight stdio MCP server for AI coding agents.

Exposes thefuck's deterministic rule engine as MCP tools optimized for
token efficiency on local 4-6 GB VRAM coding models:

- ``fix_shell_command``: returns the best corrected command for a failed
  command (plus its error output). NEVER re-executes the command.
- ``check_known_patterns``: checks a failed command against known
  deterministic patterns and reports matches. NEVER re-executes it.

## No re-execution guarantee (Phase 3B.3)

Legacy thefuck's #1 pain point was re-running the failed command (or the
corrected one) on the host. Here the AI agent passes ``output``
(stderr/stdout) directly as a tool argument, and the server NEVER
spawns a subprocess: tools only run in-process rule matching. Commands
are constructed with ``rerun_allowed=False`` (see
``thefuck.types.Command``), which disables the legacy output
re-execution path entirely. This is verified by
``tests/test_mcp_server.py``.
"""

import json
import os
import re

try:
    from fastmcp import FastMCP
except ImportError:  # pragma: no cover
    FastMCP = None

from ..conf import settings
from ..corrector import get_corrected_commands
from ..types import Command

mcp = FastMCP('thefuck') if FastMCP is not None else None

# Security hardening (prompt-injection mitigation): tool inputs come from an
# external agent, so they are length-capped and stripped of ANSI escape
# sequences and control characters before being handed to the rule engine.
# `output` (pasted stderr from untrusted tooling) gets a strict 8000-char cap.
MAX_COMMAND_CHARS = 4000
MAX_OUTPUT_CHARS = 8000

# Matches ANSI/VT escape sequences (CSI, OSC, charset selection, etc.)
# plus other C0/C1 control characters (except \t and \n).
_ANSI_ESCAPE_RE = re.compile(
    r'\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-_])'
    r'|[\x00-\x08\x0b-\x1f\x7f-\x9f]')


def _sanitize_input(value, max_chars):
    """Caps and sanitizes an externally-supplied tool input."""
    value = (value or '')[:max_chars]
    return _ANSI_ESCAPE_RE.sub('', value)


def _init_settings():
    """Initializes thefuck settings for in-process rule matching."""
    settings.init(None)


def fix_shell_command(command: str, output: str = '') -> str:
    """Corrects a failed shell command using thefuck's rule engine.

    The command is NOT executed. Provide the command text and its error
    output (stderr/stdout) so rules can match deterministically.

    :param command: the failed command, e.g. ``git brunch``
    :param output: the command's error output (stderr), optional
    :return: JSON with ``corrected`` (best suggestion or null),
        ``all`` (up to 3 suggestions, best first) and ``source``.
    """
    _init_settings()
    command = _sanitize_input(command, MAX_COMMAND_CHARS)
    output = _sanitize_input(output, MAX_OUTPUT_CHARS)
    corrected = []
    cmd = Command(command, output, rerun_allowed=False)
    for corrected_command in get_corrected_commands(cmd):
        corrected.append(corrected_command.script)
        if len(corrected) >= 3:
            break
    result = {
        'corrected': corrected[0] if corrected else None,
        'all': corrected,
        'source': 'thefuck-rules',
    }
    return json.dumps(result, ensure_ascii=False)


def check_known_patterns(command: str, output: str = '') -> str:
    """Checks a failed command against thefuck's known error patterns.

    The command is NOT executed. Returns a JSON report of which
    deterministic rules would fire for the given command + output.

    :param command: the failed command, e.g. ``apt-get instal foo``
    :param output: the command's error output (stderr), optional
    :return: JSON with ``matches`` (rule names) and ``suggestions``.
    """
    from ..corrector import get_rules

    _init_settings()
    command = _sanitize_input(command, MAX_COMMAND_CHARS)
    output = _sanitize_input(output, MAX_OUTPUT_CHARS)
    cmd = Command(command, output, rerun_allowed=False)
    matches = []
    suggestions = []
    for rule in get_rules():
        if rule.is_match(cmd):
            matches.append(rule.name)
            for corrected in rule.get_corrected_commands(cmd):
                suggestions.append(corrected.script)
            if len(matches) >= 5:
                break
    result = {
        'matches': matches,
        'suggestions': suggestions[:3],
        'source': 'thefuck-rules',
    }
    return json.dumps(result, ensure_ascii=False)


if mcp is not None:
    mcp.tool(name='fix_shell_command')(fix_shell_command)
    mcp.tool(name='check_known_patterns')(check_known_patterns)


def main():
    """Console entry point for the `thefuck-mcp` script."""
    if FastMCP is None:
        raise SystemExit(
            'thefuck-mcp requires the `mcp` extra: '
            'pip install thefuck-modern[mcp]')
    # Guard against accidental environment influence on rule matching.
    os.environ.setdefault('TF_NO_COLORS', '1')
    mcp.run()


if __name__ == '__main__':
    main()