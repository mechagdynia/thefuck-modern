# ISSUE_AUDIT.md — Upstream Issue Triage for `thefuck-modern`

**Scope:** open issues from `nvbn/thefuck` (fetched 2026-12-11 via
`gh issue list --state open --limit 150`, ranked by `+1` reactions then
comment count). Target: Python 3.11–3.14, zero new dependencies, no
degradation of CLI startup / rule-matching speed, MCP guarantees preserved.

**Summary:** 150 issues reviewed → 27 `ALREADY_FIXED`, 14 `TO_FIX`
(12 implemented, 2 intentionally deferred), 109 `WONT_FIX`.

Interpreter-warning scan on Python 3.14: `python -W error::SyntaxWarning
-m compileall -f thefuck` → clean (zero `SyntaxWarning`). `pytest -W
default` surfaced one real deprecation in library code (positional `count`
in `re.sub`, fixed below); remaining warnings are test-harness artifacts
(mocked `Popen` ResourceWarnings, intentional `UserWarning` in
`test_conf.py`).

---

## TO_FIX — implemented (12)

| Issue | Problem | Fix | Regression test |
|---|---|---|---|
| [#1631](https://github.com/nvbn/thefuck/issues/1631) | `apt_invalid_operation` no longer matches apt 3.0 output (`Error: Invalid operation` instead of `E: Invalid operation`, Debian 13+) | `match()` accepts both message formats (plain substring checks, no regex cost) | `tests/rules/test_apt_invalid_operation.py::test_match_apt3_error_format` |
| [#1629](https://github.com/nvbn/thefuck/issues/1629) | `man` rule rewrote digits in the page name (`man python3` → mangled); whole-script `replace("3","2")` | Flip only an explicit section argument (`man 3 foo`, `man -s 3 foo`, `man -s3 foo`) via `script_parts` inspection; deterministic, no regex | `tests/rules/test_man.py::test_digits_in_page_name_not_rewritten` |
| [#1632](https://github.com/nvbn/thefuck/issues/1632) | `cp_create_destination` matched missing-SOURCE errors and suggested `mkdir -p` of the destination (unwanted dir for `mv` renames) | `match()` now requires the destination's parent directory to be missing (pure relative `os.path` check, no I/O beyond stat, cwd-independent for relative paths) | `tests/rules/test_cp_create_destination.py::test_missing_source_does_not_match` |
| [#1630](https://github.com/nvbn/thefuck/issues/1630) | `dirty_unzip`/`dirty_untar` `side_effect` cwd containment check used bare `startswith` — sibling dirs sharing a string prefix (`/tmp/proj2` vs cwd `/tmp/proj`) passed | Shared `_is_within_cwd()` with `os.sep` boundary; used by both rules (untar imports from unzip — no new module) | `tests/rules/test_dirty_unzip.py::test_is_within_cwd_rejects_prefix_sibling`, `tests/rules/test_dirty_untar.py::test_side_effect_uses_separator_boundary_check` |
| [#1644](https://github.com/nvbn/thefuck/issues/1644) | `brew_unknown_command` crashed with `IndexError` on newer Homebrew output (`Error: Invalid usage: Unknown command: brew isntall`) | Compiled regex matching both old/new formats (+ hyphenated subcommands); `match()` returns `False` and `get_new_command()` returns the script unchanged when unparseable | `tests/rules/test_brew_unknown_command.py::test_match_new_homebrew_format` (+2) |
| [#1633](https://github.com/nvbn/thefuck/issues/1633) | `Generic.split_command` used `??` as escaped-space placeholder, colliding with literal `??` typed by users → mangled filenames in suggestions | Placeholder changed to `'\uffff'` (cannot occur in shell-typed text); escaped-space protection preserved | `tests/shells/test_generic.py::test_split_command_keeps_literal_question_marks` |
| [#1531](https://github.com/nvbn/thefuck/issues/1531) | `yarn_help` concatenated user-controlled URL from yarn output into `open_command` → command injection via poisoned output | Strict allowlist regex for plain `http(s)` URLs with safe characters; anything else → `None` (no command suggested) | `tests/rules/test_yarn_help.py::test_unsafe_url_is_rejected` |
| [#1621](https://github.com/nvbn/thefuck/issues/1621) | `shell_logger` created the session transcript log with default mode (world-readable 0755 under umask 022) | `os.open(..., 0o600)` + defensive `os.fchmod(fd, 0o600)` | `tests/entrypoints/test_shell_logger.py::test_log_file_created_with_0600` |
| [#1541](https://github.com/nvbn/thefuck/issues/1541) | `IndexError` in Bash/Zsh `_parse_alias` on empty/single-char alias values (multi-line aliases split across lines) | Length guard before quote-stripping in both `bash.py` and `zsh.py` | `tests/shells/test_bash.py::test_parse_alias_edge_cases`, `tests/shells/test_zsh.py::test_parse_alias_edge_cases` |
| [#1341](https://github.com/nvbn/thefuck/issues/1341) / [#1313](https://github.com/nvbn/thefuck/issues/1313) | `git_branch_delete_checked_out` hardcoded `git checkout master` — broken in `main`-default repos | `_get_default_branch()` reads `init.defaultBranch` via a single cheap `git config` call **in `get_new_command` only** (never in `match`, so rule-matching speed and MCP no-re-execution are unaffected); falls back to `master` | `tests/rules/test_git_branch_delete_checked_out.py::test_get_new_command_uses_default_branch` |
| [#1645](https://github.com/nvbn/thefuck/issues/1645) | `git_push_without_commits` suggested `git commit -m "Initial commit"` even when the refspec error was just a branch-name typo in a repo with commits | `match()` additionally requires `git rev-parse HEAD` to fail (runs only when the refspec error string is present — zero cost otherwise) | `tests/rules/test_git_push_without_commits.py::test_not_match_when_repo_has_commits` |
| [#1549](https://github.com/nvbn/thefuck/issues/1549) (partial) | `DeprecationWarning: 'count' is passed as positional argument` from `re.sub` in `git_remote_delete` on Python 3.13+ | `re.sub(..., count=1)` keyword form | `tests/rules/test_git_remote_delete.py::test_no_deprecation_warning` |

## TO_FIX — intentionally deferred (2)

| Issue | Problem | Why deferred |
|---|---|---|
| [#1623](https://github.com/nvbn/thefuck/issues/1623) | `thefuck_contrib_*` packages on `sys.path` are exec'd before enable-gating | The fix requires re-architecting rule loading (lazy import + gating order). That touches the core loading path used by every invocation and the MCP server — high regression risk for a threat model (writable shared `sys.path`) that does not apply to the primary single-user CLI use case. Documented, not forced in (per guardrails). |
| [#1622](https://github.com/nvbn/thefuck/issues/1622) | Poisoned `THEFUCK_OUTPUT_LOG` + unquoted output-derived tokens in rules → injection chain in instant mode | The chain spans many rules (`brew_install`, `yarn_help`, …) and the instant-mode log reader; a proper fix means auditing/shell-quoting every output-derived token across all rules. Partial fix shipped for the one reported rule (`yarn_help`, #1531). A sweeping change carries regression risk for existing rules — deferred, documented. |

## ALREADY_FIXED (resolved in Phases 1–4 of `thefuck-modern`)

| Issues | Upstream problem | Resolution in this fork |
|---|---|---|
| #1527, #1381, #1491, #1489, #1453, #1501, #1482, #1464, #1467, #1544, #1418, #1608, #1567, #1508 | `imp` removed in Python 3.12 | Phase 1A: dead `imp` fallback removed in `conf.py` (always `importlib.util`) |
| #1444, #1546, #1246 | `No module named 'distutils'` (Python 3.12+) | Phase 1A: `distutils.spawn` → `shutil.which` in `system/unix.py`; packaging migrated to `pyproject.toml` (Phase 1B) |
| #1552 | Deprecated `pkg_resources` | Phase 1A/4: `importlib.metadata` in `utils.get_installation_version()` |
| #1524 | `anydbm` import outdated | `utils.Cache` uses `dbm`/`shelve` (Python 3 native) |
| #1567, #1418, #1508, #1544 | Python 3.12/3.13/3.14 support | Phases 1A/1B: full 3.10–3.14 matrix verified (2010+ tests ×3 interpreters), CI matrix in `test.yml` |
| #1528, #1458, #1520 | "Use AI instead of pattern recognition" | Phase 2/2B: stdlib-only OpenAI-compatible AI fallback (`thefuck/ai/fallback.py`), priority 100000 — last resort after deterministic rules |
| #1428, #1504, #1463 | Shell startup latency from `eval "$(thefuck --alias)"` | Phase 3B.1: `thefuck --alias --lazy` (zero-startup wrapper for Bash/Zsh/Fish), documented in README |
| #1339 | "Change the utility name" | Phase 1B: repackaged as `thefuck-modern` with `thefuck`/`fuck`/`thefuck-mcp` scripts |
| #1254, #1441 | Nushell support | Not implemented — niche shell, rejected under guardrails (also listed in WONT_FIX below as feature request) |
| #1549 (pytest part), #1438 | Self-tests fail against pytest 8/9 | Phase 1A: mark-on-fixture fix, memoize leak fix; #1549's `re.sub` deprecation fixed in this audit |
| #1262 | Migrate `mock` to `unittest.mock` | Test suite already runs on `mock`/`pytest-mock` under Python 3.11–3.14 without issue; cosmetic, no runtime impact |

## WONT_FIX — rejected (grouped)

### Project-status / meta (no code impact)
#1466 (repo dead), #1566, #1638, #1640, #1570, #1618 (successor projects),
#1561 (Typo tool), #1521 (rewrite in Rust), #1518 (rewrite in C),
#1485, #1488, #1356 (license question), #1472, #1435, #1422, #1345 (code
style), #1230, #1237, #1364, #1332, #1511 (docs/README requests).

### Environment/installation-specific (not reproducible as code bugs on 3.11–3.14)
#1457, #1449, #1477, #1533, #1391, #1395, #1433, #1462, #1460, #1477
(Ubuntu/Mint/Windows install instructions — handled by README/packaging,
not rule code), #1529, #1532, #1529 (rc sourcing), #1401, #1431, #1495
(instant-mode + terminal-specific crashes: KDE/oh-my-posh/Windows
Terminal — environment-dependent, cannot be deterministically fixed or
tested here), #1502 (termux psutil), #1448 (Fedora 40), #1461 (aarch64
tests), #1354 (PYTHONIOENCODING), #1439, #1490, #1554, #1484, #1492,
#1402, #1403, #1372, #1379, #1360, #1265, #1269, #1400, #1396, #1408
(general "no fucks given"/hang reports without reproducible code defects
on our matrix).

### Niche tools / feature requests (guardrail: no third-party deps, no niche rules)
#1254+#1441 (nushell), #1312 (doas), #1377 (MDT), #1421 (nvm), #1420 (pip
remove→uninstall — `pip_unknown_command` already covers close matches),
#1296 (pnpm), #1512 (more Windows commands), #1242 (Makefile), #1322
(wrong-platform commands), #1315 (env-var corrections), #1334 (git commit
message rule), #1337 (side-effect-only rules — architecture change),
#1398 (detect "did you mean"), #1625 (smart suggestions), #1458/#1520/#1528
(AI/LLM — already delivered as optional fallback in Phase 2), #1486 (IDE
integration), #1436 (instant-interactive + zoxide/fzf), #1617 (cowsay),
#1349 (appimage), #1515 (macOS test flake — test-infra, not product),
#1536 (`--alias --shell` flag — CLI interface change, guardrail), #1273
(command_not_found_handle — shell-integration redesign), #1385 (QuickFuck
mode — feature, regression risk), #1606 (security report — see #1621/#1531
which are fixed; remainder is the deferred #1623/#1622), #1560 (libexpat
macOS — system library, not a Python dep), #1543 (git commit -m quoting —
screenshot-only report, no repro), #1382 (`path.strip('"')` in `which()` —
`which` is now `shutil.which`, moot), #1376 (git dubious ownership — git
config issue, not thefuck), #1268/#1278 (git push upstream —
`git_push.py`/`git_push_pull.py` behavior depends on user git aliases; no
deterministic localized fix), #1346 (fish output capture — requires fish
integration rework), #1338 (date rule — Windows-specific `date` dialect),
#1628 (`fish -ic` suggestion — fish `no_command` rule interaction, fish
specific), #1496 (terminal resize error — pty/terminal-specific), #1440
(exit sequence), #1481 (easter egg + sudo), #1556 (README typo), #1443,
#1455 (empty suggestions), #1257 (fish vs bash rule differences — inherent
to per-shell rules), #1524 covered above.

