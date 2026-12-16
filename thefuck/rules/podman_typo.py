from thefuck.utils import for_app, get_closest

PODMAN_SUBCOMMANDS = [
    'run', 'ps', 'images', 'pull', 'push', 'build', 'exec', 'rm',
    'rmi', 'logs', 'start', 'stop', 'restart', 'kill', 'inspect',
    'cp', 'volume', 'network', 'pod', 'compose', 'system', 'info',
    'version', 'login', 'logout', 'tag', 'search', 'save', 'load',
    'import', 'export', 'attach', 'wait', 'port', 'top', 'stats',
    'generate', 'healthcheck', 'container', 'image', 'play', 'kube',
]


@for_app('podman')
def match(command):
    parts = command.script_parts
    return len(parts) >= 2 and parts[1] not in PODMAN_SUBCOMMANDS


@for_app('podman')
def get_new_command(command):
    parts = command.script_parts
    wrong = parts[1]
    closest = get_closest(wrong, PODMAN_SUBCOMMANDS)
    parts[1] = closest
    return ' '.join(parts)


priority = 900