# -*- coding: utf-8 -*-
"""Tests for the `thefuck-mcp` stdio MCP server.

Includes the Phase 3B.3 guarantee: MCP tools NEVER re-execute the failed
command on the host (no subprocess spawning during tool calls).
"""

import json
from unittest import mock

import pytest

from thefuck.entrypoints import mcp_server


class TestFixShellCommand:
    def test_returns_corrected_command(self):
        result = json.loads(
            mcp_server.fix_shell_command('apt-get instal vim',
                                         'E: Invalid operation instal'))
        # Structured payload: {command, rule, priority, is_destructive,
        # risk_reason} per suggestion.
        assert result['corrected']['command'] == 'apt-get install vim'
        assert result['corrected']['rule'] == 'apt_invalid_operation'
        assert result['source'] == 'thefuck-rules'
        assert 'apt-get install vim' in [s['command'] for s in result['all']]
        assert isinstance(result['corrected']['is_destructive'], bool)

    def test_empty_output_still_works(self):
        result = json.loads(mcp_server.fix_shell_command('l', ''))
        assert isinstance(result['all'], list)

    def test_no_match_returns_null(self):
        result = json.loads(mcp_server.fix_shell_command('echo hello', ''))
        assert result['corrected'] is None

    def test_long_inputs_are_capped(self):
        # Should not raise, just truncate.
        result = json.loads(
            mcp_server.fix_shell_command('x' * 10000, 'y' * 10000))
        assert result['source'] == 'thefuck-rules'
        assert result['corrected'] is None

    def test_ansi_escapes_are_stripped(self):
        """Prompt-injection mitigation: ANSI/control sequences from
        untrusted output must be removed before rule matching."""
        sanitized = mcp_server._sanitize_input(
            'apt-get instal vim\x1b[31m\nE: Invalid operation instal\x1b[0m'
            '\x07\x08\x1b]0;title\x07', 8000)
        assert '\x1b' not in sanitized
        assert '\x07' not in sanitized
        assert '\x08' not in sanitized
        assert 'apt-get instal vim' in sanitized
        assert 'E: Invalid operation instal' in sanitized

    def test_output_hard_capped_at_8000_chars(self):
        assert mcp_server.MAX_OUTPUT_CHARS == 8000
        sanitized = mcp_server._sanitize_input('a' * 20000,
                                               mcp_server.MAX_OUTPUT_CHARS)
        assert len(sanitized) == 8000

    def test_tools_do_not_rerun_or_spawn(self):
        with mock.patch('thefuck.output_readers.rerun.Popen') as popen:
            result = json.loads(
                mcp_server.fix_shell_command(
                    'apt-get instal vim', 'E: Invalid operation instal'))
            popen.assert_not_called()
        # Structured suggestions, never raw re-execution.
        assert isinstance(result['corrected'], dict)


class TestCheckKnownPatterns:
    def test_reports_matching_rules(self):
        result = json.loads(
            mcp_server.check_known_patterns(
                'apt-get instal vim', 'E: Invalid operation instal'))
        assert 'apt_invalid_operation' in result['matches']
        assert 'apt-get install vim' in result['suggestions']

    def test_no_matches(self):
        result = json.loads(mcp_server.check_known_patterns('echo hi', ''))
        assert 'apt_invalid_operation' not in result['matches']
        assert all('apt-get' not in s for s in result['suggestions'])


class TestNoReExecutionGuarantee:
    """Phase 3B.3: tools must never re-execute commands on the host."""

    @pytest.mark.parametrize('tool, args', [
        ('fix_shell_command', ('apt-get instal vim',
                               'E: Invalid operation instal')),
        ('check_known_patterns', ('apt-get instal vim',
                                  'E: Invalid operation instal')),
    ])
    def test_no_subprocess_during_tool_call(self, tool, args):
        with mock.patch('thefuck.output_readers.rerun.Popen',
                        side_effect=AssertionError('subprocess spawned!')), \
                mock.patch('subprocess.run',
                           side_effect=AssertionError('subprocess.run!')), \
                mock.patch('subprocess.call',
                           side_effect=AssertionError('subprocess.call!')), \
                mock.patch('subprocess.check_output',
                           side_effect=AssertionError('check_output!')), \
                mock.patch('os.system',
                           side_effect=AssertionError('os.system!')), \
                mock.patch('os.popen',
                           side_effect=AssertionError('os.popen!')):
            result = getattr(mcp_server, tool)(*args)
        # Tools return a JSON string that must parse.
        parsed = json.loads(result)
        assert isinstance(parsed, dict)

    def test_module_has_no_subprocess_import(self):
        import inspect
        source = inspect.getsource(mcp_server)
        # The MCP module must not import or execute subprocesses at all.
        assert 'import subprocess' not in source
        assert 'Popen' not in source
        assert 'os.system' not in source
        assert 'check_output' not in source
        # And commands are built with the no-re-execution flag.
        assert 'rerun_allowed=False' in source

    def test_no_re_execution_with_dangerous_command(self):
        # Even a command that would be "fixed" into something harmful
        # must not be run: the tool only returns a JSON string.
        result = json.loads(
            mcp_server.fix_shell_command('rm -rf /tmp/whatever', ''))
        assert isinstance(result, dict)
        assert result['source'] == 'thefuck-rules'


class TestServerSetup:
    def test_fastmcp_instance_exists(self):
        assert mcp_server.mcp is not None

    def test_tools_registered(self):
        import asyncio

        async def _names():
            tools = await mcp_server.mcp.list_tools()
            return {tool.name for tool in tools}

        names = asyncio.run(_names())
        assert 'fix_shell_command' in names
        assert 'check_known_patterns' in names

    def test_main_without_fastmcp_exits(self, monkeypatch):
        monkeypatch.setattr(mcp_server, 'FastMCP', None)
        with pytest.raises(SystemExit):
            mcp_server.main()