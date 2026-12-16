from subprocess import PIPE, Popen

from thefuck.shells import shell
from thefuck.specific.git import git_support
from thefuck.utils import replace_argument


def _get_default_branch():
    """Returns the repo's default branch (`init.defaultBranch` config),
    falling back to `master` when it cannot be determined.

    Regression test for nvbn/thefuck#1341 / #1313: `master` used to be
    hardcoded, breaking the rule in repos whose default branch is `main`.
    The git call only happens in `get_new_command` (after the user already
    accepted a correction), never in `match`, so rule-matching speed and
    the MCP no-re-execution guarantee are unaffected.
    """
    try:
        with Popen(['git', 'config', '--get', 'init.defaultBranch'],
                   stdout=PIPE, stderr=PIPE) as proc:
            output, _ = proc.communicate()
        branch = output.decode('utf-8').strip()
        if branch:
            return branch
    except Exception:
        pass
    return 'master'


@git_support
def match(command):
    return (
        ("branch -d" in command.script or "branch -D" in command.script)
        and "error: Cannot delete branch '" in command.output
        and "' checked out at '" in command.output
    )


@git_support
def get_new_command(command):
    return shell.and_("git checkout {}".format(_get_default_branch()), "{}").format(
        replace_argument(command.script, "-d", "-D")
    )
