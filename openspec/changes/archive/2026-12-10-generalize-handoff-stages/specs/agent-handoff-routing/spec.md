## ADDED Requirements

### Requirement: Records are routed by the stage's next and failure
The hook SHALL find the stage named by the record's `role` in the loop's recorded settings and take its target from them: a `done` record goes to the stage's `next`, a `failure` record to the stage's `failure`. A target that is a stage SHALL be handed the round. The target `end` SHALL complete the loop: no stage is handed anything and the loop-complete notice is sent. A `blocked` record, and a record whose stage the loop does not record, SHALL be handed to no stage; the user is notified.

#### Scenario: Done goes to the next stage
- **WHEN** the newest record of an `auto-deployment` loop (`deployment` → `log` → `end`) is `role: deployment`, `status: done`
- **THEN** the `log` stage is handed the round at the recorded `head`

#### Scenario: Failure goes to the failure stage
- **WHEN** the `log` stage has `failure: deployment`, the newest record is `role: log`, `status: failure`, and `deployment` has not reached its round limit
- **THEN** the `deployment` stage is handed the round with the record's `report`

#### Scenario: Done at the last stage completes the loop
- **WHEN** the newest record is `role: log`, `status: done` and the `log` stage has `next: end`
- **THEN** the loop-complete notice is sent and no stage's session is opened or messaged

#### Scenario: Work is blocked
- **WHEN** the newest record of any stage has `status: blocked`
- **THEN** the user is notified and no stage is handed the round, whatever the record's note says

#### Scenario: Record of a stage the loop does not have
- **WHEN** the newest record is `07-verify.yaml` and the loop records no `verify` stage
- **THEN** the user is notified that the record names an unknown stage and no stage is handed the round

#### Scenario: Three stages run in order
- **WHEN** a `coding-auto-flow` loop records `implement`/`done`, then `review`/`done`, then `finish`/`done`
- **THEN** the round is handed to `review`, then to `finish` like any other stage, and the third record completes the loop

#### Scenario: Design loop reaches end
- **WHEN** the gate stage of a design loop records `status: done` and its `next` is `end`
- **THEN** no stage is handed anything; who is told, and with which notice, is defined by `agent-handoff-design-loop` and `agent-handoff-notifications`

### Requirement: A stage's round limit stops the hand-over
Before handing a round to a stage that has `max_round`, the hook SHALL count the records that stage has already written in the loop, across the loop's worktrees. When the count has reached `max_round`, the hook SHALL hand nothing over and SHALL notify the user that the stage's round limit was reached, naming `handoff-set <change> <stage> --max-round <n>`. A stage without `max_round` has no limit. The limit applies whether the stage is reached by `next` or by `failure`.

#### Scenario: Limit reached on a failure
- **WHEN** `deployment` has `max_round: 3` and has written three records, and `log` records `status: failure`
- **THEN** the user is notified that the round limit of `deployment` was reached, with the `handoff-set` command, and `deployment` receives no message

#### Scenario: Failure within the limit
- **WHEN** `deployment` has `max_round: 3` and has written two records, and `log` records `status: failure`
- **THEN** `deployment` is handed the round

#### Scenario: Limit reached on a next
- **WHEN** the `review` stage of a `coding-review-flow` loop has `max_round: 5` and has written five records, and `implement` records `status: done`
- **THEN** the user is notified that the round limit of `review` was reached and the reviewer receives no message

#### Scenario: Stage without a limit
- **WHEN** the `log` stage sets no `max_round` and has written eight records, and `deployment` records `status: done`
- **THEN** `log` is handed the round

#### Scenario: Example workflow stops where it did
- **WHEN** the third review of a `coding-review-flow` loop whose `implement` stage has `max_round: 3` records `status: failure`
- **THEN** the user is notified of the round limit and the implementer receives no message, while the second such review is handed back

### Requirement: One procedure hands a round to any stage
Every hand-over SHALL follow the same steps, whatever the stage's name and whether it was reached by `next` or by `failure`: prepare the stage's worktree, then open the stage's role from its recorded template when the stage has no recorded session or its last opening still waits for its first prompt, and otherwise message the recorded session. A newly opened session SHALL be recorded in `loop.yaml`. A delivery that cannot be confirmed SHALL stop for the user and MUST NOT be sent again.

