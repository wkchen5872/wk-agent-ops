# Spec Delta

## Purpose

Defines the named workflows of a handoff loop: where they are configured, which shapes are supported, how a loop selects one, and when a loop counts as complete.

## ADDED Requirements

### Requirement: Workflows are read from workflows.yaml or built in
Workflows SHALL be read from `.agent-handoff/workflows.yaml` in the repository's main worktree. The file MUST NOT be tracked by Git. When the file is missing, the built-in workflows SHALL be used: `coding-review-flow` (the default) and `coding-auto-flow`. When the file exists it SHALL replace the built-in workflows entirely.

#### Scenario: No workflows file
- **WHEN** `handoff-start add-export` runs and `.agent-handoff/workflows.yaml` does not exist
- **THEN** the loop uses the built-in `coding-review-flow`

#### Scenario: Project file replaces the built-in workflows
- **WHEN** `workflows.yaml` defines only `my-flow` and `handoff-start add-export --workflow coding-auto-flow` runs
- **THEN** it exits non-zero, names the workflows the file defines, and opens nothing

#### Scenario: Command runs from a linked worktree
- **WHEN** `handoff-start` runs inside a linked worktree of the repository
- **THEN** it reads `workflows.yaml` from the main worktree

### Requirement: A workflow names its start and its stages
A workflows file SHALL hold a top-level `default` naming one of its workflows, and one section per workflow. Each workflow SHALL set `start` and one section per stage. A stage SHALL set `role` (a section of `roles.yaml`) and MAY set `next`, `failure`, `max_round`, `worktree`, and `name`. `next` and `failure` SHALL name a stage of the same workflow, and `next` MAY be `end`.

#### Scenario: Stage names a role that does not exist
- **WHEN** a stage sets `role: engineer` and `roles.yaml` has no `engineer` section
- **THEN** `handoff-start` exits non-zero, names the stage and the missing role, and opens nothing

#### Scenario: Default names an unknown workflow
- **WHEN** `default` names a workflow the file does not define
- **THEN** `handoff-start` without `--workflow` exits non-zero, names the value, and opens nothing

#### Scenario: Stage overrides the session name
- **WHEN** the review stage sets `name: "codex - check - {change}"`
- **THEN** the reviewer session of a loop started from that workflow is opened with that name instead of the role's own

### Requirement: Only the implement, review, and finish shapes are supported
A workflow SHALL be accepted only when `start` is `implement`; its stages are `implement` and `review`, optionally with `finish`; `implement.next` is `review`; `review.failure` is `implement`; `review.next` is `finish` or `end`; `finish.next`, when set, is `end`; and `implement.max_round` is a positive integer. Any other stage, key, or value SHALL be refused before any session opens, naming the workflow, the stage, and the key.

#### Scenario: Unknown stage
- **WHEN** a workflow defines a stage named `deploy`
- **THEN** `handoff-start --workflow` for it exits non-zero, says only `implement`, `review`, and `finish` are supported, and opens nothing

#### Scenario: Review passes to a missing finish stage
- **WHEN** `review.next` is `finish` and the workflow has no `finish` stage
- **THEN** `handoff-start` exits non-zero naming the missing stage and opens nothing

#### Scenario: Unknown key
- **WHEN** a stage sets `blocked: starter`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `blocked`, and opens nothing

#### Scenario: Round limit is not a positive integer
- **WHEN** `implement.max_round` is `ten`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

