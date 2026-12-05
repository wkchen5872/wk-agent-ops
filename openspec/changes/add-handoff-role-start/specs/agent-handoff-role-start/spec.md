## ADDED Requirements

### Requirement: handoff-start can open one role without a loop
`handoff-start [<branch>] --role <role> [--prompt <text>]` SHALL open one agent from the `roles.yaml` section `<role>` with that role's tool, model, and effort, through the role's host, using the launcher `agent-start` uses. It SHALL NOT need an OpenSpec change, and SHALL NOT write `loop.yaml` or a handoff record, register a starter, or route anything when the agent stops.

#### Scenario: Role with a branch
- **WHEN** `handoff-start fix-typo --role reviewer` runs and `roles.yaml` defines `reviewer` as Codex `gpt-6.2-sol` at `high`
- **THEN** one Codex agent on `gpt-6.2-sol` at `high` is opened in the worktree of the branch that `agent-start` resolves `fix-typo` to, and no `.agent-handoff/fix-typo/` directory is created

#### Scenario: Role without a branch
- **WHEN** `handoff-start --role meeting-helper --prompt "summarise notes/1205.md"` runs
- **THEN** one agent is opened in the current directory, no branch or worktree changes, and no loop is recorded

#### Scenario: Unknown role
- **WHEN** `--role helper` is given and `roles.yaml` has no `helper` section
- **THEN** the command exits non-zero, lists the defined roles, and opens nothing

#### Scenario: Pi role
- **WHEN** the role sets `harness: pi`, `provider: openai-codex`, and `model: gpt-6.2-sol`
- **THEN** the agent is opened on `openai-codex/gpt-6.2-sol`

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
`--role` SHALL be refused together with `--workflow`, `--design`, `--impl`, `--review`, `--worktree`, or `--reviewer-session`, and `--prompt` SHALL be refused without `--role`, each before anything opens and naming the two options.

#### Scenario: Role and workflow
- **WHEN** `handoff-start add-export --role reviewer --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming `--role` and `--workflow` and opens nothing

#### Scenario: Prompt without role
- **WHEN** `handoff-start add-export --prompt "be quick"` runs
- **THEN** it exits non-zero saying `--prompt` needs `--role` and starts no loop
