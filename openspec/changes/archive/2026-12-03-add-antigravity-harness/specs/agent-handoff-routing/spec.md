## MODIFIED Requirements

### Requirement: Routing runs when an agent stops
A Stop hook SHALL run when a Claude Code, Codex, or Antigravity agent stops, and the Pi trigger defined by `agent-handoff-pi` SHALL run when a Pi agent settles. It SHALL act only on the newest handoff record in the stopping agent's worktree that it has not processed, and SHALL exit without any action when there is no such record, no `loop.yaml` for that change, or the stop may not route that record as defined by `agent-handoff-antigravity`.

#### Scenario: Agent stops after an ordinary question
- **WHEN** an agent stops after answering a question and wrote no new handoff record
- **THEN** the hook sends nothing and exits successfully

#### Scenario: Agent stops after recording a handoff
- **WHEN** an agent stops, its hook input has no `fullyIdle` field or has `fullyIdle: true`, a new handoff record exists for a change with a `loop.yaml`, and `agent-handoff-antigravity` allows this stop to route it
- **THEN** the hook routes that record exactly once

#### Scenario: Stop that is not fully idle
- **WHEN** an agent stops with hook input `fullyIdle: false` and a new handoff record exists for a change with a `loop.yaml`
- **THEN** the hook sends nothing, opens nothing, and leaves the record unprocessed

#### Scenario: Pi agent settles after recording a handoff
- **WHEN** a Pi role settles and a new handoff record exists for a change with a `loop.yaml`
- **THEN** the record is routed exactly once, as for Claude Code and Codex

#### Scenario: Antigravity agent stops after recording a handoff
- **WHEN** an Antigravity role stops with `fullyIdle: true`, a new handoff record it wrote exists in the worktree named by the hook input's `cwd`, and the stop is identified as that role's session as defined by `agent-handoff-antigravity`
- **THEN** the record is routed exactly once, as for Claude Code and Codex

### Requirement: Each routing step records the session's actual model
When the hook processes a record, it SHALL append to a routing log in the change directory the record file, the action taken, and the stopping session's identifiers and model as reported by its host, or by the hook input of an attributed stop, at that moment. When neither reports a model, the log SHALL show the role template's model marked as taken from the template. The hook SHALL use `CHIRP_SESSION_ID` as the stopping session's Xirp identifier only outside a herdr pane.

#### Scenario: Model changed during the session
- **WHEN** the user switched the implementer to another model before it stopped
- **THEN** the routing log shows the model in use when that record was processed

#### Scenario: herdr does not report the model
- **WHEN** a herdr reviewer whose template sets `gpt-6.1-sol` stops with hook input that has no `modelName`, and its record is processed
- **THEN** the routing log shows `gpt-6.1-sol` marked as the template model

#### Scenario: Inherited Xirp variable in a herdr pane
- **WHEN** a record is processed in a herdr pane whose environment carries `CHIRP_SESSION_ID` from the shell that started herdr
- **THEN** the routing log does not name that value as the stopping session

#### Scenario: Antigravity reports its model
- **WHEN** an Antigravity reviewer on herdr-app makes the first, non-manual routing attempt of its own record with hook input `modelName: gemini-4-hydrogen-medium` and `conversationId: c-1`
- **THEN** the routing log shows `gemini-4-hydrogen-medium` without the template mark and names `c-1` as the native session

#### Scenario: Retry triggered by another Antigravity session
- **WHEN** delivery of Antigravity session A's record failed, and Antigravity session B in the same worktree stops with `fullyIdle: true`, `conversationId: c-2`, and `modelName: gemini-4-neon-low`, which retries A's record
- **THEN** the routing log and the notice name neither `c-2` nor `gemini-4-neon-low` as the record's session or model; the log shows the stopping session as unknown, B only as the trigger, and the template model with the template mark

#### Scenario: Manual resend
- **WHEN** the user runs `handoff-route --foreground` with hook input that has `conversationId` and `modelName`
- **THEN** the routing log and the notice do not attribute that session or model to the record's author

### Requirement: The hook is installed for supported providers
An installer SHALL register the Stop hook for Claude Code, Codex, and Antigravity idempotently, SHALL install the Pi trigger in Pi's global extension directory idempotently, and SHALL tell the user that Codex requires trusting the new hook once and that Pi and Antigravity sessions opened before installation do not route until they reload or restart. It MUST NOT mark the hook as trusted on the user's behalf.

#### Scenario: Installer runs twice
- **WHEN** the installer is run twice on a machine where no provider had a handoff Stop hook registered
- **THEN** each provider has exactly one registration of the Stop hook
- **AND** Pi's extension directory contains exactly one handoff trigger

#### Scenario: Codex trust is left to the user
- **WHEN** the installer registers the Codex hook
- **THEN** it prints that the hook must be trusted in Codex and does not edit Codex trust state
