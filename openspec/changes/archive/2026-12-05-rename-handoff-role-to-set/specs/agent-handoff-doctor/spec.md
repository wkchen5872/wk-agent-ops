## MODIFIED Requirements

### Requirement: Loop commands refuse on a failed check
`handoff-start`, `handoff-set`, and `handoff-finish` SHALL run the same checks as `handoff-doctor` for the roles they act on before opening a session or writing `loop.yaml`. When any check fails they SHALL print the failing lines, exit non-zero, and change nothing. Warnings SHALL be printed without stopping.

#### Scenario: Start with a failed check
- **WHEN** `handoff-start add-export` runs and the reviewer's harness is not installed
- **THEN** it prints the `fail` line, opens no session, and writes no `loop.yaml`

#### Scenario: Start with only warnings
- **WHEN** the only non-ok result is a `warn notify` line
- **THEN** `handoff-start` prints it and opens the implementer