#### Scenario: Session is opened once
- **WHEN** `deployment` hands over its first record and the `log` stage has no recorded session
- **THEN** one session is opened from the `log` stage's recorded template and recorded for `log` in `loop.yaml`
- **AND** the next record handed to `log` is sent to that same session

#### Scenario: Failure messages the open session
- **WHEN** `log` records `status: failure` and the `deployment` stage has a recorded session
- **THEN** that session is messaged and no session is opened

#### Scenario: Session supplied at start
- **WHEN** the loop was started with an existing session for the `log` stage and `deployment` hands over its first record
- **THEN** that session is messaged and no session is opened

#### Scenario: Replaced role is opened
- **WHEN** the role of `deployment` was replaced, so the stage has no recorded session, and `log` records `status: failure`
- **THEN** a session is opened for `deployment` from its recorded template with the same message an open session would have been sent

#### Scenario: Opening stopped at a dialog
- **WHEN** the session recorded for `log` still waits for its first prompt because its opening stopped at a dialog, and a record is handed to `log`
- **THEN** the stage is opened again instead of being messaged

#### Scenario: Delivery cannot be confirmed
- **WHEN** the host cannot confirm that the message reached the stage's session
- **THEN** the user is notified, the routing log marks the delivery as unconfirmed, and no later hook run sends the message again

#### Scenario: Stage of a design loop played by the starter
- **WHEN** the gate stage of a design loop records `status: failure` and its `failure` stage has `role: starter`
- **THEN** the round is handed by message to the author's session as `agent-handoff-design-loop` defines, with the same stage message

### Requirement: A stage works in the start worktree or in its own
A loop SHALL have one start worktree, chosen by `handoff-start`. A stage without `worktree`, or with `worktree: shared`, SHALL work there. A stage with `worktree: new` SHALL work in `<start worktree>-<stage>`, which the hook creates the first time a round is handed to that stage and records in every copy of `loop.yaml`. The worktree a stage uses SHALL NOT depend on the stage's name.

#### Scenario: Own worktree is created at the first hand-over
- **WHEN** the `log` stage sets `worktree: new`, the start worktree is `/w/app-deploy`, and `deployment` hands over its first record
- **THEN** `/w/app-deploy-log` is created, every copy of `loop.yaml` lists it, and the `log` session opens there

#### Scenario: Shared stage
- **WHEN** the `log` stage sets no `worktree`
- **THEN** the `log` session opens in the start worktree and no worktree is created

#### Scenario: Own worktree is reused
- **WHEN** a second record is handed to `log`
- **THEN** no worktree is created and `/w/app-deploy-log` is used again

#### Scenario: Records are numbered across the worktrees
- **WHEN** `deployment` in the start worktree and `log` in `/w/app-deploy-log` each write two records in turn, and `log` reads nothing but absolute paths from its messages
- **THEN** the records are numbered 01 to 04 across both worktrees

### Requirement: The branch follows the work between worktrees
When a round is handed to a stage whose worktree does not have the loop's branch, the hook SHALL find the worktree that has it from git, confirm both worktrees are clean, leave the first at its commit without the branch, and check the branch out in the second. Before the stage is opened or messaged, its worktree's `HEAD` SHALL equal the record's `head`. When a check fails or git refuses a step, the hook SHALL stop for the user and leave the branch where it was.

#### Scenario: Branch moves to the receiving stage
- **WHEN** `deployment` in the start worktree hands over commit X on `feature/app-deploy` and `log` has its own worktree
- **THEN** the start worktree stays at X detached, the `log` worktree has `feature/app-deploy` checked out at X, and only then is `log` opened or messaged

#### Scenario: Branch moves back
- **WHEN** `log`, a gate that did not commit, records `status: failure` at X and `deployment` works in the start worktree
- **THEN** the `log` worktree is left detached at X and the start worktree has the branch checked out again before `deployment` is messaged

#### Scenario: Stages share one worktree
- **WHEN** the writing stage and the receiving stage both work in the start worktree
- **THEN** no checkout is made

