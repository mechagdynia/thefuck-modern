from thefuck.utils import for_app, get_closest

GH_SUBCOMMANDS = [
    'pr', 'issue', 'repo', 'auth', 'release', 'run', 'cache', 'codespace',
    'gist', 'label', 'org', 'project', 'secret', 'variable', 'api',
    'browse', 'checkout', 'clone', 'create', 'diff', 'gpg', 'help',
    'label', 'status', 'switch', 'view', 'alias', 'attestation',
    'bash', 'completion', 'config', 'export-entry', 'import-entry',
    'list', 'search', 'set', 'sync', 'upgrade',
]


@for_app('gh')
def match(command):
    parts = command.script_parts
    return len(parts) >= 2 and parts[1] not in GH_SUBCOMMANDS


@for_app('gh')
def get_new_command(command):
    parts = command.script_parts
    wrong = parts[1]
    closest = get_closest(wrong, GH_SUBCOMMANDS)
    parts[1] = closest
    return ' '.join(parts)


priority = 900