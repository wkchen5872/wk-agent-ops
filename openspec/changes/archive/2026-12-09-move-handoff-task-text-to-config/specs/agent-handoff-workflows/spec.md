## ADDED Requirements

### Requirement: Workflows are read only from the project's workflows.yaml
Workflows SHALL be read from `.agent-handoff/workflows.yaml` in the repository's main worktree, which MUST NOT be tracked by Git. The runtime SHALL define no workflow of its own. When the file is missing, `handoff-start` SHALL refuse every loop before any file is written or session opened, naming the missing path, the example file of the `agent-handoff` skill, and the project installer.

#### Scenario: No workflows file
- **WHEN** `handoff-start add-export` runs and `.agent-handoff/workflows.yaml` does not exist
- **THEN** it exits non-zero, names `.agent-handoff/workflows.yaml` and `workflows.example.yaml`, creates no loop directory, and opens no session

#### Scenario: Workflow the file does not define
- **WHEN** `workflows.yaml` defines only `my-flow` and `handoff-start add-export --workflow coding-auto-flow` runs
- **THEN** it exits non-zero, names the workflows the file defines, and opens nothing

#### Scenario: Command runs from a linked worktree
- **WHEN** `handoff-start` runs inside a linked worktree of the repository
- **THEN** it reads `workflows.yaml` from the main worktree

#### Scenario: Single role without a workflows file
- **WHEN** `handoff-start --role engineer --prompt "look at this"` runs and `workflows.yaml` does not exist
- **THEN** the role opens, because a role started alone uses no workflow

### Requirement: The example file defines the standard workflows
The `agent-handoff` skill SHALL ship `workflows.example.yaml` with `default: coding-review-flow`, `task_default: task-review-flow`, and the workflows `coding-review-flow`, `coding-auto-flow`, `design-review-flow`, and `task-review-flow`. Their stages, roles, and round limit of 3 SHALL be those of the earlier built-in workflows. Every stage SHALL set `prompt`, and `blocked: starter` where the stage accepts it; every workflow SHALL set `end: starter`.

#### Scenario: Round limit of the example workflow
- **WHEN** a loop started from the example `coding-review-flow` reaches its third review and that review records `failure`
- **THEN** the user is notified that the round limit was reached, and the second such review still hands back to the implementer

#### Scenario: Shapes of the example workflows
- **WHEN** the example file is read
- **THEN** a passing review leads to `end` in `coding-review-flow` and to `finish` in `coding-auto-flow`, both use `engineer`, `reviewer`, and `closer`, `design-review-flow` has `implement.role: starter` and `review.role: design_review`, and `task-review-flow` uses `task_engineer` and `task_reviewer` with `review.next: end`

#### Scenario: Example files start a loop together
- **WHEN** a repository holds unedited copies of the example workflows and roles files and `handoff-start add-export` runs from an agent session
- **THEN** the implementer opens, with no role or prompt reported missing

#### Scenario: Started from a plain terminal
- **WHEN** a loop of an example workflow was started with `--host` from a terminal that is not an agent session and a record is blocked
- **THEN** the user is notified and no session receives a message

#### Scenario: Started by an agent
- **WHEN** a loop of an example workflow was started by an agent session and a record is blocked
- **THEN** the user is notified and that session receives one message

### Requirement: The installer creates workflows.yaml when it is missing
The project installer SHALL copy the skill's `workflows.example.yaml` to `.agent-handoff/workflows.yaml` in the main worktree when that path does not exist, under the same conditions as it creates `roles.yaml`, and SHALL report the created file. It SHALL NOT change an existing file.

#### Scenario: New repository
- **WHEN** the project installer runs in a repository without `.agent-handoff/workflows.yaml`
- **THEN** the file exists afterwards with the same content as the installed `workflows.example.yaml`

#### Scenario: Existing file is kept
- **WHEN** the project installer runs in a repository whose `workflows.yaml` the user edited
- **THEN** the file's content is unchanged

#### Scenario: Existing file has a stage without a prompt
- **WHEN** the project installer runs in a repository whose `workflows.yaml` has more stages that set `role` than stages that set `prompt`
- **THEN** it prints a warning that names the file and `handoff-doctor`, changes nothing in the file, and finishes the installation

### Requirement: Every stage sets its prompt
Every stage of a workflow SHALL set a non-empty `prompt`, including an implement stage held by the starter and the review stage of a design workflow. A workflow with a stage that sets none SHALL be refused before any session opens, naming the workflow and the stage and pointing to the example file. The runtime SHALL NOT supply a task text for a stage.

#### Scenario: Stage without a prompt
- **WHEN** the `review` stage of `my-flow` sets no `prompt` and `handoff-start add-export --workflow my-flow` runs
- **THEN** it exits non-zero naming `my-flow`, `review`, and `prompt`, and opens nothing

#### Scenario: Empty prompt
- **WHEN** a stage sets `prompt: ""`
- **THEN** `handoff-start` refuses the workflow in the same way

