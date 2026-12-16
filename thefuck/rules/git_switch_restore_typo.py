from thefuck.specific.git import git_support

SWITCH_SUBCOMMANDS = ['switch', 'restore', 'checkout', 'branch', 'merge',
                      'rebase', 'pull', 'push', 'fetch', 'commit', 'add',
                      'status', 'log', 'diff', 'show', 'tag', 'stash']
RESTORE_SUBCOMMANDS = ['restore', 'checkout', 'switch', 'clean', 'reset']


@git_support
def match(command):
    parts = command.script_parts
    if len(parts) < 2:
        return False
    if parts[1] == 'switch':
        return 'unknown option' in command.output \
            or 'did you mean' in command.output
    if parts[1] == 'restore':
        return 'unknown option' in command.output \
            or 'did you mean' in command.output
    return False


@git_support
def get_new_command(command):
    parts = command.script_parts
    if parts[1] == 'switch':
        # `git switch --help`-style misuse: suggest checkout/restore.
        return command.script.replace('switch', 'restore', 1)
    return command.script.replace('restore', 'checkout', 1)


priority = 900