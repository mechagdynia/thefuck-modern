from thefuck.specific.sudo import sudo_support
from thefuck.utils import for_app, which


@sudo_support
@for_app('docker-compose')
def match(command):
    if which('docker-compose'):
        return False
    output = command.output
    return ('command not found' in output
            or 'No such file or directory' in output
            or 'is not recognized' in output
            or 'not found' in output)


@sudo_support
@for_app('docker-compose')
def get_new_command(command):
    # Phase 7 fuzz finding: without the `for_app` gate this rule ran for
    # EVERY command (match() only inspects output text), making every
    # `docker-compose ...` suggestion a full rule-engine re-run and adding
    # avoidable latency to unrelated corrections.
    return command.script.replace('docker-compose', 'docker compose', 1)


priority = 800