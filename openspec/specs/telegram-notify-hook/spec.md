# Spec: telegram-notify-hook

## Purpose

提供 Claude Code、Codex、Antigravity CLI 與 Copilot CLI 的 Telegram 通知
hook 整合，讓 AI 任務完成、需要使用者操作或異常停止時自動發送訊息。

## Requirements

### Requirement: 通知設定檔讀寫
The notification setup SHALL read and write `~/.config/ai-notify/config`, and the deployed hook SHALL read it. Four boolean category keys SHALL exist: `NOTIFY_COMPLETION`, `NOTIFY_AUTHORIZATION`, `NOTIFY_USER_INPUT`, and `NOTIFY_FAILURE`. Category saves MUST preserve unrelated keys and credentials atomically with mode 600. The canonical `NOTIFY_LEVEL` values SHALL
be `all` and `attention_required`; runtime consumers MUST continue treating the
legacy `notify_only` value as equivalent to `attention_required`.

#### Scenario: 首次安裝寫入 config
- **WHEN** setup writes a new Telegram configuration
- **THEN** the file is created with mode 600 and a canonical `NOTIFY_LEVEL` value

#### Scenario: 更新通知等級
- **WHEN** the update command changes the level to `attention_required`
- **THEN** `NOTIFY_LEVEL=attention_required` is persisted while unrelated keys remain unchanged

#### Scenario: 舊設定仍保持低噪音行為
- **WHEN** the hook reads an existing config containing `NOTIFY_LEVEL=notify_only`
- **THEN** it applies `attention_required` behavior instead of falling back to `all`

#### Scenario: Saving categories writes the four keys
- **WHEN** the category menu is saved
- **THEN** the config holds the four category keys and no longer holds `NOTIFY_ACTION_REQUIRED`, `NOTIFY_CODEX_HUMAN_APPROVAL`, or `NOTIFY_CODEX_USER_INPUT`

### Requirement: Idempotent hook 註冊
Setup SHALL register hooks idempotently for Claude Code and detected Codex
and Antigravity, and install the owned Pi extension when detected. Install,
repair, and uninstall SHALL remove only owned legacy Gemini entries and
SHALL NOT register new ones. Copilot registration SHALL remain repository-local
and opt-in. Repair SHALL rebuild existing owned Copilot hooks and preserve
files that contain only third-party hooks.

#### Scenario: 首次註冊 Claude Code hook
- **WHEN** registration runs and the owned Claude hooks are absent
- **THEN** one `Stop`, one `StopFailure`, and one `Notification` command are added without changing unrelated settings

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

### Requirement: registry.sh 在 hook 指令中帶入 tool name
Global and repository-local registrations SHALL pass the canonical host name as
the hook's second argument so the shared hook does not infer host identity from
legacy environment variables.

#### Scenario: Claude registration includes tool name
- **WHEN** the Claude hook is registered
- **THEN** its command invokes the deployed hook with `"Claude Code"` as the second argument

#### Scenario: Codex and Antigravity registrations include tool names
- **WHEN** Codex or Antigravity hooks are registered
- **THEN** their commands invoke the deployed hook with `"Codex"` or `"Antigravity CLI"` respectively

#### Scenario: Copilot registration includes tool name
- **WHEN** Copilot hooks are registered
- **THEN** their commands invoke the deployed hook with `"Copilot CLI"` as the second argument

#### Scenario: Pi extension uses the Pi tool name
- **WHEN** the Pi extension sends an event to the deployed hook
- **THEN** it invokes the hook with `"Pi"` as the second argument

---

### Requirement: 互動式安裝精靈
The notification setup command SHALL guide the user through credential
setup, a grouped Traditional Chinese category menu with help, cancellation and a save summary; legacy notification-level compatibility, hook deployment, supported-host
registration, safe Antigravity approval observation, optional Copilot
registration, and a test notification. It SHALL NOT offer Gemini CLI
registration or a separate Antigravity approval-notification preference.

#### Scenario: 成功完整安裝
- **WHEN** the user completes setup with a valid Bot Token
- **THEN** config and the deployed hook are created; each host settings file to be registered either holds the owned entries (written now or already present) and is listed as completed, or is left unchanged and listed as skipped with its reason; and a legacy Gemini settings file is either cleaned of owned entries and listed as completed, or left unchanged and listed as skipped

#### Scenario: 選擇 attention_required
- **WHEN** the user chooses `attention_required`
- **THEN** setup persists the canonical value and explains that successful completions are suppressed

#### Scenario: 重複執行 install
- **WHEN** install runs again for an existing installation
- **THEN** configuration remains valid and owned hooks are not duplicated

#### Scenario: Bot Token 無效
- **WHEN** the user provides an invalid Bot Token
- **THEN** setup requests another value and does not continue to registration

#### Scenario: Antigravity approval observer is installed automatically
- **WHEN** Antigravity is detected, its settings file is not reported as skipped, and no different custom status-line command exists
- **THEN** setup registers the notification-owned approval observer without asking for a separate approval-notification preference

#### Scenario: Existing Antigravity status line is preserved
- **WHEN** Antigravity settings contain a different custom status-line command
- **THEN** setup leaves it unchanged and reports that Antigravity approval observation is unavailable

#### Scenario: 選擇註冊 Copilot CLI hook
- **WHEN** the user opts in to repository-local Copilot hooks
- **THEN** `.github/hooks/hooks.json`, when missing or valid, contains the owned completion and action-required entries

#### Scenario: 跳過 Copilot CLI hook 註冊
- **WHEN** the user declines Copilot registration
- **THEN** `.github/hooks/hooks.json` is not created or changed

#### Scenario: Category edit cancelled
- **WHEN** category editing is cancelled or input ends before saving
- **THEN** no config or deployment changes are made by that edit

### Requirement: 通知 hook 的事件分類與類別開關
The deployed Telegram hook SHALL normalize recognized provider events into
`completion`, `authorization`, `user_input`, or `failure` before applying the category switches, falling back to
`NOTIFY_LEVEL` when a category key is absent. `all` SHALL send all four categories.
`attention_required` and legacy `notify_only` SHALL suppress only successful completion.
Authorization events SHALL follow the delayed confirmation of `notify-authorization-wait`; user-input events SHALL be sent immediately.
Native provider control responses SHALL be returned even when delivery is
suppressed or unavailable.

