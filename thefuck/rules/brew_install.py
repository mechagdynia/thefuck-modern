import re

from thefuck.specific.brew import brew_available
from thefuck.utils import for_app

# Security hardening (nvbn/thefuck#1622): formula names come from
# (potentially poisoned) command output, so only conservative formula-name
# characters are accepted and anything else is rejected instead of being
# interpolated into the suggested shell command.
_SAFE_FORMULA_RE = re.compile(r'^[A-Za-z0-9@._+/-]+$')

enabled_by_default = brew_available


def _get_suggestions(str):
    # Trailing '?' from the "Did you mean ...?" prompt is not part of any
    # formula name; strip it before splitting.
    str = str.rstrip('?').strip()
    suggestions = str.replace(" or ", ", ").split(", ")
    return suggestions


@for_app('brew', at_least=2)
def match(command):
    is_proper_command = ('install' in command.script and
                         'No available formula' in command.output and
                         'Did you mean' in command.output)
    return is_proper_command


def get_new_command(command):
    matcher = re.search(
        'Warning: No available formula with the name "(?:[^"]+)"\\.'
        ' Did you mean (.+)', command.output)
    if matcher is None:
        return []
    suggestions = _get_suggestions(matcher.group(1))
    return ['brew install ' + formula
            for formula in suggestions
            if _SAFE_FORMULA_RE.match(formula)]
