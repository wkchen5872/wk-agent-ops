# Spec Delta

## MODIFIED Requirements

### Requirement: Each handoff step produces a notification kind
When the routing hook processes a handoff record, it SHALL notify the user with one of four kinds: implementation handed over, review result, finish completed, or attention needed. An `implement`/`done` record SHALL produce the first, a `review`/`failure` record (changes required) or a `review`/`done` record (pass) the second, and a `finish`/`done` record the third.

#### Scenario: Implementer hands over
- **WHEN** an `implement`/`done` record is routed to the reviewer
- **THEN** the user receives an implementation notification naming the change and the round

#### Scenario: Review asks for changes
- **WHEN** a `review`/`failure` record is routed to the implementer
- **THEN** the user receives a review notification saying round N needs changes

#### Scenario: Review passes
- **WHEN** a `review`/`done` record opens the finish session
- **THEN** the user receives a review notification saying round N passed

#### Scenario: Finish completes
- **WHEN** a `finish`/`done` record is processed
- **THEN** the user receives a finish notification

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
