import difflib
from collections import Counter

from thefuck.utils import get_all_executables, get_close_matches, \
    get_valid_history_without_current, get_closest, which
from thefuck.specific.sudo import sudo_support

#: Candidate pool for ranking: wider than `num_close_matches` so that the
#: true correction (e.g. `git` for the typo `gti`) is not filtered out by
#: difflib's raw cutoff before re-ranking can happen.
_RANK_POOL_SIZE = 10
_RANK_POOL_CUTOFF = 0.45

#: Ultra-short typos (1-2 chars, e.g. `sl`, `ks`) fall below difflib's
#: ratio cutoff no matter the pool size, so for them we also probe a
#: curated set of the most common short aliases found on real systems.
_SHORT_TYPO_CANDIDATES = (
    'ls', 'll', 'la', 'l', 'dir', 'cp', 'mv', 'rm', 'cd', 'pwd', 'ps',
    'df', 'du', 'fd', 'rg', 'fdp', 'top', 'htop', 'vim', 'nano', 'Emacs',
    'Emacs', 'git', 'ssh', 'scp', 'rsync', 'tar', 'zip', 'unzip', 'grep',
    'awk', 'sed', 'curl', 'wget', 'ping', 'nslookup', 'dig', 'tree',
    'less', 'more', 'head', 'tail', 'sort', 'uniq', 'wc', 'which',
    'whereis', 'locate', 'find', 'xargs', 'watch', 'kill', 'jobs', 'bg',
    'fg', 'history', 'alias', 'export', 'source', 'clear', 'exit',
)


@sudo_support
def match(command):
    # Phase 7 fuzz finding: guard against empty script_parts.
    return (bool(command.script_parts)
            and not which(command.script_parts[0])
            and ('not found' in command.output
                 or 'is not recognized as' in command.output)
            and bool(_ranked_close_matches(command.script_parts[0])))


def _get_used_executables(command):
    for script in get_valid_history_without_current(command):
        yield script.split(' ')[0]


def _char_multiset_similarity(a, b):
    """Jaccard-style overlap of character multisets in [0, 1].

    This is exactly what transposition-style typos preserve: ``gti``/``git``,
    ``sl``/``ls``, ``dcoker``/``docker`` and ``pytohn``/``python`` all have
    identical character multisets, while difflib's ratio alone ranks poorly.
    """
    ca, cb = Counter(a), Counter(b)
    shared = sum((ca & cb).values())
    total = max(sum(ca.values()), sum(cb.values()))
    return shared / total if total else 0.0


def rank_executables(typo, candidates):
    """Deduplicates and re-ranks executable candidates for a mistyped word.

    Plain ``difflib.get_close_matches`` favours short same-length names:
    for the common typo ``gti`` it returns ``tic``/``gtf`` before ``git``.
    This re-ranking combines three deterministic, cheap signals (no I/O):

    1. difflib's sequence ratio;
    2. a character-multiset (transposition) bonus — typos of the
       ``gti``->``git`` / ``sl``->``ls`` kind preserve the letter pool;
    3. penalties: length mismatch beyond 2 characters, and a small bonus
       for sharing the first character.

    :type typo: basestring
    :type candidates: iterable
    :rtype: [basestring]
    """
    seen = set()
    unique = []
    for candidate in candidates:
        if candidate not in seen:
            seen.add(candidate)
            unique.append(candidate)

    def score(candidate):
        base = difflib.SequenceMatcher(None, typo, candidate).ratio()
        multiset = _char_multiset_similarity(typo, candidate)
        transposition_bonus = 0.3 if multiset >= 0.999 else 0.0
        length_penalty = 0.15 * max(
            0, abs(len(candidate) - len(typo)) - 2)
        first_char_bonus = 0.05 if (candidate and typo
                                    and candidate[0] == typo[0]) else 0.0
        return base + transposition_bonus - length_penalty + first_char_bonus

    return sorted(unique, key=score, reverse=True)


def _ranked_close_matches(word):
    """Wider, deduplicated, typo-aware candidate list for `word`."""
    candidates = get_close_matches(word, get_all_executables(),
                                   n=_RANK_POOL_SIZE,
                                   cutoff=_RANK_POOL_CUTOFF)
    if len(word) <= 2:
        # difflib cannot surface 2-char corrections (like `ls` for `sl`)
        # within its cutoff; add the curated short-alias pool (installed
        # executables only — no I/O beyond the already-cached PATH scan).
        installed = get_all_executables()
        candidates = list(candidates) + [
            alias for alias in _SHORT_TYPO_CANDIDATES if alias in installed]
    return rank_executables(word, candidates)


@sudo_support
def get_new_command(command):
    old_command = command.script_parts[0]

    # One from history:
    already_used = get_closest(
        old_command, _get_used_executables(command),
        fallback_to_first=False)
    if already_used:
        new_cmds = [already_used]
    else:
        new_cmds = []

    # Other from all executables (deduplicated + typo-aware ranking):
    new_cmds += [cmd for cmd in _ranked_close_matches(old_command)
                 if cmd not in new_cmds]

    return [command.script.replace(old_command, cmd, 1) for cmd in new_cmds]


priority = 3000
