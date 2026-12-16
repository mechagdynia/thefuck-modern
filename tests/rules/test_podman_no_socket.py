import pytest

from thefuck.rules.podman_no_socket import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('output', [
    'permission denied trying to connect to /var/run/podman/podman.sock',
    'Cannot connect to podman socket',
])
def test_match(output):
    assert match(Command('podman ps', output))


@pytest.mark.parametrize('output', [
    '',
    'some other error',
])
def test_not_match(output):
    assert not match(Command('podman ps', output))


def test_get_new_command():
    assert get_new_command(
        Command('podman ps', '')) == 'podman ps --socket'