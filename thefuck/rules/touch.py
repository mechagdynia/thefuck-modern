import re

from thefuck.shells import shell
from thefuck.utils import for_app


@for_app('touch')
def match(command):
    return 'No such file or directory' in command.output


def get_new_command(command):
    # The path may be absent from the output (e.g. truncated stderr);
    # in that case there is nothing to `mkdir -p`, so return the original
    # command unchanged instead of crashing with IndexError. Found by the
    # Phase 7 fuzzing campaign.
    found = re.findall(
        r"touch: (?:cannot touch ')?(.+)/.+'?:", command.output)
    if not found:
        return command.script
    path = found[0]
    return shell.and_(u'mkdir -p {}'.format(path), command.script)
