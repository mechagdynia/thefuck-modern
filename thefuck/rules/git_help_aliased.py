from thefuck.specific.git import git_support
from thefuck.validation import is_safe_ref


@git_support
def match(command):
    return 'help' in command.script and ' is aliased to ' in command.output


@git_support
def get_new_command(command):
    aliased = command.output.split('`', 2)[2].split("'", 1)[0].split(' ', 1)[0]
    # Security hardening (thebleep#2 class): the alias name is extracted
    # from `command.output`; validate before splicing into the suggestion.
    if not is_safe_ref(aliased):
        return
    return 'git help {}'.format(aliased)