#### Scenario: Receiving worktree is not clean
- **WHEN** a record is handed to `log` and the `log` worktree has uncommitted changes
- **THEN** the user is notified naming that worktree, the branch stays in the start worktree, and `log` receives no message

#### Scenario: Git refuses the move
- **WHEN** git refuses to check the branch out in the receiving worktree
- **THEN** the user is notified, the branch stays in the worktree that held it, and the receiving stage receives no message

#### Scenario: Receiving checkout fails after the source let go
- **WHEN** the worktree holding the branch has been left detached at X and git then refuses to check the branch out in the receiving worktree
- **THEN** the hook checks the branch out again in the worktree that held it before it notifies the user, so that worktree is on the branch at X, the receiving worktree is unchanged, and the record is not handed over

#### Scenario: Receiving checkout moved on while a delivery waited
- **WHEN** the branch was moved to the `log` worktree at X, the message to `log` could not be delivered, the `log` worktree's `HEAD` has since become Y, and the record is routed again
- **THEN** `log` is neither opened nor messaged, the user is notified naming the worktree, X and Y, and the `log` worktree stays at Y

#### Scenario: Retry with the receiving checkout unchanged
- **WHEN** the same delivery is retried while the `log` worktree is still at X and clean
- **THEN** the record is handed to `log` once

#### Scenario: Holder is read from git
- **WHEN** a record is routed after the branch moved to the `log` worktree
- **THEN** the hook takes the `log` worktree as the one that has the branch because git reports it, whatever any copy of `loop.yaml` says

#### Scenario: Loop continues after the user clears the cause
- **WHEN** the user has cleaned the worktree that blocked the move and the stage that wrote the record writes a new record
- **THEN** the new record is routed like any record and the branch is moved then

#### Scenario: Design and task loops never move the branch
- **WHEN** a design loop or a task loop hands a round to any stage
- **THEN** no worktree is created and no checkout is made, since neither accepts `worktree: new`

### Requirement: The previous report is the newest one a gate stage recorded
When a message or prompt names the previous report, it SHALL name the report of the newest record that has a `report` and was written by a stage that has `failure`. A record without a `report`, and a record of a stage without `failure`, SHALL be skipped. When no such record exists the message SHALL name no previous report.

#### Scenario: Passing gate recorded no report
- **WHEN** the first `log` record is `status: failure` with a report, the second is `status: done` without one, and `log` is handed a third round
- **THEN** the message names the first record's report as the previous report

#### Scenario: No gate recorded a report
- **WHEN** no record of a stage that has `failure` holds a `report`
- **THEN** the message names no previous report

#### Scenario: Report of a stage without failure is skipped
- **WHEN** `deployment`, which has no `failure`, attached a report to its newest record, and an older `log` record holds a report
- **THEN** the previous report is the one of the `log` record

#### Scenario: Example workflow keeps its previous report
- **WHEN** round 1's review of a `coding-review-flow` loop recorded `failure` with a report, round 2's review recorded `done` without one, and the reviewer is asked for round 3
- **THEN** the request names the round 1 report

### Requirement: A record that ends or stops the loop is processed once
A record whose outcome is not a hand-over — a `blocked` status, a stage's round limit, the loop reaching `end`, an unknown stage, a worktree that is not clean or not at the recorded head, a branch that cannot be moved, a delivery that cannot be confirmed, or an unreadable record — SHALL be marked as processed after the user was notified. Later hook runs MUST NOT notify or route it again. Only a failed delivery or a failed attempt to open a session SHALL leave a record unprocessed for retry.

#### Scenario: Loop reached end
- **WHEN** a `done` record whose stage has `next: end` is processed and the agent later stops again without a new record
- **THEN** the record is already marked as processed and nothing is sent

#### Scenario: Blocked record
- **WHEN** a `blocked` record is processed twice
- **THEN** the second run does nothing

#### Scenario: Branch could not be moved
- **WHEN** a record stopped because the receiving worktree was not clean, and the hook runs again
- **THEN** no second notice is sent and the branch is not moved

#### Scenario: Session cannot be opened
- **WHEN** the session of the receiving stage cannot be opened for a `done` record
- **THEN** the record stays unprocessed and a later run tries to open that stage again

