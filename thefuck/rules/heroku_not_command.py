import re

from thefuck.utils import for_app

# Security hardening (nvbn/thefuck#1622): the suggested command is taken from
# (potentially poisoned) command output, so only conservative command tokens
# (no shell metacharacters) are accepted.
_COMMAND_RE = re.compile(
    r'Run heroku _ to run (?:heroku\s+)?([A-Za-z0-9][A-Za-z0-9 ./:_@=-]*?)'
    r'[.]')


@for_app('heroku')
def match(command):
    return 'Run heroku _ to run' in command.output


def get_new_command(command):
    matches = _COMMAND_RE.findall(command.output)
    if not matches:
        return None
    return matches[0]
