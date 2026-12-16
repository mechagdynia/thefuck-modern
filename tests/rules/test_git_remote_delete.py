import warnings

import pytest

from thefuck.rules.git_remote_delete import get_new_command, match
from thefuck.types import Command


def test_match():
    assert match(Command('git remote delete foo', ''))


@pytest.mark.parametrize('command', [
    Command('git remote remove foo', ''),
    Command('git remote add foo', ''),
    Command('git commit', '')
])
def test_not_match(command):
    assert not match(command)


@pytest.mark.parametrize('command, new_command', [
    (Command('git remote delete foo', ''), 'git remote remove foo'),
    (Command('git remote delete delete', ''), 'git remote remove delete'),
])
def test_get_new_command(command, new_command):
    assert get_new_command(command) == new_command


# Regression test for nvbn/thefuck#1549 (pytest 9 / Python 3.13+): the rule
# must not emit DeprecationWarning about positional `count` in re.sub.
def test_no_deprecation_warning():
    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        assert get_new_command(Command('git remote delete foo', '')) == \
            'git remote remove foo'
