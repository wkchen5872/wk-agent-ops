## MODIFIED Requirements

### Requirement: roles.yaml has no top-level host
The runtime SHALL ignore a top-level `host` in `roles.yaml`: a loop's roles open on the host the other rules choose, as if the line were absent. `handoff-doctor` SHALL report it as a setting that is no longer used, naming the `--host` option, the workflow's `host`, and the role's `host`.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: herdr-app` and `handoff-start add-export` runs in a Xirp session with no other host setting
- **THEN** the roles open on Xirp and the command does not refuse the file