#### Scenario: Another workflow in the file is incomplete
- **WHEN** `workflows.yaml` defines `my-flow` with a stage that sets no `prompt`, and `handoff-start add-export --workflow coding-review-flow` runs
- **THEN** it exits non-zero naming `my-flow` and that stage, as for any workflow the file does not accept

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file with a stage that sets no `prompt`
- **THEN** it prints a `fail` line with the same message

### Requirement: A round's message is the stage's prompt, the role's instructions, and the record line
Every message that hands a round to a stage SHALL consist of the stage's `prompt`, then the `instructions` of the stage's role when it has any, then a record line the runtime adds, whether the session is opened or an open one is messaged. The record line SHALL give the runtime's `handoff-write` command for the stage and, for a stage held by a role, the tool and template model it was launched with. Prompt and instructions SHALL be sent as written apart from placeholders.

#### Scenario: First and later rounds use the same prompt
- **WHEN** the review stage sets `prompt: "Round {round} of {change}"` and the reviewer is opened for round 1 and messaged for round 2 of `add-export`
- **THEN** the first message starts with `Round 1 of add-export` and the second with `Round 2 of add-export`

#### Scenario: Instructions follow the prompt
- **WHEN** the `engineer` role has instructions `Design for common paths.` and its stage's prompt is `Implement {change}`
- **THEN** the implementer's message holds `Implement add-export`, then `Design for common paths.`, then the record line

#### Scenario: Record line names the writer
- **WHEN** any stage of `add-export` is handed a round by the installed runtime
- **THEN** the message holds `<home>/.config/wk-workflow/handoff/handoff-write`, `--change add-export`, and `--role` with the stage's name, also when the stage's prompt mentions none of them

#### Scenario: Record line of a review
- **WHEN** a review stage is handed a round
- **THEN** the record line names the statuses `done`, `failure`, and `blocked`, the `--report` and `--note` options, and `--head` with the full SHA of the commit handed over for review

#### Scenario: Record line commands can be run as given
- **WHEN** a role runs the command of its record line after filling in only the status, the note, and for a review the report path
- **THEN** the writer accepts it for the implement, review, and finish stages; the review record's `head` is the reviewed commit even when the checkout's HEAD has moved since, and the implement and finish records' `head` is the checkout's HEAD

#### Scenario: Skill call is not rewritten
- **WHEN** a stage's prompt starts with `/change-impl-review {change}` and its role runs Codex
- **THEN** the message starts with `/change-impl-review add-export`

### Requirement: Placeholders give a round its facts
A stage's prompt and its role's instructions SHALL have `{change}`, `{head}`, `{round}`, `{report}`, `{record}`, `{handoff_write}`, and `{author}` filled for each round. `{record}` SHALL be the absolute path of the record being handed over, empty when the loop starts. `{round}` SHALL be the round of the record the receiving stage will write: the handed-over record's round for a review or finish, that round plus one for an implement stage handed a failed review.

#### Scenario: Record placeholder on a repair round
- **WHEN** the implement stage's prompt holds `see {record}` and the review record `02-review.yaml` of `add-export` is handed back
- **THEN** the implementer's message holds the absolute path of that `02-review.yaml`

#### Scenario: Round of a repair
- **WHEN** the review of round 1 records `failure` and the implement stage's prompt is `round {round}`
- **THEN** the implementer's message starts with `round 2`, whether its open session is messaged or a replacement with any tool is opened, in a change loop, a task loop, and for the starter of a design loop

#### Scenario: Round of a review
- **WHEN** the implement record of round 2 is handed to the reviewer and the review stage's prompt is `round {round}`
- **THEN** the reviewer's message starts with `round 2`

#### Scenario: Record placeholder at the start
- **WHEN** the loop starts and the implementer is opened for round 1
- **THEN** `{record}` is replaced with nothing

#### Scenario: Existing writer placeholder still works
- **WHEN** a stage's prompt holds `{handoff_write} --change {change}`
- **THEN** the role is given the runtime's writer path followed by `--change add-export`

### Requirement: A workflow whose implement role is starter is a design workflow
The implement stage SHALL accept the reserved value `role: starter`: the session that runs `handoff-start` holds the stage, and the loop is a design loop (`agent-handoff-design-loop`). Such a workflow SHALL define no `finish` stage, SHALL NOT set `review.worktree: new`, SHALL NOT set `name` or `blocked` on the implement stage, and SHALL NOT set `max_round` on the review stage. Both stages SHALL set `prompt`. `role: starter` on another stage SHALL be refused.

#### Scenario: Starter workflow with a finish stage
- **WHEN** a workflow sets `implement.role: starter` and defines a `finish` stage
- **THEN** `handoff-start` exits non-zero naming the workflow and the stage, and opens nothing

#### Scenario: Starter workflow sets a review limit
- **WHEN** a workflow sets `implement.role: starter` and `review.max_round`
- **THEN** `handoff-start` exits non-zero naming the stage and the key, and opens nothing

