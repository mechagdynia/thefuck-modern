from thefuck.rules import git_push_without_commits
from thefuck.rules.git_push_without_commits import get_new_command, match
from thefuck.types import Command

REFSPEC_OUTPUT = ("error: src refspec master does not match any\n"
                  "error: failed to...")


def test_match(monkeypatch):
    # Repo without commits: HEAD does not resolve.
    monkeypatch.setattr(git_push_without_commits, '_repo_has_commits',
                        lambda: False)
    assert match(Command("git push -u origin master", REFSPEC_OUTPUT))


def test_not_match():
    script = "git push -u origin master"
    assert not match(Command(script, "Everything up-to-date"))


# Regression test for nvbn/thefuck#1645: when the repo already has commits,
# the refspec error is a branch-name typo and "Initial commit" must not be
# suggested.
def test_not_match_when_repo_has_commits(monkeypatch):
    monkeypatch.setattr(git_push_without_commits, '_repo_has_commits',
                        lambda: True)
    assert not match(Command("git push origin mian", REFSPEC_OUTPUT))


def test_get_new_command():
    script = "git push -u origin master"
    new_command = 'git commit -m "Initial commit" && git push -u origin master'
    assert get_new_command(Command(script, REFSPEC_OUTPUT)) == new_command
