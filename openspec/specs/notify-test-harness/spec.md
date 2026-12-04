# Spec: notify-test-harness

## Purpose

提供自動化測試框架，驗證部署的通知 hook 在各種情境下的行為正確性，無需真實 Telegram 連線。利用 dry-run 模式捕捉輸出並與期望值比對。

## Requirements

### Requirement: 通知 hook dry-run 模式
The hook SHALL support `TELEGRAM_DRY_RUN=true`, skipping Telegram HTTP delivery
while exposing the rendered message for assertions. Dry-run SHALL preserve
semantic event classification, canonical and legacy notification-level
behavior, provider control responses, privacy filtering, and Antigravity state
transitions.

#### Scenario: Dry-run outputs a rendered notification
- **WHEN** dry-run receives an event allowed by the active notification level
- **THEN** the complete rendered message is written without an HTTP request

#### Scenario: Dry-run suppresses completion under attention_required
- **WHEN** dry-run receives a successful completion with `NOTIFY_LEVEL=attention_required`
- **THEN** no Telegram message is rendered

#### Scenario: Dry-run keeps attention events
- **WHEN** dry-run receives an action-required or failure event with `NOTIFY_LEVEL=attention_required`
- **THEN** the corresponding Action Required or Task Stopped message is rendered

---

### Requirement: notify 測試套件
notify 的自動化測試 SHALL 是 `tests/notify/` 下的 Python `unittest` 套件，以 `python3 -I -B tests/notify/test_all.py` 執行全部測試（也可用 `python3 -I -B -m unittest discover -s tests/notify` 執行），利用 `TELEGRAM_DRY_RUN=true`、假 curl 與暫存 HOME 驗證部署的通知 hook、安裝流程與 Pi extension（Node 無法執行 TypeScript 時標為 skip），無需真實 Telegram 連線。全部通過時 exit 0，有任何失敗時 exit 非 0。`tests/run_all.sh` SHALL 直接執行 `tests/notify/test_all.py`；`scripts/notify/` 下 SHALL NOT 再有測試套件。

#### Scenario: 執行所有測試並顯示結果
- **WHEN** 執行 `python3 -I -B tests/notify/test_all.py`
- **THEN** 每個測試單元顯示名稱、耗時與結果（ok、skip 或 FAIL），失敗時顯示該單元的完整輸出，最後顯示總數

#### Scenario: unittest discover 仍可執行
- **WHEN** 執行 `python3 -I -B -m unittest discover -s tests/notify -v`
- **THEN** 跑出與 `test_all.py` 相同的測試案例，且載入 `test_all.py` 不會啟動第二次執行

#### Scenario: 全部通過時 exit 0
- **WHEN** 所有測試案例通過
- **THEN** 指令 exit 0

#### Scenario: 有失敗時 exit 1
- **WHEN** 至少一個測試案例失敗
- **THEN** 指令 exit 非 0，`tests/run_all.sh` 將 `notify/test_all.py` 列為失敗

#### Scenario: setup 選單執行同一套件
- **WHEN** 在 `setup.py update` 選單選擇第 7 項
- **THEN** 執行的是 `tests/notify/` 的測試套件

### Requirement: 測試覆蓋已知問題情境
The notify test suite SHALL cover the supported host mappings, semantic notification policy,
legacy level compatibility, session formatting, and previously reported
provider regressions. It SHALL NOT retain active Gemini CLI behavior tests.

#### Scenario: [BUG-01] Copilot sessionEnd is completion
- **WHEN** the harness replays `sessionEnd`
- **THEN** the output contains Task Complete and not a generic AI CLI event

#### Scenario: [BUG-02] Explicit tool name wins
- **WHEN** a hook command supplies Copilot CLI while another provider environment variable is present
- **THEN** the output identifies Copilot CLI only

#### Scenario: [BUG-04] Claude Stop is completion
- **WHEN** the harness replays Claude Stop under `all`
- **THEN** the output contains Task Complete and Claude Code

