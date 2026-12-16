from thefuck.utils import for_app


@for_app('uv')
def match(command):
    output = command.output
    return ('No virtual environment found' in output
            or 'No new packages found' in output and 'virtual environment' in output
            or 'venv' in output.lower() and 'not found' in output.lower()
            or 'project environment' in output.lower())


@for_app('uv')
def get_new_command(command):
    return command.script + ' --system'


priority = 1100