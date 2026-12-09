## ADDED Requirements

### Requirement: Doctor checks the configuration files alone
`handoff-doctor --config` SHALL check only `roles.yaml` and `workflows.yaml` of the main worktree, without checking hosts, harnesses, or notifications. It SHALL print a `fail config` line for each problem that makes `handoff-start` refuse, a `warn config` line for each setting that is no longer used, and `ok config` when there is neither. It SHALL exit non-zero only when it printed a `fail` line. It SHALL refuse `--host` or a change id beside `--config`.

#### Scenario: Unedited example files
- **WHEN** both files are copies of the examples and `handoff-doctor --config` runs in a plain terminal
- **THEN** it prints `ok config` and exits zero

#### Scenario: Stage without a prompt
- **WHEN** a stage of `workflows.yaml` has no `prompt` and `handoff-doctor --config` runs
- **THEN** it prints a `fail config` line naming the workflow and the stage, and exits non-zero

#### Scenario: Problems in both files
- **WHEN** `roles.yaml` sets `max_rounds` and `workflows.yaml` names a role `roles.yaml` does not define
- **THEN** it prints one `fail config` line for each and exits non-zero

#### Scenario: With a change id
- **WHEN** `handoff-doctor add-export --config` runs
- **THEN** it exits non-zero with a usage message and checks nothing

### Requirement: Doctor reports settings that are no longer used
`handoff-doctor`, with or without `--config`, SHALL print a `warn` line for each setting in `roles.yaml` that the runtime no longer uses, naming the setting and saying it can be deleted. Such a setting SHALL NOT make any check fail.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: xirp` and is otherwise valid, and `handoff-doctor --config` runs
- **THEN** it prints a `warn config` line naming the top-level `host` and exits zero
