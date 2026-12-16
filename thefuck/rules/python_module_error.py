import re

from thefuck.shells import shell

# Security hardening (nvbn/thefuck#1622): the module name is extracted from
# (potentially poisoned) command output, so only conservative Python module
# name characters are accepted; anything else is not matched at all.
MISSING_MODULE = (
    r"ModuleNotFoundError: No module named '([A-Za-z0-9_.-]+)'")


def match(command):
    return (bool(re.findall(MISSING_MODULE, command.output)))


def get_new_command(command):
    found = re.findall(MISSING_MODULE, command.output)
    if not found:
        return None
    return shell.and_("pip install {}".format(found[0]), command.script)
