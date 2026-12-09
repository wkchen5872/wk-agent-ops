# agent-handoff-role-start Specification

## Purpose

TBD - created by archiving change add-handoff-role-start. Update Purpose after archive.

## Requirements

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

### Requirement: A role started alone gets its instructions and the given prompt
The first message SHALL be the role's `instructions` followed by the `--prompt` text. `--prompt` SHALL add to the instructions and never replace them. When both are empty the command SHALL refuse, since there is nothing to ask the agent.

#### Scenario: Both given
- **WHEN** the role's instructions are `Review only; do not edit.` and `--prompt "check docs/x.md"` is given
- **THEN** the agent's first message is the instructions followed by `check docs/x.md`

#### Scenario: Only instructions
- **WHEN** the role has instructions and no `--prompt` is given
- **THEN** the agent's first message is the instructions

#### Scenario: Nothing to send
- **WHEN** the role has no instructions and no `--prompt` is given
- **THEN** the command exits non-zero saying to add `--prompt` or instructions, and opens nothing

### Requirement: --role cannot be combined with loop options
`--role` SHALL be refused together with `--workflow`, `--set`, `--session`, `--worktree`, or `--name`, each before anything opens and naming the two options. The removed options `--impl`, `--review`, and `--reviewer-session` SHALL be refused with `--role` as they are without it, naming their replacement. `--prompt` SHALL be refused when neither `--role` nor `--name` is given, naming both.

#### Scenario: Role and workflow
- **WHEN** `handoff-start add-export --role reviewer --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming `--role` and `--workflow` and opens nothing

#### Scenario: Prompt without role
- **WHEN** `handoff-start add-export --prompt "be quick"` runs
- **THEN** it exits non-zero saying `--prompt` needs `--role` or `--name` and starts no loop

#### Scenario: Role and name
- **WHEN** `handoff-start --role reviewer --name fix-readme --prompt "review"` runs
- **THEN** it exits non-zero naming `--role` and `--name` and opens nothing

#### Scenario: Role and a stage override
- **WHEN** `handoff-start --role reviewer --set review=codex:gpt-6.2-sol:high` or `handoff-start --role reviewer --session review=abc` runs
- **THEN** it exits non-zero naming `--role` and the other option, and opens nothing

### Requirement: A role started alone keeps or refuses its launch settings
Before a worktree or session is created, `handoff-start --role` SHALL refuse a role that sets `profile`, saying a profile is not supported when a role is started alone, and SHALL check a Pi role's provider, model, and declared `billing` against the actual credential as `agent-handoff-pi` specifies, refusing when they do not match or cannot be checked.

#### Scenario: Codex role with a profile
- **WHEN** the role sets `harness: codex` and `profile: handoff-net`
- **THEN** the command exits non-zero naming `profile`, and no worktree or session is created

#### Scenario: Pi role whose billing matches
- **WHEN** the role sets `harness: pi`, `provider: openai-codex`, `model: gpt-6.2-sol`, `billing: subscription`, and Pi's credential for that provider is a subscription
- **THEN** the agent is opened on `openai-codex/gpt-6.2-sol`

#### Scenario: Pi role whose billing does not match
- **WHEN** the role declares `billing: subscription` and Pi's credential for that provider is an API key, or Pi cannot be asked
- **THEN** the command exits non-zero naming the role and the mismatch, and no worktree or session is created