#### Scenario: all sends every category
- **WHEN** `NOTIFY_LEVEL=all` receives a completion, user-input, or failure event
- **THEN** each recognized event produces its corresponding Telegram notification

#### Scenario: attention_required suppresses successful completion
- **WHEN** `NOTIFY_LEVEL=attention_required` receives a successful completion
- **THEN** no Telegram message is sent and the provider's native flow continues

#### Scenario: attention_required sends a waiting question
- **WHEN** `NOTIFY_LEVEL=attention_required` receives a user-input event
- **THEN** the waiting-for-response message is sent immediately

#### Scenario: attention_required sends failure
- **WHEN** `NOTIFY_LEVEL=attention_required` receives an abnormal terminal event
- **THEN** a Task Stopped message is sent without raw error details

#### Scenario: legacy notify_only uses the new policy
- **WHEN** `NOTIFY_LEVEL=notify_only` receives the same fixtures
- **THEN** its observable filtering matches `attention_required`

#### Scenario: attention_required sends approval
- **WHEN** `NOTIFY_LEVEL=attention_required` receives a permission or confirmation request that is still waiting after the authorization delay
- **THEN** one authorization message is sent

#### Scenario: Permission request is not sent immediately
- **WHEN** a Codex PermissionRequest arrives with the authorization category enabled
- **THEN** no message is sent at that moment and the delayed confirmation is started

#### Scenario: Explicit shared switch controls Codex permissions
- **WHEN** `NOTIFY_AUTHORIZATION=false` and a PermissionRequest arrives
- **THEN** no authorization message is sent now or later

### Requirement: 工具偵測以 CLI 參數為主、環境變數為輔
The hook SHALL use its second argument as the canonical host name. When absent,
it SHALL use `"AI CLI"` rather than infer Gemini CLI from
`GEMINI_PROJECT_DIR`. Project location SHALL prefer documented payload cwd or
workspace fields, then `CLAUDE_PROJECT_DIR`, then `PWD`.

#### Scenario: 第二參數指定 tool name
- **WHEN** the hook is invoked with `"Copilot CLI"` as its second argument
- **THEN** the message identifies Copilot CLI regardless of other provider environment variables

#### Scenario: 未提供 tool name
- **WHEN** no second argument is provided
- **THEN** the message identifies the host as `"AI CLI"`

#### Scenario: Payload 提供 workspace
- **WHEN** a supported host payload contains a documented cwd or workspace path
- **THEN** the project name is derived from that path

#### Scenario: Claude environment fallback
- **WHEN** no payload path exists and `CLAUDE_PROJECT_DIR` is set
- **THEN** the project is derived from `CLAUDE_PROJECT_DIR`

#### Scenario: PWD fallback
- **WHEN** neither payload nor Claude project path is available
- **THEN** the project is derived from `PWD`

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

### Requirement: Copilot CLI 事件映射
The hook SHALL map Copilot `sessionEnd` to `completion` and
`userPromptSubmitted` to `action_required`, then apply the same semantic policy
used for every supported host.

#### Scenario: Copilot sessionEnd under all
- **WHEN** `sessionEnd` is received with `NOTIFY_LEVEL=all`
- **THEN** a Task Complete notification identifies Copilot CLI

#### Scenario: Copilot userPromptSubmitted under attention_required
- **WHEN** `userPromptSubmitted` is received with `NOTIFY_LEVEL=attention_required`
- **THEN** an Action Required notification identifies Copilot CLI

#### Scenario: Copilot sessionEnd under attention_required
- **WHEN** `sessionEnd` is received with `NOTIFY_LEVEL=attention_required`
- **THEN** the completion notification is suppressed

---

### Requirement: /notify-setup Claude Code 指令
`.claude/commands/notify-setup.md` SHALL 定義 `/notify-setup` 指令，使使用者能在 Claude Code 內完成 Telegram 通知的設定、更新、測試與移除。

#### Scenario: 無參數呼叫
- **WHEN** 使用者輸入 `/notify-setup`（無額外參數）
- **THEN** Claude 呈現選單：setup / update / test / status / uninstall，並根據選擇執行對應腳本

#### Scenario: 顯示目前設定（status）
- **WHEN** 使用者選擇 status
- **THEN** Claude 讀取 `~/.config/ai-notify/config`，顯示 NOTIFY_LEVEL、TELEGRAM_ENABLED，Bot Token 僅顯示末 4 碼

---

### Requirement: Line Notify 架構佔位
`scripts/notify/line/` 目錄 SHALL 存在，包含 `.placeholder` 檔案，說明實作時應參考 `scripts/notify/README.md` 的 Provider 擴充指南。

#### Scenario: Line provider 目錄保留擴充指引
- **WHEN** 列出 `scripts/notify/line/` 目錄
- **THEN** `.placeholder` 存在，且內容指向 `scripts/notify/README.md` 的 Provider 擴充指南

---

### Requirement: 說明文件
`docs/notify/architecture.md` SHALL 說明整體架構（目錄結構、config 格式、hook 生命週期、如何新增 provider）。
`docs/notify/telegram.md` SHALL 提供 Telegram 快速安裝說明（含 `/notify-setup` 指令用法與手動方式）。

#### Scenario: 通知文件涵蓋架構與 Telegram 安裝
- **WHEN** 讀取 `docs/notify/architecture.md` 與 `docs/notify/telegram.md`
- **THEN** 文件分別包含通知架構與 Telegram 快速安裝、`/notify-setup`、手動設定說明

---

### Requirement: Codex native lifecycle notifications
The notification installer SHALL register idempotent Codex `Stop` and
`PermissionRequest` command hooks in the user Codex hook configuration when
Codex is detected. It SHALL additionally register a neutral PreToolUse handler for synchronous structured-question inspection and a PostToolUse handler for successfully posted async questions, preserving unrelated handlers. The hooks SHALL preserve unrelated configuration and SHALL
not allow, deny, continue, or stop Codex on the user's behalf.

#### Scenario: Codex hooks are registered once
- **WHEN** Codex hook registration runs twice for the same deployed notification hook
- **THEN** `Stop` and `PermissionRequest` each contain one matching command while unrelated hooks remain unchanged

