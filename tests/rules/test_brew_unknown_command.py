import pytest

from thefuck.rules.brew_unknown_command import _brew_commands, get_new_command, match
from thefuck.types import Command


@pytest.fixture
def brew_unknown_cmd():
    return '''Error: Unknown command: inst'''


@pytest.fixture
def brew_unknown_cmd2():
    return '''Error: Unknown command: instaa'''


def test_match(brew_unknown_cmd):
    assert match(Command('brew inst', brew_unknown_cmd))
    for command in _brew_commands():
        assert not match(Command('brew ' + command, ''))


def test_get_new_command(brew_unknown_cmd, brew_unknown_cmd2):
    assert (get_new_command(Command('brew inst', brew_unknown_cmd))
            == ['brew list', 'brew install', 'brew uninstall'])

    cmds = get_new_command(Command('brew instaa', brew_unknown_cmd2))
    assert 'brew install' in cmds
    assert 'brew uninstall' in cmds


# Regression test for nvbn/thefuck#1644: newer Homebrew (4+/7) prints
# "Error: Invalid usage: Unknown command: brew isntall" — the old regex
# crashed with IndexError and suggested nothing.
def test_match_new_homebrew_format():
    output = 'Error: Invalid usage: Unknown command: brew isntall'
    assert match(Command('brew isntall wget', output))


def test_get_new_command_new_homebrew_format():
    output = 'Error: Invalid usage: Unknown command: brew isntall'
    cmds = get_new_command(Command('brew isntall wget', output))
    assert any(cmd.startswith('brew install') for cmd in cmds)


# Regression test for nvbn/thefuck#1644 (hyphenated subcommands, e.g.
# `brew doctor --force` style names) and defensive behaviour.
def test_hyphenated_command_in_output():
    output = 'Error: Invalid usage: Unknown command: brew tap-new'
    assert match(Command('brew tap-new foo/bar', output))


# Regression test for nvbn/thefuck#1644: unexpected output must not crash.
def test_unparseable_output_does_not_crash():
    output = 'Error: Unknown command happened, who knows'
    assert not match(Command('brew foo', output))
    assert get_new_command(Command('brew foo', output)) == 'brew foo'
