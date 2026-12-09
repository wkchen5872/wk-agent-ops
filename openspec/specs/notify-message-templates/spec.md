# notify-message-templates Specification

## Purpose

Keep notification wording and event classification as editable data, so messages and categories can change without changing hook logic, and users can adjust wording on their own machine.

## Requirements

### Requirement: Messages are rendered from named templates
Each notification kind SHALL have a named template whose `{name}` placeholders are replaced with event values. Built-in templates SHALL be deployed with the hook and SHALL reproduce the current wording of completion, stopped, and waiting-for-response messages.

#### Scenario: Completion uses the built-in template
- **WHEN** a completion event is rendered with no user template
- **THEN** the message equals the current Task Complete message for the same tool, project, session, and time

#### Scenario: Placeholder is replaced
- **WHEN** a template contains `{project}` and the event project is `fio-pv-twin`
- **THEN** the rendered message contains `fio-pv-twin` in that position

### Requirement: User templates override built-in ones
A file `~/.config/ai-notify/templates/<name>.md` SHALL replace the built-in template of the same name. A missing, empty, or unreadable user template SHALL fall back to the built-in one. Installation, update, repair, and uninstall MUST NOT create, modify, or delete user templates.

#### Scenario: User template present
- **WHEN** a non-empty user template exists for the completion kind
- **THEN** completion messages are rendered from the user template

#### Scenario: User template is empty
- **WHEN** the user template file exists but is empty
- **THEN** the built-in template is used

#### Scenario: Update keeps user templates
- **WHEN** the update command redeploys the hook
- **THEN** every file under the user template directory is unchanged

### Requirement: Rendering is substitution only
Rendering SHALL escape substituted values so that characters with meaning in the Telegram message format are shown literally. A line that consists only of placeholders and renders empty SHALL be removed. An unknown placeholder SHALL be left unchanged. Templates SHALL NOT support conditions, loops, or command execution.

#### Scenario: Value contains formatting characters
- **WHEN** a substituted value contains `_` or `*`
- **THEN** the delivered message shows those characters literally and is accepted by Telegram

#### Scenario: Optional line has no value
- **WHEN** a template line contains only `{reason}` and the event has no reason
- **THEN** the rendered message has no empty line in its place

#### Scenario: Unknown placeholder
- **WHEN** a template contains `{nope}`, which no event provides
- **THEN** the rendered message still contains `{nope}`

#### Scenario: Template contains shell syntax
- **WHEN** a template contains `$(date)` or backticks
- **THEN** the text is delivered literally and nothing is executed

### Requirement: Events are classified by a data table
The hook SHALL resolve each recognized provider event to a category, a switch, and a template through a data table deployed with the hook. Adding or renaming a notification kind SHALL require a table entry and a template, not a new branch of hook logic. An event absent from the table SHALL keep the current generic-event behavior.

#### Scenario: Known event resolves through the table
- **WHEN** a Codex stop event arrives
- **THEN** it resolves to the completion category, the completion switch, and the completion template

#### Scenario: Unknown event
- **WHEN** an event absent from the table arrives under level `all`
- **THEN** the generic event message is sent as before

### Requirement: Handoff templates are named by outcome and show the stages
The data table SHALL resolve the handoff kinds `next`, `failure`, `end`, and `attention` to the built-in templates `handoff-next`, `handoff-failure`, `handoff-end`, and `handoff-attention`. Handoff events SHALL provide `{stage}`, the stage that wrote the record, and `{target}`, the stage that receives the work, empty when there is none; the built-in progress templates SHALL show both. `{verdict}` SHALL NOT be provided, and templates under the old handoff names SHALL NOT be read.

#### Scenario: Next stage shown
- **WHEN** a handoff next event with stage `deployment` and target `log` is rendered with no user template
- **THEN** the message is rendered from `handoff-next` and contains `deployment` and `log`

#### Scenario: Sent back
- **WHEN** a handoff failure event with stage `log` and target `deployment` is rendered with no user template
- **THEN** the message is rendered from `handoff-failure` and contains `log` and `deployment`

#### Scenario: Loop complete has no target
- **WHEN** a handoff end event with stage `log` and no target is rendered with no user template
- **THEN** the message is rendered from `handoff-end`, contains `log`, and has no empty line or leftover separator where the target would be

#### Scenario: Stage name contains formatting characters
- **WHEN** a handoff event's stage or target contains a character with meaning in the Telegram message format
- **THEN** the delivered message shows it literally

#### Scenario: Old user template is not used
- **WHEN** only `~/.config/ai-notify/templates/handoff-review.md` exists and a handoff failure event arrives
- **THEN** the message is rendered from the built-in `handoff-failure` template

#### Scenario: User template under the new name
- **WHEN** a non-empty `~/.config/ai-notify/templates/handoff-failure.md` exists and a handoff failure event arrives
- **THEN** the message is rendered from that file

#### Scenario: Template still uses verdict
- **WHEN** a user template contains `{verdict}`
- **THEN** the rendered message still contains `{verdict}`, as for any unknown placeholder
