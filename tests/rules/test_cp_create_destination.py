import pytest

from thefuck.rules.cp_create_destination import get_new_command, match
from thefuck.types import Command


@pytest.mark.parametrize(
    "script, output",
    [("cp", "cp: directory foo does not exist\n"),
     ("mv foo /nonexistent-parent-dir/bar", "No such file or directory")],
)
def test_match(script, output):
    assert match(Command(script, output))


@pytest.mark.parametrize(
    "script, output", [("cp", ""), ("mv", ""), ("ls", "No such file or directory")]
)
def test_not_match(script, output):
    assert not match(Command(script, output))


# Regression test for nvbn/thefuck#1632: when the SOURCE does not exist,
# the rule must not match (previously `mkdir -p` of the destination was
# suggested, creating an unwanted directory for `mv` renames).
def test_missing_source_does_not_match(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    command = Command('mv src.txt out/renamed',
                      "mv: cannot stat 'src.txt': No such file or directory")
    assert not match(command)


# Regression test for nvbn/thefuck#1632: destination whose parent exists
# must not match either.
def test_existing_destination_parent_does_not_match(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    command = Command('mv src.txt out/renamed',
                      'mv: No such file or directory')
    assert not match(command)


@pytest.mark.parametrize(
    "script, output, new_command",
    [
        ("cp foo bar/", "cp: directory foo does not exist\n", "mkdir -p bar/ && cp foo bar/"),
        ("mv foo nodir/bar", "No such file or directory", "mkdir -p nodir/bar && mv foo nodir/bar"),
        ("cp foo bar/baz/", "cp: directory foo does not exist\n", "mkdir -p bar/baz/ && cp foo bar/baz/"),
    ],
)
def test_get_new_command(script, output, new_command):
    assert get_new_command(Command(script, output)) == new_command