#### Scenario: Codex completion keeps the native stop decision
- **WHEN** the notification hook receives a Codex `Stop` payload
- **THEN** it emits a completion notification and returns neutral JSON that does not continue or stop Codex

#### Scenario: Codex approval keeps the native prompt
- **WHEN** the notification hook receives a Codex `PermissionRequest` payload
- **THEN** it emits an action-required notification and returns no allow or deny decision so the normal Codex approval prompt continues

#### Scenario: Question registration lifecycle
- **WHEN** registration runs twice and is then removed
- **THEN** each owned question handler exists once and is removed without changing unrelated PreToolUse or PostToolUse hooks

### Requirement: Antigravity completion notifications
The installer SHALL register an idempotent named Antigravity `Stop` command
hook in the global Antigravity hook configuration when Antigravity CLI is
detected. The hook SHALL return a non-continue decision, notify only after
`fullyIdle` is true, and match `terminationReason` case-insensitively:
`NO_TOOL_CALL` and legacy `model_stop` are completion, `USER_CANCELED` sends
nothing, and any other reason is a stopped execution with a fixed label.

#### Scenario: Fully idle normal completion
- **WHEN** Antigravity sends `fullyIdle=true` and `terminationReason=NO_TOOL_CALL`
- **THEN** the hook emits a task-complete notification and returns a decision that allows Antigravity to stop

#### Scenario: Fully idle model stop is complete
- **WHEN** Antigravity sends `fullyIdle=true` and the legacy value `terminationReason=model_stop`
- **THEN** the hook emits a task-complete notification and returns a decision that allows Antigravity to stop

#### Scenario: Background work remains active
- **WHEN** Antigravity sends `fullyIdle=false`
- **THEN** the hook emits no Telegram notification and still returns a decision that allows the current stop transition

#### Scenario: User cancelled
- **WHEN** Antigravity sends `fullyIdle=true` and `terminationReason=USER_CANCELED`
- **THEN** no Telegram notification is sent

#### Scenario: Error termination is not reported as success
- **WHEN** Antigravity sends `fullyIdle=true` with `terminationReason=ERROR`, `MAX_INVOCATIONS`, or `MAX_TOKEN_BUDGET_EXCEEDED`
- **THEN** the hook reports a stopped execution with the matching fixed label, without the raw error text and without claiming successful completion

#### Scenario: Unknown termination reason
- **WHEN** Antigravity sends `fullyIdle=true` with a reason the hook does not know
- **THEN** the hook reports a stopped execution with a generic label

### Requirement: Automatic Antigravity approval observer
When Antigravity is detected, global registration SHALL attempt to install the
notification-owned custom status-line observer. It SHALL preserve a different
existing command, track pending confirmations by conversation, and hand a pending confirmation to the delayed confirmation of `notify-authorization-wait` under the authorization category.

#### Scenario: First pending confirmation notifies
- **WHEN** an installed observer sees `tool_confirmation_pending` transition from false to true and it is still true after the authorization delay
- **THEN** one authorization notification is sent under either supported notification level

#### Scenario: Pending confirmation answered quickly
- **WHEN** the observer sees `tool_confirmation_pending` become true and then stop being true (false or absent) before the authorization delay ends
- **THEN** no notification is sent

#### Scenario: Repeated pending confirmation is deduplicated
- **WHEN** the observer receives repeated true states for the same still-pending conversation
- **THEN** no duplicate notification is sent

#### Scenario: False state resets the conversation
- **WHEN** the observer receives a state whose `tool_confirmation_pending` is not true, including a state that omits the field
- **THEN** its pending marker is cleared even when Telegram delivery is disabled

#### Scenario: Observer remains a valid status line
- **WHEN** Antigravity invokes the installed observer
- **THEN** it always returns a compact agent-state value without Telegram delivery details

### Requirement: Cross-provider lifecycle preservation
Setup, repair, status, and uninstall SHALL manage only notification-owned
entries for Claude Code, Codex, Antigravity, Copilot, Pi, and legacy Gemini
cleanup. Active provider status SHALL cover Claude Code, Codex, Antigravity
completion, Antigravity approval, Copilot, and Pi without listing Gemini CLI as a
supported host or exposing credentials.

#### Scenario: Provider-aware setup
- **WHEN** setup detects Codex or Antigravity
- **THEN** it registers their completion hooks in each settings file not reported as skipped, safely attempts the Antigravity approval observer, and lists every skipped file with its reason

#### Scenario: Status reports supported coverage
- **WHEN** notification status is requested
- **THEN** it reports Claude Code, Codex, Antigravity completion, Antigravity approval, Copilot, and Pi coverage without a Gemini support row

#### Scenario: Status reports approval conflict
- **WHEN** a different Antigravity status-line command prevents approval observation
- **THEN** status distinguishes unavailable approval observation from an installed observer

#### Scenario: Uninstall preserves unrelated settings
- **WHEN** notification uninstall runs
- **THEN** owned commands and state are removed from every host settings file not reported as skipped, while unrelated provider settings remain unchanged and a skipped file is left byte-for-byte unchanged

#### Scenario: Status reports a Pi conflict
- **WHEN** a Pi extension file of the same name without the ownership marker prevents installation
- **THEN** status reports Pi notifications as unavailable because of the existing file

### Requirement: Notification privacy and bounded failure
Codex, Antigravity, and Pi notifications SHALL include only the CLI name, the
model label, project, session label, event type, and a generic tool or
termination label. They SHALL
exclude raw commands, prompts, transcripts, tool arguments, and raw error text.
Telegram delivery failure SHALL not block the invoking CLI beyond the configured
short timeout.

#### Scenario: Codex approval payload contains a command
- **WHEN** a Codex approval payload includes a raw command or other tool arguments
- **THEN** the Telegram message identifies the requesting tool but does not contain those arguments

#### Scenario: Telegram is unavailable
- **WHEN** Telegram delivery times out or fails
- **THEN** the hook returns the provider's neutral control response and the AI CLI continues its native flow

#### Scenario: Pi failure carries an error message
- **WHEN** a Pi run settles with an error whose message contains a file path and an API response
- **THEN** the Telegram message reports a failure for `Pi` without that text