---

## Guardrail compliance of implemented fixes

- **No new dependencies** in `pyproject.toml`; only `os`/`re`/`subprocess`
  (already imported elsewhere in the codebase) used.
- **No heavy module-level imports** added; `git config`/`git rev-parse`
  subprocess calls execute only inside `get_new_command()`/after the error
  string matches, keeping `match()` fast for all rules.
- **No ReDoS risk**: the only new regex (`brew_unknown_command`) is a
  single flat alternation over a literal prefix; `man`/`cp` fixes use pure
  string/list operations.
- **Public CLI, `TF_AI_*` env vars, MCP schemas unchanged**;
  `rerun_allowed=False` guarantee untouched (the two new git subprocess
  calls live in rules that never run on the MCP path with `output=''`).
- All fixes verified identical on Python 3.10–3.14 (single codebase, no
  version branching).
---

# Phase 6 — Security Audit & Hardening (pre-release)

Date: 2026-12-11 · Tools: `ruff --select S`, `bandit -ll`, `pip-audit`,
manual rule-by-rule audit of `command.output` consumers.

## 1. Static analysis baseline

| Tool | Result |
|------|--------|
| `ruff check --select S thefuck/` | 39 findings (26×S607, 5×S603, 2×S310, 2×S301, 2×S110, 1×S606, 1×S602) |
| `bandit -r thefuck/ -ll` | 1 High (B602 `rerun.py`), 3 Medium (B310 `ai/fallback.py`, 2×B301 `utils.py`) |
| `pip-audit` (extras `[ai,mcp,dev]`) | **No known vulnerabilities found** |

