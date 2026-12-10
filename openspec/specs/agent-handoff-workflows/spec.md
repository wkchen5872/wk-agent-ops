# agent-handoff-workflows Specification

## Purpose

Defines the named workflows of a handoff loop: where they are configured, which shapes are supported, how a loop selects one, and when a loop counts as complete.

## Requirements

### Requirement: A workflow names its start and its stages
A workflows file SHALL hold a top-level `default` naming one of its workflows, and one section per workflow. Each workflow SHALL set `start` and one section per stage. A stage SHALL set `role` (a section of `roles.yaml`) and MAY set `name`; the other keys a stage accepts are listed in "Each stage accepts a fixed set of keys".

#### Scenario: Stage names a role that does not exist
- **WHEN** a stage sets `role: deployer` and `roles.yaml` has no `deployer` section
- **THEN** `handoff-start` exits non-zero, names the stage and the missing role, and opens nothing

#### Scenario: Default names an unknown workflow
- **WHEN** `default` names a workflow the file does not define
- **THEN** `handoff-start` without `--workflow` exits non-zero, names the value, and opens nothing

#### Scenario: Stage overrides the session name
- **WHEN** the `log` stage sets `name: "codex - check - {change}"`
- **THEN** the session of the `log` stage of a loop started from that workflow is opened with that name instead of the role's own

### Requirement: Each stage accepts a fixed set of keys
Every stage SHALL accept the same keys, whatever its name: `role`, `prompt`, and `next`, which are required, and `failure`, `max_round`, `worktree`, `name`, and `blocked`, which are optional. `max_round` SHALL be an integer from 1 to 40. Any other key, a missing required key, and a key that another requirement refuses on that stage SHALL be refused before any session opens, naming the stage and the key.

#### Scenario: Unknown key
- **WHEN** a stage sets `success: log`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `success`, and opens nothing

#### Scenario: Key not accepted on that stage
- **WHEN** the start stage sets `worktree: new`
- **THEN** `handoff-start` exits non-zero naming the stage and the key and opens nothing

#### Scenario: Round limit is not an integer from 1 to 40
- **WHEN** a stage's `max_round` is `ten`, `41`, or `0`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message

#### Scenario: Same keys on every stage
- **WHEN** the last stage of a workflow sets `max_round: 1`, or a middle stage sets `failure` naming an earlier stage that sets `max_round`
- **THEN** the file is accepted

#### Scenario: Required key is missing
- **WHEN** a stage sets no `next`
- **THEN** `handoff-start` exits non-zero naming the stage and the key `next`, and opens nothing

### Requirement: Every line of a workflows file is placed
Each workflow, stage, and key SHALL be set once, as a `key: value` line indented at its level. Any other line SHALL be refused before any session opens, naming the workflow, the stage, and the key or line.

#### Scenario: Line that cannot be placed
- **WHEN** a stage holds `max_round 1` without a colon, sets `next` twice, or indents a key deeper than the stage's other keys
- **THEN** `handoff-start` exits non-zero naming the workflow, the stage, and the key or line, and opens nothing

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

### Requirement: Doctor checks the workflows file
Without a change ID, `handoff-doctor` SHALL report a `fail` line when `workflows.yaml` is missing or is not accepted, naming the same problem `handoff-start` would, and SHALL check the role of every stage of the default workflow. With a change ID it SHALL check the role recorded for every stage of that loop.

#### Scenario: Unsupported workflow reported
- **WHEN** `handoff-doctor` runs and the default workflow defines a single stage
- **THEN** it prints a `fail` line naming the workflow and exits non-zero

#### Scenario: Custom role names are checked
- **WHEN** the default workflow's stages name the roles `engineer`, `reviewer`, and `closer`
- **THEN** `handoff-doctor` checks those three sections of `roles.yaml`

#### Scenario: Workflows file is missing
- **WHEN** `handoff-doctor` runs in a repository without `.agent-handoff/workflows.yaml`
- **THEN** it prints a `fail` line naming the missing path and the example file, and exits non-zero

#### Scenario: Custom stage names are checked
- **WHEN** the default workflow is `auto-deployment` with the stages `deployment` (role `deployer`) and `log` (role `logger`)
- **THEN** `handoff-doctor` prints no `fail` line for the stage names and checks the `deployer` and `logger` sections of `roles.yaml`

