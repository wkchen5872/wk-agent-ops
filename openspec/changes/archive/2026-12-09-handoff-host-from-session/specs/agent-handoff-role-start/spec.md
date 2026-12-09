## MODIFIED Requirements

### Requirement: handoff-start can open one role without a loop
`handoff-start [<branch>] --role <role> [--prompt <text>] [--host <host>]` SHALL open one agent from the `roles.yaml` section `<role>` with that role's tool, model, and effort, using the launcher `agent-start` uses. The host SHALL be the first of `--host`, the role's `host`, and the session's host; with none the command SHALL exit non-zero naming `--host`. It SHALL NOT need an OpenSpec change, write `loop.yaml` or a handoff record, register a starter, or route anything when the agent stops.

#### Scenario: Role with a branch
- **WHEN** `handoff-start fix-typo --role reviewer` runs and `roles.yaml` defines `reviewer` as Codex `gpt-6.2-sol` at `high`
- **THEN** one Codex agent on `gpt-6.2-sol` at `high` is opened in the worktree of the branch that `agent-start` resolves `fix-typo` to, and no `.agent-handoff/fix-typo/` directory is created

#### Scenario: Role without a branch
- **WHEN** `handoff-start --role meeting-helper --prompt "summarise notes/1205.md"` runs
- **THEN** one agent is opened in the current directory, no branch or worktree changes, and no loop is recorded

#### Scenario: Unknown role
- **WHEN** `--role helper` is given and `roles.yaml` has no `helper` section
- **THEN** the command exits non-zero, lists the defined roles, and opens nothing

#### Scenario: Role opens on the session's host
- **WHEN** the `reviewer` role sets no `host` and `handoff-start --role reviewer` runs in a Herdr app terminal
- **THEN** the agent opens through the Herdr app

#### Scenario: Role with the host option
- **WHEN** the `reviewer` role sets `host: xirp` and `handoff-start --role reviewer --host herdr` runs
- **THEN** the agent opens through herdr

#### Scenario: Role in a plain terminal with no host
- **WHEN** the `reviewer` role sets no `host` and `handoff-start --role reviewer` runs in a terminal outside any host session
- **THEN** the command exits non-zero, names `--host`, and opens nothing
