# Spec Delta

## Purpose

Run the design review of one OpenSpec Change as a handoff loop between the session that wrote the Change and a design
reviewer, so that review rounds, repairs, and stops for the user follow handoff records instead of hand-relayed messages.

## ADDED Requirements

### Requirement: Design review templates come from roles.yaml
The design reviewer SHALL be opened from the `design_review` section of `.agent-handoff/roles.yaml`, which defines the same fields as the `review` template. `--review <override>` SHALL override it for one design loop, and `--reviewer-session <id>` SHALL reuse an existing session as the design reviewer.

#### Scenario: Missing design review template
- **WHEN** `handoff-start <id> --design` runs and `roles.yaml` has no `design_review` section
- **THEN** it refuses, names the missing section and the example file, writes no file, and opens no session

#### Scenario: Reviewer override for one loop
- **WHEN** `handoff-start <id> --design --review claude:opus:high` runs
- **THEN** the loop's recorded review template uses Claude Code with `opus` and `high`, the prompt's skill call follows the new tool, and `roles.yaml` is unchanged

### Requirement: The example roles file has a design review template
The example roles file SHALL include a `design_review` template whose prompt calls `change-design-review` and passes the change, round, commit, report directory, previous report, handoff writer, and author line.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` from the example
- **THEN** `handoff-doctor` checks a `design_review` role and its prompt names `change-design-review`

### Requirement: Design start adopts the current session as author
`handoff-start <change-id> --design` SHALL record the session running the command as the author (the loop's implementer): a Herdr app terminal first, then a herdr pane, then a Xirp session. It SHALL take the author's tool from what the host reports for that session. It MUST NOT create a worktree or open an author session.

#### Scenario: Started from Claude Code in the Herdr app
- **WHEN** a Claude Code session in a Herdr app terminal runs `handoff-start <id> --design`
- **THEN** `loop.yaml` records that terminal as the implementer session with host `herdr-app` and harness `claude`, and the implementer worktree is the current checkout

### Requirement: Design start refuses an unidentified author
Design start SHALL refuse, writing no file and opening no session, when it does not run inside a supported host session, when the host does not report exactly one supported author tool, or when the author tool is Pi.

#### Scenario: Started outside any host
- **WHEN** `handoff-start <id> --design` runs in a terminal that is not a Herdr app terminal, herdr pane, or Xirp session
- **THEN** it refuses and says that the command must run in the author's host session

### Requirement: Design start verifies the planning version
Before writing anything, design start SHALL check that the current checkout is on `feature/<change-id>`, is clean, has the Change committed at `HEAD`, and that no loop for the Change exists in any worktree. It SHALL run the environment checks for `design_review`, and with `--then-impl` also for `implement`, `review`, and `finish`. On failure it SHALL report the cause and change nothing.

#### Scenario: Planning artifacts not committed
- **WHEN** the Change directory has uncommitted edits
- **THEN** start refuses and asks the author to commit the artifacts first

#### Scenario: Wrong branch
- **WHEN** the current checkout is on `main`
- **THEN** start refuses and names the expected branch `feature/<change-id>`

### Requirement: Design start hands round 1 to the reviewer
After its checks pass, design start SHALL write `loop.yaml` with `phase: design`, the round limit, the author, the recorded templates, and whether `--then-impl` was given. It SHALL then write the author's round 1 `implement`/`done` record at `HEAD` through the installed handoff writer and route it at once as the Stop hook would. Design loop records SHALL use the existing record format and roles.

#### Scenario: One command starts the review
- **WHEN** design start succeeds with no reviewer session given
- **THEN** `01-implement.yaml` names the current `HEAD`, a reviewer session is opened from the design review template for round 1, and `loop.yaml` records it

#### Scenario: Existing reviewer session
- **WHEN** design start runs with `--reviewer-session <id>` for a live session of the design review tool
- **THEN** that session receives a round 1 design review message and no reviewer session is opened

### Requirement: Design rounds follow the loop's routing rules
In a loop with `phase: design`, the hook SHALL apply the same record checks, round limit, blocked handling, and delivery outcomes as an implementation loop.

#### Scenario: Author needs the user
- **WHEN** the author writes an `implement`/`blocked` record with a note
- **THEN** the user is notified with the note and the reviewer receives no message

#### Scenario: Round limit
- **WHEN** a design review returns `changes-required` in the round equal to `max_rounds`
- **THEN** the user is notified that the limit was reached and the author receives no message

### Requirement: Design review requests name the design review
A message asking the reviewer of a design loop to review a round SHALL ask for a design review with `change-design-review` and SHALL name the change, round, commit, report directory, handoff writer, and from round 2 on the previous report's absolute path.

#### Scenario: Resume after the user decides
- **WHEN** after a `blocked` record the author commits revised artifacts and writes an `implement`/`done` record
- **THEN** the reviewer is asked for a design review of the new commit in the next round with the previous report's path

### Requirement: Design repair requests give the author the handoff commands
After a design review returns `changes-required`, the message to the author SHALL name the change, round, reviewed commit, and report's absolute path. It SHALL tell the author to revise the planning artifacts and commit them without pushing, and SHALL give the full handoff writer commands for an `implement`/`done` record and for a `blocked` record with a note. It MUST NOT restate the findings.

#### Scenario: Changes required
- **WHEN** the design reviewer's round 1 record is `changes-required`
- **THEN** the author session receives the report path and both handoff commands, and no implementation is requested

### Requirement: A design pass stops unless implementation was pre-authorized
On a `review`/`pass` record in a design loop started without `--then-impl`, the hook SHALL notify the user that the design review passed for the reviewed commit and that implementation needs the user's instruction, and MUST NOT open or message any session.

#### Scenario: Pass without pre-authorization
- **WHEN** a design review passes in a loop started without `--then-impl`
- **THEN** the user receives one notice naming the commit and saying implementation needs their instruction, and no session is opened

### Requirement: A pre-authorized design pass starts implementation
On a `review`/`pass` record in a design loop started with `--then-impl`, the hook SHALL clean up the design loop as `handoff-cleanup` does, except that it MUST NOT close the reviewer session whose stop triggered it and SHALL name that session in the notice. It SHALL then start the implementation loop in the author's checkout as `handoff-start <change-id> --worktree here` does. On any failure it SHALL stop and notify the user with the cause and the command to run.

#### Scenario: Pass with pre-authorization
- **WHEN** a design review passes in a loop started with `--then-impl`
- **THEN** the design records are archived under `archive/<id>/design/`, the author session is kept, and an implementer session opens in the author's checkout from the implement template

#### Scenario: Implementation start fails after the pass
- **WHEN** the design loop was archived but the implementation start fails its checks
- **THEN** the user is notified with the reason and told to run `handoff-start <id> --worktree here` after fixing it

### Requirement: Design loop cleanup keeps what the loop did not open
`handoff-cleanup <change-id>` on a design loop SHALL archive its records and review reports to `<main worktree>/.agent-handoff/archive/<change-id>/design/`, close the reviewer session the loop opened, remove a separate review worktree it created, and remove the loop's change directory. It MUST NOT close the author session or a reviewer supplied with `--reviewer-session`, or remove the author's checkout.

#### Scenario: Author worktree is not the main worktree
- **WHEN** a design loop whose author works in a linked worktree passes and `handoff-cleanup <id> --yes` runs
- **THEN** the linked worktree and the author session remain, and the records are in `archive/<id>/design/`

#### Scenario: Reused reviewer is kept
- **WHEN** the design loop was started with `--reviewer-session <id>` and is cleaned up
- **THEN** that reviewer session is not closed

### Requirement: Other loop commands respect the design phase
While a design loop exists for a Change, `handoff-start <change-id>` without `--design` SHALL refuse and suggest `handoff-cleanup <change-id>`; `handoff-finish` SHALL refuse; and `handoff-role` SHALL accept only the `review` role.

#### Scenario: Implementation start during a design loop
- **WHEN** a design loop for `<id>` has not been cleaned up and `handoff-start <id>` runs
- **THEN** it refuses, names the design loop, and suggests `handoff-cleanup <id>`

#### Scenario: Finish in a design loop
- **WHEN** `handoff-finish <id>` runs for a design loop
- **THEN** it refuses and opens no session

### Requirement: Doctor checks the design review role
`handoff-doctor` without a change SHALL also check `design_review` when `roles.yaml` defines it, and `handoff-doctor <change-id>` on a design loop SHALL check the loop's recorded review template and no finish role.

#### Scenario: Roles file without a design review template
- **WHEN** `handoff-doctor` runs and `roles.yaml` has no `design_review`
- **THEN** its output is the same as before this change
