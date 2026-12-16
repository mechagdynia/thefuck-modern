# -*- coding: utf-8 -*-

import pytest
from tests.utils import Rule, CorrectedCommand
from thefuck import corrector, const
from thefuck.system import Path
from thefuck.types import Command
from thefuck.corrector import get_corrected_commands, organize_commands


@pytest.fixture
def glob(mocker):
    results = {}
    mocker.patch('thefuck.system.Path.glob',
                 new_callable=lambda: lambda *_: results.pop('value', []))
    return lambda value: results.update({'value': value})


class TestGetRules(object):
    @pytest.fixture(autouse=True)
    def load_source(self, monkeypatch):
        monkeypatch.setattr('thefuck.types.load_source',
                            lambda x, _: Rule(x))

    def _compare_names(self, rules, names):
        assert {r.name for r in rules} == set(names)

    @pytest.mark.parametrize('paths, conf_rules, exclude_rules, loaded_rules', [
        (['git.py', 'bash.py'], const.DEFAULT_RULES, [], ['git', 'bash']),
        (['git.py', 'bash.py'], ['git'], [], ['git']),
        (['git.py', 'bash.py'], const.DEFAULT_RULES, ['git'], ['bash']),
        (['git.py', 'bash.py'], ['git'], ['git'], [])])
    def test_get_rules(self, glob, settings, paths, conf_rules, exclude_rules,
                       loaded_rules):
        glob([Path(path) for path in paths])
        settings.update(rules=conf_rules,
                        priority={},
                        exclude_rules=exclude_rules)
        rules = corrector.get_rules()
        self._compare_names(rules, loaded_rules)


def test_get_rules_rule_exception(mocker, glob):
    load_source = mocker.patch('thefuck.types.load_source',
                               side_effect=ImportError("No module named foo..."))
    glob([Path('git.py')])
    assert not corrector.get_rules()
    load_source.assert_called_once_with('git', 'git.py')


def test_get_corrected_commands(mocker):
    command = Command('test', 'test')
    rules = [Rule(match=lambda _: False),
             Rule(match=lambda _: True,
                  get_new_command=lambda x: x.script + '!', priority=100),
             Rule(match=lambda _: True,
                  get_new_command=lambda x: [x.script + '@', x.script + ';'],
                  priority=60)]
    mocker.patch('thefuck.corrector.get_rules', return_value=rules)
    assert ([cmd.script for cmd in get_corrected_commands(command)]
            == ['test!', 'test@', 'test;'])


def test_organize_commands():
    """Ensures that the function removes duplicates and sorts commands."""
    commands = [CorrectedCommand('ls'), CorrectedCommand('ls -la', priority=9000),
                CorrectedCommand('ls -lh', priority=100),
                CorrectedCommand(u'echo café', priority=200),
                CorrectedCommand('ls -lh', priority=9999)]
    assert list(organize_commands(iter(commands))) \
        == [CorrectedCommand('ls'), CorrectedCommand('ls -lh', priority=100),
            CorrectedCommand(u'echo café', priority=200),
            CorrectedCommand('ls -la', priority=9000)]


class TestAIFallbackIntegration(object):
    """Phase 2B: AI fallback is integrated into `get_corrected_commands`."""

    @pytest.fixture
    def command(self):
        return Command('git brunch', "git: 'brunch' is not a git command.")

    def test_disabled_by_default(self, mocker, command):
        mocker.patch('thefuck.corrector.get_rules', return_value=[])
        ai = mocker.patch('thefuck.corrector.ai_fallback.get_ai_correction')
        assert list(get_corrected_commands(command)) == []
        ai.assert_not_called()

    def test_ai_correction_appended_when_enabled(self, mocker, settings,
                                                  command):
        settings['ai_fallback'] = 'http://localhost:9999/v1/chat/completions'
        mocker.patch('thefuck.corrector.get_rules', return_value=[])
        mocker.patch('thefuck.corrector.ai_fallback.get_ai_correction',
                     return_value='git branch')
        commands = list(get_corrected_commands(command))
        assert [cmd.script for cmd in commands] == ['git branch']
        assert commands[0].priority == 100000

    def test_rule_wins_over_ai(self, mocker, settings, command):
        settings['ai_fallback'] = 'http://localhost:9999/v1/chat/completions'
        rule = Rule(match=lambda _: True,
                    get_new_command=lambda x: x.script + '-fixed',
                    priority=100)
        mocker.patch('thefuck.corrector.get_rules', return_value=[rule])
        mocker.patch('thefuck.corrector.ai_fallback.get_ai_correction',
                     return_value='git branch')
        commands = list(get_corrected_commands(command))
        # Deterministic rule has better (lower) priority, AI comes last.
        assert [cmd.script for cmd in commands] == ['git brunch-fixed',
                                                    'git branch']

    def test_ai_error_does_not_break_correction(self, mocker, settings,
                                                 command):
        settings['ai_fallback'] = 'http://localhost:9999/v1/chat/completions'
        mocker.patch('thefuck.corrector.get_rules', return_value=[])
        mocker.patch('thefuck.corrector.ai_fallback.get_ai_correction',
                     side_effect=RuntimeError('boom'))
        assert list(get_corrected_commands(command)) == []
