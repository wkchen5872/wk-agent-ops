# agent-handoff-routing Specification

## Purpose

Route work between the implementer, reviewer, and finish agents when an agent stops, using handoff records and the loop configuration, without polling, without a model, and without writing to GitHub.

## Requirements

### Requirement: Routing runs when an agent stops
A Stop hook SHALL run when a Claude Code, Codex, or Antigravity agent stops, and the Pi trigger defined by `agent-handoff-pi` SHALL run when a Pi agent settles. It SHALL act only on the newest handoff record in the stopping agent's worktree that it has not processed, and SHALL exit without any action when there is no such record, no `loop.yaml` for that change, or the stop may not route that record as defined by `agent-handoff-antigravity`.

#### Scenario: Agent stops after an ordinary question
- **WHEN** an agent stops after answering a question and wrote no new handoff record
- **THEN** the hook sends nothing and exits successfully

#### Scenario: Agent stops after recording a handoff
- **WHEN** an agent stops, its hook input has no `fullyIdle` field or has `fullyIdle: true`, a new handoff record exists for a change with a `loop.yaml`, and `agent-handoff-antigravity` allows this stop to route it
- **THEN** the hook routes that record exactly once

#### Scenario: Stop that is not fully idle
- **WHEN** an agent stops with hook input `fullyIdle: false` and a new handoff record exists for a change with a `loop.yaml`
- **THEN** the hook sends nothing, opens nothing, and leaves the record unprocessed

#### Scenario: Pi agent settles after recording a handoff
- **WHEN** a Pi role settles and a new handoff record exists for a change with a `loop.yaml`
- **THEN** the record is routed exactly once, as for Claude Code and Codex

#### Scenario: Antigravity agent stops after recording a handoff
- **WHEN** an Antigravity role stops with `fullyIdle: true`, a new handoff record it wrote exists in the worktree named by the hook input's `cwd`, and the stop is identified as that role's session as defined by `agent-handoff-antigravity`
- **THEN** the record is routed exactly once, as for Claude Code and Codex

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

### Requirement: Handoffs require a clean worktree at the recorded head
Before routing, the hook SHALL check that the `HEAD` of the worktree holding the record equals the record's `head` and that this worktree has no uncommitted changes to tracked or untracked non-ignored files. If either check fails, it SHALL notify the user and MUST NOT route the record.

#### Scenario: Implementer left changes uncommitted
- **WHEN** an implement record names `head` X but the worktree has uncommitted changes
- **THEN** the user is notified of the unclean handoff and the reviewer is not asked to review

#### Scenario: Reviewer modified files
- **WHEN** a review record is written but the shared worktree has new uncommitted changes
- **THEN** the user is notified and the implementer is not asked to continue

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

### Requirement: A separate review worktree is moved to each new handoff
In a loop with a separate review worktree, before asking the reviewer to review a later implement record, the hook SHALL confirm that the review worktree has no uncommitted non-ignored changes and then check it out detached at the record's `head`. If the review worktree is not clean, the hook SHALL notify the user and MUST NOT move it or message the reviewer.

#### Scenario: Two rounds across two worktrees
- **WHEN** the implementer in A hands over X, the reviewer in B returns `changes-required` with a report saved under B, the implementer reads that report by its absolute path, commits Y in A, and hands over again
- **THEN** B is moved to Y before the reviewer is messaged, the second review is bound to Y, the records are numbered 01 to 04 across A and B, and a final `pass` in B lets `handoff-finish` run from A

#### Scenario: Reviewer left changes in its worktree
- **WHEN** a new implement record arrives and the review worktree has uncommitted changes
- **THEN** the user is notified and the review worktree is not moved

### Requirement: Finish follows the configured trigger
On a `review`/`pass` record, the hook SHALL start the finish session from the finish template when the loop's review stage has `next: finish`, and SHALL start no finish session and notify the user that the review passed and the loop is complete when it has `next: end`. The notice for `next: end` SHALL give the `handoff-finish` and `handoff-cleanup` commands. This applies to an implementation loop; a design loop (`phase: design`) has no finish stage.

#### Scenario: Default waits for the user
- **WHEN** a review passes in a `coding-review-flow` loop
- **THEN** the user is notified that the loop is complete, with the `handoff-finish` and `handoff-cleanup` commands, and no finish session is started

#### Scenario: Automatic finish
- **WHEN** a review passes in a `coding-auto-flow` loop
- **THEN** a finish session is started from the finish template

### Requirement: Routing never writes to GitHub
The hook MUST NOT create, edit, reply to, or close any GitHub Issue or pull request, and MUST NOT push. GitHub writes remain inside the skills that own them.

