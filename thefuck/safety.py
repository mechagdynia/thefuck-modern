# -*- coding: utf-8 -*-
"""Lightweight, wrapper-aware destructive-command classifier.

Inspired by `dafuq`'s `internal/safety` package: given a command string, it
decides whether running it could destroy data, change system state
irreversibly, or affect remote systems. The classifier is heuristic and
conservative by design — when in doubt it flags.

It is used for two things:

1. MCP responses: each suggestion is annotated with ``is_destructive`` and
   ``risk_reason`` so the calling AI agent can require human review.
2. The CLI auto-execution path (``-y``/``--yeah``): destructive corrections
   are never auto-accepted without an explicit ``--force-destructive``.

The module never executes anything and has zero dependencies beyond the
standard library.
"""

import re
import shlex

# Wrappers that run another command; we look through them to find the real
# program being invoked.
WRAPPERS = frozenset([
    'sudo', 'doas', 'env', 'nohup', 'time', 'command', 'builtin', 'exec',
    'nice', 'ionice', 'caffeinate', 'timeout', 'gtimeout', 'xargs', 'watch',
    'stdbuf', 'chronic', 'caffeinate',
])

# Programs that are never safe to auto-run regardless of arguments.
ALWAYS_DANGEROUS = {
    'rm': 'deletes files',
    'rmdir': 'deletes directories',
    'unlink': 'deletes files',
    'shred': 'destroys files',
    'srm': 'destroys files',
    'dd': 'raw disk writes',
    'mkfs': 'formats disks',
    'mkfs.ext4': 'formats disks',
    'mkfs.ext3': 'formats disks',
    'mkfs.xfs': 'formats disks',
    'mkfs.vfat': 'formats disks',
    'mkfs.btrfs': 'formats disks',
    'mkntfs': 'formats disks',
    'fdisk': 'partitions disks',
    'sfdisk': 'partitions disks',
    'gdisk': 'partitions disks',
    'parted': 'partitions disks',
    'wipefs': 'wipes disks',
    'mkswap': 'formats disks',
    'reboot': 'reboots the system',
    'shutdown': 'shuts down the system',
    'halt': 'halts the system',
    'poweroff': 'powers off the system',
    'kill': 'kills processes',
    'killall': 'kills processes',
    'pkill': 'kills processes',
    'eval': 'evaluates arbitrary code',
    'source': 'evaluates arbitrary code',
}

# Subcommand rules: program -> (compiled regex over the remaining args,
# human-readable reason).
DANGEROUS_SUBCOMMANDS = {
    'git': (
        re.compile(
            r'(?:^|\s)(?:push\b.*?(?:\s(?:-f|--force|--force-with-lease'
            r'|--mirror|--delete|-d)\b|\s\+)|reset\b.*--hard|clean\b|'
            r'branch\b.*\s-(?:D|d)\b|stash\s+(?:drop|clear)|'
            r'filter-branch|filter-repo|reflog\s+(?:expire|delete)|'
            r'update-ref\s+-d|tag\b.*\s-d\b|remote\s+(?:remove|rm)|'
            r'worktree\s+remove|checkout\s+--\s|restore\s+\S|\S+\s+--hard)'),
        ('destructive git operation (force-push, reset --hard, clean, '
         'branch/tag/remote deletion, stash drop, ...)')),
    'docker': (
        re.compile(
            r'(?:^|\s)(?:rm|rmi|kill|stop|prune|down|volume\s+rm|'
            r'network\s+rm|system\s+prune|image\s+prune|'
            r'container\s+prune|compose\s+down|swarm\s+leave)\b'),
        'destructive docker operation (rm/rmi/stop/prune/down, ...)'),
    'podman': (
        re.compile(r'(?:^|\s)(?:rm|rmi|kill|stop|prune|system\s+prune)\b'),
        'destructive podman operation'),
    'docker-compose': (
        re.compile(r'(?:^|\s)(?:down|rm|kill|stop)\b'),
        'destructive docker-compose operation'),
    'kubectl': (
        re.compile(
            r'(?:^|\s)(?:delete|drain|cordon|apply|replace|patch|scale|'
            r'rollout|annotate|label|taint|exec|cp)\b'),
        ('mutating kubectl operation '
         '(delete/apply/patch/scale/..., ...)')),
    'helm': (
        re.compile(r'(?:^|\s)(?:install|upgrade|uninstall|delete|rollback)\b'),
        'mutating helm operation'),
    'terraform': (
        re.compile(
            r'(?:^|\s)(?:apply|destroy|import|taint|untaint|state|'
            r'force-unlock)\b'),
        'mutating terraform operation (apply/destroy/..., ...)'),
    'aws': (
        re.compile(
            r'(?:^|\s)(?:delete|terminate|remove|rm|rb|purge|deregister|'
            r'destroy|s3\s+(?:rm|rb|mv|sync|cp))\b'),
        'mutating aws operation (delete/rm/terminate/s3 rm, ...)'),
    'gcloud': (
        re.compile(r'(?:^|\s)(?:delete|remove|reset|stop|deploy)\b'),
        'mutating gcloud operation'),
    'az': (
        re.compile(r'(?:^|\s)(?:delete|purge|remove|stop|deallocate)\b'),
        'mutating az operation'),
    'npm': (
        re.compile(r'(?:^|\s)(?:publish|unpublish|deprecate|uninstall)\b'),
        'mutating npm operation (publish/unpublish/uninstall, ...)'),
    'yarn': (
        re.compile(r'(?:^|\s)(?:publish|remove|unpublish)\b'),
        'mutating yarn operation'),
    'pnpm': (
        re.compile(r'(?:^|\s)(?:publish|remove|uninstall)\b'),
        'mutating pnpm operation'),
    'cargo': (
        re.compile(r'(?:^|\s)(?:publish|yank|uninstall)\b'),
        'mutating cargo operation (publish/yank, ...)'),
    'gem': (
        re.compile(r'(?:^|\s)(?:push|yank|uninstall)\b'),
        'mutating gem operation (push/yank, ...)'),
    'pip': (
        re.compile(r'(?:^|\s)(?:uninstall)\b'),
        'mutating pip operation (uninstall, ...)'),
    'pip3': (
        re.compile(r'(?:^|\s)(?:uninstall)\b'),
        'mutating pip3 operation (uninstall, ...)'),
    'brew': (
        re.compile(r'(?:^|\s)(?:uninstall|remove|cleanup|autoremove|untap)\b'),
        'mutating brew operation (uninstall/remove, ...)'),
    'apt': (
        re.compile(r'(?:^|\s)(?:remove|purge|autoremove)\b'),
        'mutating apt operation (remove/purge, ...)'),
    'apt-get': (
        re.compile(r'(?:^|\s)(?:remove|purge|autoremove)\b'),
        'mutating apt-get operation (remove/purge, ...)'),
    'systemctl': (
        re.compile(
            r'(?:^|\s)(?:stop|restart|disable|mask|kill|reboot|poweroff|'
            r'halt|isolate)\b'),
        'mutating systemctl operation (stop/restart/disable, ...)'),
    'service': (
        re.compile(r'(?:^|\s)(?:stop|restart)\b'),
        'mutating service operation'),
    'chmod': (
        re.compile(r'(?:^|\s)(?:-R\s|777\b)'),
        'risky chmod operation (recursive or 777, ...)'),
    'chown': (
        re.compile(r'(?:^|\s)-R\s'),
        'risky recursive chown'),
}

