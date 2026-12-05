# Spec Delta

## MODIFIED Requirements

### Requirement: Records are routed by role, status, and verdict
The hook SHALL route an `implement`/`done` record to the reviewer, a `review`/`done`/`changes-required` record within the round limit to the implementer, a `review`/`done`/`pass` record according to the review stage's `next` recorded in the loop, and every `finish` record to the user. Any `blocked` status or verdict SHALL be sent to the user only, whatever the technical verdict. In a design loop (`phase: design`), a `review`/`done`/`pass` record SHALL be sent to the user only.

#### Scenario: Implementation is handed to review
- **WHEN** the newest record is `role: implement`, `status: done`
- **THEN** the reviewer is asked to review the recorded `head`

#### Scenario: Review asks for changes
- **WHEN** the newest record is `verdict: changes-required` and the round limit is not exceeded
- **THEN** the implementer is asked to fix according to the record's `report` path

#### Scenario: Work is blocked
- **WHEN** the newest record has `status: blocked` or `verdict: blocked`
- **THEN** the user is notified and no agent is asked to continue

#### Scenario: Blocked publication keeps the technical verdict from routing
- **WHEN** the newest record is `role: review`, `status: blocked`, `verdict: changes-required`
- **THEN** only the user is notified and the implementer receives no message

#### Scenario: Finish records only inform the user
- **WHEN** the newest record is `role: finish` with `status: done` or `status: blocked`
- **THEN** the user is notified of the outcome and no session is started or messaged

#### Scenario: Design pass goes to the user
- **WHEN** the newest record of a design loop is `role: review`, `status: done`, `verdict: pass`
- **THEN** the user is notified and no session is started or messaged

### Requirement: The round limit stops automatic repair
Before handing a record to the `implement` or `review` stage, the hook SHALL compare that stage's `max_round` recorded in the loop with the round the stage would run: the record's round plus one for `implement`, the record's round for `review`. When that round exceeds `max_round`, the hook SHALL notify the user instead of handing over. A review stage without `max_round` has no limit of its own. The finish stage has no round limit.

#### Scenario: Fourth repair round is not started automatically
- **WHEN** the third review in a loop whose implement stage has `max_round: 3` returns `changes-required`
- **THEN** the user is notified that the round limit was reached and the implementer receives no message

#### Scenario: Repair within the limit
- **WHEN** the second review in that loop returns `changes-required`
- **THEN** the implementer is asked to fix

#### Scenario: Review stage limit
- **WHEN** the review stage has `max_round: 5` and the implementer writes its round 6 record
- **THEN** the user is notified that the review round limit was reached and the reviewer receives no message

### Requirement: Finish follows the configured trigger
On a `review`/`pass` record, the hook SHALL start the finish session from the finish template when the loop's review stage has `next: finish`, and SHALL only notify the user that the review passed and the loop is complete when it has `next: end`. The notice for `next: end` SHALL give the `handoff-finish` and `handoff-cleanup` commands. This applies to an implementation loop; a design loop (`phase: design`) has no finish stage.

#### Scenario: Default waits for the user
- **WHEN** a review passes in a `coding-review-flow` loop
- **THEN** the user is notified that the loop is complete, with the `handoff-finish` and `handoff-cleanup` commands, and no finish session is started

#### Scenario: Automatic finish
- **WHEN** a review passes in a `coding-auto-flow` loop
- **THEN** a finish session is started from the finish template

## ADDED Requirements

### Requirement: A loop started before workflows keeps its settings
A `loop.yaml` that records no workflow SHALL be routed as before: its `max_rounds` (default 3) is the implement stage's round limit, and its `finish.trigger` `auto` means the review stage's `next` is `finish`, otherwise `end`.

#### Scenario: Old loop with automatic finish
- **WHEN** a review passes in a loop whose `loop.yaml` has `finish.trigger: auto` and no workflow
- **THEN** a finish session is started from the finish template

#### Scenario: Old loop round limit
- **WHEN** the third review returns `changes-required` in a loop whose `loop.yaml` has `max_rounds: 3` and no workflow
- **THEN** the user is notified that the round limit was reached
