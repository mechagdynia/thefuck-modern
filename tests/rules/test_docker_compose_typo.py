import pytest

from thefuck.rules.docker_compose_typo import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('script', [
    'docker compose upp',
    'docker compose lgs',
    'docker compose dnw',
    'docker-compose uppd',
])
def test_match(script):
    assert match(Command(script, ''))


@pytest.mark.parametrize('script', [
    'docker compose up',
    'docker compose ps',
    'docker compose ps -a',
    'docker-compose up',
    'docker run -it ubuntu',
])
def test_not_match(script):
    assert not match(Command(script, ''))


@pytest.mark.parametrize('script, result', [
    ('docker compose upp', 'docker compose up'),
    ('docker compose lgs', 'docker compose logs'),
    ('docker-compose uppd', 'docker-compose up'),
])
def test_get_new_command(script, result):
    assert get_new_command(Command(script, '')) == result