### Requirement: A loop recorded without a start stage stops for the user
A `loop.yaml` that records no `start` was written before stages were named by the workflow. The hook SHALL NOT route its records by any earlier rule: it SHALL hand nothing over, open no session, and stop for the user with one attention notice per record that says the loop was started by an earlier version and names `handoff-cleanup <change> --abandon` followed by a new `handoff-start`.

#### Scenario: Loop started before the upgrade
- **WHEN** a record is written in a loop whose `loop.yaml` has `implementer` and `reviewer` sections and no `start`
- **THEN** the user is notified once that the loop must be abandoned with `handoff-cleanup <change> --abandon` and started again, and no role is opened or messaged

#### Scenario: Loop from before workflows
- **WHEN** a record is written in a loop whose `loop.yaml` has `max_rounds: 3`, `finish.trigger: auto`, and no workflow
- **THEN** the same notice is sent; no finish session is started and no round limit is applied

#### Scenario: Record routed again
- **WHEN** the hook runs again after that record was processed
- **THEN** no notice is sent

### Requirement: A stage with no recorded prompt receives no round
When the loop's recorded settings hold no prompt for the stage that should receive a round, the hook SHALL send no task to that stage. The record SHALL stop for the user with one attention notice that names the stage. Like any stop, it is reported to the starter when the stage that wrote the record sets `blocked: starter`; that report states the stop and is not a task.

#### Scenario: Prompt is missing
- **WHEN** `deployment` records `status: done` and `loop.yaml` holds no prompt for `log`
- **THEN** the user is notified once naming `log`, no session is opened or messaged, and the record is marked processed

#### Scenario: Writing stage tells the starter
- **WHEN** the same record is routed and `deployment` sets `blocked: starter`
- **THEN** the starter also receives one report of the stop that holds no writer command

#### Scenario: Record routed again
- **WHEN** the hook runs again after that record was processed
- **THEN** no notice and no message is sent

### Requirement: Routing log actions name the stage
An action in the routing log that concerns a stage's session SHALL start with the stage's name as the workflow spells it, as in `<stage>:opened` and `<stage>:messaged`. The log SHALL NOT use a fixed role word in place of the stage name.

#### Scenario: Custom stage is opened
- **WHEN** a record is handed to `log` and its session is opened
- **THEN** the routing log entry's action starts with `log:opened`

#### Scenario: Example workflow
- **WHEN** a record of a `coding-review-flow` loop is handed to the open session of `review`
- **THEN** the action starts with `review:messaged`, not `reviewer:messaged`

## MODIFIED Requirements

### Requirement: Handoffs require a clean worktree at the recorded head
Before routing, the hook SHALL check that the `HEAD` of the worktree holding the record equals the record's `head` and, unless the record is `blocked`, that this worktree has no uncommitted changes to tracked or untracked non-ignored files. If a check fails, it SHALL notify the user and MUST NOT hand the record over. A `blocked` record of any stage is exempt from the clean check, since it stops for the user anyway.

#### Scenario: Implementer left changes uncommitted
- **WHEN** an `implement`/`done` record of a `coding-review-flow` loop names `head` X but the worktree has uncommitted changes
- **THEN** the user is notified of the unclean handoff and the `review` stage is not handed the round

#### Scenario: Reviewer modified files
- **WHEN** a `review` record that is not `blocked` is written but the shared worktree has new uncommitted changes
- **THEN** the user is notified and the `implement` stage is not handed the round

#### Scenario: Blocked record in a dirty worktree
- **WHEN** the `deployment` stage records `status: blocked` at its `HEAD` while its worktree has uncommitted changes
- **THEN** the record is handled as a `blocked` record: the user receives the blocked notice with its note, not the unclean notice

#### Scenario: Gate stage committed
- **WHEN** the `log` stage, which has `failure`, commits Y and then records the commit X that was handed to it
- **THEN** the user is notified that `HEAD` differs from the recorded `head` and no stage is handed the round

#### Scenario: Blocked record at another head
- **WHEN** a `blocked` record names a `head` that is not the `HEAD` of its worktree
- **THEN** the user is notified of the head mismatch

