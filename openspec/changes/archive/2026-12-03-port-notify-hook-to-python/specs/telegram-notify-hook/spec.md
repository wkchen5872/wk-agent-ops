# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: hook.sh — 通知腳本`
- TO: `### Requirement: 通知 hook 的事件分類與類別開關`

- FROM: `### Requirement: hook.sh 通知標題帶入 session 識別`
- TO: `### Requirement: 通知標題帶入 session 識別`

## MODIFIED Requirements

### Requirement: Idempotent hook 註冊
Setup SHALL register hooks idempotently for Claude Code and detected Codex
and Antigravity, and install the owned Pi extension when detected. Install,
repair, and uninstall SHALL remove only owned legacy Gemini entries and
SHALL NOT register new ones. Copilot registration SHALL remain repository-local
and opt-in. Repair SHALL rebuild existing owned Copilot hooks and preserve
files that contain only third-party hooks.

#### Scenario: 首次註冊 Claude Code hook
- **WHEN** registration runs and the owned Claude hooks are absent
- **THEN** one `Stop` and one `Notification` command are added without changing unrelated settings

#### Scenario: 重複註冊 Claude Code hook
- **WHEN** registration runs twice for the same deployed hook
- **THEN** the owned Claude entries are not duplicated

#### Scenario: Gemini CLI 不再註冊
- **WHEN** setup runs on a machine containing the Gemini CLI binary or legacy settings file
- **THEN** no Gemini `AfterAgent` or `Notification` hook is added

#### Scenario: 清除舊 Gemini hook
- **WHEN** setup, repair, or uninstall finds notification-owned commands in legacy `~/.gemini/settings.json`
- **THEN** those owned commands are removed while unrelated Gemini settings and hooks remain unchanged

#### Scenario: unregister_hook 清除全域 hooks
- **WHEN** global notification hooks are unregistered
- **THEN** owned Claude, Codex, Antigravity, and legacy Gemini entries are removed from every settings file not reported as skipped, and the owned Pi extension file is removed, without changing unrelated entries

#### Scenario: 首次註冊 Copilot CLI hook
- **WHEN** Copilot registration runs and `.github/hooks/hooks.json` does not exist
- **THEN** a version 1 file is created with one `sessionEnd` and one `userPromptSubmitted` command

#### Scenario: 重複註冊 Copilot CLI hook
- **WHEN** Copilot registration runs twice
- **THEN** neither owned command is duplicated

#### Scenario: unregister_hook_copilot 清除
- **WHEN** Copilot hooks are unregistered
- **THEN** owned commands are removed while unrelated repository hooks remain unchanged

#### Scenario: 偵測到 Pi 時安裝 extension
- **WHEN** registration runs on a machine where the `pi` command or Pi agent directory exists
- **THEN** the notification-owned Pi extension is installed once in Pi's global extension directory

#### Scenario: Registered commands keep their form
- **WHEN** registration writes a hook command for any host, now or on a later run
- **THEN** the command is `python3 "<deployed telegram-notify.py>" <event> "<host name>"`

### Requirement: 通知標題帶入 session 識別
The notification hook SHALL 在 Task Complete 與 Action Required 的標題行帶入 session 識別。Session 識別來源依序為：stdin JSON `.session_id`、stdin JSON `.sessionId`、env var `GITHUB_COPILOT_SESSION_ID` 前 8 字元。若為 UUID 格式（含 `-`），顯示前 8 字元加 `#` 前綴；否則直接顯示。無 session 資訊時標題不附加括號。

#### Scenario: Claude session_id 顯示
- **WHEN** stdin JSON 包含 `"session_id": "abc123def456"`, TOOL_NAME=Claude Code, EVENT_TYPE=stop
- **THEN** 標題行為 `🟢 **Task Complete** (#abc123de)`

#### Scenario: Copilot sessionId 顯示
- **WHEN** stdin JSON 包含 `"sessionId": "copilot-xyz"`, TOOL_NAME=Copilot CLI
- **THEN** 標題行為 `🟢 **Task Complete** (copilot-xyz)`（非 UUID 格式，直接顯示）

#### Scenario: 無 session 資訊
- **WHEN** stdin JSON 無 session 欄位，env var 亦無
- **THEN** 標題行為 `🟢 **Task Complete**`（無括號）