#### Scenario: [BUG-05] Claude Notification is action required
- **WHEN** the harness replays a Claude Notification
- **THEN** the output contains Action Required and the sanitized message

#### Scenario: [SESSION-01] UUID session is shortened
- **WHEN** a payload contains a UUID session identifier
- **THEN** the title contains a `#` followed by its first eight characters

#### Scenario: [SESSION-02] Missing session has no suffix
- **WHEN** no session information is available
- **THEN** the notification title has no empty session brackets

#### Scenario: [LEVEL-01] attention_required suppresses completion
- **WHEN** each supported completion fixture runs with `NOTIFY_LEVEL=attention_required`
- **THEN** every completion message is suppressed

#### Scenario: [LEVEL-02] attention_required allows action required
- **WHEN** each supported permission or confirmation fixture runs with `NOTIFY_LEVEL=attention_required`
- **THEN** each produces an Action Required message

#### Scenario: [LEVEL-03] attention_required allows failure
- **WHEN** Antigravity error and max-step fixtures run with `NOTIFY_LEVEL=attention_required`
- **THEN** each produces Task Stopped and never Task Complete

#### Scenario: [LEVEL-04] legacy value matches canonical behavior
- **WHEN** the same fixtures run with `notify_only` and `attention_required`
- **THEN** their delivery decisions are identical

### Requirement: Codex notification contract tests
The dry-run harness SHALL verify Codex completion and approval messages as well
as native control responses without contacting Telegram.

#### Scenario: Codex Stop dry-run
- **WHEN** the harness replays a Codex `Stop` payload
- **THEN** it verifies the task-complete message, Codex identity, session label, and absence of control-changing output

#### Scenario: Codex PermissionRequest dry-run
- **WHEN** the harness replays a permission payload containing a tool name and raw command
- **THEN** it verifies an action-required message containing the tool name but not the raw command

#### Scenario: Codex native response
- **WHEN** the hook runs outside dry-run with notifications disabled
- **THEN** it returns valid neutral JSON and exits zero for both Codex events

### Requirement: Antigravity notification contract tests
The harness SHALL verify Antigravity completion, failure, native stop output,
automatic approval registration, status-line conflict preservation, approval
transition deduplication, level filtering, and compact status output without a
live Antigravity session.

#### Scenario: Idle and abnormal Stop fixtures
- **WHEN** model-stop, not-idle, error, and max-step payloads are replayed under both levels
- **THEN** successful completion follows the level while abnormal terminal events remain visible

#### Scenario: Native Stop response
- **WHEN** Telegram delivery is disabled
- **THEN** the Stop hook returns a non-continue decision accepted by Antigravity

#### Scenario: Approval transition under both levels
- **WHEN** true, repeated true, false, and true states are replayed under `all` and `attention_required`
- **THEN** each level produces exactly two Action Required messages and every invocation returns a compact status value

#### Scenario: Approval registration conflict
- **WHEN** fixture settings contain a different status-line command
- **THEN** registration leaves that command unchanged and reports approval observation unavailable

### Requirement: Isolated registry lifecycle tests
Registry tests SHALL use an isolated home and repository and SHALL verify
idempotent supported-host registration, automatic Antigravity approval
observation, legacy Gemini cleanup, status coverage, conflict handling, and
ownership-scoped uninstall without changing developer settings.

#### Scenario: Supported hosts register twice
- **WHEN** global registration runs twice against isolated Claude, Codex, and Antigravity fixtures
- **THEN** owned entries are present once and unrelated JSON remains unchanged

#### Scenario: Gemini is cleanup-only
- **WHEN** isolated legacy Gemini settings contain owned and unrelated commands
- **THEN** registration removes owned commands, adds no Gemini commands, and preserves unrelated content

#### Scenario: Status excludes Gemini support
- **WHEN** status runs against registered supported-host fixtures
- **THEN** it reports supported coverage without credentials or a Gemini support row

