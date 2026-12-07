## MODIFIED Requirements

### Requirement: Design review templates come from roles.yaml
The design reviewer SHALL be opened from the section of `.agent-handoff/roles.yaml` that the workflow's review stage names: `design_review` in the built-in `design-review-flow`. `--review <override>` SHALL override it for one design loop. A `design_review` template whose `worktree` is not `shared` SHALL be refused, because the design reviewer works in the author's checkout.

#### Scenario: Missing design review template
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs and `roles.yaml` has no `design_review` section
- **THEN** it refuses, names the missing section and the example file, writes no file, and opens no session

#### Scenario: Reviewer override for one loop
- **WHEN** `handoff-start <id> --workflow design-review-flow --review claude:opus:high` runs
- **THEN** the loop's recorded review template uses Claude Code with `opus` and `high`, the prompt's skill call follows the new tool, and `roles.yaml` is unchanged

#### Scenario: Separate review worktree refused
- **WHEN** the `design_review` template sets `worktree: new`
- **THEN** design start refuses, writes no file, and opens no session

### Requirement: The example roles file has a design review template
The example roles file SHALL include a `design_review` template. The design reviewer's prompt SHALL be built in: it calls `change-design-review` in the reviewer tool's syntax and passes the change, round, commit, report directory, previous report, handoff writer, and author line, followed by the template's `instructions` when it has any.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` from the example
- **THEN** `handoff-doctor` checks a `design_review` role, and the reviewer opened by `handoff-start <id> --workflow design-review-flow` is given a prompt that starts with the `change-design-review` call

### Requirement: Design start adopts the current session as author
`handoff-start <change-id> --workflow <name>`, when the workflow's implement role is `starter`, SHALL start a design loop and record the session running the command as the author (the loop's implementer): a Herdr app terminal first, then a herdr pane, then a Xirp session. It SHALL take the author's tool from what that host reports for the session itself. It MUST NOT create a worktree or open an author session.

#### Scenario: Started from Claude Code in the Herdr app
- **WHEN** a Claude Code session in a Herdr app terminal runs `handoff-start <id> --workflow design-review-flow`
- **THEN** `loop.yaml` records that terminal as the implementer session with host `herdr-app` and harness `claude`, and the implementer worktree is the current checkout

#### Scenario: Started from Codex in Xirp
- **WHEN** a Codex session managed by Xirp runs `handoff-start <id> --workflow design-review-flow`
- **THEN** `loop.yaml` records that Xirp session as the implementer with host `xirp` and harness `codex`

### Requirement: Design start refuses an unidentified author
Design start SHALL refuse, writing no file and opening no session, when it does not run inside a supported host session, when the host cannot be queried, when the host reports no agent or an agent other than Claude Code, Codex, or Antigravity CLI, or when the author is a Pi session.

#### Scenario: Started outside any host
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs in a terminal that is not a Herdr app terminal, herdr pane, or Xirp session
- **THEN** it refuses and says that the command must run in the author's host session

#### Scenario: Host reports an unsupported agent
- **WHEN** the Xirp session running the command reports a current agent that is not a supported author tool
- **THEN** design start refuses and names the reported agent

### Requirement: Other loop commands respect the design phase
While a design loop exists for a Change, another `handoff-start <change-id>`, with any workflow, SHALL refuse and suggest `handoff-cleanup <change-id>`.

#### Scenario: Implementation start during a design loop
- **WHEN** a design loop for `<id>` has not been cleaned up and `handoff-start <id> --worktree here` runs
- **THEN** it refuses, names the design loop, and suggests `handoff-cleanup <id>`

### Requirement: Design rounds follow the loop's routing rules
In a loop with `phase: design`, the hook SHALL apply the same record checks, blocked handling, delivery outcomes, and round counting as an implementation loop. The round of a record SHALL be the number of author records so far, so a `blocked` author record counts. As in an implementation loop, the implement stage's `max_round` limits only the automatic return of a `changes-required` review; an author `implement`/`done` record is always sent for review.

#### Scenario: Author needs the user
- **WHEN** the author writes an `implement`/`blocked` record with a note
- **THEN** the user is notified with the note and the reviewer receives no message

#### Scenario: Rounds without a blocked record
- **WHEN** with `max_round: 3` the records are implement r1, review r1 `changes-required`, implement r2, review r2 `changes-required`, implement r3, review r3 `changes-required`
- **THEN** three reviews were requested, the messages name rounds 1, 2, and 3, and after the third review the user is notified that the limit was reached

