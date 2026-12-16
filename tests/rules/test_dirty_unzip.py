# -*- coding: utf-8 -*-

import os
import zipfile
from unicodedata import normalize

import pytest

from thefuck.rules.dirty_unzip import get_new_command, match, side_effect
from thefuck.types import Command


@pytest.fixture
def zip_error(tmpdir):
    def zip_error_inner(filename):
        path = os.path.join(str(tmpdir), filename)

        def reset(path):
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('a', '1')
                archive.writestr('b', '2')
                archive.writestr('c', '3')

                archive.writestr('d/e', '4')

                archive.extractall()

        os.chdir(str(tmpdir))
        reset(path)

        dir_list = os.listdir(u'.')
        if filename not in dir_list:
            filename = normalize('NFD', filename)

        assert set(dir_list) == {filename, 'a', 'b', 'c', 'd'}
        assert set(os.listdir('./d')) == {'e'}
    return zip_error_inner


@pytest.mark.parametrize('script,filename', [
    (u'unzip café', u'café.zip'),
    (u'unzip café.zip', u'café.zip'),
    (u'unzip foo', u'foo.zip'),
    (u'unzip foo.zip', u'foo.zip')])
def test_match(zip_error, script, filename):
    zip_error(filename)
    assert match(Command(script, ''))


@pytest.mark.parametrize('script,filename', [
    (u'unzip café', u'café.zip'),
    (u'unzip café.zip', u'café.zip'),
    (u'unzip foo', u'foo.zip'),
    (u'unzip foo.zip', u'foo.zip')])
def test_side_effect(zip_error, script, filename):
    zip_error(filename)
    side_effect(Command(script, ''), None)

    dir_list = os.listdir(u'.')
    if filename not in set(dir_list):
        filename = normalize('NFD', filename)

    assert set(dir_list) == {filename, 'd'}


@pytest.mark.parametrize('script,fixed,filename', [
    (u'unzip café', u"unzip café -d 'café'", u'café.zip'),
    (u'unzip foo', u'unzip foo -d foo', u'foo.zip'),
    (u"unzip 'foo bar.zip'", u"unzip 'foo bar.zip' -d 'foo bar'", u'foo.zip'),
    (u'unzip foo.zip', u'unzip foo.zip -d foo', u'foo.zip')])
def test_get_new_command(zip_error, script, fixed, filename):
    zip_error(filename)
    assert get_new_command(Command(script, '')) == fixed


# Regression test for nvbn/thefuck#1630: the cwd containment check must use
# a path-separator boundary, so a sibling directory whose name merely shares
# a string prefix with cwd (e.g. `<tmp>/proj2` vs cwd `<tmp>/proj`) is not
# treated as "inside" cwd.
def test_is_within_cwd_rejects_prefix_sibling(tmp_path, monkeypatch):
    from thefuck.rules.dirty_unzip import _is_within_cwd
    proj = tmp_path / 'proj'
    proj.mkdir()
    monkeypatch.chdir(str(proj))
    sibling = str(tmp_path / 'proj2' / 'file.txt')
    inside = str(proj / 'file.txt')
    assert not _is_within_cwd(sibling)
    assert _is_within_cwd(inside)
    assert _is_within_cwd(str(proj))
