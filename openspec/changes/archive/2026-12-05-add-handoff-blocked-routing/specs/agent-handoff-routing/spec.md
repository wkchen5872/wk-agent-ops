## ADDED Requirements

### Requirement: Routing tells the starter when a stage says so
When a record makes the loop wait for the user (a stop, or a handoff that could not be delivered), the stage of the record's role has `blocked: starter`, and the loop has a starter, routing SHALL send one message to the starter session through its host. Routing SHALL send it where it sends the user's notice, at most once per record. A handoff delivered to the next role SHALL NOT message the starter. A design loop has no starter.

#### Scenario: Blocked implementer
- **WHEN** the implementer writes a `blocked` record, the implement stage has `blocked: starter`, and the loop's starter is terminal `t2f`
- **THEN** `t2f` receives one message naming the change and the note, and the routing log records the starter delivery

#### Scenario: Round limit
- **WHEN** a review returns `changes-required` at the implement stage's round limit and the review stage has `blocked: starter`
- **THEN** the starter receives one message that the round limit was reached

#### Scenario: Undelivered handoff
- **WHEN** an implement record cannot be delivered to the reviewer and the implement stage has `blocked: starter`
- **THEN** the starter receives one message with the first notice the user gets for that record

#### Scenario: Pi record does not match its template
- **WHEN** a Pi implement record fails the template comparison and the implement stage has `blocked: starter`
- **THEN** the user is notified, no role is messaged, and the starter receives one message

#### Scenario: Passing review in a dirty worktree
- **WHEN** a passing review that would end the loop is stopped because the worktree has uncommitted changes, the review stage has `blocked: starter`, and the workflow has `end: user`
- **THEN** the starter receives one message about the stop

#### Scenario: Retry then stop
- **WHEN** an implement record first cannot be delivered and messages the starter, and a later run stops the same record for another reason
- **THEN** the starter receives no second message for that record

#### Scenario: Handoff delivered
- **WHEN** an implement record is handed to the reviewer
- **THEN** the starter receives nothing

#### Scenario: Stage says user
- **WHEN** the record's stage has `blocked: user`
- **THEN** the starter receives nothing

### Requirement: Routing tells the starter when the loop completes
When routing a record ends in the loop-complete notice (a passing review that goes to `end`, or a finish record that ends the loop), the workflow has `end: starter`, and the loop has a starter, routing SHALL send one message to the starter session, where it sends the user's notice and at most once per record. Stage `blocked` values SHALL NOT affect it.

#### Scenario: Loop completes
- **WHEN** a passing review ends a `coding-review-flow` loop, or a `finish`/`done` record ends a `coding-auto-flow` loop, and the workflow has `end: starter`
- **THEN** the starter receives one message that the loop is complete

#### Scenario: Completion with end set to user
- **WHEN** a loop completes, its workflow has `end: user`, and its stages have `blocked: starter`
- **THEN** the starter receives nothing

### Requirement: The starter message says what the user's notice says
The starter message SHALL name the change, the record's round and commit, and the absolute path of the record's report when it has one, say what happened and what comes next in the words of the user's notice, give the loop directory, and state that it is a report from the loop that session started.

#### Scenario: Message content
- **WHEN** a blocked implement record of change `add-export` with note `needs a decision on D7` messages the starter
- **THEN** the message contains `add-export`, the round, the commit, the note, the next step, and the loop directory path

#### Scenario: Round limit report
- **WHEN** a `changes-required` review at the round limit messages the starter
- **THEN** the message also gives the absolute path of that review's report and no summary of its findings

### Requirement: The starter message never replaces or delays the user's notice
The user's notice SHALL be sent for every record exactly as without a starter. An attempt to message the starter SHALL NOT be retried, SHALL NOT change whether the record counts as processed, and SHALL NOT reach the caller as an error. Routing SHALL NOT open a session for the starter.

#### Scenario: Starter session was closed
- **WHEN** the starter session no longer exists
- **THEN** the user is notified, no session is opened, and routing ends normally

#### Scenario: Loop started before this change
- **WHEN** a loop whose `loop.yaml` has no starter, no stage `blocked`, and no `end` routes a blocked record or completes
- **THEN** only the user is notified

### Requirement: The starter gets one attempt per record
Routing SHALL make one attempt per record and record its result in the routing log. It SHALL send nothing when the starter session is closed, runs another program, or waits at a dialog (blocked). A working starter SHALL get the one attempt on every host, with the host's result recorded.

#### Scenario: Starter is busy on Herdr app
- **WHEN** the Herdr app reports the starter terminal as working when a record is blocked
- **THEN** the user is notified, one message is sent to the starter, the routing log records the result, and the record is processed once as before

#### Scenario: Starter waits at a dialog
- **WHEN** the starter's host reports it as blocked when a record is blocked
- **THEN** the user is notified, nothing is sent to the starter, the routing log records that it was not messaged, and no second attempt follows

