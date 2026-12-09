# agent-handoff-notifications Specification

## Purpose

Let the user follow a handoff loop from their notifications: which step just finished, which agent did it, what happens next, and when the loop is waiting for them.

## Requirements

### Requirement: Each record is notified a bounded number of times
Each record SHALL produce at most one progress notification and at most one attention notification, however many times the hook runs for it. One exception: a record whose retryable failure was already notified and whose retry then stops for the user for a different reason SHALL get one more attention notification for that stop.

#### Scenario: Record processed twice
- **WHEN** an agent stops again without writing a new record
- **THEN** no second notification is sent for the already processed record

#### Scenario: Pass that waits for the user, hook runs twice
- **WHEN** a design loop that reached `end` has been notified and the hook runs again for the same record
- **THEN** no second notification is sent

#### Scenario: Blocked record, hook runs twice
- **WHEN** a `blocked` record has been notified and the hook runs again for the same record
- **THEN** no second notification is sent

#### Scenario: Retry that turns into a stop
- **WHEN** the role of `log` could not be opened for a `deployment`/`done` record, the user was notified, and the retry finds the worktree of `log` not clean
- **THEN** the user receives one more attention notification for the unclean worktree, the record is marked as processed, and later hook runs send nothing

### Requirement: An undelivered handoff is not announced as progress
A progress notification SHALL be sent only after the routing action for the record succeeded. When the message to the target stage could not be delivered, the hook SHALL send no `handoff:next` or `handoff:failure` notification for that record and SHALL send one attention notification that names the stage that could not be reached and how to retry. It SHALL send that attention notification at most once per record, however many retries fail.

#### Scenario: Reviewer cannot be messaged
- **WHEN** in an example coding loop an `implement`/`done` record is processed and the message to the existing `review` session fails
- **THEN** no `handoff:next` notification is sent and the user receives an attention notification saying `review` was not reached

#### Scenario: Implementer cannot be messaged
- **WHEN** in an example coding loop a `review`/`failure` record is processed and the message to the `implement` session fails
- **THEN** no `handoff:failure` notification is sent and the user receives an attention notification saying `implement` was not reached

#### Scenario: Retry fails again
- **WHEN** a later hook run retries the same record and delivery fails again
- **THEN** no second attention notification is sent for that record

#### Scenario: Retry succeeds
- **WHEN** a later hook run retries the record and the message is delivered
- **THEN** the progress notification for that record is sent once

### Requirement: Without a notification hook nothing is sent
When no notification hook is installed, the handoff hook SHALL send no notice of any kind, SHALL route records exactly as it does with notifications available, and SHALL exit successfully. This keeps the behavior of a machine where notifications were never installed.

#### Scenario: Notification hook is not installed
- **WHEN** no notification hook exists and a `done` record whose stage has `next: end` is processed
- **THEN** no notice is sent, the record is marked as processed, and the hook exits successfully

#### Scenario: Routing without a notification hook
- **WHEN** no notification hook exists and a `deployment`/`done` record is processed
- **THEN** the role of `log` is opened or messaged as usual and nothing else is sent

### Requirement: Notifications name the agent that wrote the record
A handoff notification SHALL show the tool, model, and effort of the session that wrote the record, as Xirp reports them when the record is processed, in the form `Agent Handoff (<tool> / <model> / <effort>)`. A part that Xirp does not report SHALL be omitted, and with no part known the label SHALL be `Agent Handoff`. A manual run or a retry after a failure SHALL omit the agent parts and the session label.

#### Scenario: All parts known
- **WHEN** the record was written by a Claude Code session running `claude-opus-5-5` at effort `high`
- **THEN** the notification shows `Agent Handoff (Claude / claude-opus-5-5 / high)`

#### Scenario: Effort unknown
- **WHEN** Xirp reports the tool and model but no effort
- **THEN** the notification shows `Agent Handoff (Codex / gpt-6.1-sol)`

#### Scenario: Model changed during the session
- **WHEN** the user switched the session's model before it stopped
- **THEN** the notification shows the model in use when the record was processed

#### Scenario: Retry triggered by another session
- **WHEN** a record whose delivery failed is retried by a manual foreground run or by another agent's stop
- **THEN** the notification shows `Agent Handoff` without agent parts or a session label

#### Scenario: Agent values contain formatting characters
- **WHEN** the reported model or effort contains `_` or `*`
- **THEN** the notification shows those characters literally

### Requirement: Handoff notifications never disturb routing
Handoff notifications SHALL be sent after the routing action for the record, SHALL add no polling or model call, and MUST NOT write to GitHub. A failure to read agent information or to deliver the notification SHALL NOT change routing or the hook's success status. Ordinary completion notifications of the same session SHALL remain unchanged.

