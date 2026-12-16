import re

from thefuck.utils import for_app

# Security hardening (nvbn/thefuck#1622): the replacement command is taken
# from (potentially poisoned) command output, so only conservative command
# tokens (no shell metacharacters) are accepted.
regex = re.compile(r'Run "([A-Za-z0-9 ./:_@=-]+)" instead')


@for_app('yarn', at_least=1)
def match(command):
    return regex.findall(command.output)


def get_new_command(command):
    matches = regex.findall(command.output)
    if not matches:
        return None
    return matches[0]
