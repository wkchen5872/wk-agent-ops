# agent-handoff-design-loop Specification

## Purpose

Run the design review of one OpenSpec Change as a handoff loop between the session that wrote the Change and a design
reviewer, so that review rounds, repairs, and stops for the user follow handoff records instead of hand-relayed messages.

## Requirements

### Requirement: Design review templates come from roles.yaml
Every stage of a design loop other than its start stage SHALL be opened from the section of `.agent-handoff/roles.yaml` that the stage's `role` names: `design_review` for the `review` stage of the example `design-review-flow`. `--set <stage>=<override>` SHALL override it for one design loop. A role template whose `worktree` is not `shared` SHALL be refused, because every stage of a design loop works in the author's checkout.

#### Scenario: Missing design review template
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs and `roles.yaml` has no `design_review` section
- **THEN** it refuses, names the missing section and the example file, writes no file, and opens no session

#### Scenario: Reviewer override for one loop
- **WHEN** `handoff-start <id> --workflow design-review-flow --set review=claude:opus:high` runs
- **THEN** the loop's recorded template of the `review` stage uses Claude Code with `opus` and `high`, its prompt is the one the stage and role give, and `roles.yaml` is unchanged

#### Scenario: Separate review worktree refused
- **WHEN** the `design_review` template sets `worktree: new`
- **THEN** design start refuses, writes no file, and opens no session

### Requirement: Design start adopts the current session as author
`handoff-start <change-id> --workflow <name>`, when the workflow's start stage has `role: starter`, SHALL start a design loop and record the session running the command as the author, the session of the start stage: a Herdr app terminal first, then a herdr pane, then a Xirp session. It SHALL take the author's tool from what that host reports for the session itself. It MUST NOT create a worktree or open an author session.

#### Scenario: Started from Claude Code in the Herdr app
- **WHEN** a Claude Code session in a Herdr app terminal runs `handoff-start <id> --workflow design-review-flow`
- **THEN** `loop.yaml` records that terminal as the session of the start stage `implement` with host `herdr-app` and harness `claude`, and the loop's start worktree is the current checkout

#### Scenario: Started from Codex in Xirp
- **WHEN** a Codex session managed by Xirp runs `handoff-start <id> --workflow design-review-flow`
- **THEN** `loop.yaml` records that Xirp session as the session of the start stage with host `xirp` and harness `codex`

### Requirement: Design start refuses an unidentified author
Design start SHALL refuse, writing no file and opening no session, when it does not run inside a supported host session, when the host cannot be queried, when the host reports no agent or an agent other than Claude Code, Codex, or Antigravity CLI, or when the author is a Pi session.

#### Scenario: Started outside any host
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs in a terminal that is not a Herdr app terminal, herdr pane, or Xirp session
- **THEN** it refuses and says that the command must run in the author's host session

#### Scenario: Host reports an unsupported agent
- **WHEN** the Xirp session running the command reports a current agent that is not a supported author tool
- **THEN** design start refuses and names the reported agent

### Requirement: A reused design reviewer must work in the author's checkout
`--session <stage>=<id>` SHALL be accepted in a design loop only for a stage other than the start stage, and only when `<id>` is not the author's session and the stage's host reports, for that session itself, the stage's tool as its agent and the author's checkout as its working directory. Otherwise design start SHALL refuse and change nothing.

#### Scenario: Reviewer session in another checkout
- **WHEN** `--session review=<id>` names a live session whose working directory is another worktree
- **THEN** design start refuses, names both directories, and writes no file

#### Scenario: Reviewer session runs another tool
- **WHEN** the tool of the `review` stage is Codex and `--session review=<id>` names a Claude Code session in the author's checkout, or a session whose agent the host does not report
- **THEN** design start refuses, names the reported agent, and writes no file

#### Scenario: Reviewer session is the author
- **WHEN** `--session review=<id>` names the session running design start
- **THEN** design start refuses and writes no file