#### Scenario: Xirp cannot report the session
- **WHEN** agent information cannot be read
- **THEN** the record is routed as usual and the notification is sent without the agent parts

#### Scenario: Telegram is disabled
- **WHEN** Telegram delivery is disabled
- **THEN** routing happens exactly as before and the hook exits successfully

#### Scenario: Completion notice still sent
- **WHEN** a stage's session stops after writing a `done` record that is handed to the next stage, and both completion and `handoff:next` notifications are enabled
- **THEN** the user receives the ordinary completion notification and the `handoff:next` notification

### Requirement: Notifications for Pi records show the provider and billing
For a record that has an `agent` section with `harness: pi`, the handoff notification SHALL take the agent parts from that section instead of from Xirp, in the form `Agent Handoff (Pi / <provider>/<model> / <effort> / <billing>)`, where `<billing>` is shown as `訂閱` for `subscription` and `API` for `api`. The agent parts SHALL be shown for manual runs and retries as well, because they come from the record. A value recorded as `unknown` SHALL be shown as `unknown`.

#### Scenario: Pi implementer on a subscription
- **WHEN** a record's `agent` section is `pi`, `openai-codex`, `gpt-6.2-sol`, `high`, `subscription`
- **THEN** the notification shows `Agent Handoff (Pi / openai-codex/gpt-6.2-sol / high / 訂閱)`

#### Scenario: Retry of a Pi record
- **WHEN** a Pi record whose delivery failed is retried by a manual foreground run
- **THEN** the notification still shows the agent parts from the record

#### Scenario: Mismatch notice shows the recorded billing
- **WHEN** a Pi record shows `billing: unknown` and routing stops for the mismatch
- **THEN** the attention notification shows `unknown` as the billing

### Requirement: Handoff notices go to the Python notification hook
The handoff hook SHALL send each notice as a handoff event to the notification hook named by a non-empty `HANDOFF_NOTIFY`, otherwise to `~/.config/ai-notify/hooks/telegram-notify.py`, running it with Python. It SHALL NOT run a shell notification hook.

#### Scenario: Progress through the Python hook
- **WHEN** `telegram-notify.py` is installed and a `deployment`/`done` record is handed to `log`
- **THEN** the user receives the `handoff:next` notice as a handoff event

#### Scenario: Attention through the Python hook
- **WHEN** `telegram-notify.py` is installed and a `blocked` record is processed
- **THEN** the user receives the handoff attention notice with the record's note

#### Scenario: Only a leftover shell hook
- **WHEN** `telegram-notify.py` is absent and an old `telegram-notify.sh` remains
- **THEN** the shell hook is not run, no notice is sent, and routing is unchanged

#### Scenario: Override wins
- **WHEN** `HANDOFF_NOTIFY` names a Python file and `telegram-notify.py` is also installed
- **THEN** only the file named by `HANDOFF_NOTIFY` is run

### Requirement: Each routed record produces a notification kind by its outcome
When the routing hook processes a handoff record, it SHALL notify the user with one of four kinds, chosen by the outcome and never by a stage's name: `handoff:next` when a `done` record was handed to its stage's `next` stage, `handoff:failure` when a `failure` record was handed to its stage's `failure` stage, `handoff:end` when a `done` record's `next` is `end`, and `handoff:attention` when the loop waits for the user. A design loop that reaches `end` SHALL produce `handoff:attention`.

#### Scenario: Stage hands over to the next stage
- **WHEN** in the workflow `deployment → log → end` a `deployment`/`done` record is handed to `log`
- **THEN** the user receives one `handoff:next` notification naming the change and the record's round

#### Scenario: Gate sends the work back
- **WHEN** `log` sets `failure: deployment` and a `log`/`failure` record is handed to `deployment`
- **THEN** the user receives one `handoff:failure` notification

#### Scenario: Loop completes
- **WHEN** a `log`/`done` record is processed and `log` has `next: end`
- **THEN** the user receives one `handoff:end` notification and no `handoff:attention` notification

#### Scenario: Example review that leads to end
- **WHEN** a `review`/`done` record of the example `coding-review-flow` is processed
- **THEN** the user receives `handoff:end`, not `handoff:attention`

#### Scenario: Example workflow with three stages
- **WHEN** a loop of the example `coding-auto-flow` passes its first review and finishes
- **THEN** the user receives `handoff:next` for the `implement` record, `handoff:next` for the `review` record, and `handoff:end` for the `finish` record

#### Scenario: Design loop reaches end
- **WHEN** a `done` record whose stage has `next: end` is processed in a design loop
- **THEN** the user receives `handoff:attention` and no `handoff:end` notification

