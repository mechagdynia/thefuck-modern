import pytest

from thefuck.rules.git_switch_create_branch import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('output', [
    "fatal: invalid reference: feature-x",
    "fatal: a branch named 'feature-x' already exists",
])
def test_match(output):
    assert match(Command('git switch -c feature-x', output))


@pytest.mark.parametrize('script, output', [
    ('git switch main', ''),
    ('git checkout -b feature-x', ''),
    ('git switch -c feature-x', ''),
])
def test_not_match(script, output):
    assert not match(Command(script, output))


def test_get_new_command():
    assert get_new_command(
        Command('git switch -c feature-x', '')) == 'git checkout -b feature-x'