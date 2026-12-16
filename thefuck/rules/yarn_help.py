import re

from thefuck.system import open_command
from thefuck.utils import for_app

# Only allow URLs made of safe characters; anything else (e.g. shell
# metacharacters from poisoned output) is rejected.
# Regression test for nvbn/thefuck#1531 (command injection via
# user-controlled yarn output concatenated into open_command).
_SAFE_URL_RE = re.compile(r'^https?://[A-Za-z0-9./?=_~%#:,&+-]+$')


@for_app('yarn', at_least=2)
def match(command):
    return (command.script_parts[1] == 'help'
            and 'for documentation about this command.' in command.output)


def get_new_command(command):
    found = re.findall(
        r'Visit ([^ ]*) for documentation about this command.',
        command.output)
    if not found:
        return None
    url = found[0]
    if not _SAFE_URL_RE.match(url):
        # Refuse to open anything that is not a plain http(s) URL.
        return None

    return open_command(url)
