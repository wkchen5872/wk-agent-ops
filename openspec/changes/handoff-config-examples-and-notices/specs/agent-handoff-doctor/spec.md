## ADDED Requirements

### Requirement: Doctor checks the configuration files alone
`handoff-doctor --config` SHALL check only `workflows.yaml` and `roles.yaml` of the main worktree, with the rules `handoff-start` applies to their content, and SHALL NOT check hosts, harness commands, or notifications. For each file that has a problem it SHALL print one `fail config` line giving the first problem found in that file, and `ok config` when it printed no `fail` or `warn` line. It SHALL exit 1 when it printed a `fail config` line and 0 otherwise.

#### Scenario: Unedited example files
- **WHEN** both files are copies of the examples and `handoff-doctor --config` runs in a plain terminal
- **THEN** it prints `ok config` and exits zero

#### Scenario: Two stages without a prompt
- **WHEN** two stages of one workflow have no `prompt` and `handoff-doctor --config` runs
- **THEN** it prints one `fail config` line naming the workflow and the first of the two stages, and exits 1

#### Scenario: Problems in both files
- **WHEN** `roles.yaml` sets `max_rounds` and a stage of `workflows.yaml` has no `prompt`
- **THEN** it prints two `fail config` lines, one for each file, and exits 1

### Requirement: The configuration check covers the roles that workflows name
Once `workflows.yaml` is valid, `handoff-doctor --config` SHALL treat as a problem of `roles.yaml` a role that a stage of any workflow names and that is undefined, lacks a required field, or sets a value the runtime refuses. It SHALL NOT check roles that no workflow names.

#### Scenario: Role a workflow names lacks a field
- **WHEN** `engineer` has no `model` and a workflow stage names `engineer`
- **THEN** it prints a `fail config` line naming `engineer` and `model`, and exits 1

#### Scenario: Role no workflow names
- **WHEN** a role that no workflow stage names has no `model`
- **THEN** it prints `ok config` and exits zero

#### Scenario: Worktree of the design review role
- **WHEN** `design_review` sets `worktree: shared`, as the example does
- **THEN** it prints no line about it; with `worktree: new` it prints a `fail config` line naming `design_review`

### Requirement: Doctor refuses --config with another selection
`handoff-doctor` SHALL refuse `--config` given with a change id or `--host`, exiting non-zero with a usage message and printing no `config` line.

#### Scenario: With a change id
- **WHEN** `handoff-doctor add-export --config` runs
- **THEN** it exits non-zero with a usage message and prints no `config` line

### Requirement: Doctor reports settings that are no longer used
`handoff-doctor`, with or without `--config`, SHALL print a `warn` line for each setting in `roles.yaml` that the runtime no longer uses, naming the setting and saying it can be deleted. Such a setting SHALL NOT make any check fail.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: xirp` and is otherwise valid, and `handoff-doctor --config` runs
- **THEN** it prints a `warn config` line naming the top-level `host` and exits zero
