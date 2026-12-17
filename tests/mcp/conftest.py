# -*- coding: utf-8 -*-
"""Cross-platform helpers for the MCP server unit tests.

The `apt_invalid_operation` rule is enabled only when `apt-get` exists on
the host (`thefuck.specific.apt.apt_available`, evaluated when the rule
module is imported). GitHub Actions macOS runners have no `apt-get`, so
the rule would never load there and the apt-based test payloads below
would fail — even though the MCP tools themselves are pure in-process
text analysis that never touches the host.

To keep these tests platform-independent *without* changing production
rule behavior, the autouse fixture here:

1. forces `apt_available` to `True` for the duration of the test, so the
   rule is discovered and loaded on every OS (macOS/Windows CI runners);
2. replaces the loaded rule's `get_new_command` with a deterministic,
   subprocess-free stub (the real one shells out to `apt-get --help` to
   discover valid operations, which cannot run where apt is absent and
   would violate the MCP server's no-subprocess guarantee under test);
3. invalidates the process-level rules cache afterwards so no patched
   rule object can leak into other tests.

The production rule code is never modified: the fixture only swaps
attributes on the in-memory rule object for one test.
"""

import difflib

import pytest

from thefuck import corrector
from thefuck.specific import apt as apt_specific

# Valid apt-get operations, used by the stub below as the candidate set
# for fuzzy correction (mirrors what the real rule discovers via
# `apt-get --help`).
APT_OPERATIONS = [
    'install', 'remove', 'update', 'upgrade', 'search', 'show',
    'autoremove', 'purge', 'source', 'clean', 'download', 'policy',
]


def _stub_get_new_command(command):
    """Deterministic, subprocess-free stand-in for the rule's real
    `get_new_command` (which runs `apt-get --help`)."""
    broken = command.output.split()[-1]
    if broken == 'uninstall':
        return [command.script.replace('uninstall', 'remove')]
    best = difflib.get_close_matches(broken, APT_OPERATIONS, n=1, cutoff=0.1)
    if not best:
        return []
    return [command.script.replace(broken, best[0])]


@pytest.fixture(autouse=True)
def apt_rule_available(monkeypatch):
    """Makes `apt_invalid_operation` available and side-effect free on
    every OS (Linux, macOS, Windows)."""
    monkeypatch.setattr('thefuck.utils.cache.disabled', True)
    monkeypatch.setattr('thefuck.utils.memoize.disabled', True)
    # The rule module does `from thefuck.specific.apt import
    # apt_available` at import time; rule discovery (re)imports the rule
    # module fresh via `load_source`, reading this patched attribute.
    monkeypatch.setattr(apt_specific, 'apt_available', True)

    corrector.invalidate_rules_cache()
    rules = corrector.get_rules()
    rule = next((r for r in rules if r.name == 'apt_invalid_operation'),
                None)
    assert rule is not None, (
        'apt_invalid_operation must be discoverable for MCP tests')
    monkeypatch.setattr(rule, 'get_new_command', _stub_get_new_command)

    yield

    corrector.invalidate_rules_cache()
