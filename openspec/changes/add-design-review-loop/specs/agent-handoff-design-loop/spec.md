# Spec Delta

## Purpose

Run the design review of one OpenSpec Change as a handoff loop between the session that wrote the Change and a design
reviewer, so that review rounds, repairs, and stops for the user follow handoff records instead of hand-relayed messages.

## ADDED Requirements

### Requirement: Design review templates come from roles.yaml
The design reviewer SHALL be opened from the `design_review` section of `.agent-handoff/roles.yaml`, which defines the same fields as the `review` template. `--review <override>` SHALL override it for one design loop. A `design_review` template whose `worktree` is not `shared` SHALL be refused, because the design reviewer works in the author's checkout.

#### Scenario: Missing design review template
- **WHEN** `handoff-start <id> --design` runs and `roles.yaml` has no `design_review` section
- **THEN** it refuses, names the missing section and the example file, writes no file, and opens no session

#### Scenario: Reviewer override for one loop
- **WHEN** `handoff-start <id> --design --review claude:opus:high` runs
- **THEN** the loop's recorded review template uses Claude Code with `opus` and `high`, the prompt's skill call follows the new tool, and `roles.yaml` is unchanged

#### Scenario: Separate review worktree refused
- **WHEN** the `design_review` template sets `worktree: new`
- **THEN** design start refuses, writes no file, and opens no session

