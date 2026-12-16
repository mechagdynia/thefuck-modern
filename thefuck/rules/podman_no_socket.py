from thefuck.utils import for_app


@for_app('podman')
def match(command):
    output = command.output
    return ('permission denied' in output.lower()
            and ('socket' in output.lower() or '/var/run/podman' in output)
            or 'cannot connect' in output.lower()
            and 'podman' in output.lower())


@for_app('podman')
def get_new_command(command):
    return command.script.replace('podman', 'podman --rootless', 1) \
        if 'rootless' in command.output.lower() \
        else command.script + ' --socket'


priority = 1100