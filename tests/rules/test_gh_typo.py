import pytest

from thefuck.rules.gh_typo import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('script', [
    'gh pu',
    'gh issu list',
    'gh reop clone',
    'gh aut login',
])
def test_match(script):
    assert match(Command(script, ''))


@pytest.mark.parametrize('script', [
    'gh pr list',
    'gh issue create',
    'gh repo clone x/y',
    'git status',
])
def test_not_match(script):
    assert not match(Command(script, ''))


@pytest.mark.parametrize('script, result', [
    ('gh pu', 'gh pr'),
    ('gh issu', 'gh issue'),
    ('gh reop', 'gh repo'),
    ('gh aut', 'gh auth'),
])
def test_get_new_command(script, result):
    assert get_new_command(Command(script, '')) == result