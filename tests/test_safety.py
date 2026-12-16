# -*- coding: utf-8 -*-
"""H1: wrapper-aware destructive-command classifier.

Pins the behavior the MCP server (`is_destructive`/`risk_reason`) and the
CLI `-y` guard depend on: destructive commands are flagged (with a reason),
benign read-only commands are not, and wrappers (sudo/env/xargs/...) are
seen through.
"""

import pytest

from thefuck.safety import Verdict, classify


class TestBenignCommands:
    @pytest.mark.parametrize('script', [
        'ls',
        'git status',
        'git log --oneline',
        'git branch',
        'apt-get install vim',
        'docker ps',
        'kubectl get pods',
        'terraform plan',
        'echo hello',
        'cat /etc/hosts',
        'grep -r foo .',
        '',
        '   ',
        None,
    ])
    def test_not_destructive(self, script):
        verdict = classify(script)
        assert verdict.destructive is False
        assert verdict.reason is None


class TestAlwaysDangerous:
    @pytest.mark.parametrize('script, reason_fragment', [
        ('rm -rf /tmp/x', 'deletes files'),
        ('sudo rm -rf /', 'deletes files'),
        ('dd if=/dev/zero of=/dev/sda', 'raw disk writes'),
        ('mkfs.ext4 /dev/sdb1', 'formats disks'),
        ('reboot', 'reboots the system'),
        ('kill -9 1234', 'kills processes'),
        ('eval "rm -rf /"', 'arbitrary code'),
    ])
    def test_flagged_destructive(self, script, reason_fragment):
        verdict = classify(script)
        assert verdict.destructive is True
        assert reason_fragment in verdict.reason


class TestDangerousSubcommands:
    @pytest.mark.parametrize('script', [
        'git push --force origin main',
        'git push -f origin main',
        'git reset --hard HEAD~1',
        'git clean -fd',
        'git branch -D feature',
        'git stash drop',
        'git remote remove origin',
        'docker rm mycontainer',
        'docker system prune',
        'docker-compose down',
        'kubectl delete pod foo',
        'terraform apply',
        'terraform destroy',
        'aws s3 rm s3://bucket/file',
        'npm publish',
        'pip uninstall requests',
        'systemctl stop nginx',
        'chmod -R 777 /var/www',
    ])
    def test_flagged_destructive(self, script):
        verdict = classify(script)
        assert verdict.destructive is True, script
        assert verdict.reason

    @pytest.mark.parametrize('script', [
        'git push origin main',           # normal push is fine
        'git commit -m "msg"',
        'docker run --rm alpine ls',      # `run` not in danger list
        'kubectl describe pod foo',
        'terraform init',
        'npm install',
        'systemctl status nginx',
        'chmod +x script.sh',
    ])
    def test_not_flagged(self, script):
        assert classify(script).destructive is False, script


class TestWrapperUnwrapping:
    """dafuq-inspired: wrappers must not hide the dangerous program."""

    @pytest.mark.parametrize('script', [
        'sudo rm -rf /tmp/x',
        'doas rm /tmp/x',
        'env FOO=bar rm /tmp/x',
        'nohup rm /tmp/x',
        'time rm /tmp/x',
        'nice -n 5 rm /tmp/x',
        'timeout 10 rm /tmp/x',
        'timeout 5s rm /tmp/x',
        'xargs rm',
        'sudo -u root rm /tmp/x',
    ])
    def test_wrapped_destructive_detected(self, script):
        verdict = classify(script)
        assert verdict.destructive is True, script
        assert verdict.reason

    @pytest.mark.parametrize('script', [
        'sudo git status',
        'env FOO=bar ls',
        'nohup tail -f /var/log/syslog',
    ])
    def test_wrapped_benign_not_flagged(self, script):
        assert classify(script).destructive is False, script


class TestRedirects:
    def test_redirect_to_system_path_flagged(self):
        verdict = classify('echo pwned > /etc/cron.d/backdoor')
        assert verdict.destructive is True
        assert 'system path' in verdict.reason

    def test_plain_redirect_not_flagged(self):
        assert classify('echo hello > out.txt').destructive is False


class TestVerdict:
    def test_equality(self):
        assert Verdict(True, 'x') == Verdict(True, 'x')
        assert Verdict(True, 'x') != Verdict(False, 'x')
        assert Verdict(True, 'x') != 'not a verdict'

    def test_repr(self):
        assert 'destructive=True' in repr(Verdict(True, 'x'))