# Spec Delta

## MODIFIED Requirements

### Requirement: Doctor covers base, host, harness, role, and notify checks
`base` SHALL check git, jq, Python 3.9 or later as `python3`, the main worktree, and that `roles.yaml` exists and can be read. `host` SHALL check each host in use: for `xirp` its command and the Xirp project; for `herdr` its command and the chosen session's server. `harness` SHALL check each role's command, show its version, and check its trigger is installed. `role` SHALL check template fields and every Pi role's model, credential, billing, and trust. `notify` SHALL check the notifier.

#### Scenario: Xirp project is not registered
- **WHEN** a role uses `host: xirp` and the main worktree is not a registered Xirp project
- **THEN** a `fail host` line says so and shows how to register it

#### Scenario: Pi role model is not available
- **WHEN** a Pi role names a model its provider does not list
- **THEN** a `fail role` line names the role, provider, and model

#### Scenario: Python is ready
- **WHEN** `python3` on `PATH` reports version 3.9 or later
- **THEN** an `ok base` line shows the Python version

#### Scenario: Python is missing
- **WHEN** no `python3` command is on `PATH`
- **THEN** `handoff-doctor` prints a `fail base` line that names Python 3.9 or later as required, and exits non-zero

#### Scenario: Python cannot run
- **WHEN** `python3` is on `PATH` but exits non-zero or prints no version when asked for its version
- **THEN** `handoff-doctor` prints a `fail base` line that names Python 3.9 or later as required, and exits non-zero

#### Scenario: Python is too old
- **WHEN** `python3` on `PATH` reports version 3.8
- **THEN** `handoff-doctor` prints a `fail base` line that shows the found version and names Python 3.9 or later as required, and exits non-zero

#### Scenario: Start without a usable Python
- **WHEN** `handoff-start add-export` runs and `python3` is missing, cannot run, or is older than 3.9
- **THEN** it prints the `fail base` line, opens no session, creates no worktree, and writes no `loop.yaml`
