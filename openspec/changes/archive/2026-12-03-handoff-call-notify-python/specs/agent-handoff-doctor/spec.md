## ADDED Requirements

### Requirement: Doctor points out a notifier without handoff events
`handoff-doctor` SHALL check the notification hook the handoff hook selects (`HANDOFF_NOTIFY`, else `telegram-notify.py`, else `telegram-notify.sh`). When the selected hook is a shell hook that does not declare handoff event support, it SHALL print a `warn notify` line saying progress notices are skipped and the notification side should be updated by re-running its installer. The line SHALL NOT change the exit status.

#### Scenario: Only an older shell hook is installed
- **WHEN** the selected hook is a shell hook that does not declare handoff events
- **THEN** a `warn notify` line names that hook and says to update the notification installer, and the exit status is unaffected

#### Scenario: Python hook in use
- **WHEN** `HANDOFF_NOTIFY` is not set and `telegram-notify.py` is installed
- **THEN** an `ok notify` line names `telegram-notify.py`

#### Scenario: No notification hook
- **WHEN** the selected hook does not exist
- **THEN** the existing `warn notify` line says notices will not be delivered
