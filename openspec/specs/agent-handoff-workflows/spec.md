# agent-handoff-workflows Specification

## Purpose

Defines the named workflows of a handoff loop: where they are configured, which shapes are supported, how a loop selects one, and when a loop counts as complete.

## Requirements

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

### Requirement: Each stage accepts a fixed set of keys
The `implement` stage SHALL accept `role`, `name`, `next: review`, and a required `max_round`. The `review` stage SHALL accept `role`, `name`, `worktree`, `failure: implement`, `next` as `finish` or `end`, and an optional `max_round`. The `finish` stage SHALL accept `role`, `name`, `worktree`, and `next: end`. Every stage SHALL accept `blocked` and `prompt`. `max_round` SHALL be an integer from 1 to 40. Anything else SHALL be refused before any session opens, naming the stage and the key.

#### Scenario: Unknown key
- **WHEN** a stage sets `success: review`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `success`, and opens nothing

#### Scenario: Key not accepted on that stage
- **WHEN** the finish stage sets `max_round: 1`, or the implement stage sets `failure: review`
- **THEN** `handoff-start` exits non-zero naming the stage and the key and opens nothing

#### Scenario: Round limit is not an integer from 1 to 40
- **WHEN** `implement.max_round` is `ten` or `41`, or `review.max_round` is `0`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message

### Requirement: Every line of a workflows file is placed
Each workflow, stage, and key SHALL be set once, as a `key: value` line indented at its level. Any other line SHALL be refused before any session opens, naming the workflow, the stage, and the key or line.

#### Scenario: Line that cannot be placed
- **WHEN** a stage holds `max_round 1` without a colon, sets `next` twice, or indents a key deeper than the stage's other keys
- **THEN** `handoff-start` exits non-zero naming the workflow, the stage, and the key or line, and opens nothing

