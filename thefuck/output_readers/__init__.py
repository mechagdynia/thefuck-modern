from ..conf import settings
from . import read_log, rerun, shell_logger


def get_output(script, expanded, rerun_allowed=True):
    """Get output of the script.

    :param script: Console script.
    :type script: str
    :param expanded: Console script with expanded aliases.
    :type expanded: str
    :param rerun_allowed: When False, never re-executes the command and
        returns an empty output. Used by the MCP server to guarantee
        that no command is ever run on the host (Phase 3B.3).
    :type rerun_allowed: bool
    :rtype: str

    """
    if shell_logger.is_available():
        return shell_logger.get_output(script)
    if settings.instant_mode:
        return read_log.get_output(script)
    if not rerun_allowed:
        return ''
    return rerun.get_output(script, expanded)
