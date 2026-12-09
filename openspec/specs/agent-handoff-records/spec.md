# agent-handoff-records Specification

## Purpose

Define the handoff record each agent leaves when it finishes a round, and the loop configuration that records who plays each role, so a script can decide the next step without reading conversations.

## Requirements

### Requirement: Handoff records live in an ignored per-change directory
Handoff records SHALL be written under `.agent-handoff/<change-id>/` at the root of the worktree where the agent works. The directory MUST be excluded from version control and MUST NOT be written outside that worktree.

#### Scenario: Record is written inside the worktree
- **WHEN** an agent working in a worktree records a handoff for change `add-export`
- **THEN** the record is created under `<worktree-root>/.agent-handoff/add-export/`
- **AND** `git status` in that worktree does not list it

#### Scenario: Write outside the worktree is refused
- **WHEN** the requested change ID would resolve to a path outside `.agent-handoff/` of the current worktree
- **THEN** no file is written and the writer exits non-zero with the reason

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

### Requirement: Records written in a Pi session carry the session's agent identity
When `handoff-write` runs inside a Pi session, the record SHALL contain an `agent` section with `harness: pi` and the session's current `provider`, `model`, `effort`, `billing`, and `session`, taken from the Pi runtime and from the credential check, never from arguments the agent types. A value that cannot be determined SHALL be written as `unknown` and SHALL NOT prevent the record from being written. Records written outside Pi SHALL be unchanged.

#### Scenario: Record from a Pi implementer
- **WHEN** a Pi session on `openai-codex/gpt-6.2-sol` at `high` with an `oauth` credential writes an implement record
- **THEN** the record's `agent` section is `harness: pi`, `provider: openai-codex`, `model: gpt-6.2-sol`, `effort: high`, `billing: subscription`, and the Pi session ID

#### Scenario: Credential check fails while writing
- **WHEN** the credential check cannot run while a Pi session writes a record
- **THEN** the record is written with `billing: unknown`

#### Scenario: Record from Codex
- **WHEN** a Codex session writes a record
- **THEN** the record has no `agent` section

### Requirement: Role prompts give the role's launch tool and model
The handoff loop SHALL replace `{author}` in a role's prompt with text that states the tool and the template model the role was launched with, and that tells the role to end its GitHub posts and reports with the shared attribution trailer under the rules of the skill it writes with. The text MUST present the template model as launch information, not as the model to write regardless, and MUST NOT mention session identifiers, an Author block, or a script that generates one.

#### Scenario: Claude Code implementer prompt
- **WHEN** the loop renders the prompt of a `Claude Code` role whose template model is `opus`
- **THEN** the rendered text names `Claude Code` and `opus` as what the role was launched with and points to the skill's trailer rules
- **AND** it contains no `handoff-author`, `SESSION-ID`, or `## Author`

#### Scenario: Role changed model after launch
- **WHEN** a role launched with template model `opus` knows it now runs another model and writes a pull request reply
- **THEN** the reply's trailer names the model the role knows, as the shared rules require

#### Scenario: Repository has a trailer override
- **WHEN** a role writes a pull request reply in a repository that still contains `docs/agent-trailers.md` with an extra template line
- **THEN** the reply ends with the bundled trailer script's output for the agent posting it
- **AND** the old file is ignored and its extra line is absent

#### Scenario: Existing roles file keeps working
- **WHEN** a repository's `.agent-handoff/roles.yaml`, written before this change, contains `{author}`
- **THEN** the placeholder is replaced with the new text without editing that file

### Requirement: Handoff records and the routing log keep their identity fields
This change MUST NOT alter the fields of handoff records or the routing log, including the session identifiers and models they record.

#### Scenario: Record written after the upgrade
- **WHEN** a role writes a handoff record after the upgrade
- **THEN** the record and the routing log entry have the same fields as before

### Requirement: The project installer flags an unsupported upgrade state
Both layers at the same version SHALL be the only supported state. When the project installer runs while the user's installed handoff runtime still tells roles to run `handoff-author` or still names the `github-pr` entry in its prompts, or while a handoff loop is in progress in any worktree of the target repository, it SHALL print a warning that names the unsupported state and the command or step that resolves it, and SHALL still complete. It MUST NOT delete an installed `handoff-author` copy.

#### Scenario: Project skills upgraded before the runtime
- **WHEN** the project installer runs while the installed runtime predates this change
- **THEN** it warns that loops must not be started until the handoff runtime is upgraded, names the upgrade command, and exits successfully

#### Scenario: Loop in progress during the upgrade
- **WHEN** the project installer runs in a repository that has a loop in progress
- **THEN** it warns that the loop's roles were started under the earlier rules and that the loop should be finished or cleaned up and restarted

#### Scenario: Loop lives in another worktree
- **WHEN** the project installer runs in the main worktree while the only loop in progress has its loop configuration in a linked worktree of the same repository
- **THEN** it prints the loop warning and names that worktree

#### Scenario: First install with an old runtime
- **WHEN** the project installer runs for the first time in a repository while the installed runtime predates this change
- **THEN** it prints the same runtime warning, since that runtime's prompts refer to a script the repository does not have