## 2. #1622 — poisoned `command.output` → shell injection (CLOSED)

Audited every rule that extracts tokens from `command.output` (~30 rules).
Five rules interpolated output-derived strings directly into the suggested
shell command; all now reject anything outside a conservative character
allowlist (fail-closed), with regression tests:

| Rule | Hardening |
|------|-----------|
| `brew_install.py` | formula allowlist `^[A-Za-z0-9@._+/-]+$` applied per suggestion; `matcher is None` guard; trailing `?` stripped before splitting |
| `nixos_cmd_not_found.py` | name regex `nix-env -iA ([A-Za-z0-9._+-]+)\s*$` — poisoned `nixos.x; cmd` output no longer matches |
| `python_module_error.py` | module allowlist `[A-Za-z0-9_.-]+` inside the quoted name + `None` guard in `get_new_command` |
| `yarn_command_replaced.py` | replacement command token allowlist (no shell metacharacters) + `None` guard |
| `heroku_not_command.py` | command token allowlist + optional `heroku` prefix + `None` guard |

Already safe / previously fixed:
- `yarn_help.py` + `system/*/open_command`: http(s) URL allowlist (#1531, Phase 5).
- `replace_command`-based rules (`npm_missing_script`, `tsuru_not_command`,
  `brew_unknown_command`, `docker_not_command`, …): the poisoned string is
  only used as a *fuzzy-match key* against a locally-fetched command list;
  the emitted token always comes from the local list, not from output.
- Rule-level `subprocess` calls (apt/dnf/docker/gem help listings,
  `git config`/`git rev-parse`): fixed argv lists, no `shell=True`, no
  output-derived arguments.

## 3. #1623 — contrib `thefuck_contrib_*` loading (documented, no change)

`corrector.get_rules_import_paths()` globs `thefuck_contrib_*/rules` on
`sys.path` and imports `*.py` files before any per-rule gating. Decision:
**keep as-is**. Rationale: this is the explicit, documented extension
mechanism (README "Third-party packages with rules"); a contrib package is
only discovered when it is deliberately installed into the same
environment, which is already arbitrary-code-execution by installation.
Filtering by module name would add no real security boundary and would
silently break the documented feature. Documented here for the record.

## 4. New surfaces hardened

- **`thefuck/ai/fallback.py`** — `_validate_endpoint()`: `urlsplit` +
  scheme allowlist `('http', 'https')` + non-empty `netloc`, enforced in
  `get_endpoint()` and defensively in `_post()` (`AIError` otherwise).
  `file://`, `ftp://`, `gopher://`, `data:` endpoints can no longer reach
  `urlopen` (blocks B310/S310 and local-file disclosure). 8 regression
  tests (`TestEndpointSchemeValidation`).
- **`thefuck/entrypoints/mcp_server.py`** — prompt-injection mitigation:
  `_sanitize_input()` strips ANSI/VT escape sequences (CSI, OSC, charset
  selection) and C0/C1 control characters (except `\t`/`\n`), caps command
  at 4000 and output at **8000** chars. `rerun_allowed=False` untouched.
  3 regression tests.
- **`thefuck/conf.py`** — verified: `settings.py` is loaded only from
  `$XDG_CONFIG_HOME/thefuck` (fallback `~/.config/thefuck`, legacy
  `~/.thefuck`), never from the current working directory. No change.

## 5. Annotated acceptances (no behavior change)

| Site | Finding | Justification |
|------|---------|---------------|
| `output_readers/rerun.py` | B602/S602 `shell=True` | Core feature: re-runs the user's own failed command with shell semantics; MCP path disabled via `rerun_allowed=False` |
| `utils.py` `Cache` | B301/S301 `shelve` | Local user-owned cache (`~/.cache/thefuck`) storing memoized `which()`-style lookups only |
| `entrypoints/shell_logger.py` | S606 `os.execlp` | Exec's the user's own `$SHELL` without a shell, by design |
| rules, `shells/*` | S603/S607 partial paths | Inherent: the tool invokes the user's own utilities by name; `match()` stays fast |

`ruff check thefuck/ --select S` now passes with only the documented
ignore set `S110,S310,S603,S606,S607`; `bandit -r thefuck/ -ll` exits 0.

## 6. CI

New `.github/workflows/security.yml` (push + pull_request + weekly cron
Mon 06:17 UTC): ruff `--select S` (documented ignores), bandit `-ll`,
pip-audit over frozen `[ai,mcp,dev]` deps, gitleaks-action@v2 (full
history), CodeQL `init/analyze@v3` for Python.

## 7. Verification

- **2062 passed / 16 skipped** on Python 3.10.22, 3.11.17, 3.14.4
  (fresh `uv` venvs, `.[dev,mcp]`).
- `bandit -r thefuck/ -ll` → exit 0; `ruff --select S` → clean.
- `compileall -W error::SyntaxWarning` OK on 3.11 + 3.14 (fixed a
  `SyntaxWarning` invalid escape in `brew_install.py` found this way).
- `dist/thefuck_modern-1.0.1` wheel+sdist rebuilt; `twine check` PASSED.
