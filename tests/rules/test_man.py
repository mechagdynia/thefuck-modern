import pytest

from thefuck.rules.man import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('command', [
    Command('man read', ''),
    Command('man 2 read', ''),
    Command('man 3 read', ''),
    Command('man -s2 read', ''),
    Command('man -s3 read', ''),
    Command('man -s 2 read', ''),
    Command('man -s 3 read', '')])
def test_match(command):
    assert match(command)


@pytest.mark.parametrize('command', [
    Command('man', ''),
    Command('man ', '')])
def test_not_match(command):
    assert not match(command)


@pytest.mark.parametrize('command, new_command', [
    (Command('man read', ''), ['man 3 read', 'man 2 read', 'read --help']),
    (Command('man missing', "No manual entry for missing\n"), ['missing --help']),
    (Command('man 2 read', ''), 'man 3 read'),
    (Command('man 3 read', ''), 'man 2 read'),
    (Command('man -s2 read', ''), 'man -s3 read'),
    (Command('man -s3 read', ''), 'man -s2 read'),
    (Command('man -s 2 read', ''), 'man -s 3 read'),
    (Command('man -s 3 read', ''), 'man -s 2 read')])
def test_get_new_command(command, new_command):
    assert get_new_command(command) == new_command


# Regression test for nvbn/thefuck#1629: digits inside the man page name
# must not be rewritten (`man python3` used to become `man pytho2`-ish).
@pytest.mark.parametrize('command, new_command', [
    (Command('man python3', ''), ['man 3 python3', 'man 2 python3',
                                  'python3 --help']),
    (Command('man 3 python3', ''), 'man 2 python3'),
    (Command('man 3to2', ''), ['man 3 3to2', 'man 2 3to2', '3to2 --help']),
    (Command('man gcc-3.3', ''), ['man 3 gcc-3.3', 'man 2 gcc-3.3',
                                  'gcc-3.3 --help']),
    (Command('man -s3 printf', ''), 'man -s2 printf')])
def test_digits_in_page_name_not_rewritten(command, new_command):
    assert get_new_command(command) == new_command
