# -*- coding: utf-8 -*-
"""H2: typo-aware, deduplicated ranking of executable suggestions.

Pins the fix for the `gti` -> `tic`-before-`git` ranking bias: the
re-ranked candidate list must put the transposition-correct executable
first without requiring shell history.
"""

from thefuck.rules import no_command


class TestCharMultisetSimilarity:
    def test_transposition_preserves_multiset(self):
        assert no_command._char_multiset_similarity('gti', 'git') == 1.0
        assert no_command._char_multiset_similarity('sl', 'ls') == 1.0
        assert no_command._char_multiset_similarity('dcoker', 'docker') == 1.0

    def test_unrelated_words_score_low(self):
        assert no_command._char_multiset_similarity('gti', 'python') < 0.5

    def test_empty(self):
        assert no_command._char_multiset_similarity('', '') == 0.0


class TestRankExecutables:
    def test_transposition_typo_ranks_first(self):
        candidates = ['tic', 'gtf', 'git', 'gits', 'ti', 'cit']
        assert no_command.rank_executables('gti', candidates)[0] == 'git'

    def test_two_char_transposition(self):
        candidates = ['tcsh', 'ps', 'ls', 'sh', 'slrn']
        assert no_command.rank_executables('sl', candidates)[0] == 'ls'

    def test_scrambled_longer_name(self):
        candidates = ['rokcd', 'docker', 'locker', 'corked']
        assert no_command.rank_executables('dcoker', candidates)[0] == 'docker'

    def test_deduplicates_candidates(self):
        candidates = ['git', 'ls', 'git', 'git']
        ranked = no_command.rank_executables('gti', candidates)
        assert ranked.count('git') == 1

    def test_length_mismatch_penalized(self):
        # Same first char and high ratio, but a much longer candidate
        # should not beat the near-exact short one.
        candidates = ['gitk', 'git', 'giti']
        ranked = no_command.rank_executables('git', candidates)
        assert ranked[0] == 'git'

    def test_stable_and_deterministic(self):
        candidates = ['git', 'ls', 'tic', 'gtf']
        first = no_command.rank_executables('gti', candidates)
        second = no_command.rank_executables('gti', candidates)
        assert first == second

    def test_empty_candidates(self):
        assert no_command.rank_executables('gti', []) == []


class TestShortTypoPool:
    """<=2-char typos fall below difflib's cutoff; the curated pool
    (filtered to installed executables) must surface them."""

    def test_sl_resolves_to_ls_when_installed(self, mocker):
        mocker.patch('thefuck.rules.no_command.which',
                     return_value='/usr/bin/ls')
        mocker.patch('thefuck.rules.no_command.get_all_executables',
                     return_value=['ls', 'slrn', 'sh', 'ps'])
        ranked = no_command._ranked_close_matches('sl')
        assert 'ls' in ranked
        assert ranked.index('ls') <= 1

    def test_pool_entries_are_filtered_to_installed(self, mocker):
        mocker.patch('thefuck.rules.no_command.get_all_executables',
                     return_value=['git', 'ls'])
        ranked = no_command._ranked_close_matches('sl')
        # Only installed executables may be suggested.
        assert set(ranked) <= {'git', 'ls'}

    def test_get_new_command_no_history_needed(self, mocker):
        """`gti status` must suggest `git status` without shell history."""
        mocker.patch('thefuck.rules.no_command.which',
                     return_value=None)
        mocker.patch(
            'thefuck.rules.no_command.get_all_executables',
            return_value=['git', 'tic', 'gtf', 'gits'])
        mocker.patch(
            'thefuck.rules.no_command.get_valid_history_without_current',
            return_value=[])
        mocker.patch('thefuck.rules.no_command.get_closest',
                     return_value=None)
        from thefuck.types import Command
        command = Command('gti status', "gti: command not found")
        suggestions = no_command.get_new_command(command)
        assert suggestions[0] == 'git status'