#### Scenario: Supported state
- **WHEN** the installed runtime mentions neither `handoff-author` nor `github-pr` and has the `handoff-write` command, or no runtime is installed, and no loop is in progress
- **THEN** the installer prints no such warning

#### Scenario: Upgrade in the documented order
- **WHEN** the runtime is upgraded and then the project skills, with no loop in progress
- **THEN** a newly rendered role prompt has no `handoff-author` and names the launch tool and model, and the dedicated GitHub agents accept `tool` and `model`

#### Scenario: Runtime still names the earlier PR entry
- **WHEN** the project installer runs while the installed runtime's finish prompt still names `github-pr`
- **THEN** it warns that the runtime predates the renamed entries, names the upgrade command, and exits successfully

#### Scenario: Finish prompt after the upgrade
- **WHEN** the runtime is upgraded and a finish role is rendered
- **THEN** its prompt names no pull request entry, neither `github-pr` nor `repo-pr update`

### Requirement: A loop holds at most 99 records
The writer SHALL refuse a record whose two-digit sequence number would pass 99: it SHALL exit non-zero, write nothing, and name `handoff-cleanup <change-id> --abandon`, so no record is written that routing cannot read.

#### Scenario: Hundredth record
- **WHEN** the loop already holds `99-implement.yaml` and the reviewer records a handoff
- **THEN** the writer exits non-zero, no `100-review.yaml` exists, and the message names `handoff-cleanup <change-id> --abandon`

### Requirement: The project installer flags a runtime without a writer
When the project installer runs while the handoff runtime is installed and has no `handoff-write` command, it SHALL print a warning that the runtime's prompts name a writer this project no longer ships and that names the runtime installer command, and SHALL still complete. With no runtime installed, or with a runtime that has the command, it SHALL print no such warning.

#### Scenario: Runtime has no writer
- **WHEN** the project installer runs while `~/.config/wk-workflow/handoff/handoff-route` is installed and `~/.config/wk-workflow/handoff/handoff-write` is not
- **THEN** it warns that loops must not be started until the runtime is upgraded, names `bash scripts/handoff/install.sh`, and exits successfully

#### Scenario: Runtime has the writer
- **WHEN** the project installer runs while both entries are installed
- **THEN** it prints no such warning

#### Scenario: No runtime installed
- **WHEN** the project installer runs on a machine with no handoff runtime
- **THEN** it prints no such warning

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

### Requirement: The handoff runtime provides the only writer
The handoff runtime SHALL provide `handoff-write`, installed by the runtime installer at `~/.config/wk-workflow/handoff/handoff-write`, and it SHALL be the only writer of handoff records. The `agent-handoff` skill SHALL ship no script; it SHALL document the command's path, when each role writes a record, and what each field means.

#### Scenario: Runtime installer provides the writer
- **WHEN** the runtime installer has run
- **THEN** `~/.config/wk-workflow/handoff/handoff-write` exists and is executable

#### Scenario: Record of a first implement round
- **WHEN** an implementer runs the runtime's `handoff-write --change add-export --role implement --status done --head HEAD --note "round one"` in a worktree with no records
- **THEN** `.agent-handoff/add-export/01-implement.yaml` holds `change`, `round: 1`, `role`, `status`, the full `head`, `note`, and `at`, in that order, and the command prints the record's path

#### Scenario: Rejection is reported on stderr
- **WHEN** the runtime's `handoff-write` is called with `--role review --status approve`
- **THEN** it exits 1, prints one line starting with `handoff-write:` on stderr, and writes nothing

#### Scenario: Skill ships no script
- **WHEN** the project installer has run on a repository with no earlier installation
- **THEN** neither `.claude/skills/agent-handoff/scripts/` nor `.agents/skills/agent-handoff/scripts/` exists

#### Scenario: Writer does not need jq
- **WHEN** a Pi session writes a record on a machine where `jq` is not installed
- **THEN** the record is written with its `agent` section, and `billing` reflects the credential check

#### Scenario: Skill used where the runtime is absent
- **WHEN** an agent follows the skill on a machine where `~/.config/wk-workflow/handoff/handoff-write` does not exist
- **THEN** the skill tells it to write no record and to report that the handoff runtime is not installed

#### Scenario: Design start needs no script in the checkout
- **WHEN** design start runs in a checkout that holds no `handoff-write` under any skill directory
- **THEN** `01-implement.yaml` is written at `HEAD` with a note and the round is routed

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

### Requirement: The project installer flags a runtime that still takes a verdict
When the project installer runs while the installed handoff runtime's writer still accepts `--verdict`, it SHALL print a warning that the runtime predates the single-status record and that names the runtime installer command, and SHALL still complete. With no runtime installed, or with a runtime whose writer rejects `--verdict`, it SHALL print no such warning.

#### Scenario: Project skills upgraded before the runtime
- **WHEN** the project installer runs while the installed runtime's writer accepts `--verdict`
- **THEN** it warns that loops must not be started until the runtime is upgraded, names `bash scripts/handoff/install.sh`, and exits successfully

#### Scenario: Runtime already upgraded
- **WHEN** the project installer runs while the installed runtime's writer rejects `--verdict`
- **THEN** it prints no such warning

#### Scenario: No runtime installed
- **WHEN** the project installer runs on a machine with no handoff runtime
- **THEN** it prints no such warning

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
