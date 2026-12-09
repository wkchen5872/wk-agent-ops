## ADDED Requirements

### Requirement: A record's round counts the records of its stage
The `round` of a record SHALL be the number of records its stage has written in the loop, counting the record being written and every worktree of the loop. It SHALL NOT be taken from the records of another stage.

#### Scenario: First record of each stage
- **WHEN** an `auto-deployment` loop holds `01-deployment.yaml` and the `log` stage writes its first record
- **THEN** `02-log.yaml` has `round: 1`

#### Scenario: Stage runs again after a failure
- **WHEN** the loop holds `01-deployment.yaml`, `02-log.yaml` with `status: failure`, and `deployment` writes again
- **THEN** `03-deployment.yaml` has `round: 2`

#### Scenario: Stages that ran a different number of times
- **WHEN** `deployment` has written three records, `log` has written two, and `log` writes again
- **THEN** the new `log` record has `round: 3`

#### Scenario: Example workflow keeps its rounds
- **WHEN** a `coding-review-flow` loop alternates `implement` and `review` records
- **THEN** each `review` record has the same `round` as the `implement` record it reviewed

#### Scenario: Third stage of the example workflow
- **WHEN** the `finish` stage of a `coding-auto-flow` loop writes its first record after two rounds of `implement` and `review`
- **THEN** that record has `round: 1`

