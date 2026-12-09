## ADDED Requirements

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