#### Scenario: Rounds with one blocked record
- **WHEN** with `max_round: 3` the records are implement r1, review r1 `changes-required`, implement r2 `blocked`, implement r3 `done`, review r3 `changes-required`
- **THEN** two reviews were requested, the second names round 3, and after it the user is notified that the limit was reached

#### Scenario: Author continues after the limit
- **WHEN** with `max_round: 3` the records are implement r1, review r1 `changes-required`, implement r2, review r2 `changes-required`, implement r3 `blocked`, and after the user decides the author writes implement r4 `done`
- **THEN** the reviewer is asked for a third review naming round 4, and a `changes-required` result of it stops for the user

### Requirement: A design pass stops for the user
On a `review`/`done`/`pass` record in a design loop, the hook SHALL notify the user that the design review passed for the reviewed commit and that implementation needs the user's instruction, and MUST NOT open any session or message the reviewer. The notice SHALL give the commands that fit the loop: `handoff-cleanup <change-id> --yes`, then `handoff-start <change-id> --worktree here` from the author's checkout, which still holds `feature/<change-id>`.

#### Scenario: Pass
- **WHEN** a design review passes
- **THEN** the user receives one notice naming the commit, saying implementation needs their instruction, and giving the cleanup and `--worktree here` start commands, and no session is opened

### Requirement: Design start verifies the planning version
Before writing anything, design start SHALL check that the current checkout is on `feature/<change-id>`, is clean, has the Change committed at `HEAD`, and that no loop for the Change exists in any worktree, and SHALL run the environment checks for the reviewer it will open: the review stage's role with any `--review` override applied. On failure it SHALL report the cause and change nothing.

#### Scenario: Planning artifacts not committed
- **WHEN** the Change directory has uncommitted edits
- **THEN** start refuses and asks the author to commit the artifacts first

#### Scenario: Wrong branch
- **WHEN** the current checkout is on `main`
- **THEN** start refuses and names the expected branch `feature/<change-id>`

#### Scenario: Review role other than design_review
- **WHEN** a project workflow's review stage names `architect`, `roles.yaml` has `architect` and no `design_review`, and design start runs
- **THEN** the checks run for `architect` and the loop starts

#### Scenario: Selected reviewer fails its checks
- **WHEN** the review stage's role names a tool that is not installed
- **THEN** design start refuses naming that role, writes no file, and opens no session

## REMOVED Requirements

### Requirement: A design loop has a fixed round limit
**Reason**: The limit is now the implement stage's `max_round` of the loop's workflow.
**Migration**: The built-in `design-review-flow` keeps 3. To change it, set `max_round` in a project workflow, or run `handoff-set <branch> implement --max-round <n>` on a running loop.

## ADDED Requirements

### Requirement: A design loop takes its round limit from its workflow
A design loop SHALL stop automatic repair at the implement stage's `max_round` of its workflow: when the review of that round returns `changes-required`, the hook SHALL notify the user instead of asking the author to continue. The notice SHALL name `handoff-set <change-id> implement --max-round <n>` as the way to continue.

#### Scenario: Limit from the built-in workflow
- **WHEN** the third review of a loop started with `--workflow design-review-flow` returns `changes-required`
- **THEN** the user is notified that the round limit was reached, with the `handoff-set` command, and the author receives no repair request

#### Scenario: Limit from a project workflow
- **WHEN** a project workflow whose implement stage has `role: starter` sets `max_round: 5` and its second review returns `changes-required`
- **THEN** the author receives the repair request

### Requirement: The author is told when a design loop stops
A design loop SHALL record the author as the loop's starter. When the workflow sets `end: starter`, a passing design review SHALL also send the author one message saying the review passed. When the review stage sets `blocked: starter`, a review record that makes the loop wait for the user SHALL also send the author one message. Both follow the starter rules of `agent-handoff-routing`; the notice to the user is unchanged.

#### Scenario: Pass with the built-in workflow
- **WHEN** a design review of a loop started with `--workflow design-review-flow` passes
- **THEN** the user receives the pass notice and the author session receives one message naming the reviewed commit

#### Scenario: Round limit reached
- **WHEN** the review at the round limit returns `changes-required` in such a loop
- **THEN** the user receives the limit notice and the author session receives one message saying the loop stopped at the limit

#### Scenario: Workflow tells only the user
- **WHEN** a project workflow whose implement stage has `role: starter` sets no `end` and its review passes
- **THEN** only the user is notified
