# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: 共用基礎庫 — config.sh`
- TO: `### Requirement: 通知設定檔讀寫`

- FROM: `### Requirement: 共用基礎庫 — registry.sh (idempotent hook 註冊)`
- TO: `### Requirement: Idempotent hook 註冊`

- FROM: `### Requirement: install.sh 互動式安裝精靈`
- TO: `### Requirement: 互動式安裝精靈`

## MODIFIED Requirements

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
- **WHEN** registration writes a hook command for any host
- **THEN** the command is `bash "<deployed hook path>" <event> "<host name>"`, identical to the form written before this change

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

## ADDED Requirements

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
