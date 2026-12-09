## ADDED Requirements

### Requirement: A task loop runs every stage of its workflow
A task loop SHALL use the workflow `--workflow` names, else the file's `task_default`. Without either, the command SHALL refuse, naming `task_default` and `--workflow`. It SHALL refuse a workflow in which any stage sets `worktree: new` or whose start stage has `role: starter`, naming the reason. `loop.yaml` SHALL record every stage of the workflow, and the loop SHALL run them all under the routing rules of any loop.

#### Scenario: Task default
- **WHEN** `handoff-start --name fix-readme --prompt "tidy"` runs with the example workflows file
- **THEN** the loop is recorded as `task-review-flow` with its stages `implement` and `review`

#### Scenario: No task default
- **WHEN** `workflows.yaml` sets no `task_default` and `handoff-start --name fix-readme --prompt "tidy"` runs without `--workflow`
- **THEN** it exits non-zero naming `task_default` and `--workflow`, and writes and opens nothing

#### Scenario: Workflow with other stage names
- **WHEN** `handoff-start --name ship-docs --prompt "deploy the docs" --workflow auto-deployment` runs and `auto-deployment` is `deployment → log → end` with no `worktree: new`
- **THEN** the loop starts, `loop.yaml` records `deployment` and `log`, and a `deployment`/`done` record is handed to `log`

#### Scenario: Workflow with three stages
- **WHEN** `handoff-start --name fix-readme --prompt "tidy" --workflow coding-auto-flow` runs
- **THEN** the loop starts and records `implement`, `review`, and `finish`, and a `review`/`done` record is handed to `finish`

#### Scenario: Stage with a worktree of its own
- **WHEN** the workflow named by `--workflow` has a stage with `worktree: new`
- **THEN** the command exits non-zero naming that stage and saying a task loop works in one checkout, and writes and opens nothing

#### Scenario: Design review workflow
- **WHEN** `handoff-start --name fix-readme --prompt "tidy" --workflow design-review-flow` runs
- **THEN** it exits non-zero saying a task loop cannot use a workflow whose start stage has `role: starter`, and writes and opens nothing

## MODIFIED Requirements

### Requirement: handoff-start --name starts a task loop
`handoff-start --name <loop-name> --prompt <text>` SHALL start a loop that needs no OpenSpec change. It SHALL accept `--workflow`, `--set <stage>=<override>`, and `--session <stage>=<session>` as a loop for a change does. The name SHALL be kebab-case and `--prompt` SHALL be required. A branch argument, `--worktree`, and `--role` SHALL be refused with `--name`. Every refusal SHALL come before anything is written or opened.

#### Scenario: Task loop starts
- **WHEN** `handoff-start --name fix-readme --prompt "tidy the README"` runs in a clean checkout of a repository with no change named `fix-readme`
- **THEN** it exits zero, the role of the workflow's start stage is opened, and `.agent-handoff/fix-readme/loop.yaml` exists in that checkout

#### Scenario: Name without prompt
- **WHEN** `handoff-start --name fix-readme` runs
- **THEN** it exits non-zero saying `--name` needs `--prompt`, and writes and opens nothing

#### Scenario: Name is not kebab-case
- **WHEN** `handoff-start --name "Fix README" --prompt "tidy"` runs
- **THEN** it exits non-zero saying the name must be kebab-case, and writes and opens nothing

#### Scenario: Name with a branch or a worktree option
- **WHEN** `handoff-start add-export --name fix-readme --prompt "tidy"` or `handoff-start --name fix-readme --prompt "tidy" --worktree new` runs
- **THEN** it exits non-zero naming `--name` and what it cannot be combined with, and writes and opens nothing

### Requirement: The task is saved in the loop directory
The `--prompt` text SHALL be written unchanged to `.agent-handoff/<loop-name>/task.md` before the role of the start stage is opened.

#### Scenario: Task text is kept as given
- **WHEN** the loop starts with a `--prompt` text of two lines that contains double quotes
- **THEN** `task.md` holds exactly that text

