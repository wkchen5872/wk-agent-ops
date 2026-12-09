## ADDED Requirements

### Requirement: Every handoff sends the stage's message
A message that hands a round to a role, or to the starter of a design loop, SHALL be the message of the stage that receives it, as `agent-handoff-workflows` composes it from the loop's recorded settings, with the placeholders filled for that round. Routing SHALL add no other task text, MUST NOT restate a report, and SHALL send the same kind of message whether it opens a session or messages an open one.

#### Scenario: Repair request
- **WHEN** the hook hands a `review`/`failure` record of round 1 back to the open implementer, and the implement stage's prompt is `Fix {change} round {round}: {report}, record {record}`
- **THEN** the implementer receives that text with round 2, the report's absolute path, and the review record's absolute path, followed by its instructions and the record line, and no summary of the findings

#### Scenario: Second round to an open reviewer
- **WHEN** the hook asks the open reviewer to review round 2, round 1's review recorded a report, and the review stage's prompt is `Review {change} round {round} at {head}, previous {report}`
- **THEN** the message names round 2, the handed-over commit, and the absolute path of the round 1 report

#### Scenario: Reviewer session supplied at start
- **WHEN** the loop was started with an existing reviewer session and round 1 is routed to it by message
- **THEN** the message is the review stage's message for round 1, without relying on any earlier prompt

#### Scenario: Replaced implementer
- **WHEN** the implement role was replaced after round 1's review recorded `failure`, and the new implementer is opened
- **THEN** its first message is the implement stage's message with round 2, the reviewed commit, and that review's report and record, and nothing else

#### Scenario: Replacement keeps the tool and model
- **WHEN** the replacement uses the same tool and model as the implementer it replaces
- **THEN** its first message is the same text the open implementer would have been sent

#### Scenario: Replacement changes the tool
- **WHEN** the Claude Code implementer is replaced with `codex:gpt-6.2-sol:high` after round 1's review recorded `failure`, and the implement stage's prompt holds `{author}`
- **THEN** the new implementer's message has the same prompt text, round 2, reviewed commit, report, and record as the open one would have been sent, and both `{author}` and the record line state Codex and `gpt-6.2-sol`

#### Scenario: Previous round recorded no report
- **WHEN** round 1's review recorded a report, round 2's review recorded none, and a reviewer is asked for round 3
- **THEN** `{report}` is the absolute path of the round 1 report

#### Scenario: No review ever recorded a report
- **WHEN** no review record of the loop has a report and a reviewer is asked for the next round
- **THEN** `{report}` is replaced with nothing

#### Scenario: Previous report is missing
- **WHEN** a reviewer is asked for round 3 and the report file the newest review with a report recorded no longer exists
- **THEN** `{report}` says that the previous report is unavailable, naming its path

### Requirement: A stage without a recorded prompt is not handed a round
When the loop's recorded settings hold no prompt for the stage that should receive a round, the hook SHALL send no task to that stage. The record SHALL stop for the user with one attention notice that names the stage and says the loop was started before stages recorded their prompts. Like any stop, it is reported to the starter when the stage that wrote the record sets `blocked: starter`; that report states the stop and is not a repair task.

#### Scenario: Design loop started before this change, review tells the starter
- **WHEN** a design loop whose `loop.yaml` holds no prompt for the implement stage and sets `blocked: starter` on its review stage records a `review`/`failure`
- **THEN** the user is notified once naming the implement stage, the author, who is the starter, receives one report of the stop that holds no writer command, and the record is marked processed

#### Scenario: Design loop started before this change, review tells the user
- **WHEN** the same loop sets `blocked: user` on its review stage
- **THEN** the user is notified once and the author receives no message

#### Scenario: Record routed again
- **WHEN** the hook runs again after either of those records was processed
- **THEN** no notice and no message is sent

#### Scenario: Loop with recorded role prompts
- **WHEN** a loop started before this change holds a prompt for its implement, review, and finish roles and a `review`/`failure` is routed
- **THEN** the implementer receives that recorded prompt followed by the record line

## REMOVED Requirements

### Requirement: Messages point to evidence instead of restating it
**Reason**: Routing no longer has message texts of its own; what a message names is decided by the stage's prompt.
**Migration**: Name the round's facts in the stage's `prompt` with `{change}`, `{round}`, `{head}`, `{report}`, and `{record}`, as the example file does. See "Every handoff sends the stage's message".
