import re
from thefuck.utils import replace_argument
from thefuck.specific.git import git_support
from thefuck.validation import is_safe_ref


@git_support
def match(command):
    return ('push' in command.script_parts
            and 'git push --set-upstream' in command.output)


def _get_upstream_option_index(command_parts):
    if '--set-upstream' in command_parts:
        return command_parts.index('--set-upstream')
    elif '-u' in command_parts:
        return command_parts.index('-u')
    else:
        return None


@git_support
def get_new_command(command):
    # If --set-upstream or -u are passed, remove it and its argument. This is
    # because the remaining arguments are concatenated onto the command suggested
    # by git, which includes --set-upstream and its argument
    command_parts = command.script_parts[:]
    upstream_option_index = _get_upstream_option_index(command_parts)

    if upstream_option_index is not None:
        command_parts.pop(upstream_option_index)

        # In case of `git push -u` we don't have next argument:
        if len(command_parts) > upstream_option_index:
            command_parts.pop(upstream_option_index)
    else:
        # the only non-qualified permitted options are the repository and refspec; git's
        # suggestion include them, so they won't be lost, but would be duplicated otherwise.
        push_idx = command_parts.index('push') + 1
        while len(command_parts) > push_idx and command_parts[len(command_parts) - 1][0] != '-':
            command_parts.pop(len(command_parts) - 1)

    arguments = re.findall(r'git push (.*)', command.output)[-1].strip()
    # Security hardening (thebleep#2 class): the refspec text is extracted
    # from `command.output` and may contain attacker-controlled branch names
    # with shell metacharacters. Validate every non-option token against a
    # strict allowlist; fail closed (no suggestion) on anything unsafe.
    tokens = arguments.split()
    for token in tokens:
        if token.startswith('-'):
            # option flags like --set-upstream are fine; options with values
            # are validated below as separate tokens
            continue
        if not is_safe_ref(token):
            return
    return replace_argument(" ".join(command_parts), 'push',
                            'push {}'.format(arguments))
