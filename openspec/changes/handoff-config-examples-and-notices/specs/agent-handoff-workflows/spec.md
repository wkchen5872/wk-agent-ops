## MODIFIED Requirements

### Requirement: The installer creates workflows.yaml when it is missing
The project installer SHALL copy the skill's `workflows.example.yaml` to `.agent-handoff/workflows.yaml` in the main worktree when that path does not exist, under the same conditions as it creates `roles.yaml`, and SHALL report the created file. It SHALL NOT change an existing file. What an existing file must change is reported by the installed runtime's `handoff-doctor --config`, which the installer relays.

#### Scenario: New repository
- **WHEN** the project installer runs in a repository without `.agent-handoff/workflows.yaml`
- **THEN** the file exists afterwards with the same content as the installed `workflows.example.yaml`

#### Scenario: Existing file is kept
- **WHEN** the project installer runs in a repository whose `workflows.yaml` the user edited
- **THEN** the file's content is unchanged

#### Scenario: Existing file has a stage without a prompt
- **WHEN** the project installer runs with a runtime that supports `handoff-doctor --config`, in a repository whose `workflows.yaml` has a stage without a `prompt`
- **THEN** it relays the `fail config` line naming the workflow and the stage, changes nothing in the file, finishes the installation, and exits with status 2

#### Scenario: Stage without a prompt and an earlier runtime
- **WHEN** the same repository is installed with a runtime that does not support `handoff-doctor --config`
- **THEN** the installer prints its runtime upgrade notice, says the configuration files were not checked, and exits zero
