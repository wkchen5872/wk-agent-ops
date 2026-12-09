## ADDED Requirements

### Requirement: Doctor checks the hosts a start would use
Without a change ID, `handoff-doctor` SHALL decide each role's host as `handoff-start` would for the default workflow in the same session, and SHALL accept `--host <xirp|herdr|herdr-app>` with the meaning it has for `handoff-start`. When no host can be decided for a role, it SHALL print a `fail host` line with the message `handoff-start` gives. With a change ID it SHALL check the hosts recorded in that loop's `loop.yaml`, and `--host` SHALL be refused.

#### Scenario: Doctor in a Herdr app terminal
- **WHEN** no file sets a `host` and `handoff-doctor` runs in a Herdr app terminal
- **THEN** the `host` lines are the Herdr app checks, and no Xirp check is printed

#### Scenario: Doctor with the host option
- **WHEN** `handoff-doctor --host xirp` runs in a Herdr app terminal
- **THEN** the `host` lines are the Xirp checks

#### Scenario: Doctor in a plain terminal with no host
- **WHEN** no file sets a `host` and `handoff-doctor` runs in a terminal outside any host session
- **THEN** it prints a `fail host` line naming `--host` and exits non-zero

#### Scenario: Doctor on a loop
- **WHEN** `handoff-doctor add-export` runs in a Herdr app terminal on a loop that recorded `host: xirp` for every role
- **THEN** the `host` lines are the Xirp checks
