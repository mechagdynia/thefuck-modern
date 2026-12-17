# -*- coding: utf-8 -*-

import os
import stat

import pytest

pytest.importorskip('fcntl', reason='POSIX-only module (pty/fcntl logging)')

from thefuck.entrypoints import shell_logger


# Regression test for nvbn/thefuck#1621: the session transcript log must be
# created owner-only (0600), regardless of the process umask. Previously
# `os.open` without a mode produced a world-readable (and executable) file.
@pytest.mark.skipif(os.name != 'posix', reason='POSIX file modes only')
def test_log_file_created_with_0600(tmp_path, monkeypatch):
    log_file = str(tmp_path / 'session.log')
    monkeypatch.setenv('SHELL', '/bin/sh')

    captured = {}

    def fake_spawn(shell, master_read):
        # Inspect the log file mode right after creation, before the
        # (mocked) spawn would block forever.
        captured['mode'] = stat.S_IMODE(os.stat(log_file).st_mode)
        captured['size'] = os.path.getsize(log_file)
        raise SystemExit(0)

    monkeypatch.setattr(shell_logger, '_spawn', fake_spawn)

    with pytest.raises(SystemExit):
        shell_logger.shell_logger(log_file)

    assert captured['mode'] == 0o600
    assert captured['size'] > 0