### Requirement: Review and finish stages choose their worktree
The `review` and `finish` stages SHALL accept `worktree` as `shared` (the implementer's worktree) or `new` (a separate worktree), defaulting to `shared`. Any other value, and `worktree` on the `implement` stage, SHALL be refused before any session opens.

#### Scenario: Worktree is not set
- **WHEN** the review stage sets no `worktree`
- **THEN** the reviewer is opened in the implementer's worktree

#### Scenario: Unknown worktree mode
- **WHEN** the review stage sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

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

### Requirement: The built-in workflows keep the existing loop behavior
`coding-review-flow` SHALL hand `implement` to `review`, a failed review back to `implement`, and a passing review to `end`, with a `finish` stage that nothing leads to. `coding-auto-flow` SHALL be the same except that a passing review goes to `finish` and `finish` goes to `end`. Both SHALL use the roles `engineer`, `reviewer`, and `closer` for those stages, the shared worktree for review and finish, and an implement round limit of 3.

#### Scenario: Default round limit is unchanged
- **WHEN** a loop started from a built-in workflow reaches its third review and that review returns `changes-required`
- **THEN** the user is notified that the round limit was reached, and the second such review still hands back to the implementer

#### Scenario: Existing roles file works after removing the moved settings
- **WHEN** a `roles.yaml` with `implement`, `review`, and `finish` sections and no `prompt` is used with a project `workflows.yaml` whose stages name those three roles
- **THEN** `handoff-start add-export` opens the implementer as before

#### Scenario: Old role names without a project workflow
- **WHEN** `roles.yaml` defines `implement`, `review`, and `finish` but no `engineer`, and there is no `workflows.yaml`
- **THEN** `handoff-start` exits non-zero naming the missing role `engineer` and the stage that names it, and opens nothing

### Requirement: A loop is complete when it reaches end
A loop SHALL count as complete when its newest record is the outcome of a stage whose target for that outcome is `end`: a passing review when `review.next` is `end` and `loop.yaml` records no finish session, or a `finish`/`done` record. A design loop keeps its own rule (`agent-handoff-design-loop`).

#### Scenario: Review flow ends at the passing review
- **WHEN** a `coding-review-flow` loop's newest record is `review`/`done`/`pass` and no finish session was opened
- **THEN** the loop is complete

#### Scenario: Manual finish in progress
- **WHEN** a `coding-review-flow` loop's newest record is `review`/`done`/`pass` and `handoff-finish` has recorded a finish session that has written no record
- **THEN** the loop is not complete

#### Scenario: Auto flow is not complete at the passing review
- **WHEN** a `coding-auto-flow` loop's newest record is `review`/`done`/`pass`
- **THEN** the loop is not complete

### Requirement: A finish stage nothing leads to is opened by handoff-finish
When `review.next` is `end`, the `finish` stage SHALL be opened only by `handoff-finish`, under the conditions `agent-crew-launcher` sets for it, and its `finish`/`done` record SHALL also leave the loop complete.

#### Scenario: Manual finish in the review flow
- **WHEN** a `coding-review-flow` loop has a current passing review and `handoff-finish add-export` runs
- **THEN** the finish session opens from the role of the `finish` stage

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

### Requirement: A stage's blocked names who is told besides the user
A stage's `blocked` SHALL be `starter` or `user`, and `user` when not set; any other value SHALL be refused like any other stage value. The value SHALL be stored in the loop's `loop.yaml` with the stage's other settings, so later edits of the workflows file do not change a started loop.

#### Scenario: Key omitted
- **WHEN** a project `workflows.yaml` sets no `blocked` on any stage and a record is blocked
- **THEN** only the user is notified, even when the loop has a starter

#### Scenario: Blocked target is not starter or user
- **WHEN** a stage sets `blocked: implement` or `blocked: end`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

### Requirement: handoff-start records the starter
`handoff-start` for an implementation loop SHALL record in `loop.yaml` the host and session it runs in and the agent that session runs, when the session's host reports a supported agent tool in it. Otherwise the loop SHALL have no starter. The starter SHALL be identified by the session alone, never by a name or role, and `handoff-start` SHALL NOT open any session for it.

#### Scenario: Run by an agent
- **WHEN** an agent in Herdr app terminal `t2f` runs `handoff-start add-export`
- **THEN** `loop.yaml` records `t2f` on host `herdr-app` as the starter

#### Scenario: Typed into an agent session
- **WHEN** the user runs the same command through the agent's shell escape in terminal `t2f`
- **THEN** `loop.yaml` records the same starter

#### Scenario: Run from a plain shell
- **WHEN** the command runs in a terminal whose foreground program is a shell, or outside any host session
- **THEN** `loop.yaml` records no starter and the loop starts as before

### Requirement: A workflow's end names who is told when the loop completes
A workflow SHALL accept `end` beside `start`, as `starter` or `user`, and `user` when not set; any other value SHALL be refused before any session opens, naming the workflow and the value. The value SHALL be stored in the loop's `loop.yaml`. `end` SHALL apply only to loop completion and a stage's `blocked` only to the loop waiting for the user.

#### Scenario: End omitted
- **WHEN** a project workflow sets no `end` and its loop completes
- **THEN** only the user is notified, even when the loop has a starter and every stage has `blocked: starter`

#### Scenario: End is not starter or user
- **WHEN** a workflow sets `end: finish`
- **THEN** `handoff-start` exits non-zero naming the workflow and the value and opens nothing, and `handoff-doctor` prints a `fail` line with the same message

#### Scenario: Blocked and end set differently
- **WHEN** a workflow sets `end: starter` and its review stage sets `blocked: user`
- **THEN** a blocked review record notifies only the user, and the loop's completion also messages the starter

### Requirement: The built-in workflows tell the starter
`coding-review-flow` and `coding-auto-flow`, built in and in the installed `workflows.example.yaml`, SHALL set `blocked: starter` on the implement, review, and finish stages and `end: starter` on the workflow. A built-in workflow's loop that has no starter SHALL behave as it did before stages had `blocked`.

#### Scenario: Started from a plain terminal
- **WHEN** a built-in workflow's loop is started from a terminal that is not an agent session and a record is blocked
- **THEN** the user is notified as before and no session receives a message

#### Scenario: Started by an agent
- **WHEN** a built-in workflow's loop is started by an agent session and a record is blocked
- **THEN** the user is notified as before and that session receives one message

### Requirement: A stage's prompt is the task for one round
A stage's `prompt` SHALL be the task the stage's role is given, with the placeholders `{change}`, `{head}`, `{round}`, `{report}`, `{handoff_write}`, and `{author}`. A stage that sets none SHALL use the built-in prompt for that stage: the OpenSpec one, or in a task loop the one `agent-handoff-task-loop` defines. The role's first message SHALL be the stage's prompt followed by the role's `instructions`, when it has any.

#### Scenario: Built-in prompt
- **WHEN** a loop for an OpenSpec change starts from a built-in workflow and the `engineer` role has instructions `Design for common paths.`
- **THEN** the implementer's first message starts with the `openspec-apply-change` call for the change and ends with `Design for common paths.`

#### Scenario: Stage sets its own prompt
- **WHEN** a project workflow's review stage sets `prompt: "/change-impl-review {change} round {round}"`
- **THEN** the reviewer opened for round 2 of `add-export` is given `/change-impl-review add-export round 2`, followed by its role's instructions

#### Scenario: Built-in prompts keep the loop working
- **WHEN** a loop for an OpenSpec change or a task loop runs from a built-in workflow with the example roles file
- **THEN** each role is told the round, the report to read, and to end by writing its handoff record with the runtime's writer

### Requirement: The writer placeholder names the runtime's writer
`{handoff_write}` in a stage prompt SHALL be replaced with the absolute path of the `handoff-write` command of the runtime that renders the prompt, written so a shell reads it as one word.

#### Scenario: Writer placeholder names the installed runtime
- **WHEN** the installed runtime renders a stage prompt that contains `{handoff_write} --change {change}` for `add-export`
- **THEN** the role is given `<home>/.config/wk-workflow/handoff/handoff-write --change add-export`, and the text names no path under `.agents/skills/` or `.claude/skills/`

#### Scenario: Existing project workflow keeps working
- **WHEN** a project's `.agent-handoff/workflows.yaml`, written before this change, uses `{handoff_write}` in a stage prompt
- **THEN** the role is given the runtime's writer without editing that file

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

### Requirement: A workflow may set the host of its stages
A workflow SHALL accept a `host` of `xirp`, `herdr`, or `herdr-app` beside `start` and `end`. It SHALL apply to every stage of the workflow and override the `host` of the role each stage names. A stage SHALL NOT accept `host`. Another value SHALL be refused before any session opens, naming the workflow and the value. The built-in workflows and the example workflows file SHALL set no `host`.

#### Scenario: Workflow host
- **WHEN** the workflow `coding-review-flow` sets `host: herdr` and a loop starts from it in a Xirp session
- **THEN** every role in `loop.yaml` records `host: herdr`

#### Scenario: Host on a stage
- **WHEN** the review stage sets `host: herdr`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `host`, and opens nothing

#### Scenario: Unknown workflow host
- **WHEN** a workflow sets `host: tmux`
- **THEN** `handoff-start` exits non-zero, names the workflow and `tmux`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file whose `host` `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message
