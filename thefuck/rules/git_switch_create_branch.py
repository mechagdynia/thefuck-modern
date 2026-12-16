from thefuck.specific.git import git_support


@git_support
def match(command):
    parts = command.script_parts
    if len(parts) < 3:
        return False
    if parts[1] != 'switch' or parts[2] != '-c':
        return False
    return 'invalid reference' in command.output \
        or 'a branch named' in command.output


@git_support
def get_new_command(command):
    # `git switch -c <branch>` fails when the branch does not exist yet
    # in some workflows; the robust equivalent is `git checkout -b`.
    return command.script.replace('switch -c', 'checkout -b', 1)


priority = 900