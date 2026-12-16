import re

from thefuck.specific.npm import get_scripts, npm_available
from thefuck.utils import for_app, replace_command

enabled_by_default = npm_available


# The pattern requires a trailing newline after the script name: output
# without one (e.g. truncated stderr) must not match, otherwise
# `get_new_command` below would crash with IndexError. Found by the Phase 7
# fuzzing campaign.
_MISSING_SCRIPT_RE = re.compile(r'missing script: (.*)\n')


@for_app('npm')
def match(command):
    return (any(part.startswith('ru') for part in command.script_parts)
            and bool(_MISSING_SCRIPT_RE.search(command.output)))


def get_new_command(command):
    found = _MISSING_SCRIPT_RE.findall(command.output)
    if not found:
        return None
    misspelled_script = found[0]
    return replace_command(command, misspelled_script, get_scripts())