#### Scenario: Loop with custom stages
- **WHEN** `handoff-doctor add-export` runs for a loop started from `auto-deployment`
- **THEN** it checks the roles recorded for `deployment` and `log`

### Requirement: A stage's blocked names who is told besides the user
A stage's `blocked` SHALL be `starter` or `user`, and `user` when not set; any other value SHALL be refused like any other stage value. The value SHALL be stored in the loop's `loop.yaml` with the stage's other settings, so later edits of the workflows file do not change a started loop.

#### Scenario: Key omitted
- **WHEN** a project `workflows.yaml` sets no `blocked` on any stage and a record is blocked
- **THEN** only the user is notified, even when the loop has a starter

#### Scenario: Blocked target is not starter or user
- **WHEN** a stage sets `blocked: deployment` or `blocked: end`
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
- **WHEN** a workflow sets `end: log`
- **THEN** `handoff-start` exits non-zero naming the workflow and the value and opens nothing, and `handoff-doctor` prints a `fail` line with the same message

#### Scenario: Blocked and end set differently
- **WHEN** a workflow sets `end: starter` and its `log` stage sets `blocked: user`
- **THEN** a blocked `log` record notifies only the user, and the loop's completion also messages the starter

### Requirement: The writer placeholder names the runtime's writer
`{handoff_write}` in a stage prompt SHALL be replaced with the absolute path of the `handoff-write` command of the runtime that renders the prompt, written so a shell reads it as one word.

#### Scenario: Writer placeholder names the installed runtime
- **WHEN** the installed runtime renders a stage prompt that contains `{handoff_write} --change {change}` for `add-export`
- **THEN** the role is given `<home>/.config/wk-workflow/handoff/handoff-write --change add-export`, and the text names no path under `.agents/skills/` or `.claude/skills/`

#### Scenario: Existing project workflow keeps working
- **WHEN** a project's `.agent-handoff/workflows.yaml`, written before this change, uses `{handoff_write}` in a stage prompt
- **THEN** the role is given the runtime's writer without editing that file

### Requirement: The default workflow is not a starter workflow
A workflows file whose `default` names a workflow whose start stage sets `role: starter` SHALL be refused when it is read, by `handoff-start` and `handoff-doctor` alike, naming the workflow and `--workflow`, so that `handoff-start` without `--workflow` always starts an implementation loop.

#### Scenario: Default names a starter workflow
- **WHEN** a project `workflows.yaml` sets `default: design-review-flow` and the start stage of that workflow sets `role: starter`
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
The `agent-handoff` skill SHALL ship `workflows.example.yaml` with `default: coding-review-flow`, `task_default: task-review-flow`, and the workflows `coding-review-flow`, `coding-auto-flow`, `design-review-flow`, and `task-review-flow`. `coding-review-flow` SHALL define only `implement` and `review`. Each `implement` stage SHALL set `max_round: 3`. Every stage SHALL set `prompt`, and `blocked: starter` where the stage accepts it; every workflow SHALL set `end: starter`.

#### Scenario: Round limit of the example workflow
- **WHEN** a loop started from the example `coding-review-flow` reaches its third review and that review records `failure`
- **THEN** the user is notified that the round limit was reached, and the second such review still hands back to the implementer

#### Scenario: Shapes of the example workflows
- **WHEN** the example file is read
- **THEN** it is accepted; a passing review leads to `end` in `coding-review-flow`, which has no `finish` stage, and to a `finish` stage held by `closer` in `coding-auto-flow`; both use `engineer` and `reviewer`; `design-review-flow` has `implement.role: starter` and `review.role: design_review`; `task-review-flow` uses `task_engineer` and `task_reviewer` with `review.next: end`; every `review` stage sets `failure: implement`

#### Scenario: Example files start a loop together
- **WHEN** a repository holds unedited copies of the example workflows and roles files and `handoff-start add-export` runs from an agent session
- **THEN** the implementer opens, with no role or prompt reported missing

#### Scenario: Started from a plain terminal
- **WHEN** a loop of an example workflow was started with `--host` from a terminal that is not an agent session and a record is blocked
- **THEN** the user is notified and no session receives a message

#### Scenario: Started by an agent
- **WHEN** a loop of an example workflow was started by an agent session and a record is blocked
- **THEN** the user is notified and that session receives one message

#### Scenario: Earlier copy of the review flow
- **WHEN** a project `workflows.yaml` still holds the earlier `coding-review-flow` with a `finish` stage that no `next` or `failure` names
- **THEN** `handoff-start` and `handoff-doctor` refuse the file naming `coding-review-flow` and `finish`, until that stage is deleted

