from mock import Mock
import pytest
from thefuck.entrypoints.alias import _get_alias, print_alias


@pytest.mark.parametrize(
    'py2, enable_experimental_instant_mode, which, is_instant', [
        (False, True, True, True),
        (False, False, True, False),
        (False, True, False, False),
        (True, True, True, False),
        (True, True, False, False),
        (True, False, True, False)])
def test_get_alias(monkeypatch, mocker, py2,
                   enable_experimental_instant_mode,
                   which, is_instant):
    monkeypatch.setattr('six.PY2', py2)
    args = Mock(
        enable_experimental_instant_mode=enable_experimental_instant_mode,
        lazy=False,
        alias='fuck', )
    mocker.patch('thefuck.entrypoints.alias.which', return_value=which)
    shell = Mock(app_alias=lambda _: 'app_alias',
                 instant_mode_alias=lambda _: 'instant_mode_alias')
    monkeypatch.setattr('thefuck.entrypoints.alias.shell', shell)

    alias = _get_alias(args)
    if is_instant:
        assert alias == 'instant_mode_alias'
    else:
        assert alias == 'app_alias'


class TestLazyAlias(object):
    """Phase 3B.1: `thefuck --alias --lazy` prints a zero-startup wrapper."""

    def test_lazy_alias_used_when_requested(self, monkeypatch, mocker):
        monkeypatch.setattr('six.PY2', False)
        args = Mock(enable_experimental_instant_mode=False,
                    lazy=True, alias='fuck')
        shell = Mock(app_alias=lambda _: 'app_alias',
                     lazy_app_alias=lambda name: 'lazy:' + name)
        monkeypatch.setattr('thefuck.entrypoints.alias.shell', shell)
        assert _get_alias(args) == 'lazy:fuck'

    def test_lazy_falls_back_when_unsupported(self, monkeypatch, mocker):
        monkeypatch.setattr('six.PY2', False)
        args = Mock(enable_experimental_instant_mode=False,
                    lazy=True, alias='fuck')
        # Shell without `lazy_app_alias` (e.g. powershell, tcsh).
        shell = Mock(spec=['app_alias'])
        shell.app_alias = lambda _: 'app_alias'
        monkeypatch.setattr('thefuck.entrypoints.alias.shell', shell)
        warn_mock = mocker.patch('thefuck.entrypoints.alias.warn')
        assert _get_alias(args) == 'app_alias'
        warn_mock.assert_called_once()

    def test_lazy_not_used_by_default(self, monkeypatch, mocker):
        monkeypatch.setattr('six.PY2', False)
        args = Mock(enable_experimental_instant_mode=False,
                    lazy=False, alias='fuck')
        shell = Mock(app_alias=lambda _: 'app_alias',
                     lazy_app_alias=lambda name: 'lazy:' + name)
        monkeypatch.setattr('thefuck.entrypoints.alias.shell', shell)
        assert _get_alias(args) == 'app_alias'


class TestBashZshFishLazyAliases(object):
    def test_bash_lazy_alias(self):
        from thefuck.shells.bash import Bash
        alias = Bash().lazy_app_alias('fuck')
        assert 'fuck ()' in alias
        assert 'command thefuck' in alias
        # No history/alias exports at definition time.
        assert 'TF_HISTORY' not in alias

    def test_zsh_lazy_alias(self):
        from thefuck.shells.zsh import Zsh
        alias = Zsh().lazy_app_alias('fuck')
        assert 'fuck ()' in alias
        assert 'command thefuck' in alias
        assert 'TF_HISTORY' not in alias

    def test_fish_lazy_alias(self):
        from thefuck.shells.fish import Fish
        alias = Fish().lazy_app_alias('fuck')
        assert 'function fuck' in alias
        assert 'command thefuck' in alias


def test_print_alias(mocker):
    settings_mock = mocker.patch('thefuck.entrypoints.alias.settings')
    _get_alias_mock = mocker.patch('thefuck.entrypoints.alias._get_alias')
    known_args = Mock()
    print_alias(known_args)
    settings_mock.init.assert_called_once_with(known_args)
    _get_alias_mock.assert_called_once_with(known_args)
