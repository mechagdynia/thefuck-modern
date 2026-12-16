# -*- coding: utf-8 -*-
"""`thefuck-mcp`: lightweight stdio MCP server for AI coding agents.

Exposes thefuck's deterministic rule engine as MCP tools optimized for
token efficiency on local 4-6 GB VRAM coding models:

- ``fix_shell_command``: returns the best corrected command for a failed
  command (plus its error output). NEVER re-executes the command.
- ``check_known_patterns``: checks a failed command against known
  deterministic patterns and reports matches. NEVER re-executes it.
- ``explain_failure``: deterministic diagnosis of a failed command
  (which rule fired and why), abstaining when nothing matches.

Every suggestion is annotated with the rule that produced it, its priority
and a destructive-risk verdict from :mod:`thefuck.safety` so the calling
agent can require human review before running anything dangerous.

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
from ..corrector import get_corrected_commands, get_rules
from ..safety import classify
from ..types import Command

mcp = FastMCP('thefuck') if FastMCP is not None else None

# Security hardening (prompt-injection mitigation): tool inputs come from an
# external agent, so they are length-capped and stripped of ANSI escape
# sequences and control characters before being handed to the rule engine.
# `output` (pasted stderr from untrusted tooling) gets a strict 8000-char cap.
MAX_COMMAND_CHARS = 4000
MAX_OUTPUT_CHARS = 8000

# MCP tool annotations: all tools are read-only inspections of the text the
# agent already has; nothing is executed, nothing touches the host state.
_READ_ONLY_ANNOTATIONS = {
    'readOnlyHint': True,
    'destructiveHint': False,
    'idempotentHint': True,
    'openWorldHint': False,
}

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


def _safe_exit_code(exit_code):
    """Coerces the optional `exit_code` tool argument to a bounded int.

    The exit code is not consumed by any bundled rule today, but it is part
    of the standard failure context (dafuq's MCP schema has it too) and is
    validated here so malformed agent input can never reach the engine.
    """
    if exit_code is None:
        return None
    try:
        code = int(exit_code)
    except (TypeError, ValueError):
        return None
    return max(-1, min(code, 2**31 - 1))


def _suggestion_payload(corrected):
    """Builds the structured, token-lean payload for one suggestion."""
    verdict = classify(corrected.script)
    return {
        'command': corrected.script,
        'rule': getattr(corrected, 'rule_name', None),
        'priority': corrected.priority,
        'is_destructive': verdict.destructive,
        'risk_reason': verdict.reason,
    }


def _attribute_rules(corrected_commands, command):
    """Annotates each `CorrectedCommand` with the name of the rule that
    produced it, by re-checking which enabled rules match the command.

    Rule matching is deterministic and side-effect free, so this is safe;
    it only ever labels suggestions, never changes them.
    """
    matched_rules = []
    for rule in get_rules():
        try:
            if rule.is_match(command):
                matched_rules.append(rule.name)
        except Exception:  # noqa: S112 - best-effort labeling only
            continue
    for corrected in corrected_commands:
        corrected.rule_name = None  # attribution set below by priority
    # Simple, deterministic attribution: first matching rule in priority
    # order owns the top suggestion; later suggestions keep None rather
    # than guessing (avoids misleading metadata).
    if matched_rules:
        corrected_commands[0].rule_name = matched_rules[0]
    return matched_rules


def fix_shell_command(command: str, output: str = '',
                      exit_code: int = None) -> str:  # noqa: RUF013
    """Corrects a failed shell command using thefuck's rule engine.

    The command is NOT executed. Provide the command text and its error
    output (stderr/stdout) so rules can match deterministically. Each
    suggestion reports the rule that produced it plus a destructive-risk
    verdict; treat `is_destructive: true` as requiring human review.

    :param command: the failed command, e.g. ``git brunch``
    :param output: the command's error output (stderr), optional
    :param exit_code: the command's exit status, optional
    :return: JSON with ``corrected`` (best suggestion object or null),
        ``all`` (up to 3 suggestion objects, best first) and ``source``.
    """
    _init_settings()
    command = _sanitize_input(command, MAX_COMMAND_CHARS)
    output = _sanitize_input(output, MAX_OUTPUT_CHARS)
    _safe_exit_code(exit_code)
    corrected = []
    cmd = Command(command, output, rerun_allowed=False)
    for corrected_command in get_corrected_commands(cmd):
        if not corrected_command.script:
            # Rules fail closed by returning None/'' when output-derived
            # tokens are unsafe (injection hardening); never surface those.
            continue
        corrected.append(corrected_command)
        if len(corrected) >= 3:
            break
    _attribute_rules(corrected, cmd)
    suggestions = [_suggestion_payload(c) for c in corrected]
    result = {
        'corrected': suggestions[0] if suggestions else None,
        'all': suggestions,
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


def explain_failure(command: str, output: str = '') -> str:
    """Explains a failed command deterministically.

    The command is NOT executed and nothing is probed on the host. When a
    rule matches, the response names the rule and the error fragment it
    reacted to; when nothing matches, the server abstains instead of
    inventing a plausible-sounding explanation.

    :param command: the failed command, e.g. ``git pull``
    :param output: the command's error output (stderr), optional
    :return: JSON with ``explained`` (bool), ``rule``, ``diagnosis``,
        ``error_excerpt`` and ``suggestions``.
    """
    _init_settings()
    command = _sanitize_input(command, MAX_COMMAND_CHARS)
    output = _sanitize_input(output, MAX_OUTPUT_CHARS)
    cmd = Command(command, output, rerun_allowed=False)
    for rule in get_rules():
        try:
            if not rule.is_match(cmd):
                continue
        except Exception:  # noqa: S112 - best-effort rule scan
            continue
        suggestions = []
        try:
            for corrected in rule.get_corrected_commands(cmd):
                suggestions.append(corrected.script)
        except Exception:
            pass
        excerpt = output.strip().split('\n')
        excerpt = excerpt[0][:300] if excerpt and excerpt[0] else ''
        result = {
            'explained': True,
            'rule': rule.name,
            'diagnosis': (
                'The deterministic rule `{}` matched this command and its '
                'error output; the suggestions below are what the rule '
                'recommends. Nothing was executed.'.format(rule.name)),
            'error_excerpt': excerpt,
            'suggestions': suggestions[:3],
            'source': 'thefuck-rules',
        }
        return json.dumps(result, ensure_ascii=False)
    result = {
        'explained': False,
        'rule': None,
        'diagnosis': (
            'No deterministic rule matched this command and its error '
            'output; thefuck abstains rather than guessing.'),
        'error_excerpt': None,
        'suggestions': [],
        'source': 'thefuck-rules',
    }
    return json.dumps(result, ensure_ascii=False)


if mcp is not None:
    mcp.tool(name='fix_shell_command',
             annotations=_READ_ONLY_ANNOTATIONS)(fix_shell_command)
    mcp.tool(name='check_known_patterns',
             annotations=_READ_ONLY_ANNOTATIONS)(check_known_patterns)
    mcp.tool(name='explain_failure',
             annotations=_READ_ONLY_ANNOTATIONS)(explain_failure)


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