#### Scenario: Starter on the review stage
- **WHEN** a workflow sets `review.role: starter`
- **THEN** `handoff-start` exits non-zero naming the stage and the value, and opens nothing

#### Scenario: Project workflow for design review
- **WHEN** a project workflow sets `implement.role: starter` with `max_round: 5`, `review.role: architect`, and `review.prompt: "Review the design of {change}"`, and `handoff-start add-export --workflow <its name>` runs in the author's checkout
- **THEN** a design loop starts whose reviewer opens from the `architect` role with a message that starts with `Review the design of add-export`

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file with a starter workflow that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message

### Requirement: task_default names the workflow of task loops
`workflows.yaml` SHALL accept an optional top-level setting `task_default` beside `default`. It SHALL name a defined workflow that a task loop can use (`agent-handoff-task-loop`); a file whose `task_default` names another one SHALL be refused, naming the key and the reason. A top-level key with a value that is neither `default` nor `task_default` SHALL be refused; a top-level key without a value names a workflow, as before.

#### Scenario: Task default names an unknown workflow
- **WHEN** `workflows.yaml` sets `task_default: nightly` and defines no workflow of that name
- **THEN** `handoff-start` exits non-zero naming `task_default` and the defined workflows, and opens nothing

#### Scenario: Both settings beside custom workflows
- **WHEN** `workflows.yaml` sets `default: my-flow` and `task_default: my-task-flow` and defines those two workflows
- **THEN** the file is accepted and both workflows can be selected

#### Scenario: Unknown top-level setting
- **WHEN** `workflows.yaml` also sets `review_default: my-flow` at the top level
- **THEN** `handoff-start` exits non-zero naming `review_default`, and opens nothing

#### Scenario: Task default names a workflow with automatic finish
- **WHEN** `task_default` names a workflow whose review leads to `finish`
- **THEN** `handoff-start` exits non-zero naming `task_default` and saying a task loop's review must lead to `end`

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file whose `task_default` is refused
- **THEN** it prints a `fail` line with the same message

## MODIFIED Requirements

### Requirement: Doctor checks the workflows file
Without a change ID, `handoff-doctor` SHALL report a `fail` line when `workflows.yaml` is missing or is not accepted, naming the same problem `handoff-start` would, and SHALL check the roles the default workflow's stages name. With a change ID it SHALL check the roles recorded in that loop.

#### Scenario: Unsupported workflow reported
- **WHEN** `handoff-doctor` runs and the default workflow defines a stage named `deploy`
- **THEN** it prints a `fail` line naming the workflow and the stage and exits non-zero

#### Scenario: Custom role names are checked
- **WHEN** the default workflow's stages name the roles `engineer`, `reviewer`, and `closer`
- **THEN** `handoff-doctor` checks those three sections of `roles.yaml`

#### Scenario: Workflows file is missing
- **WHEN** `handoff-doctor` runs in a repository without `.agent-handoff/workflows.yaml`
- **THEN** it prints a `fail` line naming the missing path and the example file, and exits non-zero

## REMOVED Requirements

### Requirement: Workflows are read from workflows.yaml or built in
**Reason**: The runtime no longer defines workflows; a missing file is refused instead of replaced by built-in ones.
**Migration**: Run the project installer, which creates `.agent-handoff/workflows.yaml` from the example when it is missing. See "Workflows are read only from the project's workflows.yaml".

### Requirement: The built-in workflows keep the existing loop behavior
**Reason**: There are no built-in workflows. The same shapes are defined by the example file.
**Migration**: See "The example file defines the standard workflows". A repository that relied on the built-in workflows gets them from the installer's copy of the example file.

### Requirement: The example workflows file is installed with the skill
**Reason**: The installer now creates the project file when it is missing.
**Migration**: See "The installer creates workflows.yaml when it is missing". An existing file is still never changed.

### Requirement: The built-in workflows tell the starter
**Reason**: There are no built-in workflows; the example file sets the same `blocked` and `end`.
**Migration**: See "The example file defines the standard workflows". A project file keeps whatever it sets.

### Requirement: A stage's prompt is the task for one round
**Reason**: A stage without a prompt no longer falls back to a built-in task, and the same prompt is now used for every round.
**Migration**: Add `prompt` to every stage of an existing `workflows.yaml`, copying from `workflows.example.yaml`. See "Every stage sets its prompt" and "A round's message is the stage's prompt, the role's instructions, and the record line".

### Requirement: The starter can hold the implement stage
**Reason**: A design workflow's stages now set their prompts; the design review task is no longer built in.
**Migration**: Add `prompt` to both stages of a project design workflow, copying from the example `design-review-flow`. See "A workflow whose implement role is starter is a design workflow".

### Requirement: The design review workflow is built in
**Reason**: There are no built-in workflows.
**Migration**: A project file that should start design loops defines `design-review-flow` itself, as before; the example file holds it. See "The example file defines the standard workflows".
