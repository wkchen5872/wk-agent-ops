## MODIFIED Requirements

### Requirement: handoff-start selects one workflow per loop
`handoff-start <branch> --workflow <name>` SHALL start the loop with that workflow, and without `--workflow` with the file's `default`. The removed `--finish` option SHALL be refused with a message naming `--workflow`. The removed `--design` option SHALL be refused with a message naming `--workflow design-review-flow`.

#### Scenario: Default workflow
- **WHEN** `handoff-start add-export` runs with a `workflows.yaml` whose `default` is `coding-auto-flow`
- **THEN** the loop is recorded as `coding-auto-flow`

#### Scenario: Removed finish option
- **WHEN** `handoff-start add-export --finish auto` runs
- **THEN** it exits non-zero, says `--finish` was removed and names `--workflow coding-auto-flow`, and opens nothing

#### Scenario: Removed design option
- **WHEN** `handoff-start add-export --design` runs
- **THEN** it exits non-zero, says `--design` was removed and names `--workflow design-review-flow`, and opens nothing

#### Scenario: Unknown workflow
- **WHEN** `handoff-start add-export --workflow nightly` runs and no workflow has that name
- **THEN** it exits non-zero, lists the defined workflows, and opens nothing

### Requirement: A workflow names its start and its stages
A workflows file SHALL hold a top-level `default` naming one of its workflows, and one section per workflow. Each workflow SHALL set `start` and one section per stage. A stage SHALL set `role` (a section of `roles.yaml`) and MAY set `name`; the other keys a stage accepts are listed in "Each stage accepts a fixed set of keys".

#### Scenario: Stage names a role that does not exist
- **WHEN** a stage sets `role: engineer` and `roles.yaml` has no `engineer` section
- **THEN** `handoff-start` exits non-zero, names the stage and the missing role, and opens nothing

#### Scenario: Default names an unknown workflow
- **WHEN** `default` names a workflow the file does not define
- **THEN** `handoff-start` without `--workflow` exits non-zero, names the value, and opens nothing

#### Scenario: Stage overrides the session name
- **WHEN** the review stage sets `name: "codex - check - {change}"`
- **THEN** the reviewer session of a loop started from that workflow is opened with that name instead of the role's own

### Requirement: The built-in workflows tell the starter
`coding-review-flow` and `coding-auto-flow`, built in and in the installed `workflows.example.yaml`, SHALL set `blocked: starter` on the implement, review, and finish stages and `end: starter` on the workflow. A built-in workflow's loop that has no starter SHALL behave as it did before stages had `blocked`.

#### Scenario: Started from a plain terminal
- **WHEN** a built-in workflow's loop is started from a terminal that is not an agent session and a record is blocked
- **THEN** the user is notified as before and no session receives a message

#### Scenario: Started by an agent
- **WHEN** a built-in workflow's loop is started by an agent session and a record is blocked
- **THEN** the user is notified as before and that session receives one message

## REMOVED Requirements

### Requirement: Only the implement, review, and finish shapes are supported
**Reason**: The `finish` stage is now optional, and the implement stage may be held by the starter.
**Migration**: None. Every workflow accepted before is still accepted.

## ADDED Requirements

### Requirement: A workflow has implement and review stages and may have a finish stage
A workflow SHALL be accepted only when `start` is `implement` and its stages are `implement`, `review`, and optionally `finish`. Without a `finish` stage, `review.next` SHALL be `end`. Anything else SHALL be refused before any session opens, naming the workflow and the stage. A loop whose workflow has no `finish` stage has no finish role: `handoff-finish` and `handoff-set <branch> finish` SHALL refuse it, saying so.

#### Scenario: Unknown stage
- **WHEN** a workflow defines a stage named `deploy`
- **THEN** `handoff-start --workflow` for it exits non-zero, says only `implement`, `review`, and `finish` are supported, and opens nothing

#### Scenario: Workflow without a finish stage
- **WHEN** a workflow defines only `implement` and `review`, with `review.next: end`, and its loop's review passes
- **THEN** the loop is complete, and `handoff-finish` for it exits non-zero saying the workflow has no finish stage

#### Scenario: Review leads to a finish stage that is not defined
- **WHEN** a workflow defines only `implement` and `review` and sets `review.next: finish`
- **THEN** `handoff-start` exits non-zero naming the workflow and the missing `finish` stage, and opens nothing

### Requirement: The starter can hold the implement stage
The implement stage SHALL accept the reserved value `role: starter`: the session that runs `handoff-start` holds the stage, and the loop is a design loop (`agent-handoff-design-loop`). Such a workflow SHALL define no `finish` stage, SHALL NOT set `review.worktree: new`, SHALL NOT set `name`, `prompt`, or `blocked` on the implement stage, and SHALL NOT set `prompt` or `max_round` on the review stage, whose task is the built-in design review. `role: starter` on another stage SHALL be refused.

#### Scenario: Starter workflow with a finish stage
- **WHEN** a workflow sets `implement.role: starter` and defines a `finish` stage
- **THEN** `handoff-start` exits non-zero naming the workflow and the stage, and opens nothing

#### Scenario: Starter workflow sets a review prompt or review limit
- **WHEN** a workflow sets `implement.role: starter` and `review.prompt`, or `review.max_round`
- **THEN** `handoff-start` exits non-zero naming the stage and the key, and opens nothing

#### Scenario: Starter on the review stage
- **WHEN** a workflow sets `review.role: starter`
- **THEN** `handoff-start` exits non-zero naming the stage and the value, and opens nothing

#### Scenario: Project workflow for design review
- **WHEN** a project workflow sets `implement.role: starter` with `max_round: 5` and `review.role: architect`, and `handoff-start add-export --workflow <its name>` runs in the author's checkout
- **THEN** a design loop starts whose reviewer opens from the `architect` role with the built-in design review task followed by that role's instructions

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file with a starter workflow that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message

### Requirement: The design review workflow is built in
The built-in workflows and the installed `workflows.example.yaml` SHALL include `design-review-flow`: an implement stage with `role: starter` and `max_round: 3`, a review stage with `role: design_review`, `failure: implement`, `next: end`, and `blocked: starter`, no finish stage, and `end: starter`. As for every workflow, a project `workflows.yaml` replaces the built-in ones, so a project file that does not define it has no `design-review-flow`.

#### Scenario: No project workflows file
- **WHEN** `handoff-start add-export --workflow design-review-flow` runs with no project `workflows.yaml`
- **THEN** a design loop starts with round limit 3

#### Scenario: Project file without the design workflow
- **WHEN** the project `workflows.yaml` defines only `coding-review-flow` and `handoff-start add-export --workflow design-review-flow` runs
- **THEN** it exits non-zero, lists the defined workflows, and opens nothing

### Requirement: The default workflow is not a starter workflow
A workflows file whose `default` names a workflow with `implement.role: starter` SHALL be refused when it is read, by `handoff-start` and `handoff-doctor` alike, naming the workflow and `--workflow`, so that `handoff-start` without `--workflow` always starts an implementation loop.

#### Scenario: Default names a starter workflow
- **WHEN** a project `workflows.yaml` sets `default: design-review-flow` and that workflow sets `implement.role: starter`
- **THEN** `handoff-start add-export` exits non-zero naming `design-review-flow` and `--workflow`, opens nothing, and `handoff-doctor` prints the same message as a failure