#### Scenario: A PR exists for the change
- **WHEN** a review record is routed for a change that has an open pull request
- **THEN** the hook makes no GitHub API call

### Requirement: Routing is idempotent and fails silently
The hook SHALL record which handoff records it has processed and MUST NOT send a second message for the same record. Any error SHALL end the hook with success status and without affecting the agent. When the command of the host a record would be routed through is not installed, the hook SHALL do nothing for that record.

#### Scenario: Agent stops twice after one record
- **WHEN** an agent stops again without writing a new record
- **THEN** no message is sent for the already processed record

#### Scenario: Xirp is not installed
- **WHEN** the hook runs for an `xirp` loop on a machine without the `xirp` command
- **THEN** it exits successfully without sending anything

#### Scenario: herdr loop on a machine without Xirp
- **WHEN** the hook runs for a loop whose roles all use `host: herdr` on a machine without the `xirp` command
- **THEN** it routes the record through herdr

### Requirement: Each routing step records the session's actual model
When the hook processes a record, it SHALL append to a routing log in the change directory the record file, the action taken, and the stopping session's identifiers and model as reported by its host, or by the hook input of an attributed stop, at that moment. When neither reports a model, the log SHALL show the role template's model marked as taken from the template. The hook SHALL use `CHIRP_SESSION_ID` as the stopping session's Xirp identifier only outside a herdr pane.

#### Scenario: Model changed during the session
- **WHEN** the user switched the implementer to another model before it stopped
- **THEN** the routing log shows the model in use when that record was processed

#### Scenario: herdr does not report the model
- **WHEN** a herdr reviewer whose template sets `gpt-6.1-sol` stops with hook input that has no `modelName`, and its record is processed
- **THEN** the routing log shows `gpt-6.1-sol` marked as the template model

#### Scenario: Inherited Xirp variable in a herdr pane
- **WHEN** a record is processed in a herdr pane whose environment carries `CHIRP_SESSION_ID` from the shell that started herdr
- **THEN** the routing log does not name that value as the stopping session

#### Scenario: Antigravity reports its model
- **WHEN** an Antigravity reviewer on herdr-app makes the first, non-manual routing attempt of its own record with hook input `modelName: gemini-4-hydrogen-medium` and `conversationId: c-1`
- **THEN** the routing log shows `gemini-4-hydrogen-medium` without the template mark and names `c-1` as the native session

#### Scenario: Retry triggered by another Antigravity session
- **WHEN** delivery of Antigravity session A's record failed, and Antigravity session B in the same worktree stops with `fullyIdle: true`, `conversationId: c-2`, and `modelName: gemini-4-neon-low`, which retries A's record
- **THEN** the routing log and the notice name neither `c-2` nor `gemini-4-neon-low` as the record's session or model; the log shows the stopping session as unknown, B only as the trigger, and the template model with the template mark

#### Scenario: Manual resend
- **WHEN** the user runs `handoff-route --foreground` with hook input that has `conversationId` and `modelName`
- **THEN** the routing log and the notice do not attribute that session or model to the record's author

### Requirement: The hook is installed for supported providers
An installer SHALL register the Stop hook for Claude Code, Codex, and Antigravity idempotently as a command that runs `handoff-route` with `python3`, SHALL install the Pi trigger in Pi's global extension directory idempotently, and SHALL tell the user that Codex requires trusting the new hook once and that Pi and Antigravity sessions opened before installation do not route until they reload or restart. It MUST NOT mark the hook as trusted on the user's behalf.

#### Scenario: Installer runs twice
- **WHEN** the installer is run twice on a machine where no provider had a handoff Stop hook registered
- **THEN** each provider has exactly one registration of the Stop hook, which runs `handoff-route` with `python3`
- **AND** Pi's extension directory contains exactly one handoff trigger

#### Scenario: Codex trust is left to the user
- **WHEN** the installer registers the Codex hook
- **THEN** it prints that the hook must be trusted in Codex and does not edit Codex trust state

### Requirement: Codex handoff hook has a display name
The handoff installer SHALL register its Codex Stop handler with the default `statusMessage` `Agent 交接派送`, on the handler alongside `type` and `command`. The existing hook command, matcher, timeout, and routing behavior SHALL remain unchanged.

#### Scenario: First handoff installation is named
- **WHEN** the handoff installer registers a new Codex Stop handler
- **THEN** that handler has `statusMessage` equal to `Agent 交接派送`
- **AND** the configuration contains one matching Stop registration

### Requirement: Existing Codex handoff hooks receive missing names
Installation SHALL fill absent, null, empty, or whitespace-only `statusMessage` values on the matching owned Codex handoff handler. It SHALL preserve non-blank custom names, all other handler and matcher-group fields, unrelated handlers, and top-level settings. Repeated installation MUST NOT add duplicate registrations.