### Requirement: Progress notifications have outcome switches
`NOTIFY_HANDOFF_NEXT`, `NOTIFY_HANDOFF_FAILURE`, and `NOTIFY_HANDOFF_END` SHALL enable or disable the `handoff:next`, `handoff:failure`, and `handoff:end` notifications of every stage. A missing key SHALL count as enabled. Disabling a switch MUST NOT change routing between agents. There SHALL be no switch per stage, and the keys `NOTIFY_HANDOFF_IMPLEMENT`, `NOTIFY_HANDOFF_REVIEW`, and `NOTIFY_HANDOFF_FINISH` SHALL have no effect.

#### Scenario: Failure notifications turned off
- **WHEN** `NOTIFY_HANDOFF_FAILURE=false` and a `log`/`failure` record is routed
- **THEN** `deployment` is still given the work and the user receives no `handoff:failure` notification

#### Scenario: Keys absent
- **WHEN** the config holds none of the three keys
- **THEN** `handoff:next`, `handoff:failure`, and `handoff:end` notifications are all sent

#### Scenario: Other switches unaffected
- **WHEN** only `NOTIFY_HANDOFF_NEXT=false`
- **THEN** `handoff:failure` and `handoff:end` notifications are still sent

#### Scenario: End notifications turned off
- **WHEN** `NOTIFY_HANDOFF_END=false` and a `done` record whose stage has `next: end` is processed
- **THEN** the loop completes as usual and the user receives no notification for that record

#### Scenario: Old key has no effect
- **WHEN** the config holds `NOTIFY_HANDOFF_REVIEW=false` and none of the three new keys, and a `log`/`failure` record is routed
- **THEN** the user receives the `handoff:failure` notification

### Requirement: Attention notices cannot be switched off
The hook SHALL send `handoff:attention`, whatever the three switches say, when the loop cannot continue without the user: a `blocked` record of any stage, a target stage that reached its `max_round`, a worktree that is not clean or not at the recorded head, a role or worktree that cannot be opened, a branch that cannot be moved, an undelivered message, an unreadable record or one of an unknown stage, a `loop.yaml` without `start`, and a design loop that reached `end`.

#### Scenario: Stage is blocked
- **WHEN** a `log` record has `status: blocked` and all three switches are off
- **THEN** the user receives an attention notification with the record's note

#### Scenario: Round limit reached
- **WHEN** `deployment` has `max_round: 3`, has written three records, and a `log`/`failure` record is processed
- **THEN** the user receives an attention notification and `deployment` receives no message

#### Scenario: Design loop waits for the user
- **WHEN** a design loop reaches `end` and `NOTIFY_HANDOFF_END=false`
- **THEN** the user still receives the attention notification saying implementation needs their instruction

#### Scenario: Branch cannot be moved
- **WHEN** a record is handed to a stage with `worktree: new` and the source worktree has uncommitted changes
- **THEN** the user receives an attention notification, no progress notification is sent, and the branch stays where it was

#### Scenario: Loop started before stages were generalized
- **WHEN** a record is processed in a loop whose `loop.yaml` has no `start`
- **THEN** the user receives an attention notification naming `handoff-cleanup <change-id> --abandon`

### Requirement: Notifications name the stages and say what comes next
A handoff notification SHALL have a title for its kind, the stage that wrote the record, the stage that receives the work when there is one, the change, the record's round, the commit shortened to seven characters when the record has one, and one line saying what happens next or what the user must do. Its title SHALL carry the same session label as that session's ordinary notifications. The event SHALL carry the two stage names as `stage` and `target`, and no `verdict`.

#### Scenario: Handed to the next stage
- **WHEN** round 2 of `deployment` for `add-export` is handed to `log` at commit `3f2a91c0d4e5`
- **THEN** the notification shows the change, round 2, commit `3f2a91c`, the stage `deployment`, and the target `log`

#### Scenario: Sent back
- **WHEN** a `log`/`failure` record is handed to `deployment`
- **THEN** the notification shows the stage `log` and the target `deployment`

#### Scenario: Loop complete
- **WHEN** a `log`/`done` record completes the loop
- **THEN** the notification shows the stage `log`, has no target stage, and says the loop is complete

#### Scenario: Stage blocked
- **WHEN** a `log`/`blocked` record is processed
- **THEN** the notification shows the stage `log` and the record's note, and names no retry command of `handoff-finish`

#### Scenario: Round limit
- **WHEN** a `log`/`failure` record finds `deployment` at its `max_round`
- **THEN** the next-step line is the command `handoff-set <change-id> deployment --max-round <n>`
