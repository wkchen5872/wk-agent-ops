# notify-test-harness coverage

Each of the 41 scenarios in `notify-test-harness` (after this change's delta) maps to the Python tests under
`scripts/notify/tests/`. File names drop the `test_` prefix and `.py`; `harness_cases` is the file this change adds,
with the same fixtures and assertions as the `test.sh` cases it replaces. A bracketed ID names the case row inside a
data-driven test.

Check: for every test name in the table, `python3 -I -B -m unittest discover -s scripts/notify/tests -v -k <name>`
prints that name and reports `Ran` of at least 1. The three "notify 測試套件" scenarios describe the runner itself;
they are checked by running it (task 3.1), not by a test name.

## Mapping

| # | Requirement / scenario | Python test |
|---|---|---|
| 1 | dry-run: Dry-run outputs a rendered notification | `harness_cases.test_hook_cases` [BUG-04, CODEX-01]; `harness_cases.test_golden_messages` |
| 2 | dry-run: Dry-run suppresses completion under attention_required | `harness_cases.test_hook_cases` [LEVEL-03] |
| 3 | dry-run: Dry-run keeps attention events | `harness_cases.test_hook_cases` [LEVEL-04, LEVEL-05] |
| 4 | notify 測試套件: 執行所有測試並顯示結果 | runner: `bash tests/test_notify.sh` prints each case with its result and the total (task 3.1) |
| 5 | notify 測試套件: 全部通過時 exit 0 | runner: `bash tests/run_all.sh` lists `test_notify.sh` as ok (task 3.1) |
| 6 | notify 測試套件: 有失敗時 exit 1 | runner: a temporary failing test made the wrapper exit 1 and `run_all.sh` list notify as FAIL (task 3.1); `setup_entry.test_menu_item_7_runs_the_python_suite_and_test_sh` |
| 7 | [BUG-01] Copilot sessionEnd is completion | `harness_cases.test_hook_cases` [BUG-01] |
| 8 | [BUG-02] Explicit tool name wins | `harness_cases.test_hook_cases` [BUG-02] |
| 9 | [BUG-04] Claude Stop is completion | `harness_cases.test_hook_cases` [BUG-04] |
| 10 | [BUG-05] Claude Notification is action required | `harness_cases.test_hook_cases` [BUG-05] |
| 11 | [SESSION-01] UUID session is shortened | `harness_cases.test_hook_cases` [SESSION-01] |
| 12 | [SESSION-02] Missing session has no suffix | `harness_cases.test_hook_cases` [SESSION-02] |
| 13 | [LEVEL-01] attention_required suppresses completion | `harness_cases.test_hook_cases` [LEVEL-03] |
| 14 | [LEVEL-02] attention_required allows action required | `harness_cases.test_hook_cases` [LEVEL-04] |
| 15 | [LEVEL-03] attention_required allows failure | `harness_cases.test_hook_cases` [LEVEL-05] |
| 16 | [LEVEL-04] legacy value matches canonical behavior | `harness_cases.test_hook_cases` [LEVEL-01, LEVEL-02, LEVEL-06] |
| 17 | Codex: Codex Stop dry-run | `harness_cases.test_hook_cases` [CODEX-01] |
| 18 | Codex: Codex PermissionRequest dry-run | `harness_cases.test_hook_cases` [CODEX-02]; `codex_wait.test_permission_hook_and_authorization_category` |
| 19 | Codex: Codex native response | `harness_cases.test_hook_cases` [CODEX-03] (neutral JSON and exit 0) |
| 20 | Antigravity: Idle and abnormal Stop fixtures | `harness_cases.test_hook_cases` [AGY-STOP-01..03, LEVEL-03, LEVEL-05] |
| 21 | Antigravity: Native Stop response | `harness_cases.test_hook_cases` [AGY-STOP-04] |
| 22 | Antigravity: Approval transition under both levels | `harness_cases.test_transitions_under_both_levels` |
| 23 | Antigravity: Approval registration conflict | `harness_cases.test_existing_status_line_is_kept_and_reported`; `hosts.test_antigravity_results_cover_completion_and_approval_separately` |
| 24 | Registry: Supported hosts register twice | `harness_cases.test_supported_hosts_register_twice_and_gemini_is_cleanup_only`; `hosts.test_repeated_registration_is_completed_without_backup` |
| 25 | Registry: Gemini is cleanup-only | `harness_cases.test_supported_hosts_register_twice_and_gemini_is_cleanup_only`; `hosts.test_legacy_gemini_cleanup_is_completed_and_backed_up` |
| 26 | Registry: Status excludes Gemini support | `harness_cases.test_supported_hosts_register_twice_and_gemini_is_cleanup_only` |
| 27 | Registry: Copilot regression | `harness_cases.test_copilot_registers_both_events_once_and_unregisters_them` |
| 28 | Level migration: New setup writes attention_required | `harness_cases.test_fresh_install_persists_attention_required` |
| 29 | Level migration: Legacy default is normalized | `harness_cases.test_legacy_level_update_persists_the_canonical_value` |
| 30 | Level migration: Invalid level is rejected | `harness_cases.test_invalid_level_is_rejected_without_a_change` |
| 31 | Category: Isolated category matrix | `settings.test_shared_switches_control_their_categories`; `settings.test_codex_waits_follow_the_shared_categories`; `settings.test_first_save_migrates_legacy_keys` |
| 32 | Category: Checker lifecycle fixtures | `codex_wait.test_delayed_question_wait_reset_and_privacy`; `codex_wait.test_repeated_hooks_share_one_worker`; `codex_wait.test_sessions_are_independent`; `codex_wait.test_new_turn_hook_hands_off_an_existing_checker`; `codex_wait.test_transport_failure_is_bounded_and_sanitized` |
| 33 | Template: Built-in output is unchanged | `harness_cases.test_golden_messages` |
| 34 | Template: Legacy config fixtures | `harness_cases.test_legacy_config_fixtures` |
| 35 | Delayed authorization: Delay is shortened for tests | `authorization_wait.test_waiting_request_notifies_once_after_the_delay` |
| 36 | Delayed authorization: Resolved request stays silent | `authorization_wait.test_request_answered_within_the_delay_is_silent` |
| 37 | Delayed authorization: Overlapping waits | `authorization_wait.test_second_wait_before_the_first_timer_ends` |
| 38 | Delayed authorization: Signals without an identifier | `authorization_wait.test_repeating_signals_send_exactly_one_notice`; `authorization_wait.test_rearm_counts_from_the_notice`; `authorization_wait.test_resolution_evidence_rearms_at_once` |
| 39 | Delayed authorization: Re-arm interval at or below the delay | `authorization_wait.test_first_notice_arrives_at_the_delay_whatever_the_rearm_interval` |
| 40 | Delayed authorization: Codex runtime unavailable | `codex_wait.test_offline_real_wait_is_unconfirmed`; `codex_wait.test_offline_approved_command_still_running_is_unconfirmed`; `codex_wait.test_offline_unreadable_record_is_unconfirmed` |
| 41 | Delayed authorization: Stale state fixtures | `codex_wait.test_starting_an_inspection_prunes_only_stale_unlocked_owned_state` |

No gaps remain.

## Moved out of test.sh

The cases now in `harness_cases`, removed from `test.sh` in task 3.4: BUG-01, BUG-02, BUG-04, BUG-05, SESSION-01/02,
LEVEL-01..07, CODEX-01..03, AGY-STOP-01..04, AGY-STATUS-01..04, GOLDEN-01..11, CAT-01..11, REG-GLOBAL-01/02,
REG-COPILOT-01, LIFE-CONFIG-01, and the conflict report of REG-AGY-02.

## Kept in test.sh

Not scenarios of this spec and without a Python equivalent; kept by the user's decision during implementation:

- BUG-03 (legacy Gemini environment ignored), TPL, TABLE, CLAUDE-TYPE, AGY-REASON, REARM;
- REG-CODEX-01, REG-CODEX-NAME, REG-AGY-01, the rest of REG-AGY-02;
- LIFE-STATUS-01/02, LIFE-UNINSTALL-01, LIFE-UPDATE-02/03, LIFE-TPL-01..04, LIFE-DETECT-01;
- HO-TPL, HO-SW, HO-FB (handoff notices);
- PI-EVT, PI-SW, PI-REG, PI-STATUS, PI-EXT (Pi);
- MODEL, MODEL-TPL (model labels);
- SEC-ARGV, DELIVERY-LOG (delivery).

## Reference check (task 4.1)

`rg -n 'telegram-notify\.sh|telegram/test\.sh|ai-notify-capability|forwarder' docs scripts tests AGENTS.md README.md`,
excluding `test.sh` itself. Nothing deploys, runs, or tells anyone to run the shell hook or the forwarder. Each
remaining reference and why it stays:

| Where | Reason |
|---|---|
| `docs/notify/telegram.md` 169, 176, 178 | Upgrade from the Bash hook: recognizing and rewriting the old form, removing the transition files, and the Copilot migration in other repositories |
| `docs/architecture.md` 144 | States the transition files are no longer deployed and when setup removes them |
| `docs/notify/architecture.md` 122 | States that handoff never runs a leftover shell hook |
| `docs/conventions.md` 195, `tests/test_notify.sh` 2, 8, `scripts/notify/notify_runtime/cli.py` 18 | Running the remaining `test.sh` groups |
| `scripts/notify/notify_runtime/hosts.py` 106, 530, 550, 553, 554; `cli.py` 48, 216 | Recognizing and rewriting old-form commands; finding settings that still use them |
| `scripts/notify/notify_runtime/deploy.py` 24, 71, 99, 107, 116 | Removing the transition files, uninstall list, and the Copilot reminder |
| `tests/handoff/mixed.sh` 14–21, 65; `tests/handoff/doctor.sh` 26, 30; `tests/handoff/unit/test_notify.py` 1, 24, 74–88 | Negative tests: a leftover shell hook is never run |
| `scripts/notify/tests/test_deploy.py`, `test_uninstall.py` 84, `test_settings.py` 213, 276 | Fixtures for a previous Bash deployment: removal, keep, uninstall and upgrade |
| `scripts/notify/tests/test_hosts.py` 23, 168; `test_no_jq.py` 68; `test_settings.py` 234; `test_harness_cases.py` 1, 288 | Registry fixtures: old-form commands to recognize, rewrite, or clean up; the module docstring names where the cases came from |

`docs/notify/diagrams/notify-architecture.svg` has no forwarder, shell hook, or `lib/` label; it already shows
`telegram-notify.py` as the entry, so it is unchanged.

## Manual acceptance (task 4.3)

Replayed in a temporary HOME with a fake `curl` and a `python3` whose `-m venv` fails (no network):

1. From a `main` checkout (port-notify-hook-to-python deployment), `setup.py install`; then copy the Bash-era `lib/`
   into `~/.config/ai-notify/lib/`. Result: `telegram-notify.sh` and `lib/` present.
2. With `TELEGRAM_DRY_RUN=true`, run the deployed `telegram-notify.py` for Claude Code `stop`, Codex `codex-stop`, and a
   `handoff` attention event (the event handoff-route sends); save the output with the clock line normalized.
3. From this branch, `setup.py install` (Copilot declined). Result: both transition files removed; the output has
   "Removed the transition files" and the reminder about Copilot hooks in other repositories.
4. Repeat step 2. Result: the three outputs are identical to step 2 (Task Complete for Claude Code and Codex;
   需要你處理 with `handoff-finish add-export` for handoff).

### `/notify-setup test` (review r03/F-01)

The 4.1 search did not cover `template/` or `.claude/`; there, `/notify-setup test` still ran
`telegram-notify.sh`. It now runs `python3 ~/.config/ai-notify/hooks/telegram-notify.py stop "Claude Code"`,
changed in `template/common/.claude/commands/notify-setup.md` and synced by `scripts/skills/install.sh`. A repo-wide
search for invocations of the shell hook finds no other caller. Replay: a clean install from this branch in a temporary
HOME (fake `curl`, offline venv), then the command block from the installed `.claude/commands/notify-setup.md` run
as written with `TELEGRAM_DRY_RUN=true`. Before the fix: exit 127, `telegram-notify.sh` not found. After: exit 0,
Task Complete for Claude Code.