### Requirement: The installer creates workflows.yaml when it is missing
The project installer SHALL copy the skill's `workflows.example.yaml` to `.agent-handoff/workflows.yaml` in the main worktree when that path does not exist, under the same conditions as it creates `roles.yaml`, and SHALL report the created file. It SHALL NOT change an existing file. What an existing file must change is reported by the installed runtime's `handoff-doctor --config`, which the installer relays.

#### Scenario: New repository
- **WHEN** the project installer runs in a repository without `.agent-handoff/workflows.yaml`
- **THEN** the file exists afterwards with the same content as the installed `workflows.example.yaml`

#### Scenario: Existing file is kept
- **WHEN** the project installer runs in a repository whose `workflows.yaml` the user edited
- **THEN** the file's content is unchanged

#### Scenario: Existing file has a stage without a prompt
- **WHEN** the project installer runs with a runtime that supports `handoff-doctor --config`, in a repository whose `workflows.yaml` has a stage without a `prompt`
- **THEN** it relays the `fail config` line naming the workflow and the stage, changes nothing in the file, finishes the installation, and exits with status 2

#### Scenario: Stage without a prompt and an earlier runtime
- **WHEN** the same repository is installed with a runtime that does not support `handoff-doctor --config`
- **THEN** the installer prints its runtime upgrade notice, says the configuration files were not checked, and exits zero

### Requirement: Every stage sets its prompt
Every stage of a workflow SHALL set a non-empty `prompt`, including a start stage held by the starter and the other stages of a design workflow. A workflow with a stage that sets none SHALL be refused before any session opens, naming the workflow and the stage and pointing to the example file. The runtime SHALL NOT supply a task text for a stage.

#### Scenario: Stage without a prompt
- **WHEN** the `log` stage of `my-flow` sets no `prompt` and `handoff-start add-export --workflow my-flow` runs
- **THEN** it exits non-zero naming `my-flow`, `log`, and `prompt`, and opens nothing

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
- **WHEN** the `log` stage sets `prompt: "Round {round} of {change}"` and its role is opened for round 1 and messaged for round 2 of `add-export`
- **THEN** the first message starts with `Round 1 of add-export` and the second with `Round 2 of add-export`

#### Scenario: Instructions follow the prompt
- **WHEN** the `deployer` role has instructions `Design for common paths.` and its stage's prompt is `Deploy {change}`
- **THEN** the stage's message holds `Deploy add-export`, then `Design for common paths.`, then the record line

#### Scenario: Record line names the writer
- **WHEN** any stage of `add-export` is handed a round by the installed runtime
- **THEN** the message holds `<home>/.config/wk-workflow/handoff/handoff-write`, `--change add-export`, and `--role` with the stage's name, also when the stage's prompt mentions none of them

#### Scenario: Record line of a review
- **WHEN** a stage that sets `failure`, such as the `review` stage of the example workflows or the `log` stage of `auto-deployment`, is handed a round
- **THEN** the record line names the statuses `done`, `failure`, and `blocked`, the `--report` and `--note` options, and `--head` with the full SHA of the commit handed over to the stage

#### Scenario: Record line of a stage without failure
- **WHEN** a stage that sets no `failure` is handed a round, whatever its name and position
- **THEN** the record line names the statuses `done` and `blocked`, the `--note` option, and `--head HEAD`, and names no `--report`

#### Scenario: Record line commands can be run as given
- **WHEN** a role runs the command of its record line after filling in only the status, the note, and for a stage that sets `failure` the report path
- **THEN** the writer accepts it for every stage of the workflow; the record of a stage that sets `failure` has as `head` the commit handed over even when the checkout's HEAD has moved since, and the record of any other stage has the checkout's HEAD

#### Scenario: Skill call is not rewritten
- **WHEN** a stage's prompt starts with `/change-impl-review {change}` and its role runs Codex
- **THEN** the message starts with `/change-impl-review add-export`

### Requirement: Placeholders give a round its facts
A stage's prompt and its role's instructions SHALL have `{change}`, `{head}`, `{round}`, `{report}`, `{record}`, `{handoff_write}`, and `{author}` filled for each round. `{record}` SHALL be the absolute path of the record being handed over, empty when the loop starts. `{round}` SHALL be the round of the record the receiving stage will write: the number of records that stage has already written in the loop, plus one.

