# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: hook.sh — 通知腳本`
- TO: `### Requirement: 通知 hook 的事件分類與類別開關`

- FROM: `### Requirement: hook.sh 通知標題帶入 session 識別`
- TO: `### Requirement: 通知標題帶入 session 識別`

## MODIFIED Requirements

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

### Requirement: The hook runs on Python 3.9 or later
The deployed notification hook SHALL run on Python 3.9 or later using only its standard library. On an older interpreter it SHALL send nothing, identify the event as the hook does (the first argument, else the payload's `hook_event_name`, ignoring case), print the neutral control response the host expects for it, and exit 0.

#### Scenario: Interpreter too old for a Codex event
- **WHEN** the hook is started with an interpreter older than Python 3.9 for `codex-stop`
- **THEN** it prints `{}`, sends nothing, and exits 0

#### Scenario: Interpreter too old for an Antigravity stop
- **WHEN** the hook is started with an interpreter older than Python 3.9 for `antigravity-stop`
- **THEN** it prints `{"decision":"stop"}`, sends nothing, and exits 0

#### Scenario: Interpreter too old for the Antigravity status line
- **WHEN** the hook is started with an interpreter older than Python 3.9 for `antigravity-statusline` with a payload whose `agent_state` is `running`
- **THEN** it prints `running` and exits 0

#### Scenario: Empty or false agent state
- **WHEN** the hook is started with an interpreter older than Python 3.9 for `antigravity-statusline` with `agent_state` set to `""` or `false`
- **THEN** it prints `antigravity` and exits 0

#### Scenario: Event named only in the payload
- **WHEN** the hook is started with an interpreter older than Python 3.9, no arguments, and the payload `{"hook_event_name":"Antigravity-StatusLine"}`
- **THEN** it prints `antigravity` and exits 0

#### Scenario: Payload that is not JSON
- **WHEN** the hook is started with an interpreter older than Python 3.9 for `codex-stop` and a payload that is not JSON
- **THEN** it prints `{}` and exits 0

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

### Requirement: Hook commands invoke the Python hook
Registration SHALL write each owned host command as `python3 "<deployed telegram-notify.py>" <event> "<host name>"`. Ordinary registration SHALL rewrite an owned entry in the previous form `bash "<deployed telegram-notify.sh>" <event> …` in place, keeping its other fields and position, and remove any other owned entry of the same event, so each owned event of a file not skipped has one entry. Repair, status, and unregistration SHALL treat both forms as owned.

#### Scenario: Fresh registration
- **WHEN** registration runs on a machine with no owned entries
- **THEN** every owned command uses `python3` and `telegram-notify.py`

#### Scenario: Install keeps a custom Codex name
- **WHEN** install runs where `~/.codex/hooks.json` holds an owned `bash … telegram-notify.sh codex-stop "Codex"` handler named `我的完成提醒`
- **THEN** the handler's command becomes `python3 "<hooks>/telegram-notify.py" codex-stop "Codex"`, its name stays `我的完成提醒`, and no second codex-stop handler exists

#### Scenario: Repair resets names in both forms
- **WHEN** fix-hooks runs where `~/.codex/hooks.json` holds the same owned handler in the previous form with a custom name
- **THEN** the codex-stop event has one handler, in the `python3` form, with its default name

#### Scenario: Old and new forms of the same event
- **WHEN** install runs where the Codex `Stop` list holds a previous-form handler named `我的完成提醒` and a new-form handler with the default name
- **THEN** one codex-stop handler remains, in the new form, named `我的完成提醒`, at the previous-form handler's position

### Requirement: New-form commands are written only when the Python hook runs
Every operation that would write a new-form command SHALL first confirm that the deployed Python hook runs; otherwise it SHALL write nothing and report it.

#### Scenario: Copilot registration before the Python hook is deployed
- **WHEN** `update copilot-hooks` runs on a machine that still has only the previous Bash deployment
- **THEN** `.github/hooks/hooks.json` is unchanged and the output says the Python hook must be installed first

#### Scenario: Status recognizes the new form
- **WHEN** status runs where every host holds `python3` form entries
- **THEN** each host is reported as registered

#### Scenario: Upgrade of the Antigravity status line
- **WHEN** install runs where the Antigravity status-line command is the previous owned `bash` form
- **THEN** it is replaced with the `python3` form

#### Scenario: Uninstall removes either form
- **WHEN** uninstall runs where one host holds a `bash` form entry and another a `python3` form entry
- **THEN** both owned entries are removed

### Requirement: The shell hook forwards to the Python hook
While the transition lasts, the deployed `telegram-notify.sh` SHALL keep the line `# ai-notify-capability: handoff-events` and pass its arguments and standard input to `telegram-notify.py`, returning its output. When `python3` cannot be found it SHALL exit 0 without output.

#### Scenario: Handoff runtime calls the shell hook
- **WHEN** a handoff event is sent to `bash ~/.config/ai-notify/hooks/telegram-notify.sh handoff`
- **THEN** the output and delivery are the same as sending it to `telegram-notify.py`

#### Scenario: Capability marker kept
- **WHEN** the handoff runtime reads the deployed `telegram-notify.sh`
- **THEN** it finds the handoff-events capability marker

### Requirement: The deployment switches to the Python hook only after it works
Setup and repair SHALL build each Python hook release in a new directory, confirm it runs, then make it the one in use in a single step; only then SHALL they install the forwarder, rewrite host commands, install the Pi extension, or remove previous files. If building or the confirmation fails, every file that hosts, the Codex checker, or the handoff runtime call SHALL keep working as before, and the failure SHALL be reported.

#### Scenario: First upgrade fails while building
- **WHEN** copying the release or its self-check fails during the first install of the Python hook
- **THEN** `telegram-notify.sh`, `codex-wait.py`, `events.tsv`, the built-in templates, and `~/.config/ai-notify/lib/` keep their previous content, host commands keep the `bash` form, a Codex Stop through the previous command still produces its notification, and a Codex PermissionRequest still starts the checker

#### Scenario: Rerun fails while building
- **WHEN** a later install fails while building a new release
- **THEN** the release in use is unchanged and both command forms still run it

#### Scenario: A host file is skipped
- **WHEN** the Python hook deploys correctly but a host settings file is skipped
- **THEN** that host's `bash` form command still reaches the Python hook through the forwarder

### Requirement: Uninstall keeps the whole Python hook while an owned entry remains
When uninstall keeps the deployed hook because an owned entry may remain, it SHALL keep `telegram-notify.py`, its package, the forwarder, `events.tsv`, and the built-in templates, so an entry in either form still runs.

#### Scenario: Copilot removal declined
- **WHEN** uninstall runs and the user declines removal of `python3` form Copilot entries
- **THEN** `telegram-notify.py`, its package, and the forwarder remain

### Requirement: Pending authorization waits survive the upgrade
The hook SHALL read and write the delayed-authorization state files in the same format and with the same lock as before, so a wait recorded by the previous hook is notified, absorbed, or cleared by the new one under the same rules.

#### Scenario: Wait recorded before the upgrade
- **WHEN** the previous hook recorded an unnotified wait for a Claude Code session and, after the upgrade, the turn's Stop arrives
- **THEN** the new hook clears that wait

#### Scenario: Previous worker expires after the upgrade
- **WHEN** the previous hook started a delayed check with the built-in templates and it expires after the upgrade has switched to the Python hook
- **THEN** exactly one authorization notification is sent for that wait

#### Scenario: Repeated signal after the upgrade
- **WHEN** the previous hook recorded a wait without a request identifier and a start signal for the same session arrives after the upgrade
- **THEN** the new hook treats it as the same wait and sends nothing new