#### Scenario: Copilot regression
- **WHEN** Copilot registration runs in an isolated repository
- **THEN** completion and action-required entries exist once and uninstall removes both

### Requirement: Notification level migration tests
The harness SHALL verify that setup and update accept only canonical level names
for new input while preserving safe behavior for legacy config.

#### Scenario: New setup writes attention_required
- **WHEN** setup selects the reduced-notification mode
- **THEN** the config contains `NOTIFY_LEVEL=attention_required`

#### Scenario: Legacy default is normalized
- **WHEN** setup or level update loads `NOTIFY_LEVEL=notify_only`
- **THEN** the presented and persisted canonical value is `attention_required`

#### Scenario: Invalid level is rejected
- **WHEN** setup or update receives any value other than `all` or `attention_required`
- **THEN** it requests a valid canonical value without changing the config

### Requirement: Category and on-demand checker regression tests
The harness SHALL verify five category switches, grouped editing, cancellation, legacy migration, independent hook branches and checker lifecycle against isolated HOME directories and fake daemon metadata without sending real notifications.

#### Scenario: Isolated category matrix
- **WHEN** every old and new event runs with its switch enabled and disabled
- **THEN** its own switch determines delivery and legacy fixtures retain behavior

#### Scenario: Checker lifecycle fixtures
- **WHEN** fixtures cover delayed flags, repeated hooks, wait resets, multiple sessions, turn completion and connection failure
- **THEN** tests verify non-blocking startup, deduplication, bounded failure and cleanup

### Requirement: Template and category regression tests
The harness SHALL verify, against isolated HOME directories and without real Telegram delivery: built-in template output for every notification kind; user template override, fallback, escaping, and removal of empty optional lines; the four category switches with legacy-key fallback and environment override; and the level change that keeps other switches.

#### Scenario: Built-in output is unchanged
- **WHEN** the harness renders completion, waiting-for-response, and stopped messages with no user template
- **THEN** each equals the recorded current message

#### Scenario: Legacy config fixtures
- **WHEN** the harness runs the hook with configs that hold only legacy category keys
- **THEN** the observed categories match the documented fallback

### Requirement: Delayed-authorization and provider regression tests
The harness SHALL verify delayed authorization for Claude Code, Codex, and Antigravity with a shortened delay, the classification of Claude Code notification types, the Antigravity termination reasons, and the pruning of stale Codex state, using fake session records and fake daemon metadata.

#### Scenario: Delay is shortened for tests
- **WHEN** the harness sets the authorization delay to one second and leaves a request unresolved
- **THEN** it observes exactly one authorization message after the delay and none before it

#### Scenario: Resolved request stays silent
- **WHEN** the harness resolves the request before the shortened delay ends
- **THEN** it observes no authorization message

#### Scenario: Overlapping waits
- **WHEN** the harness resolves a first wait and starts a second one before the first delay ends
- **THEN** it observes no message from the first check and one message for the second wait after the second wait's own delay

#### Scenario: Signals without an identifier
- **WHEN** the harness sends repeated start signals without an identifier, with and without resolution evidence between them
- **THEN** the delay is never restarted by a repeat, a merged wait produces one message, and a wait after the re-arm interval or after resolution evidence produces its own message

#### Scenario: Re-arm interval at or below the delay
- **WHEN** the harness sets the re-arm interval shorter than, and then equal to, the delay and keeps sending start signals without resolution
- **THEN** in both runs the first message arrives at the delay

#### Scenario: Codex runtime unavailable
- **WHEN** the harness makes the fake runtime unavailable for a real wait, an approved command that is still running, and an unreadable record
- **THEN** each case produces one message with the unconfirmed wording and none with the confirmed wording

#### Scenario: Stale state fixtures
- **WHEN** the harness starts an inspection with old, recent, locked, and unrelated files in the state directory
- **THEN** only the old unlocked notification-owned files are removed