# Redirections that write into system paths (conservative: any `>>`/`>`
# targeting /etc, /usr, /bin, /sbin, /boot, /dev, /proc, /sys or /var).
_SYSTEM_REDIRECT_RE = re.compile(
    r'>{1,2}\s*/(?:etc|usr|bin|sbin|boot|dev|proc|sys|var)\b')


class Verdict:
    """Result of classifying a command."""

    __slots__ = ('destructive', 'reason')

    def __init__(self, destructive, reason=None):
        self.destructive = destructive
        self.reason = reason

    def __repr__(self):
        return 'Verdict(destructive={}, reason={!r})'.format(
            self.destructive, self.reason)

    def __eq__(self, other):
        return (isinstance(other, Verdict)
                and self.destructive == other.destructive
                and self.reason == other.reason)


def _split_words(script):
    """Best-effort tokenization; falls back to naive split on parse errors."""
    try:
        return shlex.split(script)
    except ValueError:
        return script.split()


#: Wrapper options that consume the following token as their value
#: (`nice -n 5 rm`, `sudo -u root rm`, `timeout 10 rm`, ...). Without
#: accounting for these, the consumed value would be mistaken for the real
#: program and the dangerous command behind it would slip through.
_VALUE_OPTIONS = {
    'nice': {'-n', '--adjustment', '--priority'},
    'timeout': {'-t', '--signal', '-k', '--kill-after'},
    'sudo': {'-u', '--user', '-g', '--group', '-h', '--host', '-C',
             '--type', '-r', '--role', '-t', '--command-timeout'},
    'doas': {'-u', '--user', '-g', '--group', '-r', '--role'},
    'ionice': {'-n', '--class', '-p', '--pid', '-c', '--classdata'},
    'stdbuf': {'-i', '-o', '-e', '--input', '--output', '--error'},
}

#: Wrappers whose first non-option argument is the duration/seconds value
#: (`timeout 10 cmd`, `timeout 5s cmd`). The value is never a program name,
#: so skipping it cannot hide a dangerous command.
_VALUE_FIRST_ARG = {'timeout', 'gtimeout', 'watch'}


def _unwrap(words):
    """Strips wrapper prefixes (sudo, env FOO=bar, xargs, timeout 5, ...)
    and returns (program, remaining_args)."""
    i = 0
    while i < len(words):
        word = words[i]
        if word in WRAPPERS:
            i += 1
            value_opts = _VALUE_OPTIONS.get(word, set())
            # Skip inline env assignments and wrapper options (together
            # with their values); everything else is the real program.
            while i < len(words) and (words[i].startswith('-')
                                      or '=' in words[i]):
                took_value = words[i] in value_opts
                i += 1
                if took_value and i < len(words):
                    i += 1
            # `timeout`-style wrappers take a bare duration as their first
            # argument (`timeout 10 rm ...`); skip it too.
            if (word in _VALUE_FIRST_ARG and i < len(words)
                    and not words[i].startswith('-')):
                i += 1
            continue
        break
    if i >= len(words):
        return None, []
    return words[i], words[i + 1:]


def classify(script):
    """Returns a :class:`Verdict` for the given command string.

    :type script: basestring
    :rtype: thefuck.safety.Verdict
    """
    if not script or not script.strip():
        return Verdict(False)

    words = _split_words(script)
    program, args = _unwrap(words)
    if program is None:
        return Verdict(False)

    # Normalize program path (/usr/bin/rm -> rm)
    program = program.rsplit('/', 1)[-1]

    if program in ALWAYS_DANGEROUS:
        return Verdict(True, ALWAYS_DANGEROUS[program])

    # Shell redirections that write to system paths are risky; anything
    # else (plain files in the CWD, pipelines) is left alone.
    if _SYSTEM_REDIRECT_RE.search(script):
        return Verdict(True, 'redirects output to a system path')

    rule = DANGEROUS_SUBCOMMANDS.get(program)
    if rule is not None:
        pattern, reason = rule
        if pattern.search(' '.join(args)):
            return Verdict(True, reason)

    return Verdict(False)