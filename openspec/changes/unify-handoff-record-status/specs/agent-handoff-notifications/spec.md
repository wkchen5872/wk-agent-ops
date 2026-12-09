# Spec Delta

## MODIFIED Requirements

### Requirement: Notices that need the user cannot be switched off
The hook SHALL send an attention notification, whatever the three switches say, when the loop cannot continue without the user: a `blocked` status, the round limit, a worktree that is not clean or not at the recorded head, a reviewer or review worktree that cannot be opened or moved, a handoff message that could not be delivered, an unreadable record, a refused or stopped finish, and a passing review that waits for the user to run `handoff-finish`.

#### Scenario: Pass waits for the user
- **WHEN** a review passes, the finish trigger is `ask`, and `NOTIFY_HANDOFF_REVIEW=false`
- **THEN** the user still receives a notification telling them to run `handoff-finish <change-id>`

#### Scenario: Review is blocked
- **WHEN** a review record has `status: blocked` and all three switches are off
- **THEN** the user receives an attention notification with the record's note

#### Scenario: Round limit reached
- **WHEN** the review that reaches `max_rounds` records `status: failure`
- **THEN** the user receives an attention notification and the implementer receives no message

#### Scenario: Pass with automatic finish
- **WHEN** a review passes, the finish trigger is `auto`, and `NOTIFY_HANDOFF_REVIEW=false`
- **THEN** the finish session is opened and no review notification is sent