### Requirement: Codex notification hooks have display names
The notification installer SHALL write a non-empty `statusMessage` on each owned Codex handler. The defaults SHALL be `Telegram 完成通知` for Stop, `Telegram 操作確認與等待檢查` for PermissionRequest, `Telegram 同步問題等待檢查` for question PreToolUse, and `Telegram 非同步問題通知` for async-question PostToolUse. The field SHALL be on the handler alongside `type` and `command`.

#### Scenario: First Codex registration is named
- **WHEN** notification registration runs with no owned Codex handlers present
- **THEN** each of the four owned handlers is registered once with its documented default `statusMessage`
- **AND** existing event names, matchers, commands, timeout values, and neutral runtime behavior remain unchanged

### Requirement: Registration fills missing Codex notification names
Ordinary notification installation and repeated registration SHALL fill absent, null, empty, or whitespace-only `statusMessage` values on matching owned Codex handlers. Registration SHALL preserve non-blank custom names and all other existing fields. It MUST NOT rename unrelated handlers or duplicate existing registrations.

#### Scenario: An existing handler has no usable name
- **WHEN** registration finds an owned handler with absent, null, empty, or whitespace-only `statusMessage`
- **THEN** it fills that handler's documented default name without replacing the handler or its matcher group

#### Scenario: The user already named a handler
- **WHEN** registration finds an owned handler whose `statusMessage` is `我的完成提醒`
- **THEN** the value remains `我的完成提醒` and no duplicate handler is added

#### Scenario: Repeated registration converges
- **WHEN** registration runs twice on a configuration containing unnamed owned handlers, named owned handlers, and unrelated handlers
- **THEN** the second run leaves the JSON configuration semantically unchanged
- **AND** unrelated handlers and top-level configuration remain unchanged on both runs

### Requirement: Explicit notification repair restores default Codex names
The explicit `fix-hooks` repair SHALL recreate owned Codex notification handlers with their documented default names. Its documentation SHALL distinguish this reset from ordinary registration, which preserves custom names. Repair SHALL preserve unrelated hooks and MUST NOT approve, enable, or bypass Codex hook trust.

#### Scenario: Explicit repair rebuilds named handlers
- **WHEN** `fix-hooks` repairs an existing installation with a custom-owned notification name
- **THEN** the recreated handler has its documented default `statusMessage`
- **AND** unrelated hooks remain intact and the user is directed to review Codex hooks

### Requirement: Naming changes preserve other notification providers
Adding Codex display names SHALL leave the existing Claude Code, Antigravity, and Copilot notification registration formats and behavior unchanged. Notification registration MUST NOT add Codex naming fields to another provider's handlers.

#### Scenario: Multiple providers are configured
- **WHEN** notification registration runs with Codex and other supported providers configured
- **THEN** Codex handlers receive names while other providers retain their existing registration fields and behavior

### Requirement: Legacy category keys remain readable
When a new category key is absent from a source, the hook and the settings menu SHALL derive its value from that source's legacy keys: `NOTIFY_AUTHORIZATION` from `NOTIFY_ACTION_REQUIRED` and `NOTIFY_CODEX_HUMAN_APPROVAL`, and `NOTIFY_USER_INPUT` from `NOTIFY_ACTION_REQUIRED` and `NOTIFY_CODEX_USER_INPUT`. The derived value SHALL be enabled when either legacy key is `true`, and disabled when at least one is `false` and none is `true`.

#### Scenario: Existing config with only legacy keys
- **WHEN** the config holds `NOTIFY_ACTION_REQUIRED=true` and none of the new keys
- **THEN** the authorization and user-input categories are both enabled

#### Scenario: One legacy key on and one off
- **WHEN** the config holds `NOTIFY_ACTION_REQUIRED=true` and `NOTIFY_CODEX_HUMAN_APPROVAL=false` and no `NOTIFY_AUTHORIZATION`
- **THEN** the authorization category is enabled, including delayed Codex authorization notices

#### Scenario: Both legacy sources are off
- **WHEN** the config holds `NOTIFY_ACTION_REQUIRED=false` and `NOTIFY_CODEX_USER_INPUT=false` and no `NOTIFY_USER_INPUT`
- **THEN** the user-input category is disabled

#### Scenario: First menu save migrates the values
- **WHEN** a config holding `NOTIFY_ACTION_REQUIRED=true`, `NOTIFY_CODEX_HUMAN_APPROVAL=false`, and `NOTIFY_CODEX_USER_INPUT=true` is saved from the category menu without toggling anything
- **THEN** the config holds `NOTIFY_AUTHORIZATION=true` and `NOTIFY_USER_INPUT=true`, the three legacy keys are gone, and every other key is unchanged

### Requirement: Category values resolve in a fixed order
A category value SHALL be taken from the first source that defines it, in this order: the new key in the environment, the legacy keys in the environment, the new key in the config file, the legacy keys in the config file, then the level default. Only the exact values `true` and `false` SHALL count; any other value, including an empty one, SHALL be treated as not defined in that source.

#### Scenario: New key wins over legacy keys
- **WHEN** the config holds `NOTIFY_AUTHORIZATION=false` and `NOTIFY_ACTION_REQUIRED=true`
- **THEN** the authorization category is disabled

#### Scenario: Legacy environment override still delivers
- **WHEN** a caller sets `NOTIFY_ACTION_REQUIRED=true` in the environment and sends a notification event without a type
- **THEN** the message is delivered even when the config file sets `NOTIFY_USER_INPUT=false`

#### Scenario: New environment key beats legacy environment key
- **WHEN** the environment holds `NOTIFY_USER_INPUT=false` and `NOTIFY_ACTION_REQUIRED=true`
- **THEN** the user-input category is disabled

#### Scenario: Invalid value is ignored
- **WHEN** the config holds `NOTIFY_AUTHORIZATION=yes` and `NOTIFY_ACTION_REQUIRED=false`
- **THEN** the authorization category is disabled, as if `NOTIFY_AUTHORIZATION` were absent

#### Scenario: Nothing defined
- **WHEN** no source defines the authorization category
- **THEN** it is enabled

### Requirement: Claude Code notifications are classified by type
The hook SHALL classify a Claude Code Notification by its `notification_type`: `permission_prompt` as authorization (except for questions, see the next requirement); `idle_prompt`, `agent_needs_input`, `elicitation_dialog`, and `elicitation_url_dialog` as user input; and a notification without a type as user input. Other types SHALL NOT be sent as a request for the user's action.

