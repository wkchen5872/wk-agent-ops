## ADDED Requirements

### Requirement: A task loop uses the task workflow
A task loop SHALL use the workflow `--workflow` names, else the file's `task_default`. Without either, the command SHALL refuse, naming `task_default` and `--workflow`. It SHALL refuse a workflow whose review stage has `next: finish` or `worktree: new`, or whose implement role is `starter`, naming the reason. `loop.yaml` SHALL record the implement and review stages only, also when the workflow defines a finish stage.

#### Scenario: Task default
- **WHEN** `handoff-start --name fix-readme --prompt "tidy"` runs with the example workflows file
- **THEN** the loop is recorded as `task-review-flow` with no finish stage

#### Scenario: No task default
- **WHEN** `workflows.yaml` sets no `task_default` and `handoff-start --name fix-readme --prompt "tidy"` runs without `--workflow`
- **THEN** it exits non-zero naming `task_default` and `--workflow`, and writes and opens nothing

#### Scenario: Workflow that finishes automatically
- **WHEN** `handoff-start --name fix-readme --prompt "tidy" --workflow coding-auto-flow` runs
- **THEN** it exits non-zero saying a task loop has no finish stage and the review must lead to `end`, and writes and opens nothing

#### Scenario: Design review workflow
- **WHEN** `handoff-start --name fix-readme --prompt "tidy" --workflow design-review-flow` runs
- **THEN** it exits non-zero saying a task loop cannot use a workflow whose implement role is `starter`, and writes and opens nothing

### Requirement: A task loop's messages are its workflow's stage messages
A task loop SHALL hand every round over with the stage's message, as any loop does; the runtime SHALL hold no task loop text. In a task loop `{change}` SHALL be the loop name, so a prompt can name the task file as `.agent-handoff/{change}/task.md`. The example `task-review-flow` prompts SHALL name the task file, and the example `task_engineer` and `task_reviewer` instructions SHALL name no OpenSpec skill.

#### Scenario: Implementer message
- **WHEN** a task loop `fix-readme` starts from the example files
- **THEN** the implementer's first message names `.agent-handoff/fix-readme/task.md` and the writer command with `--change fix-readme --role implement`

#### Scenario: Stage prompt of the workflow
- **WHEN** the task workflow's implement stage sets `prompt: "Do {change}, round {round}"`
- **THEN** the implementer's first message starts with `Do fix-readme, round 1`

#### Scenario: Second review round
- **WHEN** the implementer's second record is handed to the open reviewer
- **THEN** the message is the review stage's message for round 2 with the new head

## REMOVED Requirements

### Requirement: A task loop takes a workflow that ends at the review
**Reason**: A task loop no longer borrows the default workflow of change loops, whose roles call OpenSpec skills.
**Migration**: Set `task_default` in `workflows.yaml` (the example sets `task-review-flow`) or pass `--workflow`. See "A task loop uses the task workflow".

### Requirement: A task loop has its own built-in prompts
**Reason**: The runtime holds no task text.
**Migration**: Copy `task-review-flow` from `workflows.example.yaml` and `task_engineer`, `task_reviewer` from `roles.example.yaml`. See "A task loop's messages are its workflow's stage messages".

### Requirement: Later messages of a task loop name the task
**Reason**: Later rounds use the same stage message as the first.
**Migration**: None beyond the task workflow's prompts. See "A task loop's messages are its workflow's stage messages".
