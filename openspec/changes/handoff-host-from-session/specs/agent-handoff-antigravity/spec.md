## MODIFIED Requirements

### Requirement: An Antigravity role runs only on a herdr host
An Antigravity role SHALL open only on the `herdr` or `herdr-app` host. When the role's host is decided as `xirp`, from any setting or from the session running the command, the template check SHALL fail with a message naming the role and the hosts it can use, and `handoff-start`, `handoff-set`, and `handoff-finish` SHALL open no session.

#### Scenario: No host set
- **WHEN** no file sets a `host`, the implement template sets `harness: agy`, and the command runs in a Xirp session
- **THEN** `handoff-doctor` prints `fail` for the implement role naming `herdr` and `herdr-app`, and `handoff-start` opens nothing

#### Scenario: herdr-app host
- **WHEN** the implement template sets `harness: agy` and `host: herdr-app`
- **THEN** `handoff-start` opens the implementer as a tab in the Herdr app running `agy`
