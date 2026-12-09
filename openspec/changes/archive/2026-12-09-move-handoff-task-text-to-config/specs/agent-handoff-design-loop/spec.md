## ADDED Requirements

### Requirement: The example files give the design reviewer its task
The example roles file SHALL include a `design_review` template whose `instructions` say to review the design with the `change-design-review` skill and where to save the report. The example `design-review-flow` SHALL set a review `prompt` that names the change, round, commit, previous report, and handed-over record. The runtime SHALL hold no design review task.

#### Scenario: New repository gets the template
- **WHEN** the project installer creates `roles.yaml` and `workflows.yaml` from the examples
- **THEN** `handoff-doctor` checks a `design_review` role, and the reviewer opened by `handoff-start <id> --workflow design-review-flow` is given the example review prompt for round 1 followed by the template's instructions

### Requirement: Design loop messages come from the workflow's stages
In a design loop the reviewer SHALL be given the review stage's message for every round, and after a review records `failure` the author SHALL be sent the implement stage's message: that stage's `prompt` with the round's placeholders filled, followed by the record line with the writer command for an `implement` record. The author's message SHALL hold no role instructions and no launch information.

#### Scenario: Changes required
- **WHEN** the design reviewer's round 1 record is `failure` and the implement stage's prompt is `Revise {change} per {report}`
- **THEN** the author session receives that text with the report's absolute path, then the writer command with `--change <id> --role implement`

#### Scenario: Resume after the user decides
- **WHEN** after a `blocked` record the author commits revised artifacts and writes an `implement`/`done` record within the round limit
- **THEN** the reviewer receives the review stage's message for that record's round, with the new commit and the previous report's path

#### Scenario: Author can write the record from the message
- **WHEN** the author runs the writer command its message gives, adding `--status done --head HEAD --note "<text>"`, in a checkout whose path contains a space
- **THEN** the next `implement` record is written

## MODIFIED Requirements

### Requirement: Design review templates come from roles.yaml
The design reviewer SHALL be opened from the section of `.agent-handoff/roles.yaml` that the workflow's review stage names: `design_review` in the example `design-review-flow`. `--review <override>` SHALL override it for one design loop. A `design_review` template whose `worktree` is not `shared` SHALL be refused, because the design reviewer works in the author's checkout.

#### Scenario: Missing design review template
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs and `roles.yaml` has no `design_review` section
- **THEN** it refuses, names the missing section and the example file, writes no file, and opens no session

#### Scenario: Reviewer override for one loop
- **WHEN** `handoff-start <id> --workflow design-review-flow --review claude:opus:high` runs
- **THEN** the loop's recorded review template uses Claude Code with `opus` and `high`, its prompt is the one the stage and role give, and `roles.yaml` is unchanged

#### Scenario: Separate review worktree refused
- **WHEN** the `design_review` template sets `worktree: new`
- **THEN** design start refuses, writes no file, and opens no session

## REMOVED Requirements

### Requirement: The example roles file has a design review template
**Reason**: The design review task is no longer built in; it is written in the example role and workflow.
**Migration**: Copy `design_review` from `roles.example.yaml` and `design-review-flow` from `workflows.example.yaml`. See "The example files give the design reviewer its task".

### Requirement: Design review requests name the design review
**Reason**: Routing has no design review text of its own.
**Migration**: See "Design loop messages come from the workflow's stages"; the review stage's `prompt` names what the reviewer needs.

### Requirement: Design repair requests give the author the handoff commands
**Reason**: The author's message is now the implement stage's prompt followed by the record line.
**Migration**: See "Design loop messages come from the workflow's stages". The record line gives the writer command; the example prompt says when to record `blocked`.
