from thefuck.specific.sudo import sudo_support
from thefuck.utils import for_app, get_closest

DOCKER_COMPOSE_SUBCOMMANDS = [
    'up', 'down', 'logs', 'ps', 'exec', 'build', 'start', 'stop',
    'restart', 'rm', 'pull', 'push', 'config', 'run', 'scale',
    'images', 'top', 'port', 'pause', 'unpause', 'cp', 'events',
    'create', 'kill', 'bundle', 'convert', 'migrate', 'version',
]


@sudo_support
@for_app('docker', 'docker-compose')
def match(command):
    parts = command.script_parts
    if parts[0] == 'docker' and len(parts) >= 3 and parts[1] == 'compose':
        return parts[2] not in DOCKER_COMPOSE_SUBCOMMANDS
    if parts[0] == 'docker-compose' and len(parts) >= 2:
        return parts[1] not in DOCKER_COMPOSE_SUBCOMMANDS
    return False


@sudo_support
def get_new_command(command):
    parts = command.script_parts
    if parts[0] == 'docker' and parts[1] == 'compose':
        wrong = parts[2]
        index = 2
    else:
        wrong = parts[1]
        index = 1
    closest = get_closest(wrong, DOCKER_COMPOSE_SUBCOMMANDS)
    parts[index] = closest
    return ' '.join(parts)


priority = 900