### Requirement: Review and finish stages choose their worktree
The `review` and `finish` stages SHALL accept `worktree` as `shared` (the implementer's worktree) or `new` (a separate worktree), defaulting to `shared`. Any other value, and `worktree` on the `implement` stage, SHALL be refused before any session opens.

#### Scenario: Worktree is not set
- **WHEN** the review stage sets no `worktree`
- **THEN** the reviewer is opened in the implementer's worktree

#### Scenario: Unknown worktree mode
- **WHEN** the review stage sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

### Requirement: handoff-start selects one workflow per loop
`handoff-start <branch> --workflow <name>` SHALL start the loop with that workflow, and without `--workflow` with the file's `default`. The removed `--finish` option SHALL be refused with a message naming `--workflow`. `--workflow` SHALL be refused together with `--design`.

#### Scenario: Default workflow
- **WHEN** `handoff-start add-export` runs with a `workflows.yaml` whose `default` is `coding-auto-flow`
- **THEN** the loop is recorded as `coding-auto-flow`

#### Scenario: Removed finish option
- **WHEN** `handoff-start add-export --finish auto` runs
- **THEN** it exits non-zero, says `--finish` was removed and names `--workflow coding-auto-flow`, and opens nothing

#### Scenario: Unknown workflow
- **WHEN** `handoff-start add-export --workflow nightly` runs and no workflow has that name
- **THEN** it exits non-zero, lists the defined workflows, and opens nothing

### Requirement: The built-in workflows keep the existing loop behavior
`coding-review-flow` SHALL hand `implement` to `review`, a failed review back to `implement`, and a passing review to `end`, with a `finish` stage that nothing leads to. `coding-auto-flow` SHALL be the same except that a passing review goes to `finish` and `finish` goes to `end`. Both SHALL use the roles `implement`, `review`, and `finish`, the shared worktree for review and finish, and an implement round limit of 10.

#### Scenario: Existing roles file works after removing the moved settings
- **WHEN** a `roles.yaml` with `implement`, `review`, and `finish` sections and no moved settings is used without a `workflows.yaml`
- **THEN** `handoff-start add-export` opens the implementer as before

### Requirement: A loop is complete when it reaches end
A loop SHALL count as complete when its newest record is the outcome of a stage whose target for that outcome is `end`: a passing review when `review.next` is `end`, or a `finish`/`done` record. A design loop keeps its own rule (`agent-handoff-design-loop`).

#### Scenario: Review flow ends at the passing review
- **WHEN** a `coding-review-flow` loop's newest record is `review`/`done`/`pass`
- **THEN** the loop is complete

#### Scenario: Auto flow is not complete at the passing review
- **WHEN** a `coding-auto-flow` loop's newest record is `review`/`done`/`pass`
- **THEN** the loop is not complete

### Requirement: handoff-finish needs a finish stage
`handoff-finish` SHALL refuse a loop whose workflow has no `finish` stage, saying so and opening nothing. A `finish` stage that no `next` leads to SHALL be opened only by `handoff-finish`.

#### Scenario: Manual finish in the review flow
- **WHEN** a `coding-review-flow` loop has a current passing review and `handoff-finish add-export` runs
- **THEN** the finish session opens from the role of the `finish` stage

#### Scenario: Workflow without a finish stage
- **WHEN** the loop's workflow defines only `implement` and `review` and `handoff-finish add-export` runs
- **THEN** it exits non-zero, says the workflow has no finish stage, and opens nothing

### Requirement: Doctor checks the workflows file
Without a change ID, `handoff-doctor` SHALL report a `fail` line when `workflows.yaml` exists and is not accepted, naming the same problem `handoff-start` would, and SHALL check the roles the default workflow's stages name. With a change ID it SHALL check the roles recorded in that loop.

#### Scenario: Unsupported workflow reported
- **WHEN** `handoff-doctor` runs and the default workflow defines a stage named `deploy`
- **THEN** it prints a `fail` line naming the workflow and the stage and exits non-zero

#### Scenario: Custom role names are checked
- **WHEN** the default workflow's stages name the roles `engineer`, `reviewer`, and `closer`
- **THEN** `handoff-doctor` checks those three sections of `roles.yaml`

### Requirement: The example workflows file is installed with the skill
The `agent-handoff` skill SHALL ship `workflows.example.yaml` holding the built-in workflows, and the project installer SHALL NOT create or change `.agent-handoff/workflows.yaml`.

#### Scenario: Installer leaves the project file alone
- **WHEN** the project installer runs in a repository with or without `.agent-handoff/workflows.yaml`
- **THEN** that path is unchanged and the skill directory holds `workflows.example.yaml`