#### Scenario: Reviewer session in the author's checkout
- **WHEN** `--session review=<id>` names another live session of the stage's tool working in the author's checkout
- **THEN** that session receives the `review` stage's message for round 1; its report and record are written in the author's checkout, and the record is routed

### Requirement: Design start verifies the planning version
Before writing anything, design start SHALL check that the current checkout is on `feature/<change-id>`, is clean, has the Change committed at `HEAD`, and that no loop for the Change exists in any worktree, and SHALL run the environment checks for every role it may open: the role of each stage other than the start stage, with any `--set` override applied. On failure it SHALL report the cause and change nothing.

#### Scenario: Planning artifacts not committed
- **WHEN** the Change directory has uncommitted edits
- **THEN** start refuses and asks the author to commit the artifacts first

#### Scenario: Wrong branch
- **WHEN** the current checkout is on `main`
- **THEN** start refuses and names the expected branch `feature/<change-id>`

#### Scenario: Review role other than design_review
- **WHEN** a project workflow's second stage names `architect`, `roles.yaml` has `architect` and no `design_review`, and design start runs
- **THEN** the checks run for `architect` and the loop starts

#### Scenario: Selected reviewer fails its checks
- **WHEN** the role of a stage other than the start stage names a tool that is not installed
- **THEN** design start refuses naming that role, writes no file, and opens no session

### Requirement: Design start hands round 1 to the reviewer
After its checks pass, design start SHALL write `loop.yaml` with `phase: design`, the workflow's stages, the author, and the recorded templates, then write the author's round 1 `done` record of the start stage at `HEAD` through the installed handoff writer, then route that record at once as the Stop hook would, which hands it to the start stage's `next`. Design loop records SHALL use the record format of any loop.

#### Scenario: One command starts the review
- **WHEN** design start of the example `design-review-flow` succeeds with no `--session` given
- **THEN** `01-implement.yaml` names the current `HEAD`, a session of the `review` stage is opened in the author's checkout from the design review template for round 1, and `loop.yaml` records it

### Requirement: A design start that stops part way can be continued
If design start fails before the round 1 record exists, it SHALL remove the `loop.yaml` it wrote. Once the round 1 record exists, a failed or unconfirmed routing of it SHALL have the same outcome, notice, and retry as a Stop hook run, and the loop SHALL be kept. Running design start again for that Change SHALL refuse, write no record, and name the retry command and `handoff-cleanup <change-id> --abandon`.

#### Scenario: Reviewer could not be opened
- **WHEN** the round 1 record was written and the reviewer session could not be opened
- **THEN** the loop and `01-implement.yaml` remain unprocessed, the user receives one attention notice with the retry command, and a later retry opens one reviewer for round 1

#### Scenario: Start run twice
- **WHEN** design start runs again for a Change whose design loop already has `01-implement.yaml`
- **THEN** it refuses, writes no second record, and names `handoff-route --foreground` and `handoff-cleanup <change-id> --abandon`

### Requirement: Design rounds follow the loop's routing rules
In a loop with `phase: design`, the hook SHALL apply the same record checks, blocked handling, delivery outcomes, and round counting as any loop. The round of a record SHALL be the number of records of its own stage so far, so a `blocked` record counts for its stage. A stage's `max_round` SHALL limit the handing of work to that stage as in any loop, for the start stage and for any other stage alike.

#### Scenario: Reviewing stage is at its limit
- **WHEN** the `review` stage sets `max_round: 1`, has written one `failure` record, and the author writes the next `done` record of the start stage
- **THEN** the record is not handed to `review`, and the user is notified naming `handoff-set <change-id> review --max-round <n>`

#### Scenario: Limit of the reviewing stage raised
- **WHEN** that loop is stopped at the limit and `handoff-set <change-id> review --max-round 2` runs
- **THEN** the waiting record is handed to `review` once

