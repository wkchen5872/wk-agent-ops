## RENAMED Requirements

- FROM: `### Requirement: test.sh — hook 行為測試腳本`
- TO: `### Requirement: notify 測試套件`

## MODIFIED Requirements

### Requirement: notify 測試套件
notify 的自動化測試 SHALL 是 `scripts/notify/tests/` 下的 Python `unittest` 套件，以 `python3 -I -B -m unittest discover -s scripts/notify/tests` 執行，利用 `TELEGRAM_DRY_RUN=true`、假 curl 與暫存 HOME 驗證部署的通知 hook 與安裝流程，無需真實 Telegram 連線。全部通過時 exit 0，有任何失敗時 exit 非 0。`scripts/notify/telegram/test.sh` 只保留不屬於本 spec 情境的案例。`tests/run_all.sh` SHALL 經由 `tests/test_notify.sh` 依序執行這個套件與 `test.sh`，任一失敗即失敗。

#### Scenario: 執行所有測試並顯示結果
- **WHEN** 執行 `python3 -I -B -m unittest discover -s scripts/notify/tests -v`
- **THEN** 每個測試案例顯示名稱與結果，失敗時顯示期望與實際內容，最後顯示總數

#### Scenario: 全部通過時 exit 0
- **WHEN** 所有測試案例通過
- **THEN** 指令 exit 0

#### Scenario: 有失敗時 exit 1
- **WHEN** 至少一個測試案例失敗
- **THEN** 指令 exit 非 0，`tests/run_all.sh` 將 notify 列為失敗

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
