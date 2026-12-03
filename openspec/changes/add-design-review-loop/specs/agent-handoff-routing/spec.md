# Spec Delta

## MODIFIED Requirements

### Requirement: Records are routed by role, status, and verdict
The hook SHALL route an `implement`/`done` record to the reviewer, a `review`/`done`/`changes-required` record within the round limit to the implementer, a `review`/`done`/`pass` record according to the finish trigger, and every `finish` record to the user. Any `blocked` status or verdict SHALL be sent to the user only, whatever the technical verdict. In a design loop (`phase: design`), a `review`/`done`/`pass` record SHALL be sent to the user only, whatever the finish trigger.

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

### Requirement: Finish follows the configured trigger
On a `review`/`pass` record, the hook SHALL start the finish session from the finish template when `finish.trigger` is `auto`, and SHALL only notify the user that the review passed when it is `ask`. The default SHALL be `ask`. This applies to an implementation loop; a design loop (`phase: design`) has no finish trigger.

#### Scenario: Default waits for the user
- **WHEN** a review passes in a loop with the default finish trigger
- **THEN** the user is notified and no finish session is started

#### Scenario: Automatic finish
- **WHEN** a review passes in a loop with `finish.trigger: auto`
- **THEN** a finish session is started from the finish template

### Requirement: The first review opens the reviewer
On the first `implement`/`done` record, the hook SHALL start the reviewer from the recorded review template unless a reviewer session is recorded, and record it in `loop.yaml`. With `worktree: shared` it works in the implementer's worktree; with `worktree: new` the hook first creates a detached review worktree at `head`. Later rounds SHALL message the same reviewer. In a design loop (`phase: design`) the reviewer always works in the author's checkout.

#### Scenario: Separate review worktree is prepared
- **WHEN** the review template sets `worktree: new` and the implementer hands over commit X
- **THEN** a review worktree is created detached at X, both copies of `loop.yaml` list it, and the reviewer session opens there

#### Scenario: Reviewer session is created once
- **WHEN** the implementer hands over round 1 and no reviewer is recorded
- **THEN** one reviewer session is started from the review template and recorded in `loop.yaml`
- **AND** the next implement handoff is sent to that same session

#### Scenario: Design reviewer shares the author's checkout
- **WHEN** a design loop opens its reviewer for round 1
- **THEN** the reviewer session opens in the author's checkout and no review worktree is created

### Requirement: An undelivered handoff stays unprocessed
When the hook cannot deliver the message that hands a record to the reviewer or the implementer, it SHALL NOT mark the record as processed and SHALL NOT report the handoff as delivered in the routing log. A later hook run in that worktree, or a manual foreground run of the hook, SHALL retry the delivery. The hook SHALL still exit successfully. In a design loop, a reviewer that may have been opened is retried only after the user resolves its opening mark.

#### Scenario: Message to the reviewer fails
- **WHEN** an `implement`/`done` record is processed and Xirp fails to deliver the message to the existing reviewer
- **THEN** the record is not marked as processed, the routing log records a failed delivery, and the hook exits successfully

#### Scenario: Message to the implementer fails
- **WHEN** a `changes-required` review is processed and Xirp fails to deliver the message to the implementer
- **THEN** the record is not marked as processed and the implementer is not reported as asked

#### Scenario: Later run retries
- **WHEN** the hook runs again for a record whose delivery failed and Xirp now delivers the message
- **THEN** the message is sent once and the record is marked as processed

#### Scenario: Manual retry
- **WHEN** the user runs the hook in the foreground from the worktree that holds the undelivered record
- **THEN** the delivery is retried without waiting for an agent to stop

#### Scenario: Design reviewer open failed
- **WHEN** in a design loop the host reports failure opening the reviewer for `01-implement.yaml`
- **THEN** the record is not marked as processed, the opening mark stays, later stops and foreground runs neither open a reviewer nor send another notice, and after the user clears the mark a foreground run opens exactly one reviewer

### Requirement: A record that stops for the user is processed once
A record that stops for the user — `blocked`, the round limit, any `finish` record, a pass waiting for `handoff-finish` or, in a design loop, for the user, an unclean worktree or wrong head, or an unreadable record — SHALL be marked processed once the user is notified, and MUST NOT be notified or routed again. Only a failed delivery, session open, or review worktree preparation SHALL leave a record unprocessed; in a design loop a failed open waits until the user clears the opening mark.

#### Scenario: Pass that waits for the user
- **WHEN** a passing review with the finish trigger `ask` is processed and the agent later stops again without a new record
- **THEN** the record is already marked as processed and nothing is sent

#### Scenario: Blocked record
- **WHEN** a `blocked` record is processed twice
- **THEN** the second run does nothing

#### Scenario: Reviewer session cannot be opened
- **WHEN** in an implementation loop the first review session cannot be opened for an `implement`/`done` record
- **THEN** the record stays unprocessed and a later run tries to open the reviewer again

#### Scenario: Design reviewer session cannot be opened
- **WHEN** in a design loop the first review session cannot be opened for `01-implement.yaml`
- **THEN** the record stays unprocessed, the opening mark stays, and no later run opens a reviewer until the user clears the mark
