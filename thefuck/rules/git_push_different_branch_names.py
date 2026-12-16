import re
from thefuck.specific.git import git_support
from thefuck.validation import is_safe_ref


@git_support
def match(command):
    return "push" in command.script and "The upstream branch of your current branch does not match" in command.output


@git_support
def get_new_command(command):
    found = re.findall(r'^ +(git push [^\s]+ [^\s]+)', command.output,
                       re.MULTILINE)
    if not found:
        return
    suggestion = found[0]
    # Security hardening (thebleep#2 class): the branch name is extracted
    # from `command.output`, which may embed attacker-controlled ref names
    # containing shell metacharacters (`;`, `$()`, backticks, ...). The
    # suggestion is later evaluated by the user's shell, so every spliced
    # token must pass a strict allowlist. Fail closed: no suggestion when
    # any token is unsafe.
    # `suggestion` looks like "git push <remote> <refspec>" (e.g.
    # "git push origin HEAD:bar"); tokens after the fixed "git push" prefix
    # are exactly remote + refspec. A refspec may contain a single ':'
    # (HEAD:branch / src:dst), which is safe: the shell treats ':' as an
    # ordinary character and it can never terminate/split a word.
    tokens = suggestion.split()[2:]
    if len(tokens) != 2:
        return
    remote, refspec = tokens
    if not (is_safe_ref(remote) and is_safe_ref(refspec.replace(':', ''))):
        return
    return suggestion