#### Scenario: Permission prompt
- **WHEN** a Notification with `notification_type=permission_prompt` arrives
- **THEN** it is handled as an authorization event with delayed confirmation

#### Scenario: Waiting for input
- **WHEN** a Notification with `notification_type=idle_prompt` arrives
- **THEN** the waiting-for-response message is sent immediately

#### Scenario: Notification without a type
- **WHEN** a notification event arrives with a message and no `notification_type`
- **THEN** it is sent immediately under the user-input category

#### Scenario: Informational notification
- **WHEN** a Notification with `notification_type=auth_success` arrives
- **THEN** no waiting or authorization message is sent

### Requirement: Claude Code completion waits for background agents
The hook SHALL NOT send a completion message for a Claude Code Stop whose `background_tasks` holds a `subagent` or `workflow` task, because its end starts another turn and another Stop. Other task types, and a missing or malformed list, SHALL NOT hold the message back. The Stop SHALL still clear the session's authorization wait.

#### Scenario: Background agent still running
- **WHEN** a Stop arrives with a `subagent` entry in `background_tasks`
- **THEN** no message is sent

#### Scenario: Background agents finished
- **WHEN** a later Stop of the same session arrives with an empty `background_tasks`
- **THEN** the completion message is sent

#### Scenario: Only a background shell runs
- **WHEN** a Stop arrives whose `background_tasks` holds only `shell` entries
- **THEN** the completion message is sent

### Requirement: Claude Code API errors are reported as failures
Setup SHALL register the Claude Code `StopFailure` event, and the hook SHALL send it as a Task Stopped message under the failure category. The message SHALL show a fixed label for the payload's `error` type, `API error` for a type the hook does not know, and SHALL NOT contain the error details or the last assistant message. The event SHALL clear the session's authorization wait.

#### Scenario: Rate limit ends the turn
- **WHEN** a StopFailure arrives with `error=rate_limit` and the failure category is enabled
- **THEN** a Task Stopped message with the label `rate limit reached` is sent without the raw error text

#### Scenario: Failure category disabled
- **WHEN** a StopFailure arrives and `NOTIFY_FAILURE=false`
- **THEN** no message is sent

### Requirement: Claude Code questions are not authorization waits
Claude Code also raises `AskUserQuestion` through a `permission_prompt` Notification. When the pending tool call in the session record is `AskUserQuestion`, the hook SHALL send the waiting-for-response question message at once under the user-input category, without the authorization delay or authorization wording.

#### Scenario: Question raised through a permission prompt
- **WHEN** a Notification with `notification_type=permission_prompt` arrives and the pending tool call in the session record is `AskUserQuestion`
- **THEN** the question message is sent at once under the user-input category and no authorization wait is started

#### Scenario: Questions disabled
- **WHEN** the same question arrives and the user-input category is disabled
- **THEN** no message is sent, even when the authorization category is enabled

### Requirement: Changing the level keeps other switches
Changing `NOTIFY_LEVEL` through the update menu SHALL write only `NOTIFY_LEVEL` and the completion switch that the level defines. It MUST NOT change the authorization, user-input, or failure switches.

#### Scenario: Level changed while authorization is off
- **WHEN** `NOTIFY_AUTHORIZATION=false` and the user changes the level to `attention_required`
- **THEN** `NOTIFY_AUTHORIZATION` is still `false` afterward

### Requirement: Settings menu names the four categories
The category menu SHALL list 工作結束, 授權要求, 等待回應, and 異常停止, each with its on or off state, and SHALL state that 授權要求 notifies only when an agent is still waiting after the configured delay.

#### Scenario: Menu shows the renamed category
- **WHEN** the user opens the category menu
- **THEN** the menu shows 授權要求 and no entry named 既有操作提醒

### Requirement: Handoff events are delivered through the notification hook
The notification hook SHALL accept handoff events of the kinds `next`, `failure`, `end`, and `attention` from the handoff routing hook, render each kind from its own template, and apply the switches `NOTIFY_HANDOFF_NEXT`, `_FAILURE`, and `_END` itself. Attention events SHALL be delivered whenever Telegram delivery is enabled, independent of the category switches and of `NOTIFY_LEVEL`. The sender MUST NOT need an environment override. An event of any other kind SHALL NOT be sent.

#### Scenario: Attention event with other categories off
- **WHEN** every category switch is off, Telegram delivery is enabled, and a handoff attention event arrives
- **THEN** the attention message is sent

#### Scenario: Progress event with its switch off
- **WHEN** `NOTIFY_HANDOFF_END=false` and a handoff end event arrives
- **THEN** no message is sent

#### Scenario: Attention event without a usable template
- **WHEN** a handoff attention event arrives and its template or table entry is missing
- **THEN** the attention message is still sent with a built-in fallback text

#### Scenario: Handoff event uses its own template
- **WHEN** a handoff failure event arrives
- **THEN** the message is rendered from the `handoff-failure` template, not from the waiting-for-response template

#### Scenario: Old kind is not sent
- **WHEN** a handoff event of the kind `implement`, `review`, or `finish` arrives
- **THEN** no message is sent

#### Scenario: Old switch has no effect
- **WHEN** the config holds `NOTIFY_HANDOFF_FINISH=false` and no `NOTIFY_HANDOFF_END`, and a handoff end event arrives
- **THEN** the end message is sent

### Requirement: Settings menu lists the handoff switches
The category menu SHALL list the three handoff switches — 交件單交給下一階段, 交件單退回, 交件單迴圈完成 — with their on or off state, and SHALL state that notices needing the user are always sent. Saving SHALL write the three keys `NOTIFY_HANDOFF_NEXT`, `NOTIFY_HANDOFF_FAILURE`, and `NOTIFY_HANDOFF_END` without changing other keys.

#### Scenario: Handoff switch saved
- **WHEN** the user turns off 交件單交給下一階段 and saves
- **THEN** the config holds `NOTIFY_HANDOFF_NEXT=false` and every other key is unchanged

### Requirement: The hook finds the model of the session
The hook SHALL take the model from the payload's `model` string when present.
When the payload has none and the host is Claude Code, it SHALL take the model of
the most recent assistant entry in the session record named by
`transcript_path`, skipping values that start with `<`. The model SHALL be
reduced to a value without a trailing bracketed suffix, made of letters, digits,
and `._:/-`, at most 64 characters; an empty result means no model is known.

