## MODIFIED Requirements

### Requirement: Routing tells the starter when a stage says so
When a record makes the loop wait for the user (a stop, or a handoff that could not be delivered), the stage of the record's role has `blocked: starter`, and the loop has a starter, routing SHALL send one message to the starter session through its host. Routing SHALL send it where it sends the user's notice, at most once per record. A handoff delivered to the next role SHALL NOT message the starter. A design loop's starter is its author (`agent-handoff-design-loop`).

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

#### Scenario: Design loop started before it had a workflow
- **WHEN** a design loop whose `loop.yaml` records no workflow and no starter stops at its round limit
- **THEN** only the user is notified
