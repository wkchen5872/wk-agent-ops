# Spec Delta

## MODIFIED Requirements

### Requirement: A record that stops for the user is processed once
A record whose outcome is a stop for the user — a `blocked` status, the round limit, any `finish` record, a passing review that waits for `handoff-finish`, a worktree that is not clean or not at the recorded head, or an unreadable record — SHALL be marked as processed after the user was notified. Later hook runs MUST NOT notify or route it again. Only a failed delivery or a failed attempt to open a session or prepare the review worktree SHALL leave a record unprocessed for retry.

#### Scenario: Pass that waits for the user
- **WHEN** a passing review with the finish trigger `ask` is processed and the agent later stops again without a new record
- **THEN** the record is already marked as processed and nothing is sent

#### Scenario: Blocked record
- **WHEN** a `blocked` record is processed twice
- **THEN** the second run does nothing

#### Scenario: Reviewer session cannot be opened
- **WHEN** the first review session cannot be opened for an `implement`/`done` record
- **THEN** the record stays unprocessed and a later run tries to open the reviewer again

## ADDED Requirements

### Requirement: Records are routed by role and status
The hook SHALL route an `implement`/`done` record to the reviewer, a `review`/`failure` record within the round limit to the implementer, a `review`/`done` record according to the review stage's `next` recorded in the loop, and every `finish` record to no role. A `blocked` record SHALL be handed to no role; the user is notified. In a design loop (`phase: design`), a `review`/`done` record SHALL be handed to no role: the user is notified, and the starter is told only as the workflow's `end` says.

#### Scenario: Implementation is handed to review
- **WHEN** the newest record is `role: implement`, `status: done`
- **THEN** the reviewer is asked to review the recorded `head`

#### Scenario: Review asks for changes
- **WHEN** the newest record is `role: review`, `status: failure` and the round limit is not exceeded
- **THEN** the implementer is asked to fix according to the record's `report` path

#### Scenario: Review passes
- **WHEN** the newest record is `role: review`, `status: done` in a loop whose review stage has `next: finish`
- **THEN** the finish session is opened

#### Scenario: Work is blocked
- **WHEN** the newest record has `status: blocked`
- **THEN** the user is notified and no agent is asked to continue

#### Scenario: Blocked review hands nothing back
- **WHEN** the newest record is `role: review`, `status: blocked` and its note says the review found problems
- **THEN** the user is notified and the implementer receives no message

#### Scenario: Finish records only inform the user
- **WHEN** the newest record is `role: finish` with `status: done` or `status: blocked`
- **THEN** the user is notified of the outcome, no role's session is started or messaged, and the starter receives a report only as the workflow's `end` (done) or the finish stage's `blocked` (blocked) says

#### Scenario: Design pass goes to the user
- **WHEN** the newest record of a design loop is `role: review`, `status: done`
- **THEN** the user is notified and no role is opened or asked to continue

#### Scenario: Design pass with the built-in workflow
- **WHEN** a design review of a loop started with `--workflow design-review-flow` records `status: done`
- **THEN** the user receives the pass notice and the author session, as the loop's starter, receives one report

#### Scenario: Design pass that tells only the user
- **WHEN** a design loop whose workflow sets no `end` records a passing review
- **THEN** only the user is notified

### Requirement: The previous report is the newest one a review recorded
When a message or prompt names the previous round's report, it SHALL name the report of the newest `review` record that has a `report`. A `review` record without a `report` SHALL be skipped, and when no `review` record has one the message SHALL name no previous report.

#### Scenario: Passing review recorded no report
- **WHEN** round 1's review recorded `status: failure` with a report, round 2's review recorded `status: done` without one, and a reviewer is asked for round 3
- **THEN** the request names the round 1 report as the previous report

#### Scenario: No review recorded a report
- **WHEN** the only review record of a loop has no `report` and the reviewer is asked for the next round
- **THEN** the request names no previous report

## REMOVED Requirements

### Requirement: Records are routed by role, status, and verdict
**Reason**: Records no longer carry a verdict; routing reads the role and the single `status`.
**Migration**: See "Records are routed by role and status". A `review`/`failure` record is routed as a `changes-required` review was, and a `review`/`done` record as a passing review was.
