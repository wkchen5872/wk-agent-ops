## ADDED Requirements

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

## MODIFIED Requirements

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
