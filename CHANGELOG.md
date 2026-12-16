# Changelog

All notable changes to `thefuck-modern` are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/).

## [1.1.0] — 2026-12-11

### Added

- **Python 3.10–3.14 support**: full compatibility matrix in CI
  (ubuntu/macos/windows × 3.10/3.11/3.12/3.13/3.14); removed deprecated
  `distutils`/`imp`/`pipes` usage; PEP 621 `pyproject.toml` packaging
  (`thefuck-modern` on PyPI).
- **Zero-latency shell startup**: `thefuck --alias --lazy` prints a static
  wrapper for Bash/Zsh/Fish that loads Python only on the first `fuck`
  invocation (README: "Zero-latency shell startup").
- **Modern CLI rules** (deterministic, <5 ms): `uv` (pip/run/sync/venv/add),
  `docker compose` v2 (+ `docker-compose` fallback), `gh` (pr/issue/repo/
  auth), `podman`, modern `git` (`git switch`/`git restore`, branch
  creation).
- **Zero-dependency AI fallback**: `thefuck/ai/fallback.py` talks to any
  OpenAI-compatible endpoint using only stdlib (`urllib` + `json`).
  Configuration via `TF_AI_FALLBACK`, `TF_AI_MODEL`, `TF_AI_API_KEY`,
  `TF_AI_TIMEOUT`. AI suggestions always lose to deterministic rules
  (priority 100000) and never break the offline flow.
- **MCP server**: `thefuck-mcp` (FastMCP stdio) exposing
  `fix_shell_command` and `check_known_patterns` tools with a hard
  **no-re-execution guarantee** (`rerun_allowed=False`; verified by tests).
- **CI/CD**: test matrix workflow, OIDC trusted publishing
  (`publish.yml`), and a dedicated `security.yml` (ruff `--select S`,
  bandit, pip-audit, gitleaks, CodeQL, weekly cron).

### Security

- **#1622 closed** — hardened every rule that interpolates
  `command.output` into suggested commands with conservative character
  allowlists (fail-closed): `brew_install`, `nixos_cmd_not_found`,
  `python_module_error`, `yarn_command_replaced`, `heroku_not_command`.
- **SSRF/local-file protection** — AI endpoint URLs are restricted to
  `http`/`https` schemes with a non-empty netloc (`_validate_endpoint`),
  so `file://`, `ftp://`, `gopher://`, `data:` can never reach `urlopen`.
- **#1531** — `yarn help` URLs opened in the browser must pass an
  http(s) allowlist.
- **MCP input sanitization** — tool inputs are stripped of ANSI/VT escape
  sequences and control characters and length-capped (command 4000,
  output 8000 chars) as a prompt-injection mitigation.
- **#1621** — the shell log file is created with mode `0600`.
- **Property-based fuzzing campaign** (Hypothesis, 50 000 examples):
  seeded with real command prefixes and adversarial payloads (`$(...)`,
  backticks, `file://`, `javascript:`, unbalanced quotes, 32 KB payloads);
  found and fixed crash-on-mismatch bugs in `yarn_alias`,
  `npm_missing_script`, `git_checkout`, `touch`; empty-script
  `IndexError` crashes fixed in `cd_cs`, `ln_s_order`, `no_command`,
  `missing_space_before_subcommand`, `wrong_hyphen_before_subcommand`,
  `apt_get`, `git_branch_0flag`; latency blowup fixed in
  `docker_compose_v1_missing` (its `get_new_command` now gated with
  `@for_app`); all counterexamples kept as permanent regression tests;
  the corrector now skips rules whose `get_new_command` raises instead of
  aborting the whole correction.

### Fixed (upstream `nvbn/thefuck` issues)

- #1313 / #1341 — `git branch -d` falls back to the repo's actual
  `init.defaultBranch` instead of hardcoded `master`.
- #1531 — unsafe URLs no longer opened by the `yarn help` rule.
- #1541 — quoted-alias parsing no longer crashes on empty alias values
  (bash/zsh).
- #1549 — `git remote delete` suggestion no longer emits a
  `DeprecationWarning` (positional `count` in `re.sub`).
- #1621 — shell log file permissions restricted to owner-only.
- #1622 — poisoned command output can no longer inject shell metacharacters
  into suggested commands (see Security above).
- #1629 — `man 3 prog` ⇄ `man 2 prog` section flip handles `-s2`/`-s3`
  forms and never rewrites digits that are part of a page name.
- #1630 — `unzip`/`tar` extraction guard uses a proper path-separator
  boundary check (no prefix-sibling bypass).
- #1631 — `apt` rule also matches the newer `Error: Invalid operation`
  format (apt 3.x).
- #1632 — `cp`/`mv` missing-destination-parent rule no longer matches
  when only the *source* is missing.
- #1633 — shell history splitting keeps literal `??` question marks
  (no more `pipes.quote`-style placeholder collisions).
- #1644 — `brew` unknown-command rule parses the new Homebrew output
  format and never crashes on unparseable output.
- #1645 — `git push` rule with no upstream no longer suggests
  `--set-upstream` in repos that have no commits at all.

[1.1.0]: https://github.com/nvbn/thefuck/compare/v1.0.0...v1.1.0
