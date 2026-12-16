import re

from thefuck.specific.git import git_support


@git_support
def match(command):
    return "remote delete" in command.script


@git_support
def get_new_command(command):
    # Regression test for nvbn/thefuck#1549 (DeprecationWarning on Python 3.13+):
    # positional `count` argument is deprecated, use the `count` keyword.
    return re.sub(r"delete", "remove", command.script, count=1)
