import pytest

from thefuck.rules.uv_no_venv import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('output', [
    'error: No virtual environment found; run `uv venv` to create one',
    'No project environment found',
])
def test_match(output):
    assert match(Command('uv run pytest', output))


@pytest.mark.parametrize('output', [
    '',
    'some other error',
])
def test_not_match(output):
    assert not match(Command('uv run pytest', output))


def test_get_new_command():
    assert get_new_command(
        Command('uv run pytest', '')) == 'uv run pytest --system'