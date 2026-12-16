import pytest

from thefuck.rules.podman_typo import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('script', [
    'podman rn',
    'podman mag',
    'podman pst',
])
def test_match(script):
    assert match(Command(script, ''))


@pytest.mark.parametrize('script', [
    'podman run -it ubuntu',
    'podman ps',
    'podman ps -a',
    'docker run ubuntu',
])
def test_not_match(script):
    assert not match(Command(script, ''))


@pytest.mark.parametrize('script, result', [
    ('podman rn', 'podman run'),
    ('podman mag', 'podman image'),
])
def test_get_new_command(script, result):
    assert get_new_command(Command(script, '')) == result