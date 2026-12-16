# -*- coding: utf-8 -*-
"""H3 + N2: MCP server upgrades.

Pins the Stage-5 additions to the stdio MCP server:
- optional `exit_code` argument with bounded coercion;
- read-only tool annotations on all registered tools;
- structured suggestion payloads with safety metadata;
- the deterministic `explain_failure` tool.
"""

import asyncio
import json

import pytest

from thefuck.entrypoints import mcp_server


class TestSafeExitCode:
    def test_none_passthrough(self):
        assert mcp_server._safe_exit_code(None) is None

    @pytest.mark.parametrize('value, expected', [
        (1, 1),
        (127, 127),
        ('2', 2),
        (-5, -1),                    # clamped low
        (2**40, 2**31 - 1),          # clamped high
        ('not-a-number', None),
        ({}, None),
        (None, None),
    ])
    def test_coercion(self, value, expected):
        assert mcp_server._safe_exit_code(value) == expected

    def test_fix_shell_command_accepts_exit_code(self):
        result = json.loads(
            mcp_server.fix_shell_command('apt-get instal vim',
                                         'E: Invalid operation instal',
                                         exit_code=100))
        assert result['corrected']['command'] == 'apt-get install vim'

    def test_malformed_exit_code_does_not_raise(self):
        result = json.loads(
            mcp_server.fix_shell_command('apt-get instal vim',
                                         'E: Invalid operation instal',
                                         exit_code='bogus'))
        assert isinstance(result, dict)


class TestSuggestionPayload:
    @pytest.fixture
    def payload(self):
        return json.loads(
            mcp_server.fix_shell_command('apt-get instal vim',
                                         'E: Invalid operation instal'))

    def test_payload_fields(self, payload):
        corrected = payload['corrected']
        assert set(corrected) == {'command', 'rule', 'priority',
                                  'is_destructive', 'risk_reason'}

    def test_rule_attributed(self, payload):
        assert payload['corrected']['rule'] == 'apt_invalid_operation'

    def test_benign_suggestion_not_destructive(self, payload):
        assert payload['corrected']['is_destructive'] is False
        assert payload['corrected']['risk_reason'] is None

    def test_at_most_three_suggestions(self):
        result = json.loads(
            mcp_server.fix_shell_command('gti status', ''))
        assert len(result['all']) <= 3

    def test_empty_scripts_filtered(self):
        """Fail-closed rules that yield no script must not leak
        null/empty suggestions into `all`."""
        result = json.loads(
            mcp_server.fix_shell_command('git push', ''))
        for suggestion in result['all']:
            assert suggestion['command']


class TestExplainFailure:
    def test_explains_known_failure(self):
        result = json.loads(
            mcp_server.explain_failure('apt-get instal vim',
                                       'E: Invalid operation instal'))
        assert result['explained'] is True
        assert result['rule'] == 'apt_invalid_operation'
        assert result['error_excerpt'].startswith('E: Invalid operation')
        assert 'apt-get install vim' in result['suggestions']

    def test_abstains_when_nothing_matches(self):
        result = json.loads(
            mcp_server.explain_failure('echo hello world', ''))
        assert result['explained'] is False
        assert result['rule'] is None
        assert result['suggestions'] == []
        assert 'abstain' in result['diagnosis']

    def test_no_match_does_not_raise(self):
        result = json.loads(mcp_server.explain_failure('', ''))
        assert isinstance(result, dict)


class TestToolAnnotations:
    def test_all_tools_read_only_annotated(self):
        async def _check():
            tools = await mcp_server.mcp.list_tools()
            by_name = {tool.name: tool for tool in tools}
            assert 'fix_shell_command' in by_name
            assert 'check_known_patterns' in by_name
            assert 'explain_failure' in by_name
            for name in ('fix_shell_command', 'check_known_patterns',
                         'explain_failure'):
                annotations = by_name[name].annotations
                assert annotations.read_only_hint is True, name
                assert annotations.destructive_hint is False, name
                assert annotations.open_world_hint is False, name

        asyncio.run(_check())