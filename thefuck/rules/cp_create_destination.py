import os

from thefuck.shells import shell
from thefuck.utils import for_app


def _get_parent_dir(path):
    """Returns the parent directory of `path` as a relative path.

    A bare filename (no `/`) has the current directory as parent, which
    always exists, so it is reported as `''` (meaning: nothing to create).
    """
    head, _tail = os.path.split(path)
    return head if os.path.isabs(head) else ''


@for_app("cp", "mv")
def match(command):
    # Regression test for nvbn/thefuck#1632: `cp`/`mv` also print
    # "No such file or directory" when the SOURCE is missing; in that case
    # `mkdir -p` of the destination is wrong (for `mv` it would silently
    # create an unwanted directory). Only match when the destination's
    # parent directory is missing. Filesystem checks are pure relative
    # path ops (no I/O beyond stat), so they stay fast and deterministic
    # without knowing the user's cwd mapping.
    if "No such file or directory" in command.output:
        parent = _get_parent_dir(command.script_parts[-1])
        return bool(parent) and not os.path.isdir(parent)
    return (command.output.startswith("cp: directory")
            and command.output.rstrip().endswith("does not exist"))


def get_new_command(command):
    return shell.and_(u"mkdir -p {}".format(command.script_parts[-1]), command.script)