#### Scenario: A session of the design loop is gone
- **WHEN** the newest record is `blocked` and the session of its stage no longer exists
- **THEN** no role is replaced; the user abandons the loop with `handoff-cleanup <change-id> --abandon --yes` and starts the design loop again

#### Scenario: Author needs the user
- **WHEN** the author writes a `blocked` record of the start stage with a note
- **THEN** the user is notified with the note and no other stage receives a message

#### Scenario: Rounds without a blocked record
- **WHEN** in the example `design-review-flow` with `max_round: 3` the records are implement r1, review r1 `failure`, implement r2, review r2 `failure`, implement r3, review r3 `failure`
- **THEN** three reviews were requested, the messages name rounds 1, 2, and 3, and after the third review the user is notified that the limit was reached

#### Scenario: Rounds with one blocked record
- **WHEN** with `max_round: 3` the records are implement r1, review r1 `failure`, implement r2 `blocked`, implement r3 `done`, review r2 `failure`
- **THEN** two reviews were requested, the second names round 2, and after it the user is notified that the limit was reached, because `implement` has three records

#### Scenario: Author continues after the limit
- **WHEN** with `max_round: 3` the records are implement r1, review r1 `failure`, implement r2, review r2 `failure`, implement r3 `blocked`, and after the user decides the author writes implement r4 `done`
- **THEN** the reviewer is asked for a third review naming round 3, and a `failure` result of it stops for the user

### Requirement: A design pass stops for the user
On a `done` record whose stage has `next: end` in a design loop, the hook SHALL notify the user, as an attention notice, that the design review passed for the reviewed commit and that implementation needs the user's instruction, and MUST NOT open any session or message any stage. The notice SHALL give the commands that fit the loop: `handoff-cleanup <change-id> --yes`, then `handoff-start <change-id> --worktree here` from the author's checkout, which still holds `feature/<change-id>`.

#### Scenario: Pass
- **WHEN** a design review passes
- **THEN** the user receives one attention notice naming the commit, saying implementation needs their instruction, and giving the cleanup and `--worktree here` start commands, and no session is opened

### Requirement: Design loop cleanup keeps what the loop did not open
`handoff-cleanup <change-id>` on a design loop SHALL archive its records and review reports, close the sessions the loop opened, and remove the loop's change directory from the author's checkout. It SHALL remove from the author's checkout a Pi settings file the loop wrote that still holds what the loop wrote. It MUST NOT close the author session or a session supplied with `--session`, and MUST NOT remove the author's checkout.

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
- **WHEN** the design loop was started with `--session review=<id>` and is cleaned up
- **THEN** that reviewer session is not closed

### Requirement: Each design loop is archived separately
Each design loop of a Change SHALL be archived to a new directory `<main worktree>/.agent-handoff/archive/<change-id>/design-NN/`, where `NN` is the next unused two-digit number, and MUST NOT merge into or overwrite an earlier archive.

#### Scenario: Two design loops for one Change
- **WHEN** a design loop of `<id>` is cleaned up, a second design loop of `<id>` runs in the same checkout, and it is cleaned up too
- **THEN** `design-01/` and `design-02/` each hold their own `01-implement.yaml`, records, and reports, and the first archive is unchanged

### Requirement: Other loop commands respect the design phase
While a design loop exists for a Change, another `handoff-start <change-id>`, with any workflow, SHALL refuse and suggest `handoff-cleanup <change-id>`.

#### Scenario: Implementation start during a design loop
- **WHEN** a design loop for `<id>` has not been cleaned up and `handoff-start <id> --worktree here` runs
- **THEN** it refuses, names the design loop, and suggests `handoff-cleanup <id>`

### Requirement: Doctor checks the design review role
`handoff-doctor` without a change SHALL also check `design_review` when `roles.yaml` defines it, and `handoff-doctor <change-id>` on a design loop SHALL check the recorded template of every stage other than the start stage, and no other role.

