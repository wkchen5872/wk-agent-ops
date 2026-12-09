# agent-handoff-task-loop Specification

## Purpose

TBD - created by archiving change add-handoff-task-loop. Update Purpose after archive.

## Requirements

### Requirement: handoff-start --name starts a task loop
`handoff-start --name <loop-name> --prompt <text>` SHALL start an implement–review loop that needs no OpenSpec change. It SHALL accept `--workflow`, `--impl`, `--review`, and `--reviewer-session` as a loop for a change does. The name SHALL be kebab-case and `--prompt` SHALL be required. A branch argument, `--worktree`, and `--role` SHALL be refused with `--name`. Every refusal SHALL come before anything is written or opened.

#### Scenario: Task loop starts
- **WHEN** `handoff-start --name fix-readme --prompt "tidy the README"` runs in a clean checkout of a repository with no change named `fix-readme`
- **THEN** it exits zero, the implementer is opened, and `.agent-handoff/fix-readme/loop.yaml` exists in that checkout

#### Scenario: Name without prompt
- **WHEN** `handoff-start --name fix-readme` runs
- **THEN** it exits non-zero saying `--name` needs `--prompt`, and writes and opens nothing

#### Scenario: Name is not kebab-case
- **WHEN** `handoff-start --name "Fix README" --prompt "tidy"` runs
- **THEN** it exits non-zero saying the name must be kebab-case, and writes and opens nothing

#### Scenario: Name with a branch or a worktree option
- **WHEN** `handoff-start add-export --name fix-readme --prompt "tidy"` or `handoff-start --name fix-readme --prompt "tidy" --worktree new` runs
- **THEN** it exits non-zero naming `--name` and what it cannot be combined with, and writes and opens nothing

### Requirement: A task loop works in the current checkout
A task loop SHALL work in the Git worktree the command runs in, on whatever is checked out there. It MUST NOT create a branch or a worktree. The command SHALL refuse outside a Git worktree, when the checkout has uncommitted non-ignored changes, and when a loop of that name exists in any worktree of the repository.

#### Scenario: Any branch
- **WHEN** the command runs in a clean checkout on `main`
- **THEN** the implementer is opened in that checkout, and the repository has the same branches and worktrees as before

#### Scenario: Unclean checkout
- **WHEN** the checkout has an uncommitted change to a tracked file
- **THEN** the command exits non-zero naming the checkout, and writes and opens nothing

#### Scenario: Name already in use
- **WHEN** a loop named `fix-readme` exists in another worktree of the repository
- **THEN** the command exits non-zero naming that loop, and writes and opens nothing

### Requirement: The task is saved in the loop directory
The `--prompt` text SHALL be written unchanged to `.agent-handoff/<loop-name>/task.md` before the implementer is opened.

#### Scenario: Task text is kept as given
- **WHEN** the loop starts with a `--prompt` text of two lines that contains double quotes
- **THEN** `task.md` holds exactly that text

### Requirement: Task loop rounds are checked like any round
Routing in a task loop SHALL apply the same checks, round limit, and reports as in a loop for a change: a record is handed over only when the checkout is clean and its `HEAD` is the recorded head, and a passing review completes the loop.

#### Scenario: Round was not committed
- **WHEN** an implement record is written while the checkout has uncommitted changes
- **THEN** it is not handed to the reviewer and the user is notified, as in a loop for a change

#### Scenario: Branch switches are not detected
- **WHEN** the checkout is switched to another branch at the same commit and the next record is written there
- **THEN** the record is handed over as usual; the loop records no branch

#### Scenario: Passing review ends the loop
- **WHEN** a review of a task loop started from an agent session with `end: starter` records `pass`
- **THEN** the loop is complete and the starter is sent one report

### Requirement: Commands take the loop name of a task loop
`handoff-set`, `handoff-doctor`, and `handoff-cleanup` SHALL act on a task loop when given its name where they take a change id. `handoff-finish <loop-name>` and `handoff-set <loop-name> finish` SHALL refuse, saying the loop has no finish stage. `handoff-set <loop-name> review --worktree new` SHALL refuse, with or without `--replace`, changing nothing.

#### Scenario: Round limit of a task loop
- **WHEN** a task loop stopped at its round limit and `handoff-set fix-readme implement --max-round 6` runs
- **THEN** the limit is written and the loop continues, as for a loop for a change

#### Scenario: Finish is refused
- **WHEN** `handoff-finish fix-readme` runs on a task loop whose review passed
- **THEN** it exits non-zero saying the loop has no finish stage, and opens nothing

#### Scenario: Reviewer cannot move to its own worktree
- **WHEN** `handoff-set fix-readme review --worktree new` runs before the reviewer opened, or with `--replace` after it opened
- **THEN** it exits non-zero saying a task loop's reviewer works in the loop's checkout, `loop.yaml` is unchanged, no session is closed, and no worktree is created

#### Scenario: Reviewer replaced in the same checkout
- **WHEN** `handoff-set fix-readme review codex:gpt-6.2-sol:high --replace` runs on a task loop whose reviewer is open
- **THEN** the reviewer is replaced as in a loop for a change, and works in the loop's checkout

### Requirement: A task loop's name starts no other loop
While a task loop of a name exists in any worktree of the repository, `handoff-start <that name>` SHALL refuse to start an implementation loop or a design loop of that name, before a worktree, loop file, or session is created, naming the task loop and `handoff-cleanup`. A change of that name that has no loop SHALL NOT stop a task loop from starting.

#### Scenario: Change loop after a task loop
- **WHEN** a task loop `fix-readme` exists in the main worktree, `feature/fix-readme` holds the active change `fix-readme`, `../<repo>-fix-readme` does not exist, and `handoff-start fix-readme` runs
- **THEN** it exits non-zero naming the task loop, and creates no worktree, loop file, or session

#### Scenario: Design loop after a task loop
- **WHEN** the same task loop exists and `handoff-start fix-readme --workflow design-review-flow` runs from a clean checkout on `feature/fix-readme`
- **THEN** it exits non-zero naming the task loop, and writes and opens nothing

#### Scenario: Waiting implementer is still resumed
- **WHEN** the loop of the change `add-export` has an implementer that stopped at a dialog and `handoff-start add-export` runs again
- **THEN** the prompt is sent to that implementer as before

### Requirement: Cleanup of a task loop keeps the checkout
With `--yes`, cleanup of a task loop SHALL copy its records, the reports they reference, and `task.md` to a new `<main worktree>/.agent-handoff/archive/<loop-name>/task-NN/`, close the sessions the loop opened, remove the loop directory, and remove a `.pi/settings.json` the loop wrote. It MUST NOT remove the checkout or any branch.

#### Scenario: Passed task loop
- **WHEN** `handoff-cleanup fix-readme --yes` runs on a passed task loop in a clean checkout
- **THEN** the records and `task.md` are under `archive/fix-readme/task-01/`, the implementer and reviewer sessions are closed, and the checkout and its branch remain

#### Scenario: Reused reviewer is kept
- **WHEN** the loop was started with `--reviewer-session <id>` and is cleaned up
- **THEN** that reviewer session is not closed

#### Scenario: Name used again
- **WHEN** a second task loop named `fix-readme` is later cleaned up
- **THEN** its records are under `archive/fix-readme/task-02/` and `task-01/` is unchanged

#### Scenario: Task loop has not passed
- **WHEN** the newest record of a task loop is `review`/`done`/`changes-required` and `handoff-cleanup fix-readme --yes` runs without `--abandon`
- **THEN** cleanup refuses, names the newest record, and changes nothing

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
