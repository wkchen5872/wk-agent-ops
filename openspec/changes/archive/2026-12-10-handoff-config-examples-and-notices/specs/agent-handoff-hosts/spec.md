## MODIFIED Requirements

### Requirement: roles.yaml has no top-level host
The runtime SHALL ignore a top-level `host` in `roles.yaml`: `handoff-start`, for a loop and for a single role with `--role`, opens roles on the host the other rules choose, as if the line were absent. `handoff-doctor` SHALL report it as a setting that is no longer used, naming the `--host` option, the workflow's `host`, and the role's `host`.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: herdr-app` and `handoff-start add-export` runs in a Xirp session with no other host setting
- **THEN** the roles open on Xirp and the command does not refuse the file

#### Scenario: Top-level host and a single role
- **WHEN** the same file is used and `handoff-start --role reviewer --prompt "check"` runs in a Xirp session
- **THEN** the reviewer opens on Xirp and the command does not refuse the file
