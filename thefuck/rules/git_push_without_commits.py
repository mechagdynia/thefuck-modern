import re
from subprocess import PIPE, Popen

from thefuck.shells import shell
from thefuck.specific.git import git_support


def _repo_has_commits():
    """Returns `True` when HEAD resolves (the repo has at least one commit).

    `git rev-parse` is a cheap local operation (~ms); it only runs when the
    refspec error is present, so normal invocations are unaffected.
    """
    try:
        with Popen(['git', 'rev-parse', 'HEAD'],
                   stdout=PIPE, stderr=PIPE) as proc:
            proc.communicate()
        return proc.returncode == 0
    except Exception:
        return False


@git_support
def match(command):
    if not re.search(r"src refspec \w+ does not match any", command.output):
        return False
    # Regression test for nvbn/thefuck#1645: the same error also occurs when
    # the branch *name* is a typo in a repo that already has commits; only
    # suggest "Initial commit" when the repo genuinely has no commits.
    return not _repo_has_commits()


def get_new_command(command):
    return shell.and_('git commit -m "Initial commit"', command.script)
