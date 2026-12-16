import pytest

from thefuck.rules.git_branch_delete_checked_out import get_new_command, match
from thefuck.types import Command


@pytest.fixture
def output():
    return "error: Cannot delete branch 'foo' checked out at '/bar/foo'"


@pytest.mark.parametrize("script", ["git branch -d foo", "git branch -D foo"])
def test_match(script, output):
    assert match(Command(script, output))


@pytest.mark.parametrize("script", ["git branch -d foo", "git branch -D foo"])
def test_not_match(script):
    assert not match(Command(script, "Deleted branch foo (was a1b2c3d)."))


@pytest.mark.parametrize(
    "script, new_command",
    [
        ("git branch -d foo", "git checkout master && git branch -D foo"),
        ("git branch -D foo", "git checkout master && git branch -D foo"),
    ],
)
def test_get_new_command(script, new_command, output, monkeypatch):
    # Deterministic fallback when `git config init.defaultBranch` fails.
    monkeypatch.setattr(
        'thefuck.rules.git_branch_delete_checked_out._get_default_branch',
        lambda: 'master')
    assert get_new_command(Command(script, output)) == new_command


# Regression test for nvbn/thefuck#1341 / #1313: the default branch is
# no longer hardcoded to `master`.
def test_get_new_command_uses_default_branch(output, monkeypatch):
    monkeypatch.setattr(
        'thefuck.rules.git_branch_delete_checked_out._get_default_branch',
        lambda: 'main')
    assert get_new_command(Command('git branch -d foo', output)) == \
        'git checkout main && git branch -D foo'
