## MODIFIED Requirements

### Requirement: A configured host that is unavailable stops the loop
When a role's host cannot be used — its command is missing, for herdr the selected session's server is not running, or for herdr-app herdr-core or the Herdr app window is not running — the loop SHALL NOT fall back to another host. `handoff-start`, `handoff-set`, and `handoff-finish` SHALL refuse and name what is missing.

#### Scenario: herdr server is not running
- **WHEN** the implement role uses `host: herdr` and the selected herdr session has no running server
- **THEN** `handoff-start` exits non-zero, says the herdr server is not running, and opens no session on any host

#### Scenario: Herdr app is not open
- **WHEN** the implement role uses `host: herdr-app` and the Herdr app window is not running
- **THEN** `handoff-start` exits non-zero, asks the user to open the Herdr app, and opens no session on any host
