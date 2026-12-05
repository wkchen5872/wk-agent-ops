## ADDED Requirements

### Requirement: Routing tells the starter when a stage says so
When a record makes the loop wait for the user (a stop, or a handoff that could not be delivered), the stage of the record's role has `blocked: starter`, and the loop has a starter, routing SHALL send one message to the starter session through its host. Routing SHALL send it where it sends the user's notice, at most once per record. A handoff delivered to the next role SHALL NOT message the starter.

#### Scenario: Blocked implementer
- **WHEN** the implementer writes a `blocked` record, the implement stage has `blocked: starter`, and the loop's starter is terminal `t2f`
- **THEN** `t2f` receives one message naming the change and the note, and the routing log records the starter delivery

#### Scenario: Round limit
- **WHEN** a review returns `changes-required` at the implement stage's round limit and the review stage has `blocked: starter`
- **THEN** the starter receives one message that the round limit was reached

#### Scenario: Undelivered handoff
- **WHEN** an implement record cannot be delivered to the reviewer and the implement stage has `blocked: starter`
- **THEN** the starter receives one message with the first notice the user gets for that record

#### Scenario: Handoff delivered
- **WHEN** an implement record is handed to the reviewer
- **THEN** the starter receives nothing

#### Scenario: Stage says user
- **WHEN** the record's stage has `blocked: user`
- **THEN** the starter receives nothing

### Requirement: Routing tells the starter when the loop completes
When a record completes the loop (a passing review that goes to `end`, or `finish`/`done`), the workflow has `end: starter`, and the loop has a starter, routing SHALL send one message to the starter session, where it sends the user's notice and at most once per record. Stage `blocked` values SHALL NOT affect it.

#### Scenario: Loop completes
- **WHEN** a passing review ends a `coding-review-flow` loop, or a `finish`/`done` record ends a `coding-auto-flow` loop, and the workflow has `end: starter`
- **THEN** the starter receives one message that the loop is complete

#### Scenario: Completion with end set to user
- **WHEN** a loop completes, its workflow has `end: user`, and its stages have `blocked: starter`
- **THEN** the starter receives nothing

### Requirement: The starter message says what the user's notice says
The starter message SHALL name the change, say what happened and what comes next in the words of the user's notice, give the loop directory, and state that it is a report from the loop that session started.

#### Scenario: Message content
- **WHEN** a blocked implement record of change `add-export` with note `needs a decision on D7` messages the starter
- **THEN** the message contains `add-export`, the note, the next step, and the loop directory path

### Requirement: The starter message never replaces or delays the user's notice
The user's notice SHALL be sent for every record exactly as without a starter. A starter message that cannot be delivered (the session is busy, closed, or runs another program) SHALL be recorded in the routing log and SHALL NOT be retried, SHALL NOT change whether the record counts as processed, and SHALL NOT reach the caller as an error. Routing SHALL NOT open a session for the starter.

#### Scenario: Starter is busy
- **WHEN** the starter session is working when a record is blocked
- **THEN** the user is notified, the routing log records that the starter was not messaged, and the record is processed once as before

#### Scenario: Starter session was closed
- **WHEN** the starter session no longer exists
- **THEN** the user is notified, no session is opened, and routing ends normally

#### Scenario: Loop started before this change
- **WHEN** a loop whose `loop.yaml` has no starter, no stage `blocked`, and no `end` routes a blocked record or completes
- **THEN** only the user is notified