### Requirement: Task loop rounds are checked like any round
Routing in a task loop SHALL apply the same checks, round limits, and reports as in a loop for a change: a record that is not `blocked` is handed over only when the checkout is clean and its `HEAD` is the recorded head, and a `done` record whose stage has `next: end` completes the loop.

#### Scenario: Round was not committed
- **WHEN** a `done` record of a stage without `failure` is written while the checkout has uncommitted changes
- **THEN** it is not handed to the next stage and the user is notified, as in a loop for a change

#### Scenario: Branch switches are not detected
- **WHEN** the checkout is switched to another branch at the same commit and the next record is written there
- **THEN** the record is handed over as usual; the loop records no branch

#### Scenario: Passing review ends the loop
- **WHEN** the `review` stage of an example task loop started from an agent session with `end: starter` records `done`
- **THEN** the loop is complete and the starter is sent one report

### Requirement: Commands take the loop name of a task loop
`handoff-set`, `handoff-doctor`, and `handoff-cleanup` SHALL act on a task loop when given its name where they take a change id. `handoff-finish <loop-name>` SHALL refuse, saying a task loop has no OpenSpec change to finish. `handoff-set <loop-name> <stage> --worktree new` SHALL refuse for every stage, with or without `--replace`, changing nothing.

#### Scenario: Round limit of a task loop
- **WHEN** a task loop stopped at the round limit of its `implement` stage and `handoff-set fix-readme implement --max-round 6` runs
- **THEN** the limit is written and the loop continues, as for a loop for a change

#### Scenario: Finish is refused
- **WHEN** `handoff-finish fix-readme` runs on a task loop
- **THEN** it exits non-zero saying a task loop has no OpenSpec change to finish, and opens nothing

#### Scenario: Reviewer cannot move to its own worktree
- **WHEN** `handoff-set fix-readme review --worktree new` runs before the role of `review` opened, or with `--replace` after it opened
- **THEN** it exits non-zero saying every stage of a task loop works in the loop's checkout, `loop.yaml` is unchanged, no session is closed, and no worktree is created

#### Scenario: Reviewer replaced in the same checkout
- **WHEN** `handoff-set fix-readme review codex:gpt-6.2-sol:high --replace` runs on a task loop whose `review` session is open
- **THEN** the role is replaced as in a loop for a change, and works in the loop's checkout

### Requirement: Cleanup of a task loop keeps the checkout
With `--yes`, cleanup of a task loop SHALL copy its records, the reports they reference, and `task.md` to a new `<main worktree>/.agent-handoff/archive/<loop-name>/task-NN/`, close the sessions the loop opened, remove the loop directory, and remove a `.pi/settings.json` the loop wrote. It MUST NOT remove the checkout or any branch. Without `--abandon` it SHALL refuse unless the newest record is `done` and its stage has `next: end`.

#### Scenario: Passed task loop
- **WHEN** `handoff-cleanup fix-readme --yes` runs on a completed task loop in a clean checkout
- **THEN** the records and `task.md` are under `archive/fix-readme/task-01/`, the sessions the loop opened are closed, and the checkout and its branch remain

#### Scenario: Reused reviewer is kept
- **WHEN** the loop was started with `--session review=<id>` and is cleaned up
- **THEN** that session is not closed

#### Scenario: Name used again
- **WHEN** a second task loop named `fix-readme` is later cleaned up
- **THEN** its records are under `archive/fix-readme/task-02/` and `task-01/` is unchanged

#### Scenario: Task loop has not passed
- **WHEN** the newest record of a task loop is `failure`, or a `done` record whose stage's `next` is another stage, and `handoff-cleanup fix-readme --yes` runs without `--abandon`
- **THEN** cleanup refuses, names the newest record, and changes nothing

## REMOVED Requirements

### Requirement: A task loop uses the task workflow
**Reason**: It refused a workflow whose review stage led to `finish` and recorded only the `implement` and `review` stages. A task loop now runs every stage of its workflow, whatever the stages are named.
**Migration**: See "A task loop runs every stage of its workflow". A workflow with a third stage, such as `coding-auto-flow`, is now accepted and its last stage runs; use `task-review-flow` to keep a two-stage task loop.