### Requirement: An undelivered handoff stays unprocessed
When the hook cannot deliver the message that hands a record to a stage, it SHALL NOT mark the record as processed and SHALL NOT report the handoff as delivered in the routing log. This holds for every stage alike, whether it was reached by `next` or by `failure`. A later hook run in that worktree, or a manual foreground run of the hook, SHALL retry the delivery. The hook SHALL still exit successfully.

#### Scenario: Message to the reviewer fails
- **WHEN** an `implement`/`done` record of a `coding-review-flow` loop is processed and Xirp fails to deliver the message to the open session of `review`
- **THEN** the record is not marked as processed, the routing log records a failed delivery, and the hook exits successfully

#### Scenario: Message to the implementer fails
- **WHEN** a `review`/`failure` record is processed and Xirp fails to deliver the message to the session of `implement`
- **THEN** the record is not marked as processed and the stage is not reported as asked

#### Scenario: Later run retries
- **WHEN** the hook runs again for a record whose delivery failed and Xirp now delivers the message
- **THEN** the message is sent once and the record is marked as processed

#### Scenario: Manual retry
- **WHEN** the user runs the hook in the foreground from the worktree that holds the undelivered record
- **THEN** the delivery is retried without waiting for an agent to stop

#### Scenario: Custom stage
- **WHEN** a `deployment`/`done` record is processed and the host fails to deliver the message to `log`
- **THEN** the record is not marked as processed and a later run retries

### Requirement: The hook verifies a Pi role before opening it
Before the hook opens a Pi session for any stage, it SHALL repeat the model, credential, and billing verification, the trigger and trust check, and the settings file step of `agent-handoff-pi` for that stage's worktree. When any of them fails, it SHALL open no session, notify the user naming the failed check, and leave the record unprocessed so that a later hook run, after the user fixes the cause, retries the opening.

#### Scenario: Credential changed after start
- **WHEN** the template recorded for the `log` stage declares `billing: subscription` and, by the first hand-over to `log`, the provider's credential has become an API key
- **THEN** no session opens for `log`, the user is notified, and the record stays unprocessed

#### Scenario: Retry after the fix
- **WHEN** the user restores the subscription credential and the hook runs again for that record
- **THEN** the session of `log` opens and the record is marked as processed

### Requirement: Routing tells the starter when a stage says so
When a record makes the loop wait for the user (a stop, or a handoff that could not be delivered), the stage that wrote the record has `blocked: starter`, and the loop has a starter, routing SHALL send one message to the starter session through its host. Routing SHALL send it where it sends the user's notice, at most once per record. A handoff delivered to the next stage SHALL NOT message the starter. A design loop's starter is its author (`agent-handoff-design-loop`).

#### Scenario: Blocked implementer
- **WHEN** the `implement` stage of a `coding-review-flow` loop writes a `blocked` record, that stage has `blocked: starter`, and the loop's starter is terminal `t2f`
- **THEN** `t2f` receives one message naming the change and the note, and the routing log records the starter delivery

#### Scenario: Round limit
- **WHEN** a `review`/`failure` record arrives when `implement` has reached its round limit, and the `review` stage has `blocked: starter`
- **THEN** the starter receives one message that the round limit was reached

#### Scenario: Undelivered handoff
- **WHEN** an `implement` record cannot be delivered to `review` and the `implement` stage has `blocked: starter`
- **THEN** the starter receives one message with the first notice the user gets for that record

#### Scenario: Pi record does not match its template
- **WHEN** a Pi `implement` record fails the template comparison and the `implement` stage has `blocked: starter`
- **THEN** the user is notified, no stage is messaged, and the starter receives one message

#### Scenario: Passing review in a dirty worktree
- **WHEN** a `review`/`done` record that would end the loop is stopped because the worktree has uncommitted changes, the `review` stage has `blocked: starter`, and the workflow has `end: user`
- **THEN** the starter receives one message about the stop

#### Scenario: Retry then stop
- **WHEN** an `implement` record first cannot be delivered and messages the starter, and a later run stops the same record for another reason
- **THEN** the starter receives no second message for that record

