## MODIFIED Requirements

### Requirement: Notices reach the user during a mixed deployment
The handoff hook SHALL use the notification hook named by a non-empty `HANDOFF_NOTIFY`; otherwise `telegram-notify.py` when installed, else `telegram-notify.sh`. It SHALL run a `.py` hook with Python and send it handoff events. A shell hook SHALL get handoff events only when it declares support for them, deciding from that hook itself; one that does not SHALL get attention notices through the previous generic path and no progress notices.

#### Scenario: New handoff hook with an older notification hook
- **WHEN** only a shell notification hook without handoff event support is installed and a review passes with the finish trigger `ask`
- **THEN** the user receives the notice to run `handoff-finish <change-id>` through the generic notification path

#### Scenario: Blocked record with an older notification hook
- **WHEN** only a shell notification hook without handoff event support is installed and a record is `blocked`
- **THEN** the user receives the blocked notice through the generic notification path

#### Scenario: Progress with an older notification hook
- **WHEN** only a shell notification hook without handoff event support is installed and an `implement`/`done` record is routed
- **THEN** routing happens as usual and no progress notice is sent

#### Scenario: Notification hook rolled back
- **WHEN** the Python notification hook is removed and the shell hook is replaced by a version without handoff events while the new handoff hook stays installed
- **THEN** attention notices are still delivered through the generic notification path

#### Scenario: Rollback leaves newer data files behind
- **WHEN** the same rollback leaves the newer event table and templates in place, and a review passes with the finish trigger `ask`
- **THEN** the handoff hook uses the generic notification path and the user receives the notice

#### Scenario: Blocked record after such a rollback
- **WHEN** the same rolled-back state holds and a record is `blocked`
- **THEN** the user receives the blocked notice through the generic notification path

#### Scenario: Python notification hook without the shell hook
- **WHEN** `HANDOFF_NOTIFY` is not set, `telegram-notify.py` is installed, `telegram-notify.sh` is absent, and an `implement`/`done` record is routed
- **THEN** the user receives the implementation notice as a handoff event

#### Scenario: Attention through the Python notification hook
- **WHEN** `HANDOFF_NOTIFY` is not set, `telegram-notify.py` is installed, `telegram-notify.sh` is absent, and a review passes with the finish trigger `ask`
- **THEN** the user receives the handoff attention notice telling them to run `handoff-finish <change-id>`

#### Scenario: Both notification hooks installed
- **WHEN** `HANDOFF_NOTIFY` is not set, both `telegram-notify.py` and `telegram-notify.sh` are installed, and a record is routed
- **THEN** the handoff hook runs only `telegram-notify.py`

#### Scenario: Override wins over the default hooks
- **WHEN** `HANDOFF_NOTIFY` names a shell hook and both default hooks are installed
- **THEN** the handoff hook runs only the hook named by `HANDOFF_NOTIFY`