#### Scenario: Codex payload names the model
- **WHEN** a Codex Stop payload contains `"model": "gpt-6.1-terra"`
- **THEN** the message's tool line is `🤖 Codex (gpt-6.1-terra)`

#### Scenario: Claude Code model comes from the session record
- **WHEN** a Claude Code Stop payload has no model and the last assistant entry of its session record has model `claude-opus-5-5`
- **THEN** the message's tool line is `🤖 Claude Code (Opus 5.5)`

#### Scenario: Synthetic entries are skipped
- **WHEN** the newest assistant entry of a Claude Code session record has model `<synthetic>` and the one before it has `claude-fable-5-2`
- **THEN** the message's tool line is `🤖 Claude Code (Fable 5.2)`

#### Scenario: Model unknown
- **WHEN** a payload has no model and no model can be read from a session record
- **THEN** the message's tool line is the tool name alone, without empty parentheses

#### Scenario: Context-size suffix and unsafe characters
- **WHEN** a payload's model is `claude-opus-5-5[1m]` or contains backticks or spaces
- **THEN** the suffix is removed, the unsafe characters are dropped, and the message shows `Opus 5.5` for the first case

### Requirement: The tool line shows the model name
A Claude model ID SHALL be shown as its capitalized family name followed by its
version (`claude-opus-5-5` as `Opus 5.5`), and a family-only alias as the family
name alone; any other ID SHALL be shown unchanged. Templates SHALL receive
`model_suffix`, the shown name with its version in parentheses after a space, and
`model_family_suffix`, the same without the version; both SHALL be empty when no
model is known. Built-in templates SHALL show the tool name followed by
`model_suffix`.

#### Scenario: Pi on a GPT model
- **WHEN** a Pi event payload contains `"model": "gpt-6.1-sol"`
- **THEN** the message's tool line is `🤖 Pi (gpt-6.1-sol)`

#### Scenario: Dated and legacy Claude IDs
- **WHEN** the model is `claude-sonnet-4-5-20250929`, `claude-opus-4-20250514`, or `claude-3-5-sonnet-20241022`
- **THEN** the shown name is `Sonnet 4.5`, `Opus 4`, or `Sonnet 3.5` respectively

#### Scenario: User template drops the version
- **WHEN** a user template's tool line is `🤖 {tool}{model_family_suffix}` and the model is `claude-opus-5-5`
- **THEN** the message's tool line is `🤖 Claude Code (Opus)`

### Requirement: Telegram credentials stay off process command lines
Every Telegram Bot API call made by the notification hook or the setup wizard SHALL pass the bot token and the chat ID to curl through its standard input, never as command-line arguments, so other users cannot read them from the process list. The request sent to Telegram SHALL stay the same. A token or chat ID with characters outside the Telegram formats SHALL not be sent.

#### Scenario: Notification is delivered
- **WHEN** the hook delivers a completion notification with token `123:abcDEF` and chat ID `12345`
- **THEN** curl's arguments contain neither value, and the configuration curl reads from standard input contains the `sendMessage` URL with the token and `chat_id=12345`

#### Scenario: Setup wizard checks the token
- **WHEN** the setup wizard validates a token, looks up the chat ID, and sends its test message
- **THEN** none of those curl calls has the token or chat ID in its arguments

#### Scenario: Token in the config holds a quote
- **WHEN** the configured token contains a double quote or a line break
- **THEN** the hook does not call curl and still returns the provider's neutral control response

### Requirement: Telegram deliveries can be logged without message content
When `NOTIFY_DELIVERY_LOG=true`, the hook SHALL append one line to `~/.config/ai-notify/state/deliveries.log` after each Telegram call: time, event key, template, whether Telegram accepted it, and `message_id`, never the message text, token, or chat ID. Nothing SHALL be logged when the setting is absent or false, in dry-run, or when no call is made. A logging failure SHALL not affect delivery. The log SHALL keep at most its newest 500 lines.

#### Scenario: Accepted delivery is logged
- **WHEN** logging is on and Telegram accepts a completion notification with `message_id` 42
- **THEN** the log gains one line with the completion event key, its template, `ok=true` and `message_id=42`, and without the message text or token

#### Scenario: Rejected or failed delivery is logged
- **WHEN** logging is on and Telegram answers `ok:false`, or curl fails without an answer
- **THEN** the log gains one line with `ok=false` and `message_id=-`

#### Scenario: Logging is off
- **WHEN** the setting is absent and a notification is delivered
- **THEN** no delivery log file is created

#### Scenario: Log stays bounded
- **WHEN** logging is on and the log already holds 500 lines
- **THEN** after the next delivery it holds the newest 500 lines, ending with the new one

### Requirement: Setup reads the config as the previous setup did
Setup, update, and status SHALL obtain config values as the previous Bash setup did: a value is what Bash yields after sourcing the file in the setup's own environment, so a value set in the file, even empty, overrides the environment, and category switches follow the hook's line rule after the environment. Saving SHALL NOT change a setting the user did not edit.

#### Scenario: ANSI-C quoted level from the old writer
- **WHEN** the config holds `NOTIFY_LEVEL=$'attention_required'` and the user saves the category menu without changing the level
- **THEN** `NOTIFY_LEVEL` remains `attention_required` and completion notices stay off

#### Scenario: Value containing a hash
- **WHEN** the config holds `TELEGRAM_BOT_TOKEN=foo#bar` written by the previous setup
- **THEN** setup treats the existing token as `foo#bar`

#### Scenario: Value referring to the environment
- **WHEN** the config holds `NOTIFY_LEVEL="$PREFERRED_LEVEL"` and setup runs with `PREFERRED_LEVEL=attention_required`
- **THEN** setup presents the level as `attention_required`

#### Scenario: Empty value in the file
- **WHEN** the config holds `NOTIFY_LEVEL=` and setup runs with `NOTIFY_LEVEL=attention_required` in its environment
- **THEN** setup presents the level as `all`, as the previous setup did

### Requirement: Config values written by setup round-trip through Bash
Every value setup writes SHALL read back unchanged when the file is sourced by Bash, and lines setup does not update SHALL stay as written. Setup SHALL refuse to write a value that contains a line break or a NUL character and SHALL leave the file unchanged.

