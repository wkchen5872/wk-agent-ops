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

### Requirement: The configuration check refuses moved and removed settings in any role
`handoff-doctor --config` SHALL treat as a problem of `roles.yaml` a setting that moved or was removed, in any role whether or not a workflow names it: `max_rounds`, a role's `trigger` or `prompt`, and `worktree` outside `design_review`.

#### Scenario: Removed setting in a role no workflow names
- **WHEN** a role that no workflow stage names sets `prompt`
- **THEN** it prints a `fail config` line naming that role and `prompt`, and exits 1

### Requirement: The configuration check covers what starting each workflow would refuse
Once `workflows.yaml` is valid, `handoff-doctor --config` SHALL report as a problem of `roles.yaml`, for each workflow, what starting it would refuse from the two files alone: a role a stage names that is undefined, lacks a required field, or sets a refused value, and two Pi roles sharing one worktree. It SHALL NOT report missing fields of a role no workflow names.

#### Scenario: Role a workflow names lacks a field
- **WHEN** `engineer` has no `model` and a workflow stage names `engineer`
- **THEN** it prints a `fail config` line naming `engineer` and `model`, and exits 1

#### Scenario: Role no workflow names
- **WHEN** a role that no workflow stage names has no `model`
- **THEN** it prints `ok config` and exits zero

#### Scenario: Two Pi stages in one worktree
- **WHEN** two stages of a workflow name Pi roles and neither sets `worktree: new`
- **THEN** it prints a `fail config` line naming the workflow; with `worktree: new` on the later stage it prints no line about it

#### Scenario: Worktree of the design review role
- **WHEN** `design_review` sets `worktree: shared`, as the example does
- **THEN** it prints no line about it; with `worktree: new` it prints a `fail config` line naming `design_review`

### Requirement: Doctor refuses --config with another selection
`handoff-doctor` SHALL refuse `--config` given with a change id or `--host`, exiting non-zero with a message that names `--config` and printing no `config` line.

#### Scenario: With a change id
- **WHEN** `handoff-doctor add-export --config` runs
- **THEN** it exits non-zero, its message names `--config`, and it prints no `config` line

#### Scenario: With a host
- **WHEN** `handoff-doctor --config --host xirp` runs
- **THEN** it exits non-zero, its message names `--config` and does not call it a change id, and it prints no `config` line

### Requirement: Doctor reports settings that are no longer used
`handoff-doctor`, with or without `--config`, SHALL print a `warn` line for each setting in `roles.yaml` that the runtime no longer uses, naming the setting and saying it can be deleted. Such a setting SHALL NOT make any check fail.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: xirp` and is otherwise valid, and `handoff-doctor --config` runs
- **THEN** it prints a `warn config` line naming the top-level `host` and exits zero