#### Scenario: Record placeholder on a repair round
- **WHEN** the `deployment` stage's prompt holds `see {record}` and the record `02-log.yaml` of `add-export`, with status `failure`, is handed back to it
- **THEN** the message of the `deployment` stage holds the absolute path of that `02-log.yaml`

#### Scenario: Round of a repair
- **WHEN** the review of round 1 records `failure` and the implement stage's prompt is `round {round}`
- **THEN** the implementer's message starts with `round 2`, whether its open session is messaged or a replacement with any tool is opened, in a change loop, a task loop, and for the starter of a design loop

#### Scenario: Round of a review
- **WHEN** the implement record of round 2 is handed to the reviewer and the review stage's prompt is `round {round}`
- **THEN** the reviewer's message starts with `round 2`

#### Scenario: Record placeholder at the start
- **WHEN** the loop starts and the role of the start stage is opened for round 1
- **THEN** `{record}` is replaced with nothing

#### Scenario: Existing writer placeholder still works
- **WHEN** a stage's prompt holds `{handoff_write} --change {change}`
- **THEN** the role is given the runtime's writer path followed by `--change add-export`

#### Scenario: Round counts the stage's own records
- **WHEN** a workflow leads `build` to `deployment` to `log`, `log` sets `failure: deployment`, and the loop's records so far are `01-build`, `02-deployment`, and `03-log` with status `failure`
- **THEN** the message that hands `03-log` back to `deployment` fills `{round}` with `2`, and when `deployment` is done the message to `log` also fills it with `2`

### Requirement: task_default names the workflow of task loops
`workflows.yaml` SHALL accept an optional top-level setting `task_default` beside `default`. It SHALL name a defined workflow that a task loop can use (`agent-handoff-task-loop`): one in which no stage sets `worktree: new` and whose start stage does not set `role: starter`. A file whose `task_default` names another one SHALL be refused, naming the key and the reason. Any other top-level key with a value SHALL be refused; one without a value names a workflow.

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
- **WHEN** `task_default` names a workflow whose review leads to a `finish` stage, and no stage of it sets `worktree: new`
- **THEN** the file is accepted, because a task loop runs every stage of its workflow

#### Scenario: Task default names a workflow a task loop cannot use
- **WHEN** `task_default` names a workflow in which a stage sets `worktree: new`, or whose start stage sets `role: starter`
- **THEN** `handoff-start` exits non-zero naming `task_default` and the reason, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file whose `task_default` is refused
- **THEN** it prints a `fail` line with the same message

### Requirement: A workflow has two or more stages of any name
A workflow SHALL define at least two stages, and `start` SHALL name one of them. A stage name SHALL consist of lowercase letters, digits, and hyphens, and SHALL NOT be `end`, `starter`, `user`, `start`, or `host`. The names `implement`, `review`, and `finish` SHALL have no special meaning. A workflow that breaks one of these rules SHALL be refused before any session opens, naming the workflow and the stage or key.

#### Scenario: Custom stage names
- **WHEN** `workflows.yaml` defines `auto-deployment` with `start: deployment`, a `deployment` stage with `next: log` and a `log` stage with `next: end`, and `handoff-start add-export --workflow auto-deployment` runs
- **THEN** the loop starts and the role of the `deployment` stage opens

#### Scenario: More than three stages
- **WHEN** a workflow defines the stages `build`, `deployment`, `log`, and `report`, each leading to the next and the last to `end`
- **THEN** the file is accepted

#### Scenario: Single stage
- **WHEN** a workflow defines only a `deployment` stage with `next: end`
- **THEN** `handoff-start` exits non-zero, names the workflow, says a workflow needs at least two stages, and opens nothing

#### Scenario: Start is not a stage
- **WHEN** a workflow sets `start: build` and defines only `deployment` and `log`
- **THEN** `handoff-start` exits non-zero naming the workflow and `build`, and opens nothing

#### Scenario: Reserved stage name
- **WHEN** a workflow defines a stage named `end`, `starter`, `user`, `start`, or `host`
- **THEN** `handoff-start` exits non-zero naming the workflow and the stage, and opens nothing

#### Scenario: Stage name with other characters
- **WHEN** a workflow defines a stage named `Deploy` or `post_log`
- **THEN** `handoff-start` exits non-zero naming the workflow and the stage, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file that breaks one of these rules
- **THEN** it prints a `fail` line with the same message