#### Scenario: A value with shell characters survives a save
- **WHEN** setup saves a value containing a space, a quote, `$`, a backtick, or a backslash
- **THEN** sourcing the config in Bash yields exactly that value

#### Scenario: Unrelated lines are kept as written
- **WHEN** setup updates some keys in a config that also holds other lines
- **THEN** every other line remains byte-for-byte unchanged

#### Scenario: A value with a line break or NUL is refused
- **WHEN** a value to be saved contains a line break or a NUL character
- **THEN** setup reports the refusal and the config file is byte-for-byte unchanged

### Requirement: Setup runs on Python 3.9 or later
The notification setup, update, and uninstall commands SHALL run on Python 3.9 or later using only its standard library. On an older interpreter they SHALL print that Python 3.9 or later is required, exit non-zero, and change no file.

#### Scenario: Interpreter too old
- **WHEN** the setup command is started with an interpreter older than Python 3.9
- **THEN** it prints that Python 3.9 or later is required, exits non-zero, and creates or changes no file under the home directory or repository

#### Scenario: Supported interpreter
- **WHEN** the setup command is started with Python 3.9 or later
- **THEN** it proceeds to the wizard

### Requirement: Setup does not require jq
Setup, update, status, and uninstall SHALL work when the `jq` command is not installed, with the same results as when it is. The offline test harness that the update menu can start is a developer tool and MAY still require `jq`.

#### Scenario: Registration without jq
- **WHEN** install or repair runs with no `jq` on `PATH`
- **THEN** the owned hook entries are written with the same JSON content as with `jq` installed

#### Scenario: Status and uninstall without jq
- **WHEN** status or uninstall runs with no `jq` on `PATH`
- **THEN** status reports each host's coverage and uninstall removes the owned entries, with no error about `jq`

### Requirement: Host settings files are validated before any write
Before changing a host settings file, setup, repair, Copilot registration, and uninstall SHALL check that it is strict JSON, that every number in it keeps its value when written back, and that each part they edit, down to the entries inside an event list, has the expected type. A file that fails SHALL be left byte-for-byte unchanged and reported as skipped, while other files and hosts are still processed.

#### Scenario: Syntax error
- **WHEN** `~/.claude/settings.json` holds text that is not JSON and registration runs with Codex also detected
- **THEN** the Claude file is unchanged, Claude Code is reported as skipped with the reason, and the Codex hooks are still registered

#### Scenario: Valid JSON that is not an object
- **WHEN** a Copilot `hooks.json` holds a JSON array and Copilot registration runs
- **THEN** the file is unchanged and Copilot is reported as skipped

#### Scenario: Non-standard constant or number that would change
- **WHEN** a host settings file is an object containing `NaN`, or a number such as `1e400`, `1e-400`, or `1.00000000000000001` whose value would change when written back
- **THEN** the file is left unchanged and reported as skipped

#### Scenario: Ordinary numbers are kept
- **WHEN** a host settings file holds third-party numbers such as `15`, `-3`, and `0.25`
- **THEN** registration succeeds and those values are unchanged

#### Scenario: Wrong type inside an event list
- **WHEN** a Codex `Stop` list holds an entry whose `hooks` value is a string
- **THEN** the file is unchanged and Codex is reported as skipped

#### Scenario: One of Antigravity's two files fails
- **WHEN** the Antigravity hook file passes validation and the Antigravity settings file does not
- **THEN** the completion hook is registered, the approval observer is reported as skipped, and the summary lists them separately

#### Scenario: Missing file
- **WHEN** a host settings file does not exist
- **THEN** registration creates it with the owned entries, except legacy Gemini cleanup and every unregistration, which leave it absent

### Requirement: Setup reports registered and skipped hosts separately
Install, repair, Copilot registration, and uninstall SHALL end with a summary that lists the host settings files they completed and, separately, the ones they skipped with the reason. A file is skipped when it fails validation, its backup or write fails, or the user declines its change. A skipped file SHALL NOT appear among the completed ones.

#### Scenario: Partial install
- **WHEN** install finishes with Claude Code skipped and Codex registered
- **THEN** the summary lists Codex as registered and Claude Code as skipped with its reason

#### Scenario: Write fails after validation
- **WHEN** a valid Codex hooks file cannot be backed up or written during install while Claude Code succeeds
- **THEN** the Codex file is unchanged and listed as skipped, and Claude Code is listed as registered

### Requirement: Uninstall disables notifications before cleanup
After confirmation, uninstall SHALL atomically replace the existing `TELEGRAM_*` settings with `TELEGRAM_ENABLED=false` before unregistering any host or removing files. If this write fails, it SHALL report the error and stop without starting cleanup. It SHALL remove the disable setting only after cleanup completes and it confirms that the deployed hook is absent.

#### Scenario: Writing the disable setting fails
- **WHEN** the user confirms uninstall and the atomic config write fails
- **THEN** uninstall reports the error and changes no host registrations or deployment files

#### Scenario: An uninstall step raises an exception
- **WHEN** a host unregistration, remaining-host scan, runtime cleanup, or deployment cleanup raises after notifications have been disabled
- **THEN** uninstall reports the incomplete step, continues independent cleanup, retains the disable setting, exits 1, and prompts the user to rerun

### Requirement: Uninstall keeps the deployed hook while an owned entry remains
Uninstall SHALL rescan all handled host files and the current repo's Copilot file. It SHALL remove the deployment only after independent cleanup succeeds and all host files are absent or readable and contain no owned entries. Otherwise it SHALL retain the deployment, report the unresolved files, and prompt the user to rerun.

#### Scenario: Claude settings invalid during uninstall
- **WHEN** uninstall runs, `~/.claude/settings.json` is invalid while it still holds owned entries, and Codex holds owned entries in a valid file
- **THEN** the Claude file is unchanged, the Codex entries are removed, the deployed hook script remains, and the output tells the user to fix the file and rerun uninstall

#### Scenario: Copilot removal declined
- **WHEN** uninstall runs in a repository whose `.github/hooks/hooks.json` holds owned entries and the user declines their removal
- **THEN** the Copilot entries remain, the deployed hook script remains, and the output names the Copilot entries

#### Scenario: Retained hook receives Telegram settings from its environment
- **WHEN** partial uninstall leaves an owned entry and the host passes an enabled flag and Telegram credentials to the retained hook
- **THEN** the retained hook makes no Telegram request

