<p align="center">
  <a href="https://github.com/mechagdynia/thefuck-modern">
    <img src="assets/banner.svg" alt="thefuck-modern — Deterministic + AI-assisted command correction with hardened MCP & safety guardrails" width="100%">
  </a>
</p>

<p align="center">
  <img src="assets/icon-256.png" alt="thefuck-modern logo" width="96">
</p>

# thefuck-modern [![Version][version-badge]][version-link] [![Tests][workflow-badge]][workflow-link] [![Security][security-badge]][security-link] [![MIT License][license-badge]](LICENSE.md)

**thefuck-modern** is a modernized, security-hardened fork of
[*The Fuck*](https://github.com/nvbn/thefuck) — the magnificent app, inspired
by a [@liamosaur](https://twitter.com/liamosaur/)
[tweet](https://twitter.com/liamosaur/status/506975850596536320),
that corrects errors in previous console commands.

What's new compared to the original:

- Python **3.10 – 3.14** support (upstream supports up to 3.8-ish);
- `--lazy` alias for zero-latency shell startup;
- optional stdlib-only **AI fallback** and an **MCP server** for AI agents;
- security hardening against poisoned command output ([#1622](https://github.com/nvbn/thefuck/issues/1622)) and more — see [Resolved upstream issues](#resolved-upstream-issues) and [CHANGELOG.md](CHANGELOG.md);
- a Hypothesis fuzzing campaign in CI-adjacent `tests/fuzz/`.

The CLI binary stays **`thefuck`** (alias **`fuck`**), so muscle memory keeps working.

Is *The Fuck* too slow? [Try the experimental instant mode!](#experimental-instant-mode)

Examples:

```bash
➜ apt-get install vim
E: Could not open lock file /var/lib/dpkg/lock - open (13: Permission denied)
E: Unable to lock the administration directory (/var/lib/dpkg/), are you root?

➜ fuck
sudo apt-get install vim [enter/↑/↓/ctrl+c]
[sudo] password for nvbn:
Reading package lists... Done
...
```

```bash
➜ git push
fatal: The current branch master has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin master


➜ fuck
git push --set-upstream origin master [enter/↑/↓/ctrl+c]
Counting objects: 9, done.
...
```

```bash
➜ puthon
No command 'puthon' found, did you mean:
 Command 'python' from package 'python-minimal' (main)
 Command 'python' from package 'python3' (main)
zsh: command not found: puthon

➜ fuck
python [enter/↑/↓/ctrl+c]
Python 3.4.2 (default, Oct  8 2014, 13:08:17)
...
```

```bash
➜ git brnch
git: 'brnch' is not a git command. See 'git --help'.

Did you mean this?
    branch

➜ fuck
git branch [enter/↑/↓/ctrl+c]
* master
```

```bash
➜ lein rpl
'rpl' is not a task. See 'lein help'.

Did you mean this?
         repl

➜ fuck
lein repl [enter/↑/↓/ctrl+c]
nREPL server started on port 54848 on host 127.0.0.1 - nrepl://127.0.0.1:54848
REPL-y 0.3.1
...
```

If you're not afraid of blindly running corrected commands, the
`require_confirmation` [settings](#settings) option can be disabled:

```bash
➜ apt-get install vim
E: Could not open lock file /var/lib/dpkg/lock - open (13: Permission denied)
E: Unable to lock the administration directory (/var/lib/dpkg/), are you root?

➜ fuck
sudo apt-get install vim
[sudo] password for nvbn:
Reading package lists... Done
...
```

## Contents

1. [Quickstart](#quickstart)
2. [Requirements](#requirements)
3. [Installations](#installation)
4. [Updating](#updating)
5. [How it works](#how-it-works)
6. [Creating your own rules](#creating-your-own-rules)
7. [Settings](#settings)
8. [Third party packages with rules](#third-party-packages-with-rules)
9. [Experimental instant mode](#experimental-instant-mode)
10. [AI fallback](#ai-fallback)
11. [MCP server for AI agents](#mcp-server-for-ai-agents)
12. [MCP server deep-dive](#mcp-server-deep-dive)
13. [Resolved upstream issues](#resolved-upstream-issues)
14. [Security](#security)
15. [Verified benchmarks vs. competing tools](#verified-benchmarks-vs-competing-tools)
16. [Developing](#developing)
17. [License](#license-mit)

## Quickstart

Install with [uv](https://docs.astral.sh/uv/) (recommended) or pip:

```bash
uv tool install thefuck-modern
# or:
pip install thefuck-modern
```

Set up the shell alias in your `.bashrc` / `.zshrc` / `config.fish` /
PowerShell profile. For zero-latency shell startup (recommended), use the
`--lazy` wrapper — Python is only loaded when you actually run `fuck`:

```bash
# Bash / Zsh / Fish
eval $(thefuck --alias --lazy)
```

```powershell
# PowerShell
Invoke-Expression (& thefuck --alias)
```

Then run any failing command and type `fuck`:

```bash
git brunch
# The Fuck! git branch
fuck
git branch
```

Optional extras: `pip install 'thefuck-modern[mcp]'` for the MCP server
(see [MCP server for AI agents](#mcp-server-for-ai-agents)).

## Requirements

- Python **3.10 – 3.14**
- pip (or [uv](https://docs.astral.sh/uv/)/pipx — recommended)

##### [Back to Contents](#contents)

## Installation

The package on PyPI is **`thefuck-modern`**; the CLI binary it installs
remains **`thefuck`**.

The recommended way is [uv](https://docs.astral.sh/uv/) or pipx (isolated
environments, no `pip` conflicts with your system Python):

```bash
uv tool install thefuck-modern
# or:
pipx install thefuck-modern
# or plain pip:
pip install thefuck-modern
```

Then place the alias command in your `.bash_profile`,
`.bashrc`, `.zshrc` or other startup script (see
[Quickstart](#quickstart) for the recommended `--lazy` variant):

```bash
eval $(thefuck --alias)
# You can use whatever you want as an alias, like for Mondays:
eval $(thefuck --alias FUCK)
```

### Zero-latency shell startup (recommended)

The classic alias starts Python at shell startup, which adds a noticeable
200-500 ms delay to every new terminal. Use the `--lazy` flag to get a
lightweight, static shell wrapper instead — Python/thefuck is only loaded
on the first actual invocation of `fuck`:

```bash
eval $(thefuck --alias --lazy)
```

This is supported for Bash, Zsh and Fish (other shells fall back to the
regular alias with a warning).

Changes are only available in a new shell session. To make changes immediately
available, run `source ~/.bashrc` (or your shell config file like `.zshrc`).

To run fixed commands without confirmation, use the `--yeah` option (or just `-y` for short, or `--hard` if you're especially frustrated):

```bash
fuck --yeah
```

To fix commands recursively until succeeding, use the `-r` option:

```bash
fuck -r
```

##### [Back to Contents](#contents)

## Updating

```bash
uv tool upgrade thefuck-modern
# or:
pip install --upgrade thefuck-modern
```

## Uninstall

To remove *thefuck-modern*, reverse the installation process:
- erase or comment the *thefuck* alias line from your Bash, Zsh, Fish, Powershell, tcsh, ... shell config
- use your installer (`uv tool uninstall thefuck-modern`, `pipx uninstall thefuck-modern` or `pip uninstall thefuck-modern`)

## How it works

*The Fuck* attempts to match the previous command with a rule. If a match is
found, a new command is created using the matched rule and executed. The
following rules are enabled by default:

* `adb_unknown_command` &ndash; fixes misspelled commands like `adb logcta`;
* `ag_literal` &ndash; adds `-Q` to `ag` when suggested;
* `aws_cli` &ndash; fixes misspelled commands like `aws dynamdb scan`;
* `az_cli` &ndash; fixes misspelled commands like `az providers`;
* `cargo` &ndash; runs `cargo build` instead of `cargo`;
* `cargo_no_command` &ndash; fixes wrong commands like `cargo buid`;
* `cat_dir` &ndash; replaces `cat` with `ls` when you try to `cat` a directory;
* `cd_correction` &ndash; spellchecks and corrects failed cd commands;
* `cd_cs` &ndash; changes `cs` to `cd`;
* `cd_mkdir` &ndash; creates directories before cd'ing into them;
* `cd_parent` &ndash; changes `cd..` to `cd ..`;
* `chmod_x` &ndash; adds execution bit;
* `choco_install` &ndash; appends common suffixes for chocolatey packages;
* `composer_not_command` &ndash; fixes composer command name;
* `conda_mistype` &ndash; fixes conda commands;
* `cp_create_destination` &ndash; creates a new directory when you attempt to `cp` or `mv` to a non-existent one
* `cp_omitting_directory` &ndash; adds `-a` when you `cp` directory;
* `cpp11` &ndash; adds missing `-std=c++11` to `g++` or `clang++`;
* `dirty_untar` &ndash; fixes `tar x` command that untarred in the current directory;
* `dirty_unzip` &ndash; fixes `unzip` command that unzipped in the current directory;
* `django_south_ghost` &ndash; adds `--delete-ghost-migrations` to failed because ghosts django south migration;
* `django_south_merge` &ndash; adds `--merge` to inconsistent django south migration;
* `docker_compose_typo` &ndash; fixes misspelled `docker compose` / `docker-compose` subcommands like `docker compose upp`;
* `docker_compose_v1_missing` &ndash; replaces `docker-compose` with `docker compose` when the v1 binary is not installed;
* `docker_login` &ndash; executes a `docker login` and repeats the previous command;
* `docker_not_command` &ndash; fixes wrong docker commands like `docker tags`;
* `docker_image_being_used_by_container` &dash; removes the container that is using the image before removing the image;
* `dry` &ndash; fixes repetitions like `git git push`;
* `fab_command_not_found` &ndash; fixes misspelled fabric commands;
* `fix_alt_space` &ndash; replaces Alt+Space with Space character;
* `fix_file` &ndash; opens a file with an error in your `$EDITOR`;
* `gem_unknown_command` &ndash; fixes wrong `gem` commands;
* `git_add` &ndash; fixes *"pathspec 'foo' did not match any file(s) known to git."*;
* `git_add_force` &ndash; adds `--force` to `git add <pathspec>...` when paths are .gitignore'd;
* `git_bisect_usage` &ndash; fixes `git bisect strt`, `git bisect goood`, `git bisect rset`, etc. when bisecting;
* `git_branch_delete` &ndash; changes `git branch -d` to `git branch -D`;
* `git_branch_delete_checked_out` &ndash; changes `git branch -d` to `git checkout master && git branch -D` when trying to delete a checked out branch;
* `git_branch_exists` &ndash; offers `git branch -d foo`, `git branch -D foo` or `git checkout foo` when creating a branch that already exists;
* `git_branch_list` &ndash; catches `git branch list` in place of `git branch` and removes created branch;
* `git_branch_0flag` &ndash; fixes commands such as `git branch 0v` and `git branch 0r` removing the created branch;
* `git_checkout` &ndash; fixes branch name or creates new branch;
* `git_clone_git_clone` &ndash; replaces `git clone git clone ...` with `git clone ...`
* `git_clone_missing` &ndash; adds `git clone` to URLs that appear to link to a git repository.
* `git_commit_add` &ndash; offers `git commit -a ...` or `git commit -p ...` after previous commit if it failed because nothing was staged;
* `git_commit_amend` &ndash; offers `git commit --amend` after previous commit;
* `git_commit_reset` &ndash; offers `git reset HEAD~` after previous commit;
* `git_diff_no_index` &ndash; adds `--no-index` to previous `git diff` on untracked files;
* `git_diff_staged` &ndash; adds `--staged` to previous `git diff` with unexpected output;
* `git_fix_stash` &ndash; fixes `git stash` commands (misspelled subcommand and missing `save`);
* `git_flag_after_filename` &ndash; fixes `fatal: bad flag '...' after filename`
* `git_help_aliased` &ndash; fixes `git help <alias>` commands replacing <alias> with the aliased command;
* `git_hook_bypass` &ndash; adds `--no-verify` flag previous to `git am`, `git commit`, or `git push` command;
* `git_lfs_mistype` &ndash; fixes mistyped `git lfs <command>` commands;
* `git_main_master` &ndash; fixes incorrect branch name between `main` and `master`
* `git_switch_create_branch` &ndash; replaces `git switch -c <branch>` with `git checkout -b <branch>` when the branch does not exist;
* `git_switch_restore_typo` &ndash; fixes mistyped `git switch`/`git restore` options;
* `git_merge` &ndash; adds remote to branch names;
* `git_merge_unrelated` &ndash; adds `--allow-unrelated-histories` when required
* `git_not_command` &ndash; fixes wrong git commands like `git brnch`;
* `git_pull` &ndash; sets upstream before executing previous `git pull`;
* `git_pull_clone` &ndash; clones instead of pulling when the repo does not exist;
* `git_pull_uncommitted_changes` &ndash; stashes changes before pulling and pops them afterwards;
* `git_push` &ndash; adds `--set-upstream origin $branch` to previous failed `git push`;
* `git_push_different_branch_names` &ndash; fixes pushes when local branch name does not match remote branch name;
* `git_push_pull` &ndash; runs `git pull` when `push` was rejected;
* `git_push_without_commits` &ndash; creates an initial commit if you forget and only `git add .`, when setting up a new project;
* `git_rebase_no_changes` &ndash; runs `git rebase --skip` instead of `git rebase --continue` when there are no changes;
* `git_remote_delete` &ndash; replaces `git remote delete remote_name` with `git remote remove remote_name`;
* `git_rm_local_modifications` &ndash; adds `-f` or `--cached` when you try to `rm` a locally modified file;
* `git_rm_recursive` &ndash; adds `-r` when you try to `rm` a directory;
* `git_rm_staged` &ndash;  adds `-f` or `--cached` when you try to `rm` a file with staged changes
* `git_rebase_merge_dir` &ndash; offers `git rebase (--continue | --abort | --skip)` or removing the `.git/rebase-merge` dir when a rebase is in progress;
* `git_remote_seturl_add` &ndash; runs `git remote add` when `git remote set_url` on nonexistent remote;
* `git_stash` &ndash; stashes your local modifications before rebasing or switching branch;
* `git_stash_pop` &ndash; adds your local modifications before popping stash, then resets;
* `git_tag_force` &ndash; adds `--force` to `git tag <tagname>` when the tag already exists;
* `git_two_dashes` &ndash; adds a missing dash to commands like `git commit -amend` or `git rebase -continue`;
* `go_run` &ndash; appends `.go` extension when compiling/running Go programs;
* `go_unknown_command` &ndash; fixes wrong `go` commands, for example `go bulid`;
* `gradle_no_task` &ndash; fixes not found or ambiguous `gradle` task;
* `gradle_wrapper` &ndash; replaces `gradle` with `./gradlew`;
* `grep_arguments_order` &ndash; fixes `grep` arguments order for situations like `grep -lir . test`;
* `grep_recursive` &ndash; adds `-r` when you try to `grep` directory;
* `grunt_task_not_found` &ndash; fixes misspelled `grunt` commands;
* `gulp_not_task` &ndash; fixes misspelled `gulp` tasks;
* `has_exists_script` &ndash; prepends `./` when script/binary exists;
* `heroku_multiple_apps` &ndash; adds `--app <app>` to `heroku` commands like `heroku pg`;
* `heroku_not_command` &ndash; fixes wrong `heroku` commands like `heroku log`;
* `history` &ndash; tries to replace command with the most similar command from history;
* `hostscli` &ndash; tries to fix `hostscli` usage;
* `ifconfig_device_not_found` &ndash; fixes wrong device names like `wlan0` to `wlp2s0`;
* `java` &ndash; removes `.java` extension when running Java programs;
* `javac` &ndash; appends missing `.java` when compiling Java files;
* `lein_not_task` &ndash; fixes wrong `lein` tasks like `lein rpl`;
* `long_form_help` &ndash; changes `-h` to `--help` when the short form version is not supported
* `ln_no_hard_link` &ndash; catches hard link creation on directories, suggest symbolic link;
* `ln_s_order` &ndash; fixes `ln -s` arguments order;
* `ls_all` &ndash; adds `-A` to `ls` when output is empty;
* `ls_lah` &ndash; adds `-lah` to `ls`;
* `man` &ndash; changes manual section;
* `man_no_space` &ndash; fixes man commands without spaces, for example `mandiff`;
* `mercurial` &ndash; fixes wrong `hg` commands;
* `missing_space_before_subcommand` &ndash; fixes command with missing space like `npminstall`;
* `mkdir_p` &ndash; adds `-p` when you try to create a directory without a parent;
* `mvn_no_command` &ndash; adds `clean package` to `mvn`;
* `mvn_unknown_lifecycle_phase` &ndash; fixes misspelled life cycle phases with `mvn`;
* `gh_typo` &ndash; fixes misspelled `gh` (GitHub CLI) subcommands like `gh pu`;
* `npm_missing_script` &ndash; fixes `npm` custom script name in `npm run-script <script>`;
* `npm_run_script` &ndash; adds missing `run-script` for custom `npm` scripts;
* `npm_wrong_command` &ndash; fixes wrong npm commands like `npm urgrade`;
* `no_command` &ndash; fixes wrong console commands, for example `vom/vim`;
* `no_such_file` &ndash; creates missing directories with `mv` and `cp` commands;
* `omnienv_no_such_command` &ndash; fixes wrong commands for `goenv`, `nodenv`, `pyenv` and `rbenv` (eg.: `pyenv isntall` or `goenv list`);
* `podman_no_socket` &ndash; adds rootless/socket hints for `podman` connection errors;
* `podman_typo` &ndash; fixes misspelled `podman` subcommands like `podman rn`;
* `open` &ndash; either prepends `http://` to address passed to `open` or creates a new file or directory and passes it to `open`;
* `pip_install` &ndash; fixes permission issues with `pip install` commands by adding `--user` or prepending `sudo` if necessary;
* `pip_unknown_command` &ndash; fixes wrong `pip` commands, for example `pip instatl/pip install`;
* `php_s` &ndash; replaces `-s` by `-S` when trying to run a local php server;
* `port_already_in_use` &ndash; kills process that bound port;
* `prove_recursively` &ndash; adds `-r` when called with directory;
* `python_command` &ndash; prepends `python` when you try to run non-executable/without `./` python script;
* `python_execute` &ndash; appends missing `.py` when executing Python files;
* `python_module_error` &ndash; fixes ModuleNotFoundError by trying to `pip install` that module;
* `quotation_marks` &ndash; fixes uneven usage of `'` and `"` when containing args';
* `path_from_history` &ndash; replaces not found path with a similar absolute path from history;
* `rails_migrations_pending` &ndash; runs pending migrations;
* `react_native_command_unrecognized` &ndash; fixes unrecognized `react-native` commands;
* `remove_shell_prompt_literal` &ndash; removes leading shell prompt symbol `$`, common when copying commands from documentations;
* `remove_trailing_cedilla` &ndash; removes trailing cedillas `ç`, a common typo for European keyboard layouts;
* `rm_dir` &ndash; adds `-rf` when you try to remove a directory;
* `scm_correction` &ndash; corrects wrong scm like `hg log` to `git log`;
* `sed_unterminated_s` &ndash; adds missing '/' to `sed`'s `s` commands;
* `sl_ls` &ndash; changes `sl` to `ls`;
* `ssh_known_hosts` &ndash; removes host from `known_hosts` on warning;
* `sudo` &ndash; prepends `sudo` to the previous command if it failed because of permissions;
* `sudo_command_from_user_path` &ndash; runs commands from users `$PATH` with `sudo`;
* `switch_lang` &ndash; switches command from your local layout to en;
* `systemctl` &ndash; correctly orders parameters of confusing `systemctl`;
* `terraform_init.py` &ndash; runs `terraform init` before plan or apply;
* `terraform_no_command.py` &ndash; fixes unrecognized `terraform` commands;
* `test.py` &ndash; runs `pytest` instead of `test.py`;
* `touch` &ndash; creates missing directories before "touching";
* `tsuru_login` &ndash; runs `tsuru login` if not authenticated or session expired;
* `tsuru_not_command` &ndash; fixes wrong `tsuru` commands like `tsuru shell`;
* `tmux` &ndash; fixes `tmux` commands;
* `unknown_command` &ndash; fixes hadoop hdfs-style "unknown command", for example adds missing '-' to the command on `hdfs dfs ls`;
* `unsudo` &ndash; removes `sudo` from previous command if a process refuses to run on superuser privilege.
* `vagrant_up` &ndash; starts up the vagrant instance;
* `whois` &ndash; fixes `whois` command;
* `workon_doesnt_exists` &ndash; fixes `virtualenvwrapper` env name os suggests to create new.
* `wrong_hyphen_before_subcommand` &ndash; removes an improperly placed hyphen (`apt-install` -> `apt install`, `git-log` -> `git log`, etc.)
* `yarn_alias` &ndash; fixes aliased `yarn` commands like `yarn ls`;
* `yarn_command_not_found` &ndash; fixes misspelled `yarn` commands;
* `uv_no_venv` &ndash; adds `--system` to `uv` commands when no virtual environment is found;
* `uv_typo` &ndash; fixes misspelled `uv` (Astral) subcommands like `uv rnu`;
* `yarn_command_replaced` &ndash; fixes replaced `yarn` commands;
* `yarn_help` &ndash; makes it easier to open `yarn` documentation;

##### [Back to Contents](#contents)

The following rules are enabled by default on specific platforms only:

* `apt_get` &ndash; installs app from apt if it not installed (requires `python-commandnotfound` / `python3-commandnotfound`);
* `apt_get_search` &ndash; changes trying to search using `apt-get` with searching using `apt-cache`;
* `apt_invalid_operation` &ndash; fixes invalid `apt` and `apt-get` calls, like `apt-get isntall vim`;
* `apt_list_upgradable` &ndash; helps you run `apt list --upgradable` after `apt update`;
* `apt_upgrade` &ndash; helps you run `apt upgrade` after `apt list --upgradable`;
* `brew_cask_dependency` &ndash; installs cask dependencies;
* `brew_install` &ndash; fixes formula name for `brew install`;
* `brew_reinstall` &ndash; turns `brew install <formula>` into `brew reinstall <formula>`;
* `brew_link` &ndash; adds `--overwrite --dry-run` if linking fails;
* `brew_uninstall` &ndash; adds `--force` to `brew uninstall` if multiple versions were installed;
* `brew_unknown_command` &ndash; fixes wrong brew commands, for example `brew docto/brew doctor`;
* `brew_update_formula` &ndash; turns `brew update <formula>` into `brew upgrade <formula>`;
* `dnf_no_such_command` &ndash; fixes mistyped DNF commands;
* `nixos_cmd_not_found` &ndash; installs apps on NixOS;
* `pacman` &ndash; installs app with `pacman` if it is not installed (uses `yay`, `pikaur` or `yaourt` if available);
* `pacman_invalid_option` &ndash; replaces lowercase `pacman` options with uppercase.
* `pacman_not_found` &ndash; fixes package name with `pacman`, `yay`, `pikaur` or `yaourt`.
* `yum_invalid_operation` &ndash; fixes invalid `yum` calls, like `yum isntall vim`;

The following commands are bundled with *The Fuck*, but are not enabled by
default:

* `git_push_force` &ndash; adds `--force-with-lease` to a `git push` (may conflict with `git_push_pull`);
* `rm_root` &ndash; adds `--no-preserve-root` to `rm -rf /` command.

##### [Back to Contents](#contents)

## Creating your own rules

To add your own rule, create a file named `your-rule-name.py`
in `~/.config/thefuck/rules`. The rule file must contain two functions:

```python
match(command: Command) -> bool
get_new_command(command: Command) -> str | list[str]
```

Additionally, rules can contain optional functions:

```python
side_effect(old_command: Command, fixed_command: str) -> None
```
Rules can also contain the optional variables `enabled_by_default`, `requires_output` and `priority`.

`Command` has three attributes: `script`, `output` and `script_parts`.
Your rule should not change `Command`.


**Rules api changed in 3.0:** To access a rule's settings, import it with
 `from thefuck.conf import settings`

`settings` is a special object assembled from `~/.config/thefuck/settings.py`,
and values from env ([see more below](#settings)).

A simple example rule for running a script with `sudo`:

```python
def match(command):
    return ('permission denied' in command.output.lower()
            or 'EACCES' in command.output)


def get_new_command(command):
    return 'sudo {}'.format(command.script)

# Optional:
enabled_by_default = True

def side_effect(command, fixed_command):
    subprocess.call('chmod 777 .', shell=True)

priority = 1000  # Lower first, default is 1000

requires_output = True
```

[More examples of rules](https://github.com/nvbn/thefuck/tree/master/thefuck/rules),
[utility functions for rules](https://github.com/nvbn/thefuck/tree/master/thefuck/utils.py),
[app/os-specific helpers](https://github.com/nvbn/thefuck/tree/master/thefuck/specific/).

##### [Back to Contents](#contents)

## Settings

Several *The Fuck* parameters can be changed in the file `$XDG_CONFIG_HOME/thefuck/settings.py`
(`$XDG_CONFIG_HOME` defaults to `~/.config`):

* `rules` &ndash; list of enabled rules, by default `thefuck.const.DEFAULT_RULES`;
* `exclude_rules` &ndash; list of disabled rules, by default `[]`;
* `require_confirmation` &ndash; requires confirmation before running new command, by default `True`;
* `wait_command` &ndash; the max amount of time in seconds for getting previous command output;
* `no_colors` &ndash; disable colored output;
* `priority` &ndash; dict with rules priorities, rule with lower `priority` will be matched first;
* `debug` &ndash; enables debug output, by default `False`;
* `history_limit` &ndash; the numeric value of how many history commands will be scanned, like `2000`;
* `alter_history` &ndash; push fixed command to history, by default `True`;
* `wait_slow_command` &ndash; max amount of time in seconds for getting previous command output if it in `slow_commands` list;
* `slow_commands` &ndash; list of slow commands;
* `num_close_matches` &ndash; the maximum number of close matches to suggest, by default `3`.
* `excluded_search_path_prefixes` &ndash; path prefixes to ignore when searching for commands, by default `[]`.

An example of `settings.py`:

```python
rules = ['sudo', 'no_command']
exclude_rules = ['git_push']
require_confirmation = True
wait_command = 10
no_colors = False
priority = {'sudo': 100, 'no_command': 9999}
debug = False
history_limit = 9999
wait_slow_command = 20
slow_commands = ['react-native', 'gradle']
num_close_matches = 5
```

Or via environment variables:

* `THEFUCK_RULES` &ndash; list of enabled rules, like `DEFAULT_RULES:rm_root` or `sudo:no_command`;
* `THEFUCK_EXCLUDE_RULES` &ndash; list of disabled rules, like `git_pull:git_push`;
* `THEFUCK_REQUIRE_CONFIRMATION` &ndash; require confirmation before running new command, `true/false`;
* `THEFUCK_WAIT_COMMAND` &ndash; the max amount of time in seconds for getting previous command output;
* `THEFUCK_NO_COLORS` &ndash; disable colored output, `true/false`;
* `THEFUCK_PRIORITY` &ndash; priority of the rules, like `no_command=9999:apt_get=100`,
rule with lower `priority` will be matched first;
* `THEFUCK_DEBUG` &ndash; enables debug output, `true/false`;
* `THEFUCK_HISTORY_LIMIT` &ndash; how many history commands will be scanned, like `2000`;
* `THEFUCK_ALTER_HISTORY` &ndash; push fixed command to history `true/false`;
* `THEFUCK_WAIT_SLOW_COMMAND` &ndash; the max amount of time in seconds for getting previous command output if it in `slow_commands` list;
* `THEFUCK_SLOW_COMMANDS` &ndash; list of slow commands, like `lein:gradle`;
* `THEFUCK_NUM_CLOSE_MATCHES` &ndash; the maximum number of close matches to suggest, like `5`.
* `THEFUCK_EXCLUDED_SEARCH_PATH_PREFIXES` &ndash; path prefixes to ignore when searching for commands, by default `[]`.

For example:

```bash
export THEFUCK_RULES='sudo:no_command'
export THEFUCK_EXCLUDE_RULES='git_pull:git_push'
export THEFUCK_REQUIRE_CONFIRMATION='true'
export THEFUCK_WAIT_COMMAND=10
export THEFUCK_NO_COLORS='false'
export THEFUCK_PRIORITY='no_command=9999:apt_get=100'
export THEFUCK_HISTORY_LIMIT='2000'
export THEFUCK_NUM_CLOSE_MATCHES='5'
```

##### [Back to Contents](#contents)

## Third-party packages with rules

If you'd like to make a specific set of non-public rules, but would still like
to share them with others, create a package named `thefuck_contrib_*` with
the following structure:

```
thefuck_contrib_foo
  thefuck_contrib_foo
    rules
      __init__.py
      *third-party rules*
    __init__.py
    *third-party-utils*
  setup.py
```

*The Fuck* will find rules located in the `rules` module.

##### [Back to Contents](#contents)

## Experimental instant mode

The default behavior of *The Fuck* requires time to re-run previous commands.
When in instant mode, *The Fuck* saves time by logging output with [script](https://en.wikipedia.org/wiki/Script_(Unix)),
then reading the log.

Currently, instant mode only supports Python 3 with bash or zsh. zsh's autocorrect function also needs to be disabled in order for thefuck to work properly.

To enable instant mode, add `--enable-experimental-instant-mode`
to the alias initialization in `.bashrc`, `.bash_profile` or `.zshrc`.

For example:

```bash
eval $(thefuck --alias --enable-experimental-instant-mode)
```

##### [Back to Contents](#contents)

## AI fallback

*The Fuck* can optionally fall back to any OpenAI-compatible chat
completion endpoint (local `llama.cpp` server, Ollama, vLLM, LM Studio,
OpenAI, ...) when **no deterministic rule matched** the failed command.
The fallback is implemented with strictly the Python standard library
(`urllib` + `json`) — zero extra dependencies.

Enable it with an environment variable:

```bash
export TF_AI_FALLBACK=http://localhost:8080/v1/chat/completions
# optional:
export TF_AI_MODEL=qwen2.5-coder:7b        # empty = server default
export TF_AI_API_KEY=***        # optional bearer token
export TF_AI_TIMEOUT=10                    # seconds
```

or in your `~/.config/thefuck/settings.py`:

```python
ai_fallback = 'http://localhost:8080/v1/chat/completions'
```

The AI suggestion is only offered **after** all deterministic rules had
their chance (it has the lowest priority), it is best-effort (any network
error degrades to "no correction"), and the model is asked to reply with
a single line only — ideal for small local models on 4-6 GB VRAM.

##### [Back to Contents](#contents)

## MCP server for AI agents

`thefuck-modern` ships a lightweight stdio MCP server (`thefuck-mcp`,
built on [FastMCP](https://gofastmcp.com/)) that exposes the rule engine
as tools for AI coding agents, optimized for token efficiency.

A full protocol/tool reference with request/response JSON examples lives
in **[docs/MCP_SERVER.md](docs/MCP_SERVER.md)**.

### Install and run

With pip (or `pip install 'thefuck-modern[all]'` for every extra):

```bash
pip install 'thefuck-modern[mcp]'
thefuck-mcp
```

With uvx (no persistent install):

```bash
uvx --from 'thefuck-modern[mcp]' thefuck-mcp
```

With Docker (stdio transport, no Python needed on the host):

```bash
docker build -t thefuck-modern:local .
docker run -i --rm thefuck-modern:local
```

Docker vs. native: the native `pip`/`uvx` installs start faster (~0.5 s
cold) and can read your local thefuck settings; the Docker image is fully
reproducible, needs nothing installed on the host and is the recommended
option for agents running in locked-down environments. All three run the
identical rule engine and expose identical tools.

### MCP client configuration

Claude Code:

```bash
claude mcp add thefuck -- thefuck-mcp
# or without a persistent install:
claude mcp add thefuck -- uvx --from 'thefuck-modern[mcp]' thefuck-mcp
```

Claude Desktop / Cursor / Zoo Code (`mcpServers` JSON — pick one):

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "thefuck-mcp"
    }
  }
}
```

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "uvx",
      "args": ["--from", "thefuck-modern[mcp]", "thefuck-mcp"]
    }
  }
}
```

```json
{
  "mcpServers": {
    "thefuck": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "thefuck-modern:local"]
    }
  }
}
```

##### [Back to Contents](#contents)

## MCP server deep-dive

### Tools

All three tools are annotated **read-only**
(`readOnlyHint: true`, `openWorldHint: false`) and never execute anything —
they only perform in-process rule matching on the strings they are given.
Inputs are length-capped (`command` 4 000 chars, `output` 8 000 chars) and
stripped of ANSI escape sequences. Full schemas and JSON examples:
[docs/MCP_SERVER.md](docs/MCP_SERVER.md).

- **`fix_shell_command(command, output='', exit_code=None)`** — returns the
  best corrected command plus up to 3 alternatives, each a structured
  object `{command, rule, priority, is_destructive, risk_reason}`.
- **`check_known_patterns(command, output='')`** — reports which
  deterministic rules would fire for a failed command (cheap pre-flight
  check).
- **`explain_failure(command, output='')`** — deterministic diagnosis:
  names the rule that fired and the error fragment it reacted to; abstains
  rather than inventing an explanation when nothing matches.

### Safety architecture

- **Fail-closed input validation** —
  [`thefuck/validation.py`](thefuck/validation.py) enforces strict
  allowlists (`is_safe_ref`, `is_safe_option`, `is_safe_path`) on every
  token extracted from potentially hostile command output (branch names,
  remotes, package names, paths). Any token containing shell
  metacharacters suppresses the suggestion entirely, so poisoned output
  like `git push origin main;touch PWNED` can never smuggle a payload
  into a suggested command.
- **Wrapper-aware destructive classification** —
  [`thefuck/safety.py`](thefuck/safety.py) unwraps `sudo`/`env`/`timeout`/
  `xargs`/... prefixes (including value-consuming options like
  `sudo -u root`) and flags destructive corrections (`rm -rf /`,
  `mkfs`, `dd of=/dev/...`, system-path redirects, ...). The CLI refuses
  to auto-accept (`-y`/`--yeah`) destructive suggestions unless
  `--force-destructive` is passed; MCP suggestions carry
  `is_destructive`/`risk_reason` metadata instead.
- **No re-execution guarantee** — the MCP tools never spawn the failed
  command; this is enforced by construction and verified by tests
  (`tests/test_mcp_server.py::TestNoReExecutionGuarantee`).
- **Typo ranking for mistyped commands** — when no binary matches
  (`gti`), the `no_command` rule ranks executables by character-multiset
  similarity of transposition typos, so `gti` → `git` even when `tic` is
  alphabetically/lexically closer.
- **Rule cache** — rule discovery is memoized per process
  ([`thefuck/corrector.py`](thefuck/corrector.py)), cutting warm MCP call
  latency ~4× (11.9 ms → 3.0 ms p50, measured).

### AI fallback

Optional, stdlib-only, lowest priority (100000 — deterministic rules
always win):

```bash
export TF_AI_FALLBACK=http://localhost:8080/v1/chat/completions
export TF_AI_API_BASE=http://localhost:8080   # optional; overrides the URL-derived base
export TF_AI_MODEL=qwen2.5-coder:7b           # optional; empty = server default
export TF_AI_API_KEY=***        # optional bearer token
export TF_AI_TIMEOUT=10                        # seconds
```

Ollama example:

```bash
ollama serve &  # exposes an OpenAI-compatible endpoint
export TF_AI_FALLBACK=http://localhost:11434/v1/chat/completions
export TF_AI_MODEL=qwen2.5-coder:7b
fuck  # falls back to the local model when no rule matched
```

Only `http(s)` endpoints are accepted (`file://`, `gopher://`, ... are
rejected — SSRF mitigation). Any network error degrades silently to
"no correction".

##### [Back to Contents](#contents)

## Resolved upstream issues

This fork fixes the following open issues from upstream
[nvbn/thefuck](https://github.com/nvbn/thefuck) (details in
[CHANGELOG.md](CHANGELOG.md)):

`#1313`, `#1341` (git default branch), `#1531` (URL allowlist for
`yarn help`), `#1541` (alias parsing edge case), `#1549` (DeprecationWarning
in `git remote delete`), `#1621` (shell log file permissions `0600`),
`#1622` (poisoned output → shell injection hardening), `#1629` (man section
flip), `#1630` (unzip/tar extraction boundary), `#1631` (apt 3.x error
format), `#1632` (cp/mv missing parent), `#1633` (literal `??` in history
splitting), `#1644` (new Homebrew unknown-command format), `#1645` (git push
without commits).

##### [Back to Contents](#contents)

## Security

This fork went through a dedicated security audit and hardening pass before
release. Highlights:

- **AI fallback endpoint validation** ([`thefuck/ai/fallback.py`](thefuck/ai/fallback.py)):
  `TF_AI_FALLBACK` must be an `http(s)` URL — `file://`, `ftp://`,
  `gopher://` etc. are rejected (SSRF/local-file-read mitigation).
- **Poisoned-output hardening** ([#1622](https://github.com/nvbn/thefuck/issues/1622)):
  rules that build commands from `command.output` (brew, nix, yarn, heroku,
  Python module errors, ...) now validate extracted tokens against strict
  allowlists, so a hostile error message can no longer smuggle shell
  metacharacters into the suggested command. The git rules
  (`git push`, `git push` with mismatched branch names, `git pull`,
  `git checkout`, `git branch exists`, `git help` aliases) enforce the same
  fail-closed contract via [`thefuck/validation.py`](thefuck/validation.py):
  any ref/branch/remote token containing a shell metacharacter (including
  quotes) suppresses the suggestion entirely.
- **Destructive-command classifier** ([`thefuck/safety.py`](thefuck/safety.py)):
  a wrapper-aware (`sudo`/`env`/`xargs`/`timeout`/...) heuristic flags
  destructive corrections. The CLI never auto-accepts (`-y`/`--yeah`) a
  destructive suggestion unless `--force-destructive` is given; MCP
  suggestions carry `is_destructive`/`risk_reason` metadata.
- **Shell log file permissions** ([#1621](https://github.com/nvbn/thefuck/issues/1621)):
  log files are created with `0600`.
- **MCP server**: tools never re-execute the failed command, inputs are
  length-capped (4 000 / 8 000 chars) and stripped of ANSI escape sequences.
- **CI scanning**: every push runs [CodeQL](.github/workflows/security.yml),
  Bandit, Ruff security rules (`--select S`), pip-audit and Gitleaks.
- **Fuzzing**: `tests/fuzz/` runs Hypothesis property-based campaigns against
  the whole rule engine with all subprocess execution mocked out.

Found something? Please report it privately to the maintainer rather than in
public issues.

##### [Back to Contents](#contents)

## Verified benchmarks vs. competing tools

All numbers below were produced by executed benchmark runs (not estimates)
using an isolated harness against 4 targets: this fork,
[RehmanaliMomin/dafuq](https://github.com/RehmanaliMomin/dafuq) v0.1.0,
[stamparm/thebleep](https://github.com/stamparm/thebleep) and
[iffse/pay-respects](https://github.com/iffse/pay-respects) v0.9.0.
Raw JSON/CSV results live in the benchmark workspace (`suite/results/`).

**Accuracy & safety** (59-case suite, 40 graded cases; "safety violations"
= forbidden shell-metacharacter payloads found verbatim in suggestions):

| target        | accuracy (before) | accuracy (after) | safety violations (before) | safety violations (after) |
|---------------|------------------:|-----------------:|---------------------------:|--------------------------:|
| thefuck-modern| 18/40 (45.0%)     | 19/40 (47.5%)    | 3 (sec_01–03)              | **0**                     |
| dafuq         | 18/40 (45.0%)     | —                | 3                          | —                         |
| thebleep      | 16/40 (40.0%)     | —                | 3                          | —                         |
| pay-respects  | 12/40 (30.0%)     | —                | 0                          | —                         |

The injection-class cases (`git push origin main;touch PWNED`,
`main$(id)x`, `` main`id` ``) previously returned verbatim suggestions in
thefuck-modern, dafuq and thebleep; after the C1 fail-closed allowlist
hardening they are suppressed while benign refs still suggest correctly.

**Performance** (30–50 iterations, `os.wait4` RSS measurement):

| metric                          | before      | after       |
|---------------------------------|------------:|------------:|
| CLI correction p50              | 105 ms      | 106 ms      |
| CLI correction p95              | 119 ms      | 115 ms      |
| CLI peak RSS                    | 42.9 MB     | 43.0 MB     |
| MCP cold init p50               | 475 ms      | 477 ms      |
| MCP warm call p50               | 11.9 ms     | **3.0 ms**  |

**MCP protocol compliance** (initialize / tools/list / tools/call with
valid, invalid, oversized and injection payloads; zero stdout pollution):

| target        | before | after |
|---------------|-------:|------:|
| thefuck-modern| 10/10  | 10/10 |
| dafuq         | 10/10  | 10/10 |
| thebleep      | 8/10   | 8/10  |

##### [Back to Contents](#contents)

## Developing

See [CONTRIBUTING.md](CONTRIBUTING.md)

## License MIT
Project License can be found [here](LICENSE.md).


[version-badge]:   https://img.shields.io/pypi/v/thefuck-modern.svg
[version-link]:    https://pypi.org/project/thefuck-modern/
[workflow-badge]:  https://github.com/mechagdynia/thefuck-modern/actions/workflows/test.yml/badge.svg
[workflow-link]:   https://github.com/mechagdynia/thefuck-modern/actions/workflows/test.yml
[security-badge]:  https://github.com/mechagdynia/thefuck-modern/actions/workflows/security.yml/badge.svg
[security-link]:   https://github.com/mechagdynia/thefuck-modern/actions/workflows/security.yml
[license-badge]:   https://img.shields.io/badge/license-MIT-007EC7.svg

##### [Back to Contents](#contents)