#### Scenario: Existing handoff registration has no usable name
- **WHEN** the handoff installer finds an existing handler with absent, null, empty, or whitespace-only `statusMessage`
- **THEN** it adds the documented default name to that handler without replacing other fields

#### Scenario: Custom handoff name survives repeated installation
- **WHEN** installation runs twice with a non-blank custom handoff name and an unrelated Stop handler
- **THEN** the custom name and unrelated handler remain unchanged
- **AND** the second run leaves the JSON configuration semantically unchanged

### Requirement: Handoff naming preserves provider and trust boundaries
Adding a Codex handoff display name SHALL leave the Claude Code Stop registration format unchanged. The installer and its documentation SHALL tell the user to open a new Codex session and review new or changed hook definitions in `/hooks`. The installer MUST NOT modify Codex trust or enable state.

#### Scenario: Naming an installed hook needs review
- **WHEN** installation adds a name to an existing Codex handoff hook
- **THEN** it directs the user to review the changed hook after opening a new session
- **AND** Codex trust and enable state are left unchanged

#### Scenario: Claude Code remains compatible
- **WHEN** the handoff installer registers both supported providers
- **THEN** only the Codex handler receives the new default naming field
- **AND** the Claude Code handler retains its existing configuration fields and behavior

### Requirement: An undelivered handoff stays unprocessed
When the hook cannot deliver the message that hands a record to the reviewer or the implementer, it SHALL NOT mark the record as processed and SHALL NOT report the handoff as delivered in the routing log. A later hook run in that worktree, or a manual foreground run of the hook, SHALL retry the delivery. The hook SHALL still exit successfully.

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

### Requirement: The hook verifies a Pi role before opening it
Before the hook opens a Pi reviewer or finish session, it SHALL repeat the model, credential, and billing verification, the trigger and trust check, and the settings file step of `agent-handoff-pi` for that role's worktree. When any of them fails, it SHALL open no session, notify the user naming the failed check, and leave the record unprocessed so that a later hook run, after the user fixes the cause, retries the opening.

#### Scenario: Credential changed after start
- **WHEN** the review template declares `billing: subscription` and, by the first implement handoff, the provider's credential has become an API key
- **THEN** no reviewer session opens, the user is notified, and the record stays unprocessed

#### Scenario: Retry after the fix
- **WHEN** the user restores the subscription credential and the hook runs again for that record
- **THEN** the reviewer session opens and the record is marked as processed

### Requirement: The installer requires Python 3.9
The installer SHALL check `python3` before changing anything. When `python3` is missing or reports a version older than 3.9, it SHALL exit non-zero with a message that Python 3.9 or later is required, and MUST NOT install any file or change any hook registration.

#### Scenario: Python is missing
- **WHEN** the installer runs and no `python3` command is on `PATH`
- **THEN** it exits non-zero naming Python 3.9 or later as required, and no file or hook registration is changed

#### Scenario: Python is too old
- **WHEN** the installer runs and `python3` reports version 3.8
- **THEN** it exits non-zero showing the found version and naming Python 3.9 or later as required, and no file or hook registration is changed

### Requirement: The installer replaces the bash hook registration
When Claude Code, Codex, or Antigravity has the handoff Stop hook registered as `bash "<handoff dir>/handoff-route"`, the installer SHALL remove that registration and leave exactly one handoff Stop hook that runs with `python3`. It SHALL keep unrelated hooks and other fields unchanged, and SHALL keep the Codex handler's `statusMessage` rules.

#### Scenario: Upgrade from the bash entry point
- **WHEN** the installer runs where each of the three providers has the handoff Stop hook registered with `bash` next to an unrelated Stop hook
- **THEN** each provider has exactly one handoff Stop hook, which runs `handoff-route` with `python3`, and the unrelated hook is unchanged

#### Scenario: Custom Codex name survives the upgrade
- **WHEN** the old Codex handoff handler has a non-blank custom `statusMessage`
- **THEN** the new handler keeps that name

### Requirement: A loop started before workflows keeps its settings
A `loop.yaml` that records no workflow SHALL be routed as before: its `max_rounds` (default 3) is the implement stage's round limit, and its `finish.trigger` `auto` means the review stage's `next` is `finish`, otherwise `end`.

#### Scenario: Old loop with automatic finish
- **WHEN** a review passes in a loop whose `loop.yaml` has `finish.trigger: auto` and no workflow
- **THEN** a finish session is started from the finish template

#### Scenario: Old loop round limit
- **WHEN** the third review returns `changes-required` in a loop whose `loop.yaml` has `max_rounds: 3` and no workflow
- **THEN** the user is notified that the round limit was reached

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
