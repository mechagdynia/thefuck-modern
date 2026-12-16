import pytest
from thefuck.rules.git_pull import match, get_new_command
from thefuck.types import Command


@pytest.fixture
def output():
    return '''There is no tracking information for the current branch.
Please specify which branch you want to merge with.
See git-pull(1) for details

    git pull <remote> <branch>

If you wish to set tracking information for this branch you can do so with:

    git branch --set-upstream-to=origin/master my-branch

'''


def test_match(output):
    assert match(Command('git pull', output))
    assert not match(Command('git pull', ''))
    assert not match(Command('ls', output))


def test_get_new_command(output):
    assert (get_new_command(Command('git pull', output))
            == "git branch --set-upstream-to=origin/master my-branch "
               "&& git pull")


def test_get_new_command_uses_dynamic_remote():
    """Remote comes from git's own output, not a hardcoded 'origin'."""
    output = '''There is no tracking information for the current branch.
Please specify which branch you want to merge with.

    git branch --set-upstream-to=upstream/main main
'''
    assert (get_new_command(Command('git pull', output))
            == "git branch --set-upstream-to=upstream/main main "
               "&& git pull")


@pytest.mark.parametrize('hint', [
    # Injection payloads in the remote name.
    '    git branch --set-upstream-to=origin/master;touch PWNED main\n',
    '    git branch --set-upstream-to=up$(id)/main main\n',
    # Injection payloads in the local branch name.
    '    git branch --set-upstream-to=origin/main main`id`\n',
    '    git branch --set-upstream-to=origin/main main; rm -rf ~\n',
])
def test_unsafe_hint_fails_closed(hint):
    output = ('There is no tracking information for the current branch.\n'
              + hint)
    assert get_new_command(Command('git pull', output)) is None


def test_no_hint_line_returns_none():
    output = 'error: no such remote\n'
    assert get_new_command(Command('git pull', output)) is None