### Requirement: The example roles file has a design review template
The example roles file SHALL include a `design_review` template whose prompt calls `change-design-review` and passes the change, round, commit, report directory, previous report, handoff writer, and author line.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` from the example
- **THEN** `handoff-doctor` checks a `design_review` role and its prompt names `change-design-review`

### Requirement: Design start adopts the current session as author
`handoff-start <change-id> --design` SHALL record the session running the command as the author (the loop's implementer): a Herdr app terminal first, then a herdr pane, then a Xirp session. It SHALL take the author's tool from what that host reports for the session itself: the agent the Herdr app terminal or herdr pane runs, or the current agent of the Xirp session. It MUST NOT create a worktree or open an author session.

#### Scenario: Started from Claude Code in the Herdr app
- **WHEN** a Claude Code session in a Herdr app terminal runs `handoff-start <id> --design`
- **THEN** `loop.yaml` records that terminal as the implementer session with host `herdr-app` and harness `claude`, and the implementer worktree is the current checkout

#### Scenario: Started from Codex in Xirp
- **WHEN** a Codex session managed by Xirp runs `handoff-start <id> --design`
- **THEN** `loop.yaml` records that Xirp session as the implementer with host `xirp` and harness `codex`

### Requirement: Design start refuses an unidentified author
Design start SHALL refuse, writing no file and opening no session, when it does not run inside a supported host session, when the host cannot be queried, when the host reports no agent or an agent other than Claude Code, Codex, or Antigravity CLI, or when the author is a Pi session.

#### Scenario: Started outside any host
- **WHEN** `handoff-start <id> --design` runs in a terminal that is not a Herdr app terminal, herdr pane, or Xirp session
- **THEN** it refuses and says that the command must run in the author's host session

#### Scenario: Host reports an unsupported agent
- **WHEN** the Xirp session running the command reports a current agent that is not a supported author tool
- **THEN** design start refuses and names the reported agent

### Requirement: A reused design reviewer must work in the author's checkout
`--reviewer-session <id>` SHALL be accepted only when it is not the author's session and the design review role's host reports, for that session itself, the design review tool as its agent and the author's checkout as its working directory. Otherwise design start SHALL refuse and change nothing.

#### Scenario: Reviewer session in another checkout
- **WHEN** `--reviewer-session <id>` names a live session whose working directory is another worktree
- **THEN** design start refuses, names both directories, and writes no file

#### Scenario: Reviewer session runs another tool
- **WHEN** the design review tool is Codex and `--reviewer-session <id>` names a Claude Code session in the author's checkout, or a session whose agent the host does not report
- **THEN** design start refuses, names the reported agent, and writes no file

#### Scenario: Reviewer session is the author
- **WHEN** `--reviewer-session <id>` names the session running design start
- **THEN** design start refuses and writes no file

#### Scenario: Reviewer session in the author's checkout
- **WHEN** `--reviewer-session <id>` names another live session of the design review tool working in the author's checkout
- **THEN** that session receives a round 1 message asking for a design review with `change-design-review` that names the commit, report directory, and handoff writer; its report and record are written in the author's checkout, and the record is routed

### Requirement: Design start verifies the planning version
Before writing anything, design start SHALL check that the current checkout is on `feature/<change-id>`, is clean, has the Change committed at `HEAD`, and that no loop for the Change exists in any worktree, and SHALL run the environment checks for `design_review`. On failure it SHALL report the cause and change nothing.

#### Scenario: Planning artifacts not committed
- **WHEN** the Change directory has uncommitted edits
- **THEN** start refuses and asks the author to commit the artifacts first

#### Scenario: Wrong branch
- **WHEN** the current checkout is on `main`
- **THEN** start refuses and names the expected branch `feature/<change-id>`

### Requirement: Design start hands round 1 to the reviewer
After its checks pass, design start SHALL write `loop.yaml` with `phase: design`, the round limit, the author, and the recorded templates, then write the author's round 1 `implement`/`done` record at `HEAD` through the installed handoff writer, then route that record at once as the Stop hook would. Design loop records SHALL use the existing record format and roles.

#### Scenario: One command starts the review
- **WHEN** design start succeeds with no reviewer session given
- **THEN** `01-implement.yaml` names the current `HEAD`, a reviewer session is opened in the author's checkout from the design review template for round 1, and `loop.yaml` records it

### Requirement: A design start that stops part way can be continued
If design start fails before the round 1 record exists, it SHALL remove the `loop.yaml` it wrote. Once the round 1 record exists, a failed or unconfirmed routing of it SHALL have the same outcome, notice, and retry as a Stop hook run, and the loop SHALL be kept. Running design start again for that Change SHALL refuse, write no record, and name the retry command and `handoff-cleanup <change-id> --abandon`.

#### Scenario: Reviewer could not be opened
- **WHEN** the round 1 record was written and the reviewer session could not be opened
- **THEN** the loop and `01-implement.yaml` are kept, the user receives one attention notice, and after the user confirms on the host that no reviewer opened and clears the opening mark, a retry opens one reviewer for round 1

#### Scenario: Start and another stop route at the same time
- **WHEN** design start routes `01-implement.yaml` while another session in the author's checkout stops and its hook routes the same loop
- **THEN** the reviewer is opened or messaged for round 1 once, `.routed` lists the record once, and a failed delivery is still retried later

#### Scenario: Start run twice
- **WHEN** design start runs again for a Change whose design loop already has `01-implement.yaml`
- **THEN** it refuses, writes no second record, and names `handoff-route --foreground` and `handoff-cleanup <change-id> --abandon`

### Requirement: Design rounds follow the loop's routing rules
In a loop with `phase: design`, the hook SHALL apply the same record checks, blocked handling, delivery outcomes, and round counting as an implementation loop. The round of a record SHALL be the number of author records so far, so a `blocked` author record counts. As in an implementation loop, `max_rounds` limits only the automatic return of a `changes-required` review; an author `implement`/`done` record is always sent for review.

#### Scenario: Author needs the user
- **WHEN** the author writes an `implement`/`blocked` record with a note
- **THEN** the user is notified with the note and the reviewer receives no message

#### Scenario: Rounds without a blocked record
- **WHEN** with `max_rounds: 3` the records are implement r1, review r1 `changes-required`, implement r2, review r2 `changes-required`, implement r3, review r3 `changes-required`
- **THEN** three reviews were requested, the messages name rounds 1, 2, and 3, and after the third review the user is notified that the limit was reached

#### Scenario: Rounds with one blocked record
- **WHEN** with `max_rounds: 3` the records are implement r1, review r1 `changes-required`, implement r2 `blocked`, implement r3 `done`, review r3 `changes-required`
- **THEN** two reviews were requested, the second names round 3, and after it the user is notified that the limit was reached

#### Scenario: Author continues after the limit
- **WHEN** with `max_rounds: 3` the records are implement r1, review r1 `changes-required`, implement r2, review r2 `changes-required`, implement r3 `blocked`, and after the user decides the author writes implement r4 `done`
- **THEN** the reviewer is asked for a third review naming round 4, and a `changes-required` result of it stops for the user

### Requirement: Design review requests name the design review
A message asking the reviewer of a design loop to review a round SHALL ask for a design review with `change-design-review` and SHALL name the change, round, commit, report directory, handoff writer, and from the second review on the previous report's absolute path.

#### Scenario: Resume after the user decides
- **WHEN** after a `blocked` record the author commits revised artifacts and writes an `implement`/`done` record within the round limit
- **THEN** the reviewer is asked for a design review of the new commit with that record's round and the previous report's path

### Requirement: Design repair requests give the author the handoff commands
After a design review returns `changes-required`, the message to the author SHALL name the change, round, reviewed commit, and report's absolute path. It SHALL tell the author to revise the planning artifacts and commit them without pushing, and SHALL give the full handoff writer commands for an `implement`/`done` record and for a `blocked` record with a note. It MUST NOT restate the findings.

#### Scenario: Changes required
- **WHEN** the design reviewer's round 1 record is `changes-required`
- **THEN** the author session receives the report path and both handoff commands, and no implementation is requested

### Requirement: A design pass stops for the user
On a `review`/`done`/`pass` record in a design loop, the hook SHALL notify the user that the design review passed for the reviewed commit and that implementation needs the user's instruction, and MUST NOT open or message any session. The notice SHALL give the commands that fit the loop: `handoff-cleanup <change-id> --yes`, then `handoff-start <change-id> --worktree here` from the author's checkout, which still holds `feature/<change-id>`.

#### Scenario: Pass
- **WHEN** a design review passes
- **THEN** the user receives one notice naming the commit, saying implementation needs their instruction, and giving the cleanup and `--worktree here` start commands, and no session is opened

### Requirement: Design loop cleanup keeps what the loop did not open
`handoff-cleanup <change-id>` on a design loop SHALL archive its records and review reports, close the reviewer session the loop opened, and remove the loop's change directory from the author's checkout. It SHALL remove from the author's checkout a Pi settings file the loop wrote that still holds what the loop wrote. It MUST NOT close the author session or a reviewer supplied with `--reviewer-session`, and MUST NOT remove the author's checkout.

#### Scenario: Author worktree is not the main worktree
- **WHEN** a design loop whose author works in a linked worktree passes and `handoff-cleanup <id> --yes` runs
- **THEN** the linked worktree and the author session remain, and the reviewer session the loop opened is closed

#### Scenario: A later implementation loop follows its own rules
- **WHEN** after the design cleanup an implementation loop is started with `--worktree here` in that linked worktree and later cleaned up
- **THEN** that cleanup follows the implementation loop's rules, which remove the linked worktree and keep the branch

#### Scenario: Pi reviewer settings in a linked author checkout
- **WHEN** a design loop with a Pi reviewer in a linked author checkout is cleaned up, and a second design loop with a different Pi model starts there
- **THEN** the first loop's `.pi/settings.json` was removed, the second reviewer opens with its own settings, and its cleanup removes them too

#### Scenario: User's own Pi settings are kept
- **WHEN** the author's checkout had a `.pi/settings.json` before the loop, or the user changed the one the loop wrote
- **THEN** cleanup leaves that file as it is

#### Scenario: Reused reviewer is kept
- **WHEN** the design loop was started with `--reviewer-session <id>` and is cleaned up
- **THEN** that reviewer session is not closed

### Requirement: Design loop cleanup stops before a partial result
Design loop cleanup SHALL remove the loop's Pi settings file before archiving or closing anything; if that removal fails it SHALL report the cause and change nothing else. It SHALL record the archive directory it chose in `loop.yaml` before copying, and a rerun SHALL reuse that directory.

#### Scenario: Pi settings cannot be removed
- **WHEN** cleanup cannot remove the `.pi/settings.json` the loop wrote
- **THEN** it exits non-zero naming the file, archives nothing, closes no session, and keeps the loop, so a rerun after fixing the cause cleans up normally

#### Scenario: Rerun after a failed close
- **WHEN** cleanup archived to `design-01/` and then failed to close the reviewer, and is run again
- **THEN** the rerun archives into `design-01/` again and creates no `design-02/`

### Requirement: Routing, start, and cleanup of a loop do not overlap
Routing a record, design start, and cleanup of a loop SHALL each hold one lock per change and checkout, kept outside the loop's change directory so that removing the loop does not remove it. Routing SHALL return without acting when the loop no longer exists once it holds the lock.

#### Scenario: Abandon while the reviewer is being opened
- **WHEN** routing of round 1 is opening the reviewer and has not recorded its session, and `handoff-cleanup <id> --abandon --yes` runs
- **THEN** cleanup waits until routing has recorded the reviewer, then closes that reviewer and archives the loop, so no reviewer is left unrecorded

#### Scenario: Design start routes round 1 under its own lock
- **WHEN** `handoff-start <id> --design` holds the lock and routes `01-implement.yaml`
- **THEN** the command finishes without waiting on itself and round 1 is routed once

#### Scenario: Old routing after the Change starts again
- **WHEN** a routing run waits for the lock while the loop is cleaned up and a new design loop for the same Change is started
- **THEN** the waiting run finds its loop gone or routes only after the new start has finished, and never writes a record of the old loop into the new one

### Requirement: A design reviewer being opened stays tracked until recorded
In a design loop, routing SHALL mark the reviewer as opening in `loop.yaml` before asking the host to open it, and SHALL clear the mark only after the reviewer session is recorded. While the mark is set and no reviewer session is recorded, routing SHALL NOT ask the host to open a reviewer and SHALL stop for the user, and cleanup SHALL refuse.

#### Scenario: Reviewer opened but not recorded
- **WHEN** routing opened the reviewer but could not record its session in `loop.yaml`, and `handoff-cleanup <id> --abandon --yes` runs
- **THEN** cleanup refuses, names that session, and archives and removes nothing until the session is recorded or the user has closed it

#### Scenario: Host reports failure after the create request
- **WHEN** the host's create command succeeded but the session did not appear in time, so the host reports failure
- **THEN** the opening mark stays, the user is notified to check the host, and later stops and manual retries open no second reviewer

#### Scenario: Neither the session nor the routing log could be written
- **WHEN** routing opened the reviewer, and writing both its session to `loop.yaml` and the routing log failed
- **THEN** the opening mark is still set, so cleanup refuses, says the session ID is unknown, and keeps the loop until the user clears the mark after closing the reviewer

### Requirement: Each design loop is archived separately
Each design loop of a Change SHALL be archived to a new directory `<main worktree>/.agent-handoff/archive/<change-id>/design-NN/`, where `NN` is the next unused two-digit number, and MUST NOT merge into or overwrite an earlier archive.

#### Scenario: Two design loops for one Change
- **WHEN** a design loop of `<id>` is cleaned up, a second design loop of `<id>` runs in the same checkout, and it is cleaned up too
- **THEN** `design-01/` and `design-02/` each hold their own `01-implement.yaml`, records, and reports, and the first archive is unchanged

### Requirement: Other loop commands respect the design phase
While a design loop exists for a Change, `handoff-start <change-id>` without `--design` SHALL refuse and suggest `handoff-cleanup <change-id>`.

#### Scenario: Implementation start during a design loop
- **WHEN** a design loop for `<id>` has not been cleaned up and `handoff-start <id> --worktree here` runs
- **THEN** it refuses, names the design loop, and suggests `handoff-cleanup <id>`

### Requirement: Doctor checks the design review role
`handoff-doctor` without a change SHALL also check `design_review` when `roles.yaml` defines it, and `handoff-doctor <change-id>` on a design loop SHALL check the loop's recorded review template and no finish role.

#### Scenario: Roles file without a design review template
- **WHEN** `handoff-doctor` runs and `roles.yaml` has no `design_review`
- **THEN** its output is the same as before this change