#### Scenario: Rerun after the fix
- **WHEN** the user resolves every remaining entry and runs uninstall again
- **THEN** the owned entries and the deployed hook script are removed

### Requirement: Host settings files are backed up before they change
Before the first write in a run to a host settings file whose content will change, setup, repair, Copilot registration, and uninstall SHALL copy the original into that run's backup directory under `~/.config/ai-notify/backups/`, readable only by the user. Later writes to the same file in the run SHALL keep that first copy. If the copy fails, that file SHALL NOT be written and SHALL be reported as skipped. The 10 most recent run directories SHALL be kept.

#### Scenario: Registration changes the Claude settings
- **WHEN** registration adds the owned entries to an existing `~/.claude/settings.json`
- **THEN** a byte-for-byte copy of the original exists under `~/.config/ai-notify/backups/<run>/` with mode 600 and the output names it

#### Scenario: Repair writes the same file twice
- **WHEN** repair removes and then re-adds the owned Codex handlers in `~/.codex/hooks.json` that held a custom handler name
- **THEN** the run's backup of that file equals the file as it was before repair, including the custom name

#### Scenario: Backup cannot be written
- **WHEN** the backup copy of a host settings file fails
- **THEN** that file is byte-for-byte unchanged, it is reported as skipped, and existing backups remain

#### Scenario: Nothing to change
- **WHEN** registration runs again and every host settings file already holds the owned entries
- **THEN** no backup directory is created for that run

#### Scenario: Old backups pruned
- **WHEN** a run creates a backup while 10 run directories already exist
- **THEN** the oldest run directory is removed and 10 remain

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
Setup, repair, and standalone Copilot registration SHALL deploy the Python hook and confirm that it runs before writing host commands. If the check fails, they SHALL report the failure and stop without removing any deployed file.

#### Scenario: Copilot registration on a Bash-only deployment
- **WHEN** `update copilot-hooks` runs on a machine that still has only the previous Bash deployment and global host settings still run the shell hook
- **THEN** the Python hook is deployed first, the written Copilot commands run it, the previous `telegram-notify.sh` and `lib/` stay so global host commands keep working, and the output tells the user to run install or fix-hooks

#### Scenario: Self-check fails
- **WHEN** the deployed Python hook cannot import its package during install
- **THEN** install reports the failure, the deployed `telegram-notify.sh` and `~/.config/ai-notify/lib/` are left as they were, and host commands are not rewritten

### Requirement: Deployment removes the transition files
Deployment SHALL NOT deploy a shell hook. After registration, setup SHALL remove the deployed `hooks/telegram-notify.sh` and `~/.config/ai-notify/lib/` only when it confirms that no global host setting, installed Pi extension, or current-repository Copilot hook runs the shell hook. Otherwise, including an unreadable setting, it SHALL keep them and name each file with what to do. After removing them, it SHALL remind the user about Copilot hooks in other repositories.

#### Scenario: Upgrade from a deployment with the forwarder
- **WHEN** install runs where `telegram-notify.sh` and `~/.config/ai-notify/lib/` are deployed and, after registration, every existing setting in scope is readable and none runs the shell hook
- **THEN** both are removed, `telegram-notify.py` runs, and the output reminds the user about Copilot hooks in other repositories

#### Scenario: Fresh install
- **WHEN** install runs on a machine without a previous deployment
- **THEN** no shell hook and no `lib/` directory are created and no Copilot reminder is printed

#### Scenario: Only some hosts installed
- **WHEN** install runs where only Claude Code is installed, the shell hook and `lib/` are deployed, and, after registration, every existing setting in scope is readable and none runs the shell hook
- **THEN** the other hosts are reported as not detected and both transition files are removed

#### Scenario: Current repository Copilot left on the previous form
- **WHEN** `update types` runs and the current repository's Copilot hooks still run the shell hook
- **THEN** the shell hook and `lib/` are kept and the output names that file and `update copilot-hooks`

#### Scenario: Install skips the current repository Copilot
- **WHEN** install runs, the user declines Copilot registration, and the current repository's Copilot hooks still run the shell hook
- **THEN** the shell hook and `lib/` are kept and the output names that file and `update copilot-hooks`

#### Scenario: Standalone Copilot registration removes the last use
- **WHEN** global hosts and Pi already run the Python hook, only the current repository's Copilot hooks still run the shell hook, and `update copilot-hooks` runs there
- **THEN** the Copilot entries are rewritten, the shell hook and `lib/` are removed, and the reminder about other repositories is printed

#### Scenario: Unreadable setting keeps the transition files
- **WHEN** `~/.claude/settings.json` exists but is not valid JSON
- **THEN** registration reports that file as before, the shell hook and `lib/` are kept, and the output names the file and says to fix it and run setup again

#### Scenario: Previous form still recognized
- **WHEN** the current repository's Copilot hooks still run `bash "<…>/telegram-notify.sh"` and `update copilot-hooks` runs there
- **THEN** each entry is rewritten in place to the Python form

### Requirement: Setup warns about retired handoff switches and templates
When the notification hook is installed, updated, or repaired, setup SHALL print one warning for each of `NOTIFY_HANDOFF_IMPLEMENT`, `NOTIFY_HANDOFF_REVIEW`, and `NOTIFY_HANDOFF_FINISH` found in the config, and for each of `handoff-implement.md`, `handoff-review.md`, and `handoff-finish.md` found in `~/.config/ai-notify/templates/`. Each warning SHALL name the new key or file name. Setup SHALL NOT change, rename, or delete those keys or files, and SHALL still succeed.

#### Scenario: Old switch in the config
- **WHEN** the config holds `NOTIFY_HANDOFF_REVIEW=false` and the hook is updated
- **THEN** setup prints a warning naming `NOTIFY_HANDOFF_REVIEW` and `NOTIFY_HANDOFF_FAILURE`, exits successfully, and leaves the config unchanged

#### Scenario: Old custom template
- **WHEN** `~/.config/ai-notify/templates/handoff-implement.md` exists and the hook is installed
- **THEN** setup prints a warning naming that file and `handoff-next.md`, and the file is unchanged

#### Scenario: Nothing retired
- **WHEN** the config holds none of the three old keys and the user template directory has none of the three old files
- **THEN** setup prints no such warning