### Requirement: The next of each stage leads from start to end
A stage's `next` SHALL be a defined stage or `end`, and its `failure` SHALL be a defined stage. Following only `next` from any stage SHALL reach `end` without passing a stage twice, so that only `failure` sends work back. Every stage SHALL be reachable from `start` by following `next` or `failure`. A workflow that breaks one of these rules SHALL be refused before any session opens, naming the workflow and the stage.

#### Scenario: Next names an undefined stage
- **WHEN** the `deployment` stage sets `next: verify` and the workflow defines no `verify` stage
- **THEN** `handoff-start` exits non-zero naming the workflow, the stage, and `verify`, and opens nothing

#### Scenario: Failure is end
- **WHEN** the `log` stage sets `failure: end`
- **THEN** `handoff-start` exits non-zero naming the workflow, the stage, and the value, and opens nothing

#### Scenario: Next forms a cycle
- **WHEN** `deployment` sets `next: log` and `log` sets `next: deployment`
- **THEN** `handoff-start` exits non-zero naming the workflow and a stage of the cycle, and opens nothing

#### Scenario: Next cycle among stages reached only by failure
- **WHEN** `a` sets `next: b`, `b` sets `next: end` and `failure: c`, `c` sets `max_round: 1` and `next: d`, and `d` sets `next: d`
- **THEN** `handoff-start` and `handoff-doctor` both refuse the workflow naming it and `d`, and the same workflow with `d` set to `next: end` is accepted by both

#### Scenario: Stage nothing leads to
- **WHEN** a workflow defines `deployment` with `next: log`, `log` with `next: end`, and a `cleanup` stage that no `next` or `failure` names
- **THEN** `handoff-start` exits non-zero naming the workflow and `cleanup`, and opens nothing

#### Scenario: Stage reached only by failure
- **WHEN** `deployment` leads to `log`, `log` sets `next: end` and `failure: rollback`, and `rollback` sets `next: end` and `max_round: 1`
- **THEN** the file is accepted

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file that breaks one of these rules
- **THEN** it prints a `fail` line with the same message

### Requirement: A stage that work is sent back to sets a round limit
Every stage that the `failure` of any stage names SHALL set `max_round`, so that sending work back is bounded. A workflow with such a stage that sets none SHALL be refused before any session opens, naming the workflow, the stage, and `max_round`. A stage that no `failure` names MAY set `max_round` or leave it out.

#### Scenario: Failure target without a limit
- **WHEN** `log` sets `failure: deployment` and `deployment` sets no `max_round`
- **THEN** `handoff-start` exits non-zero naming the workflow, `deployment`, and `max_round`, and opens nothing

#### Scenario: No stage sends work back
- **WHEN** no stage of a workflow sets `failure` and no stage sets `max_round`
- **THEN** the file is accepted

#### Scenario: Limit on a stage no failure names
- **WHEN** `log` sets `failure: deployment` and `max_round: 2`, and `deployment` sets `max_round: 3`
- **THEN** the file is accepted and both limits are stored in the loop's `loop.yaml`

### Requirement: The start stage is not a gate
The start stage SHALL NOT set `failure`: a gate records the commit handed to it, and nothing is handed over when a loop starts. A workflow whose start stage sets `failure` SHALL be refused before any session opens, naming the workflow, the stage, and `failure`.

#### Scenario: Start stage sets failure
- **WHEN** `start: deployment` and `deployment` sets `failure: log`
- **THEN** `handoff-start` exits non-zero naming the workflow, `deployment`, and `failure`, and opens nothing

### Requirement: A stage's keys decide what it does
What a stage does SHALL follow only from the keys it sets, never from its name. A stage that sets `failure` is a gate: it MAY record `failure`, its record line asks for a report and gives the handed-over commit as `--head`, and it does not commit. A stage without `failure` records only `done` or `blocked`. The settings of every stage SHALL be stored in the loop's `loop.yaml` under the stage's name when the loop starts, so later edits of the workflows file do not change a started loop.

#### Scenario: Gate with a custom name
- **WHEN** the `log` stage of `auto-deployment` sets `failure: deployment` and is handed a round
- **THEN** its record line names the statuses `done`, `failure`, and `blocked` and the `--report` option

#### Scenario: Stage named review without failure
- **WHEN** a workflow defines a stage named `review` that sets no `failure` and that stage is handed a round
- **THEN** its record line names only the statuses `done` and `blocked`