### Requirement: loop.yaml names its sections after the stages
`loop.yaml` in the change directory SHALL record the change ID, the workflow's name, and its `start` stage. For each stage of the workflow it SHALL hold `stage_<stage>` (the stage's `next`, `failure`, `max_round`, and `blocked`), `template_<stage>` (the role template and the stage's prompt and worktree setting), and `session_<stage>` (host, session, and worktree once known). It SHALL hold no section named after a fixed role, and SHALL NOT record which worktree has the branch: git is asked.

#### Scenario: Custom workflow
- **WHEN** `handoff-start` starts an `auto-deployment` loop (`start: deployment`, then `log`)
- **THEN** `loop.yaml` records `start: deployment` and holds `stage_deployment`, `template_deployment`, `session_deployment`, `stage_log`, `template_log`, and `session_log`, and no `implementer`, `reviewer`, `finish`, or `<name>_template` section

#### Scenario: Later stage is filled in when it opens
- **WHEN** the loop has just started and nothing was handed to `log` yet
- **THEN** `session_deployment` lists the opened session and the start worktree, and `session_log` has no session and no worktree

#### Scenario: Host of each stage is recorded
- **WHEN** a loop starts with `deployment` on `host: xirp` and `log` on `host: herdr`
- **THEN** `loop.yaml` records `xirp` for `deployment` and `herdr` with its herdr session for `log`

#### Scenario: Stage worktree is recorded with the template
- **WHEN** the `log` stage sets `worktree: new`
- **THEN** `template_log` has `worktree: new`, and `session_log.worktree` is filled when that worktree is created

#### Scenario: Branch holder is not recorded
- **WHEN** the branch is moved from the start worktree to the worktree of `log`
- **THEN** no copy of `loop.yaml` changes because of the move, and the worktree that has the branch is the one git reports

#### Scenario: Example workflow
- **WHEN** `handoff-start` starts a `coding-review-flow` loop
- **THEN** `loop.yaml` records `start: implement` and holds the three sections for `implement` and for `review`, none for `finish`, and no `delivery` key

### Requirement: loop.yaml fixes the loop's settings at start
A loop SHALL keep using the stage settings and role templates recorded in its `loop.yaml`, whatever `workflows.yaml` and `roles.yaml` say later. A Pi role's template SHALL record its harness, provider, model, effort, and billing. A design loop SHALL also record `phase: design`, the author's adopted session, host, and tool under its start stage. A task loop SHALL also record `phase: task` and its starting commit as `base`.

#### Scenario: Templates are fixed per loop
- **WHEN** the repository's role templates are edited while a loop is running
- **THEN** that loop keeps using the templates recorded in its `loop.yaml`

#### Scenario: Workflow is fixed per loop
- **WHEN** `workflows.yaml` is edited while a loop is running
- **THEN** that loop keeps using the stage settings recorded in its `loop.yaml`

#### Scenario: Pi template is recorded
- **WHEN** `handoff-start` opens a Pi role for the start stage from `roles.yaml` or from an override
- **THEN** that stage's template in `loop.yaml` records the harness, provider, model, effort, and billing

#### Scenario: Design loop configuration
- **WHEN** `handoff-start add-export --workflow design-review-flow` succeeds from a Herdr app terminal running Claude Code
- **THEN** `loop.yaml` records `phase: design`, `start: implement`, the terminal as the adopted session of `implement` with host `herdr-app` and harness `claude`, the template of `review`, and the author's checkout as the worktree of both stages

#### Scenario: Task loop configuration
- **WHEN** `handoff-start --name fix-readme --prompt "tidy the README"` succeeds in a checkout whose `HEAD` is `abc1234`
- **THEN** `loop.yaml` records `change: fix-readme`, `phase: task`, `base` as that commit, the checkout as the start worktree, and one set of sections for every stage of the task workflow

## MODIFIED Requirements

### Requirement: Each round produces one numbered record
Each handoff SHALL be a new file named `<NN>-<stage>.yaml`, where `NN` is the next two-digit sequence number across all worktrees listed in the loop configuration (or the current change directory when there is none) and `<stage>` is the name of the stage that writes it, as the loop's workflow spells it. Any stage name a workflow may define is a valid file name. Existing records MUST NOT be overwritten.

#### Scenario: Records accumulate in order
- **WHEN** the directory already contains `01-deployment.yaml` and `02-log.yaml` and the `deployment` stage records a new handoff
- **THEN** the new record is `03-deployment.yaml` and the earlier files are unchanged

#### Scenario: Sequence spans a separate review worktree
- **WHEN** the start worktree A holds `01-implement.yaml`, the worktree B of a `review` stage with `worktree: new` holds `02-review.yaml`, and the implementer in A records a new handoff
- **THEN** the new record in A is `03-implement.yaml`

#### Scenario: Stage name with a hyphen
- **WHEN** a stage named `smoke-test` writes the fourth record of a loop
- **THEN** the record is `04-smoke-test.yaml` and routing reads it as a record of `smoke-test`

### Requirement: Records carry one status and their evidence
A record SHALL contain `change`, `round`, `role` (the name of the stage that wrote it), `status` (`done`, `failure`, or `blocked`), `head`, `note` (one sentence, never empty), and `at` (ISO 8601 with offset). `head` is the commit handed to the stage when the stage has `failure`, and otherwise the commit the stage finished at. A record MAY contain `report` (a path relative to the root of its worktree), and a `failure` record SHALL contain it. A record SHALL NOT contain `verdict`.

#### Scenario: Failure record is complete
- **WHEN** the `review` stage of a `coding-review-flow` loop records that the round needs changes
- **THEN** the record has `role: review`, `status: failure`, the reviewed `head`, the `report` path, a `note`, and no `verdict`

#### Scenario: Passing review record
- **WHEN** the `review` stage records a passing round
- **THEN** the record has `role: review`, `status: done`, the reviewed `head`, a `note`, and no `verdict`

#### Scenario: Blocked review states the reason
- **WHEN** a stage cannot finish its round and needs the user
- **THEN** the record has `status: blocked`, a `note` stating why it is blocked, and no `verdict`

#### Scenario: Implement record
- **WHEN** the `implement` stage records a finished round
- **THEN** the record has `role: implement`, `status: done`, its own `HEAD` as `head`, a `note`, and no `verdict`

#### Scenario: Any role may attach a report
- **WHEN** a stage without `failure` records `status: done` with `--report` naming a file in its worktree
- **THEN** the record contains that `report` path

#### Scenario: Record of a custom stage
- **WHEN** the `log` stage of an `auto-deployment` loop, which has `failure: deployment`, records a failure on the commit X handed to it
- **THEN** the record has `role: log`, `status: failure`, `head` X, and the `report` path

### Requirement: The writer checks a record before writing it
The `handoff-write` command SHALL reject a record with a missing required field, an empty `note`, an unknown status, a `--role` that is not a stage of the loop's workflow, a `--verdict` argument, `status: failure` from a stage that sets no `failure` or without a `report`, a `head` that is not a commit in the current repository, or a `report` that is not an existing file whose resolved path lies inside the worktree. A rejected record MUST NOT leave a partial file.

#### Scenario: Unknown status is rejected
- **WHEN** `handoff-write` is called with `--role review --status approve`
- **THEN** it exits non-zero, names the allowed values, and writes nothing

#### Scenario: Verdict argument is rejected
- **WHEN** `handoff-write` is called with `--role review --status done --verdict pass`
- **THEN** it exits non-zero and writes nothing; the message says that `--verdict` was removed, that a call whose status or verdict was `blocked` uses `--status blocked`, and that otherwise `pass` becomes `--status done` and `changes-required` becomes `--status failure`

#### Scenario: Failure from a role with no failure route
- **WHEN** `handoff-write` is called with `--role deployment --status failure --report r.md` in a loop whose `deployment` stage sets no `failure`
- **THEN** it exits non-zero, says that the `deployment` stage has no `failure` route and can record only `done` or `blocked`, and writes nothing

#### Scenario: Failure without a report
- **WHEN** `handoff-write` is called with `--role log --status failure` and no `--report`, in a loop whose `log` stage sets `failure`
- **THEN** it exits non-zero, says that a failure record needs `--report`, and writes nothing

#### Scenario: Missing note
- **WHEN** `handoff-write` is called with every other argument valid and no `--note`, or a `--note` that is blank
- **THEN** it exits non-zero, says that `--note` is required, and writes nothing

#### Scenario: Head must exist
- **WHEN** `--head` names a commit that does not exist in the repository
- **THEN** it exits non-zero and writes nothing

#### Scenario: Report path leaves the worktree
- **WHEN** `--report` is `../notes/r.md`, or names a symbolic link inside the worktree whose target is a file outside it
- **THEN** it exits non-zero, says that the report must be inside this worktree, and writes nothing

#### Scenario: Report inside the worktree
- **WHEN** `--report` is the absolute path of an existing file inside the worktree
- **THEN** the record is written with that file's path relative to the worktree root

#### Scenario: Passing review without a report
- **WHEN** `handoff-write` is called with `--role review --status done`, a note, and no `--report`
- **THEN** the record is written without a `report` field

#### Scenario: Any stage of the loop's workflow is accepted
- **WHEN** `handoff-write` is called with `--role log --status done` and a note in an `auto-deployment` loop
- **THEN** the record `NN-log.yaml` is written

#### Scenario: Stage of another workflow
- **WHEN** `handoff-write` is called with `--role review` in an `auto-deployment` loop, whose stages are `deployment` and `log`
- **THEN** it exits non-zero, names the stages of the loop, and writes nothing

#### Scenario: Failure from a stage that has a failure route
- **WHEN** `handoff-write` is called with `--role log --status failure --report r.md` and a note, and the `log` stage sets `failure: deployment`
- **THEN** the record is written with `status: failure`

#### Scenario: No loop configuration
- **WHEN** `handoff-write` is called in a change directory that has no `loop.yaml`, with a `--role` that is a well-formed stage name
- **THEN** the role is accepted as written, and `status: failure` is accepted with a `report`, since no stage settings exist to check against

#### Scenario: Role that is not a stage name
- **WHEN** `--role` is `End`, `end`, or `my stage`
- **THEN** it exits non-zero and writes nothing, with or without a `loop.yaml`

### Requirement: Records written with a verdict are read by a fixed mapping
A record that contains `verdict`, written before that field was removed, SHALL be read as one status: `blocked` when its `status` or `verdict` is `blocked`, otherwise `failure` for `changes-required`, otherwise `done` for `pass`. Any other verdict SHALL make the record unreadable. Routing, `handoff-cleanup`, and `handoff-set` SHALL all read it this way, and the record SHALL NOT be rewritten.

#### Scenario: Earlier changes-required review
- **WHEN** the newest record of a loop holds `role: review`, `status: done`, `verdict: changes-required`, the `review` stage has `failure: implement`, and `implement` has not reached its round limit
- **THEN** routing hands the report to `implement`, as for a `review`/`failure` record

#### Scenario: Earlier passing review
- **WHEN** the newest record of a loop holds `role: review`, `status: done`, `verdict: pass` and the `review` stage has `next: end`
- **THEN** `handoff-cleanup` treats the loop as complete, and the record file is unchanged

#### Scenario: Earlier blocked verdict
- **WHEN** a record holds `role: review`, `status: done`, `verdict: blocked`
- **THEN** it is read as `blocked`: the user is notified and no stage is messaged

#### Scenario: Earlier blocked status with a passing verdict
- **WHEN** a record holds `role: review`, `status: blocked`, `verdict: pass`
- **THEN** it is read as `blocked`, and `handoff-cleanup` does not treat the loop as complete

#### Scenario: Earlier record with an unknown verdict
- **WHEN** the newest record of a loop holds `role: review`, `status: done`, `verdict: maybe`
- **THEN** routing stops for the user and asks for a new record, no stage is handed the round, and `handoff-cleanup` does not treat the loop as complete

## REMOVED Requirements

### Requirement: Loop configuration identifies the crew
**Reason**: It describes `loop.yaml` by the fixed `implementer`, `reviewer`, and `finish` sections and their `<name>_template` sections, and by finish settings that no longer exist.
**Migration**: See "loop.yaml names its sections after the stages" and "loop.yaml fixes the loop's settings at start". A `loop.yaml` written before this change is not converted: finish that loop before upgrading, or end it with `handoff-cleanup <change> --abandon` and start it again.
