import re

from thefuck.utils import for_app, replace_argument

_FIX_RE = re.compile(r'Did you mean [`"](?:yarn )?([^`"]*)[`"]')


@for_app('yarn', at_least=1)
def match(command):
    # Require the full "Did you mean `x`" pattern, not just the phrase:
    # otherwise unrelated output containing "Did you mean" (e.g. from a
    # brew error) would match and crash `get_new_command` below.
    # Found by the Phase 7 fuzzing campaign.
    return bool(_FIX_RE.search(command.output))


def get_new_command(command):
    broken = command.script_parts[1]
    found = _FIX_RE.findall(command.output)
    if not found:
        return None
    fix = found[0]

    return replace_argument(command.script, broken, fix)
