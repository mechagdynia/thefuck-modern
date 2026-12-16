# -*- coding: utf-8 -*-

import pytest
from thefuck.types import Command
from thefuck.rules.heroku_not_command import match, get_new_command


suggest_output = '''
 ▸    log is not a heroku command.
 ▸    Perhaps you meant logs?
 ▸    Run heroku _ to run heroku logs.
 ▸    Run heroku help for a list of available commands.'''


@pytest.mark.parametrize('cmd', ['log'])
def test_match(cmd):
    assert match(
        Command('heroku {}'.format(cmd), suggest_output))


@pytest.mark.parametrize('script, output', [
    ('cat log', suggest_output)])
def test_not_match(script, output):
    assert not match(Command(script, output))


@pytest.mark.parametrize('cmd, result', [
    # The legacy output contains "heroku logs" which the legacy regex used to
    # return as a full replacement; the hardened regex extracts "logs".
    ('log', 'logs')])
def test_get_new_command(cmd, result):
    command = Command('heroku {}'.format(cmd), suggest_output)
    assert get_new_command(command) == result


def test_unsafe_output_is_rejected():
    """Regression test for nvbn/thefuck#1622: poisoned output must not be
    interpolated into the suggested command."""
    poisoned = (' ▸    Run heroku _ to run '
                'logs; touch /tmp/pwned# hacked.\n')
    assert get_new_command(Command('heroku log', poisoned)) is None
    # Safe plain commands are still accepted:
    assert get_new_command(
        Command('heroku log',
                ' ▸    Run heroku _ to run logs --app=my-app.\n')) \
        == 'logs --app=my-app'
