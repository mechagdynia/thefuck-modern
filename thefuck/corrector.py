import sys
from .conf import settings
from .types import Rule, CorrectedCommand
from .system import Path
from . import logs
from .ai import fallback as ai_fallback


def get_loaded_rules(rules_paths):
    """Yields all available rules.

    :type rules_paths: [Path]
    :rtype: Iterable[Rule]

    """
    for path in rules_paths:
        if path.name != '__init__.py':
            rule = Rule.from_path(path)
            if rule and rule.is_enabled:
                yield rule


def _get_corrected_commands_from_rules(rules, command):
    """Yields corrected commands, skipping rules whose `match`/`get_new_command`
    raises (e.g. a rule parsing inconsistent output). Mirrors the guard in
    `Rule.is_match`, which already swallows exceptions from `match`."""
    for rule in rules:
        try:
            if rule.is_match(command):
                for corrected in rule.get_corrected_commands(command):
                    yield corrected
        except Exception:
            logs.rule_failed(rule, sys.exc_info())


def get_rules_import_paths():
    """Yields all rules import paths.

    :rtype: Iterable[Path]

    """
    # Bundled rules:
    yield Path(__file__).parent.joinpath('rules')
    # Rules defined by user:
    yield settings.user_dir.joinpath('rules')
    # Packages with third-party rules:
    for path in sys.path:
        for contrib_module in Path(path).glob('thefuck_contrib_*'):
            contrib_rules = contrib_module.joinpath('rules')
            if contrib_rules.is_dir():
                yield contrib_rules


#: Process-level cache of the discovered rule list (N1). Rule discovery
#: globs the rules directories and imports every rule module, which dominates
#: CLI/MCP startup; the result is stable within one process, so we compute it
#: once and reuse it. `invalidate_rules_cache()` exists for tests and for
#: long-running hosts that add user rules at runtime.
_rules_cache = None


def invalidate_rules_cache():
    """Drops the process-level rule cache (used by tests)."""
    global _rules_cache
    _rules_cache = None


def get_rules():
    """Returns all enabled rules.

    :rtype: [Rule]

    """
    global _rules_cache
    if _rules_cache is None:
        paths = [rule_path for path in get_rules_import_paths()
                 for rule_path in sorted(path.glob('*.py'))]
        _rules_cache = sorted(get_loaded_rules(paths),
                              key=lambda rule: rule.priority)
    return _rules_cache


def organize_commands(corrected_commands):
    """Yields sorted commands without duplicates.

    :type corrected_commands: Iterable[thefuck.types.CorrectedCommand]
    :rtype: Iterable[thefuck.types.CorrectedCommand]

    """
    try:
        first_command = next(corrected_commands)
        yield first_command
    except StopIteration:
        return

    without_duplicates = {
        command for command in sorted(
            corrected_commands, key=lambda command: command.priority)
        if command != first_command}

    sorted_commands = sorted(
        without_duplicates,
        key=lambda corrected_command: corrected_command.priority)

    logs.debug(u'Corrected commands: {}'.format(
        ', '.join(u'{}'.format(cmd) for cmd in [first_command] + sorted_commands)))

    for command in sorted_commands:
        yield command


def get_ai_corrected_commands(command):
    """Returns AI-suggested correction as a `CorrectedCommand` or `None`.

    This is a best-effort fallback used only when no deterministic rule
    matched. It requires the `ai_fallback` setting (or `TF_AI_FALLBACK`
    env var) to point at an OpenAI-compatible endpoint and uses only the
    standard library (`urllib` + `json`).

    :type command: thefuck.types.Command
    :rtype: thefuck.types.CorrectedCommand or None

    """
    if not settings.get('ai_fallback'):
        return None
    try:
        correction = ai_fallback.get_ai_correction(command)
    except Exception:
        logs.debug('AI fallback failed: {}'.format(sys.exc_info()))
        return None
    if correction:
        logs.debug('AI fallback suggested: {}'.format(correction))
        return CorrectedCommand(script=correction,
                                side_effect=None,
                                priority=ai_fallback.AI_FALLBACK_PRIORITY)


def get_corrected_commands(command):
    """Returns generator with sorted and unique corrected commands.

    :type command: thefuck.types.Command
    :rtype: Iterable[thefuck.types.CorrectedCommand]

    """
    corrected_commands = _get_corrected_commands_from_rules(
        get_rules(), command)
    # Optional AI fallback: only used when no deterministic rule matched.
    ai_correction = get_ai_corrected_commands(command)
    if ai_correction is not None:
        corrected_commands = iter(list(corrected_commands) + [ai_correction])
    return organize_commands(corrected_commands)
