import pytest

from thefuck.rules.docker_compose_v1_missing import get_new_command, match
from thefuck.types import Command


@pytest.fixture
def no_docker_compose(monkeypatch):
    monkeypatch.setattr('thefuck.rules.docker_compose_v1_missing.which',
                        lambda _: None)


@pytest.mark.parametrize('output', [
    'docker-compose: command not found',
    "bash: docker-compose: No such file or directory",
    "'docker-compose' is not recognized as an internal or external command",
])
def test_match(no_docker_compose, output):
    assert match(Command('docker-compose up', output))


@pytest.mark.parametrize('output', [
    '',
    'some other error',
])
def test_not_match(no_docker_compose, output):
    assert not match(Command('docker-compose up', output))


def test_not_match_when_v1_installed(monkeypatch):
    monkeypatch.setattr('thefuck.rules.docker_compose_v1_missing.which',
                        lambda _: '/usr/bin/docker-compose')
    assert not match(Command('docker-compose up',
                             'docker-compose: command not found'))


def test_get_new_command():
    assert get_new_command(
        Command('docker-compose up', '')) == 'docker compose up'