#### Scenario: Roles file without a design review template
- **WHEN** `handoff-doctor` runs and `roles.yaml` has no `design_review`
- **THEN** its output has no design review check

#### Scenario: Doctor on a design loop
- **WHEN** `handoff-doctor <change-id>` runs on a loop of the example `design-review-flow`
- **THEN** it checks the recorded template of `review` and reports no check for the author or for a `closer` role

### Requirement: A design loop takes its round limit from its workflow
A design loop SHALL stop automatic repair at the `max_round` its workflow sets for the stage the work returns to: when a `failure` record would return work to a stage that has written that many records, the hook SHALL notify the user instead of asking that stage to continue. The notice SHALL name `handoff-set <change-id> <stage> --max-round <n>` as the way to continue.

#### Scenario: Limit from the built-in workflow
- **WHEN** the third review of a loop started with `--workflow design-review-flow` records `failure`
- **THEN** the user is notified that the round limit was reached, with the command `handoff-set <change-id> implement --max-round <n>`, and the author receives no repair request

#### Scenario: Limit from a project workflow
- **WHEN** a project workflow whose start stage has `role: starter` sets `max_round: 5` on it and its second review records `failure`
- **THEN** the author receives the repair request

### Requirement: The author is told when a design loop stops
A design loop SHALL record the author as the loop's starter. When the workflow sets `end: starter`, a design loop that reaches `end` SHALL also send the author one message saying the review passed. When a stage sets `blocked: starter`, a record of that stage that makes the loop wait for the user SHALL also send the author one message. Both follow the starter rules of `agent-handoff-routing`; the notice to the user is unchanged.

#### Scenario: Pass with the built-in workflow
- **WHEN** a design review of a loop started with `--workflow design-review-flow` passes
- **THEN** the user receives the pass notice and the author session receives one message naming the reviewed commit

#### Scenario: Round limit reached
- **WHEN** the review at the round limit records `failure` in such a loop
- **THEN** the user receives the limit notice and the author session receives one message saying the loop stopped at the limit

#### Scenario: Workflow tells only the user
- **WHEN** a project workflow whose start stage has `role: starter` sets no `end` and its review passes
- **THEN** only the user is notified

### Requirement: The example files give the design reviewer its task
The example roles file SHALL include a `design_review` template whose `instructions` say to review the design with the `change-design-review` skill and where to save the report. The example `design-review-flow` SHALL set a review `prompt` that names the change, round, commit, previous report, and handed-over record. The runtime SHALL hold no design review task.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` and `workflows.yaml` from the examples
- **THEN** `handoff-doctor` checks a `design_review` role, and the reviewer opened by `handoff-start <id> --workflow design-review-flow` is given the example review prompt for round 1 followed by the template's instructions

### Requirement: Design loop messages come from the workflow's stages
In a design loop every stage SHALL be given its own stage's message for every round. When a `failure` record returns work to the start stage, the author SHALL be sent that stage's message: its `prompt` with the round's placeholders filled, followed by the record line with the writer command for a record of that stage. The author's message SHALL hold no role instructions and no launch information.

#### Scenario: Changes required
- **WHEN** in the example `design-review-flow` the design reviewer's round 1 record is `failure` and the `implement` stage's prompt is `Revise {change} per {report}`
- **THEN** the author session receives that text with the report's absolute path, then the writer command with `--change <id> --role implement`

#### Scenario: Resume after the user decides
- **WHEN** after a `blocked` record the author commits revised artifacts and writes a `done` record of the start stage within the round limit
- **THEN** the next stage receives its stage's message for the round of the record it will write, with the new commit and the previous report's path

#### Scenario: Author can write the record from the message
- **WHEN** the author runs the writer command its message gives, adding `--status done --head HEAD --note "<text>"`, in a checkout whose path contains a space
- **THEN** the next record of the start stage is written
