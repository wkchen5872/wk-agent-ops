# Spec Delta

## MODIFIED Requirements

### Requirement: Routing is idempotent and fails silently
The hook SHALL record which handoff records it has processed and MUST NOT send a second message for the same record. Any error SHALL end the hook with success status and without affecting the agent. When the command of the host a record would be routed through is not installed, the hook SHALL do nothing for that record. When no `python3` of version 3.9 or later is available, the hook SHALL do nothing and SHALL NOT mark any record as processed.

#### Scenario: Agent stops twice after one record
- **WHEN** an agent stops again without writing a new record
- **THEN** no message is sent for the already processed record

#### Scenario: Xirp is not installed
- **WHEN** the hook runs for an `xirp` loop on a machine without the `xirp` command
- **THEN** it exits successfully without sending anything

#### Scenario: herdr loop on a machine without Xirp
- **WHEN** the hook runs for a loop whose roles all use `host: herdr` on a machine without the `xirp` command
- **THEN** it routes the record through herdr

#### Scenario: Python is not usable when an agent stops
- **WHEN** an agent stops after recording a handoff and `python3` is missing or older than 3.9
- **THEN** the hook sends nothing, leaves the record unprocessed, and exits successfully

#### Scenario: Routing resumes once Python is usable
- **WHEN** a record was left unprocessed because Python was not usable, and the agent stops again after `python3` 3.9 or later is available
- **THEN** the hook routes that record