#### Scenario: GITHUB_COPILOT_SESSION_ID fallback
- **WHEN** stdin JSON 無 session 欄位，`GITHUB_COPILOT_SESSION_ID=abc12345xyz` 存在
- **THEN** 標題行包含 `(#abc12345)`（取前 8 字元）

## ADDED Requirements

### Requirement: The hook does not require jq
The notification hook SHALL classify events, read the Claude Code session record, take the model name, and start the Codex wait checker without the `jq` command, with the same results as when `jq` is installed.

#### Scenario: AskUserQuestion without jq
- **WHEN** a Claude Code `permission_prompt` Notification arrives with no `jq` on `PATH` and the pending tool call in the session record is `AskUserQuestion`
- **THEN** the waiting-for-response question message is sent

#### Scenario: Model from the session record without jq
- **WHEN** a Claude Code Stop arrives with no `jq` on `PATH` and no model in the payload
- **THEN** the message shows the model of the most recent assistant entry in the session record

#### Scenario: Codex wait checker without jq
- **WHEN** a Codex PermissionRequest arrives with no `jq` on `PATH` and the authorization category enabled
- **THEN** the Codex wait checker is started as it is with `jq` installed

### Requirement: Previous hook commands are upgraded
Ordinary registration SHALL rewrite an owned entry in the previous form `bash "<deployed telegram-notify.sh>" <event> …` in place to the Python form, keeping its position and other fields, and filling a blank Codex name as registration already does. Repair, status, and unregistration SHALL treat both forms as owned.

#### Scenario: Install keeps a custom Codex name
- **WHEN** install runs where `~/.codex/hooks.json` holds an owned `bash … telegram-notify.sh codex-stop "Codex"` handler named `我的完成提醒`
- **THEN** the handler's command becomes `python3 "<hooks>/telegram-notify.py" codex-stop "Codex"`, its name stays `我的完成提醒`, and no second codex-stop handler exists

#### Scenario: Install fills a blank Codex name
- **WHEN** install runs where the owned previous-form codex-stop handler has an empty `statusMessage`
- **THEN** the handler is rewritten in place to the `python3` form with its default name

#### Scenario: Repair resets names
- **WHEN** fix-hooks runs where `~/.codex/hooks.json` holds the same owned handler in the previous form with a custom name
- **THEN** the codex-stop event has one handler, in the `python3` form, with its default name

#### Scenario: Upgrade of the Antigravity status line
- **WHEN** install runs where the Antigravity status-line command is the previous owned `bash` form
- **THEN** it is replaced with the `python3` form

#### Scenario: Status and uninstall recognize both forms
- **WHEN** status or uninstall runs where one host holds a `bash` form entry and another a `python3` form entry
- **THEN** status reports both hosts as registered, and uninstall removes both owned entries

### Requirement: Host commands are rewritten only after the Python hook runs
Setup, repair, and standalone Copilot registration SHALL deploy the Python hook and confirm that it runs before replacing `telegram-notify.sh` with the forwarder or writing host commands. If the check fails, they SHALL report the failure and stop.

#### Scenario: Copilot registration on a Bash-only deployment
- **WHEN** `update copilot-hooks` runs on a machine that still has only the previous Bash deployment
- **THEN** the Python hook is deployed first and the written Copilot commands run it

#### Scenario: Self-check fails
- **WHEN** the deployed Python hook cannot import its package during install
- **THEN** install reports the failure, `telegram-notify.sh` is not replaced, and host commands are not rewritten

### Requirement: The shell hook forwards to the Python hook
While the transition lasts, the deployed `telegram-notify.sh` SHALL keep the line `# ai-notify-capability: handoff-events` and pass its arguments and standard input to `telegram-notify.py`, returning its output.

#### Scenario: Handoff runtime calls the shell hook
- **WHEN** a handoff event is sent to `bash ~/.config/ai-notify/hooks/telegram-notify.sh handoff`
- **THEN** the output and delivery are the same as sending it to `telegram-notify.py`

#### Scenario: Capability marker kept
- **WHEN** the handoff runtime reads the deployed `telegram-notify.sh`
- **THEN** it finds the handoff-events capability marker
