from thefuck.shells import shell
from thefuck.specific.git import git_support
from thefuck.validation import is_safe_ref


@git_support
def match(command):
    return 'pull' in command.script and 'set-upstream' in command.output


def _find_hint_line(output):
    """Returns the `git branch --set-upstream-to=<remote>/<branch> <branch>`
    hint line from git's output, or None."""
    marker = 'git branch --set-upstream-to='
    for line in output.split('\n'):
        line = line.strip()
        if line.startswith(marker):
            # Return only the actionable tokens, dropping the literal
            # "git branch" prefix: the caller splits on whitespace.
            return line[len('git branch'):].strip()
    return None


@git_support
def get_new_command(command):
    line = _find_hint_line(command.output)
    if line is None:
        return
    # Expected format:
    #   git branch --set-upstream-to=<remote>/<branch> <branch>
    # After dropping the "git branch" prefix the line holds exactly
    # two tokens: `--set-upstream-to=<remote>/<upstream_branch>` and
    # `<local branch>`.
    parts = line.split()
    if len(parts) != 2 or not parts[0].startswith('--set-upstream-to='):
        return
    upstream_spec, branch = parts[0].split('=', 1)[1], parts[1]
    if '/' not in upstream_spec:
        return
    remote, upstream_branch = upstream_spec.split('/', 1)
    # Security hardening (thebleep#2 / pay-respects#97 class): remote, branch
    # and upstream names come from `command.output` and may carry shell
    # metacharacters from attacker-controlled refs. Validate all of them
    # against a strict allowlist and fail closed otherwise.
    if not (is_safe_ref(remote) and is_safe_ref(branch)
            and is_safe_ref(upstream_branch)):
        return
    set_upstream = 'git branch --set-upstream-to={}/{} {}'.format(
        remote, upstream_branch, branch)
    return shell.and_(set_upstream, command.script)