#### Scenario: Starter is busy on herdr or Xirp
- **WHEN** a herdr or Xirp starter is working when a record is blocked
- **THEN** the user is notified, one attempt is made through the host, the routing log records the host's result, and no second attempt follows

#### Scenario: Starter runs another program
- **WHEN** the starter session's host reports a different agent, or a shell, in it
- **THEN** nothing is sent and the routing log says so

## MODIFIED Requirements

### Requirement: Records are routed by role, status, and verdict
The hook SHALL route an `implement`/`done` record to the reviewer, a `review`/`done`/`changes-required` record within the round limit to the implementer, a `review`/`done`/`pass` record according to the review stage's `next` recorded in the loop, and every `finish` record to no role. Any `blocked` status or verdict SHALL be handed to no role, whatever the technical verdict; the user is notified. In a design loop (`phase: design`), a `review`/`done`/`pass` record SHALL be sent to the user only.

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
- **THEN** the user is notified and the implementer receives no message

#### Scenario: Finish records only inform the user
- **WHEN** the newest record is `role: finish` with `status: done` or `status: blocked`
- **THEN** the user is notified of the outcome, no role's session is started or messaged, and the starter receives a report only as the workflow's `end` (done) or the finish stage's `blocked` (blocked) says

#### Scenario: Design pass goes to the user
- **WHEN** the newest record of a design loop is `role: review`, `status: done`, `verdict: pass`
- **THEN** the user is notified and no session is started or messaged

### Requirement: Messages point to evidence instead of restating it
Messages that hand work to a role SHALL identify the change, the round, the commit to act on, and the absolute path of the report when one exists, and MUST NOT copy or paraphrase the review report's content. A message or prompt asking a reviewer to review a round SHALL also give the loop round, the directory in which to save the report and the handoff writer, and from the second round on the absolute path of the previous review report.

#### Scenario: Repair request carries only references
- **WHEN** the hook asks the implementer to fix a `changes-required` review
- **THEN** the message names the change, round, reviewed `head`, and report path, and contains no summary of the findings

#### Scenario: Second round to an open reviewer
- **WHEN** the hook asks the open reviewer to review round 2
- **THEN** the message names the change, round 2, the handed-over commit, the report directory, the handoff writer, and the absolute path of the round 1 report
- **AND** it names the same report directory as round 1

#### Scenario: Reviewer session supplied at start
- **WHEN** the loop was started with an existing reviewer session and round 1 is routed to it by message
- **THEN** that message names the change, round 1, the handed-over commit, the report directory and the handoff writer, without relying on any earlier prompt

#### Scenario: Reviewer replaced with another tool
- **WHEN** the review role was replaced and the new reviewer is opened for round 3
- **THEN** its prompt comes from the review template with the round and commit filled in, and names the absolute path of the round 2 report even when that report lies in another worktree

#### Scenario: Previous report is missing
- **WHEN** a replaced reviewer is opened for round 3 and the round 2 report file no longer exists
- **THEN** the prompt says that the previous report is unavailable, so the reviewer reviews the round as a first round and says so in its report

### Requirement: Finish follows the configured trigger
On a `review`/`pass` record, the hook SHALL start the finish session from the finish template when the loop's review stage has `next: finish`, and SHALL start no finish session and notify the user that the review passed and the loop is complete when it has `next: end`. The notice for `next: end` SHALL give the `handoff-finish` and `handoff-cleanup` commands. This applies to an implementation loop; a design loop (`phase: design`) has no finish stage.

#### Scenario: Default waits for the user
- **WHEN** a review passes in a `coding-review-flow` loop
- **THEN** the user is notified that the loop is complete, with the `handoff-finish` and `handoff-cleanup` commands, and no finish session is started

#### Scenario: Automatic finish
- **WHEN** a review passes in a `coding-auto-flow` loop
- **THEN** a finish session is started from the finish template

### Requirement: A Pi record must match its role template before it is routed
Before routing a record whose role template in `loop.yaml` has `harness: pi`, the hook SHALL compare the record's `agent` section with that template. When the section is missing, any value is `unknown`, or the provider, model, effort, or billing differs, the hook SHALL notify the user naming each mismatch, MUST NOT hand the record to any role or open any session, and SHALL mark the record as processed. Records of Claude Code and Codex roles SHALL be routed as before.

#### Scenario: Implementer switched model mid-session
- **WHEN** the implement template declares `openai-codex/gpt-6.2-sol` and the record's `agent` section shows `openai-codex/gpt-6.1-terra`
- **THEN** the user is notified of the model mismatch, the reviewer is not asked to review, and a later stop does not notify again

#### Scenario: Billing differs
- **WHEN** the template declares `billing: subscription` and the record shows `billing: api`
- **THEN** the user is notified and the record is not routed

#### Scenario: Record has no agent identity
- **WHEN** the role template is Pi and the record has no `agent` section
- **THEN** the user is notified and the record is not routed

#### Scenario: Matching record
- **WHEN** every value in the record's `agent` section equals the role template
- **THEN** the record is routed as usual