#### Scenario: Handoff delivered
- **WHEN** a `deployment` record is handed to `log`
- **THEN** the starter receives nothing

#### Scenario: Stage says user
- **WHEN** the record's stage has `blocked: user`
- **THEN** the starter receives nothing

#### Scenario: Design loop started before it had a workflow
- **WHEN** a design loop whose `loop.yaml` records no `start` and no starter writes a record
- **THEN** only the user is notified, with the notice for a loop started by an earlier version

#### Scenario: Custom stage is blocked
- **WHEN** the `log` stage has `blocked: starter` and writes a `blocked` record
- **THEN** the starter receives one message naming the change and the note

### Requirement: Routing tells the starter when the loop completes
When routing a record ends in the loop reaching `end` (a `done` record whose stage has `next: end`), the workflow has `end: starter`, and the loop has a starter, routing SHALL send one message to the starter session, where it sends the user's notice and at most once per record. Stage `blocked` values SHALL NOT affect it.

#### Scenario: Loop completes
- **WHEN** a `review`/`done` record ends a `coding-review-flow` loop, a `finish`/`done` record ends a `coding-auto-flow` loop, or a `log`/`done` record ends an `auto-deployment` loop, and the workflow has `end: starter`
- **THEN** the starter receives one message that the loop is complete

#### Scenario: Completion with end set to user
- **WHEN** a loop completes, its workflow has `end: user`, and its stages have `blocked: starter`
- **THEN** the starter receives nothing

## REMOVED Requirements

### Requirement: The round limit stops automatic repair
**Reason**: It names the `implement` and `review` stages and derives the limit from the record's round. The limit is now a count of the receiving stage's own records and applies to any stage.
**Migration**: See "A stage's round limit stops the hand-over". The example workflows stop at the same record as before.

### Requirement: The first review opens the reviewer
**Reason**: Opening a session was specified separately for the reviewer, with its own worktree rules. Every stage is now handed a round by the same procedure.
**Migration**: See "One procedure hands a round to any stage" and "A stage works in the start worktree or in its own".

### Requirement: A separate review worktree is moved to each new handoff
**Reason**: A detached copy for the reviewer and a branch takeover for finish were two special cases. One rule now moves the branch to whichever stage receives the work.
**Migration**: See "The branch follows the work between worktrees". A stage with `worktree: new` now holds the branch while it works instead of a detached copy.

### Requirement: Finish follows the configured trigger
**Reason**: A finish stage is no longer special: it is the stage another stage's `next` names, and `handoff-finish` is a shortcut outside the loop.
**Migration**: See "Records are routed by the stage's next and failure". A `coding-review-flow` loop completes when `review` records `done`; a `coding-auto-flow` loop hands `finish` its round like any stage.

### Requirement: A record that stops for the user is processed once
**Reason**: Its list of stops names `finish` records, a pass that waits for `handoff-finish`, and the review worktree.
**Migration**: See "A record that ends or stops the loop is processed once".

### Requirement: A loop started before workflows keeps its settings
**Reason**: Loops started before this change are no longer continued, so no stage settings are derived from `max_rounds` or `finish.trigger`.
**Migration**: Finish such a loop before upgrading, or end it with `handoff-cleanup <change> --abandon` and start it again. See "A loop recorded without a start stage stops for the user".

### Requirement: Records are routed by role and status
**Reason**: It fixes the routes of `implement`, `review`, and `finish` records. Routes now come from each stage's `next` and `failure`.
**Migration**: See "Records are routed by the stage's next and failure". The example workflows route the same records to the same stages; a `finish` stage is an ordinary last stage.

### Requirement: The previous report is the newest one a review recorded
**Reason**: It looks only at `review` records.
**Migration**: See "The previous report is the newest one a gate stage recorded". In the example workflows the only stage with `failure` is `review`, so the same report is named.

### Requirement: A stage without a recorded prompt is not handed a round
**Reason**: Its scenarios describe loops started before prompts were recorded, which now stop earlier because they record no `start`, and one of them lets such a loop continue.
**Migration**: See "A stage with no recorded prompt receives no round" and "A loop recorded without a start stage stops for the user".
