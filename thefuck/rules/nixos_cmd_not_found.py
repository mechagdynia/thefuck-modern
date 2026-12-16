import re

from thefuck.shells import shell
from thefuck.specific.nix import nix_available

# Security hardening (nvbn/thefuck#1622): the package name is extracted from
# command output, so only conservative nix attribute name characters are
# accepted. `match` additionally requires the attribute name to be the last
# token of the line (optionally followed by trailing whitespace), so poisoned
# output like `nix-env -iA nixos.x; rm` is rejected instead of being
# interpolated into the suggested command.
regex = re.compile(r'nix-env -iA ([A-Za-z0-9._+-]+)\s*$')
enabled_by_default = nix_available


def match(command):
    return bool(regex.search(command.output))


def get_new_command(command):
    found = regex.search(command.output)
    if found is None:
        return None
    return shell.and_('nix-env -iA {}'.format(found.group(1)), command.script)