#### Scenario: Started loop keeps its settings
- **WHEN** a loop was started from `auto-deployment` and the user then changes `log.next` in `workflows.yaml`
- **THEN** the loop still routes by the `next` recorded for `log` in its `loop.yaml`

### Requirement: A stage other than the start stage chooses its worktree
A stage SHALL accept `worktree` as `shared` (the worktree the loop was started in) or `new` (a worktree of its own), defaulting to `shared`. The start stage SHALL NOT set `worktree`: its worktree is chosen by `handoff-start`. Any other value, and `worktree` on the start stage, SHALL be refused before any session opens, naming the stage.

#### Scenario: Worktree is not set
- **WHEN** the `log` stage sets no `worktree`
- **THEN** its role is opened in the worktree the loop was started in

#### Scenario: Any later stage may ask for its own worktree
- **WHEN** a workflow with the stages `build`, `deployment`, and `log` sets `worktree: new` on `deployment` and on `log`
- **THEN** the file is accepted

#### Scenario: Unknown worktree mode
- **WHEN** the `log` stage sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

#### Scenario: Worktree on the start stage
- **WHEN** the start stage `deployment` sets `worktree: new` or `worktree: shared`
- **THEN** `handoff-start` exits non-zero naming the stage and the key `worktree`, and opens nothing

### Requirement: A loop is complete when its newest record leads to end
A loop SHALL count as complete when its newest record is `done` and the `next` of the stage that wrote it is `end`. No other record SHALL leave a loop complete. A session opened outside the loop, by `handoff-start --role` or `handoff-finish`, SHALL NOT change whether the loop is complete. A design loop keeps its own rule (`agent-handoff-design-loop`).

#### Scenario: Last stage is done
- **WHEN** an `auto-deployment` loop's newest record is `log`/`done` and `log.next` is `end`
- **THEN** the loop is complete

#### Scenario: Earlier stage is done
- **WHEN** an `auto-deployment` loop's newest record is `deployment`/`done`
- **THEN** the loop is not complete

#### Scenario: Last stage records failure or blocked
- **WHEN** the newest record is `log`/`failure` or `log`/`blocked`
- **THEN** the loop is not complete

#### Scenario: Review flow ends at the passing review
- **WHEN** a `coding-review-flow` loop's newest record is `review`/`done`
- **THEN** the loop is complete, also while a closer opened by `handoff-finish` is still working

#### Scenario: Auto flow is not complete at the passing review
- **WHEN** a `coding-auto-flow` loop's newest record is `review`/`done`
- **THEN** the loop is not complete, and it is complete once the newest record is `finish`/`done`

### Requirement: A workflow whose start stage has role starter is a design workflow
The start stage SHALL accept the reserved value `role: starter`: the session that runs `handoff-start` holds the stage, and the loop is a design loop (`agent-handoff-design-loop`). In such a workflow no stage SHALL set `worktree: new`, and the start stage SHALL NOT set `name` or `blocked`. Every stage SHALL set `prompt`. `role: starter` on another stage SHALL be refused. Each breach SHALL be refused before any session opens, naming the workflow and the stage.

#### Scenario: Starter on a later stage
- **WHEN** a workflow sets `role: starter` on a stage that is not its start stage
- **THEN** `handoff-start` exits non-zero naming the stage and the value, and opens nothing

#### Scenario: Starter workflow with its own worktree
- **WHEN** a workflow whose start stage sets `role: starter` sets `worktree: new` on another stage
- **THEN** `handoff-start` exits non-zero naming the workflow and the stage, and opens nothing

#### Scenario: Starter stage sets name or blocked
- **WHEN** a start stage with `role: starter` sets `name` or `blocked`
- **THEN** `handoff-start` exits non-zero naming the stage and the key, and opens nothing

#### Scenario: Project workflow for design review
- **WHEN** a project workflow sets `start: draft`, `draft.role: starter` with `max_round: 5` and `next: check`, and `check.role: architect` with `failure: draft`, `next: end`, and `prompt: "Review the design of {change}"`, and `handoff-start add-export --workflow <its name>` runs in the author's checkout
- **THEN** a design loop starts whose `check` stage opens from the `architect` role with a message that starts with `Review the design of add-export`

#### Scenario: Starter workflow with more than two stages
- **WHEN** a workflow whose start stage sets `role: starter` defines three stages that otherwise meet the rules for every workflow
- **THEN** the file is accepted

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file with a starter workflow that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message
