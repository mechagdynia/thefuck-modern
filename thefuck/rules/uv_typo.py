from thefuck.utils import for_app, get_closest

UV_SUBCOMMANDS = [
    'run', 'init', 'add', 'remove', 'sync', 'lock', 'export', 'tree',
    'drop', 'self', 'update', 'version', 'venv', 'pip', 'build',
    'publish', 'cache', 'python', 'tool', 'vcs',
]


@for_app('uv')
def match(command):
    parts = command.script_parts
    return len(parts) >= 2 and parts[1] not in UV_SUBCOMMANDS


@for_app('uv')
def get_new_command(command):
    parts = command.script_parts
    wrong = parts[1]
    closest = get_closest(wrong, UV_SUBCOMMANDS)
    parts[1] = closest
    return ' '.join(parts)


priority = 900