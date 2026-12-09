## ADDED Requirements

### Requirement: Handoff example files are refreshed beside the project's own
The installer SHALL write `roles.example.yaml`, `workflows.example.yaml`, and `afk-orchestrator.example.md` into `.agent-handoff/` of the target repository's main worktree on every run, replacing earlier copies. It MUST NOT modify `roles.yaml`, `workflows.yaml`, or `afk-orchestrator.md` when they exist.

#### Scenario: Examples replace earlier copies
- **WHEN** `.agent-handoff/roles.example.yaml` exists with other content and the installer runs
- **THEN** the file equals the shipped example

#### Scenario: Project files stay as edited
- **WHEN** `roles.yaml`, `workflows.yaml`, and `afk-orchestrator.md` exist with user edits and the installer runs
- **THEN** the three files are unchanged and the three example files are present beside them

### Requirement: The installer reports the runtime's check of the handoff configuration
After installing, the installer SHALL run the installed runtime's `handoff-doctor --config` in the main worktree and print its `fail` and `warn` lines. With a `fail` line it SHALL name the example files and exit with status 2, after everything else is installed; status 1 stays the status of a failed installation. With only `warn` lines or none it SHALL exit zero. When no installed runtime supports `--config`, it SHALL skip the check and keep its exit status.

#### Scenario: Configuration that must change
- **WHEN** `roles.yaml` sets `max_rounds` and the installer runs with a current runtime
- **THEN** the skills and example files are installed, the output names `max_rounds` and `.agent-handoff/roles.example.yaml`, and the installer exits with status 2

#### Scenario: Setting no longer used
- **WHEN** `roles.yaml` has a top-level `host` and is otherwise valid, and the installer runs
- **THEN** the output says the top-level `host` is no longer used, `roles.yaml` is unchanged, and the installer exits zero

#### Scenario: Valid configuration
- **WHEN** the configuration files are unedited copies of the examples and the installer runs
- **THEN** it prints no `fail` or `warn` line about them and exits zero

#### Scenario: Runtime without the check
- **WHEN** the installed runtime does not accept `handoff-doctor --config`
- **THEN** the installer prints its runtime upgrade notice, does not check the configuration files, and exits zero

## REMOVED Requirements

### Requirement: Role prompts that name the earlier review skill are reported
**Reason**: A role no longer sets `prompt`; the runtime refuses it and `handoff-doctor --config` reports it.
**Migration**: Read the `fail` lines the installer prints from `handoff-doctor --config`.

### Requirement: Review prompts that lack what a loop round needs are reported
**Reason**: A role no longer sets `prompt`; the runtime refuses it and `handoff-doctor --config` reports it.
**Migration**: Read the `fail` lines the installer prints from `handoff-doctor --config`.
