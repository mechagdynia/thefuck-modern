import pytest

from thefuck.rules.uv_typo import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize('script', [
    'uv rnu',
    'uv syn',
    'uv ven',
    'uv addd requests',
])
def test_match(script):
    assert match(Command(script, ''))


@pytest.mark.parametrize('script', [
    'uv run pytest',
    'uv sync',
    'uv venv',
    'uv pip install flask',
    'uv pip instal',
    'git status',
])
def test_not_match(script):
    assert not match(Command(script, ''))


@pytest.mark.parametrize('script, result', [
    ('uv rnu', 'uv run'),
    ('uv syn', 'uv sync'),
    ('uv ven', 'uv venv'),
])
def test_get_new_command(script, result):
    assert get_new_command(Command(script, '')) == result