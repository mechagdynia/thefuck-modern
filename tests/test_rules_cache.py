# -*- coding: utf-8 -*-
"""N1: process-level rule discovery caching.

Rule discovery (glob + import of every rule module) dominates CLI/MCP
startup. The cache must compute the rule list exactly once per process and
be invalidatable for tests and long-running hosts.
"""

import pytest

from thefuck import corrector


@pytest.fixture(autouse=True)
def clean_cache():
    corrector.invalidate_rules_cache()
    yield
    corrector.invalidate_rules_cache()


class TestRulesCache:
    def test_get_rules_computed_once(self, mocker):
        loader = mocker.patch(
            'thefuck.corrector.get_loaded_rules',
            return_value=[])
        mocker.patch('thefuck.corrector.get_rules_import_paths',
                     return_value=[])
        first = corrector.get_rules()
        second = corrector.get_rules()
        third = corrector.get_rules()
        assert first is second is third
        # Rule discovery ran exactly once for three calls.
        assert loader.call_count == 1

    def test_invalidate_forces_recompute(self, mocker):
        loader = mocker.patch(
            'thefuck.corrector.get_loaded_rules',
            return_value=[])
        mocker.patch('thefuck.corrector.get_rules_import_paths',
                     return_value=[])
        corrector.get_rules()
        corrector.invalidate_rules_cache()
        corrector.get_rules()
        assert loader.call_count == 2

    def test_cache_starts_empty(self):
        assert corrector._rules_cache is None
        corrector.invalidate_rules_cache()
        assert corrector._rules_cache is None

    def test_cached_rules_are_sorted_by_priority(self, mocker):
        from tests.utils import Rule
        rules = [Rule(name='low', priority=9000),
                 Rule(name='high', priority=100)]
        mocker.patch('thefuck.corrector.get_loaded_rules',
                     return_value=rules)
        mocker.patch('thefuck.corrector.get_rules_import_paths',
                     return_value=[])
        cached = corrector.get_rules()
        assert [rule.priority for rule in cached] == [100, 9000]