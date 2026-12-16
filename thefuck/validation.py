# -*- coding: utf-8 -*-
"""Strict validation helpers for identifiers extracted from command output.

Several rules extract branch names, remote names, paths or option tokens out
of `command.output` (text an attacker may influence, e.g. via a malicious
git branch name) and splice them into a suggested command. That suggestion is
later evaluated by the user's shell, so any shell metacharacter in the
extracted value becomes a command-injection vector (the same class as
stamparm/thebleep#2).

These helpers are deliberately fail-closed: when a value does not match the
strict allowlist, the calling rule must NOT suggest anything.
"""

import re

# Conservative allowlist for git refs / branch / remote names and simple
# pathspec-ish tokens:
#   - letters, digits and the punctuation git itself allows in refs;
#   - NO shell metacharacters at all ( ; & | $ ` ' " \n < > ( ) { } space
#     and quotes included): quotes are rejected too, because an embedded
#     quote can terminate a quoting context and re-open injection. Git's
#     own hints quote special branch names, and those branches are exactly
#     the attacker-controlled ones we must fail closed on;
#   - no leading '-' (would be parsed as an option) and no '~^:?*[\`
#     anywhere (disallowed in git ref components anyway).
_REF_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._/@+-]*$')

# Allowlist for single option tokens spliced from tool output (e.g. the
# "did you mean --foo?" suggestions): plain long/short options only.
_OPTION_RE = re.compile(r'^--?[A-Za-z0-9][A-Za-z0-9_-]*$')

# Allowlist for file/directory path tokens taken from error messages.
_PATH_RE = re.compile(r'^[A-Za-z0-9._/@~+-][A-Za-z0-9._/@~+ -]*$')


def is_safe_ref(value):
    """Returns True when `value` is safe to splice into a shell command
    as a single git ref/branch/remote token.

    Any value containing a shell metacharacter (including quotes) is
    rejected — fail closed, so poisoned output never yields a suggestion.
    """
    if not value or not isinstance(value, str):
        return False
    return bool(_REF_RE.match(value))


def is_safe_option(value):
    """Returns True when `value` looks like a plain CLI option token."""
    if not value or not isinstance(value, str):
        return False
    return bool(_OPTION_RE.match(value))


def is_safe_path(value):
    """Returns True when `value` is a conservative safe path token."""
    if not value or not isinstance(value, str):
        return False
    return bool(_PATH_RE.match(value))