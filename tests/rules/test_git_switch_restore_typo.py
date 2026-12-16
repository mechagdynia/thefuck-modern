import pytest

from thefuck.rules.git_switch_restore_typo import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('script, output', [
    ('git switch --foo', 'error: unknown option `foo`'),
    ('git switch --foo', "did you mean `--force`?"),
    ('git restore --foo', 'error: unknown option `foo`'),
])
def test_match(script, output):
    assert match(Command(script, output))


@pytest.mark.parametrize('script, output', [
    ('git switch main', ''),
    ('git restore file.txt', ''),
    ('git status', ''),
])
def test_not_match(script, output):
    assert not match(Command(script, output))


@pytest.mark.parametrize('script, result', [
    ('git switch --foo', 'git restore --foo'),
    ('git restore --foo', 'git checkout --foo'),
])
def test_get_new_command(script, result):
    assert get_new_command(Command(script, '')) == result