## MODIFIED Requirements

### Requirement: Templates define how each role is opened
Each of the `implement`, `review`, and `finish` templates SHALL define the harness (`claude`, `codex`, `pi`, or `agy`), model, effort, session name pattern, and prompt; a `pi` template SHALL also define `provider` and `billing` as specified by `agent-handoff-pi`, and an `agy` template SHALL use a host allowed by `agent-handoff-antigravity`.

#### Scenario: Template omits model or effort
- **WHEN** a template does not set both model and effort
- **THEN** the command refuses to open that role and names the missing field

#### Scenario: Unknown worktree mode
- **WHEN** the review template sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

#### Scenario: Unknown harness
- **WHEN** a template sets `harness: gemini`
- **THEN** `handoff-start` exits non-zero, names the allowed values `claude`, `codex`, `pi`, and `agy`, and opens nothing

#### Scenario: Antigravity in every role
- **WHEN** the `implement`, `review`, and `finish` templates each set `harness: agy` with `host: herdr-app`
- **THEN** `handoff-doctor` reports all three roles as `ok` and `handoff-start` opens the implementer running `agy`

### Requirement: An override that changes the tool also changes its skill call and session name
When an override from `handoff-start` or `handoff-role` sets a tool different from the template's, the role's prompt SHALL start with the new tool's skill call syntax — `/<skill>` for Claude Code, `$<skill>` for Codex, `/skill:<skill>` for Pi, `/<skill>` for Antigravity — when it started with a skill call, and a session name that starts with the old tool's name SHALL start with the new tool's name.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the review template is `codex` with prompt `$change-impl-review {change}…` and name `codex - review - {change}`, and `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds prompt `/skill:change-impl-review {change}…` and name `pi - review - {change}`

#### Scenario: Codex review overridden with Antigravity at start
- **WHEN** the review template is `codex` with prompt `$change-impl-review {change}…` and name `codex - review - {change}`, the review host is `herdr-app`, and `handoff-start add-export --review agy:gemini-4-neon-high:high` runs
- **THEN** `loop.yaml` holds prompt `/change-impl-review {change}…` and name `agy - review - {change}`

#### Scenario: Same tool keeps its prompt
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged
