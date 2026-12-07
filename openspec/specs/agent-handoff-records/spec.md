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
Each handoff SHALL be a new file named `<NN>-<role>.yaml`, where `NN` is the next two-digit sequence number across all worktrees listed in the loop configuration (or the current change directory when there is none) and `role` is `implement`, `review`, or `finish`. Existing records MUST NOT be overwritten.

#### Scenario: Records accumulate in order
- **WHEN** the directory already contains `01-implement.yaml` and `02-review.yaml` and the implementer records a new handoff
- **THEN** the new record is `03-implement.yaml` and the earlier files are unchanged

#### Scenario: Sequence spans a separate review worktree
- **WHEN** worktree A holds `01-implement.yaml`, the review worktree B holds `02-review.yaml`, and the implementer in A records a new handoff
- **THEN** the new record in A is `03-implement.yaml`

### Requirement: Records carry a fixed set of fields
A record SHALL contain `change`, `round`, `role`, `status` (`done` or `blocked`), `head` (the commit handed over or reviewed), `note`, and `at` (ISO 8601 with offset). A `review` record SHALL also contain `verdict` (`pass`, `changes-required`, or `blocked`) and `report` (a path to the review report relative to the root of the worktree that holds the record).

#### Scenario: Review record is complete
- **WHEN** a reviewer records a `changes-required` result
- **THEN** the record includes `verdict: changes-required`, the reviewed `head`, and the `report` path

#### Scenario: Blocked review keeps its technical verdict
- **WHEN** a review's technical verdict is `changes-required` but its PR publication is unconfirmed
- **THEN** the record has `status: blocked`, `verdict: changes-required`, and a `note` stating why it is blocked

#### Scenario: Implement record has no verdict
- **WHEN** an implementer records a finished round
- **THEN** the record has `role: implement`, `status: done`, and `head`, and no `verdict`

### Requirement: The writer validates before writing
The `handoff-write` script SHALL reject a record with a missing required field, an unknown role, status, or verdict, a `head` that is not a commit in the current repository, or a `report` path that does not exist. A rejected record MUST NOT leave a partial file.

#### Scenario: Unknown verdict is rejected
- **WHEN** `handoff-write` is called with `--role review --verdict approve`
- **THEN** it exits non-zero, names the allowed values, and writes nothing

#### Scenario: Head must exist
- **WHEN** `--head` names a commit that does not exist in the repository
- **THEN** it exits non-zero and writes nothing

### Requirement: Loop configuration identifies the crew
`loop.yaml` in the change directory SHALL record the change ID, each role's host, session, and worktree once known, and the templates in effect for this loop. A loop also records the workflow's name, each stage's `next`, `failure`, and `max_round`, and the templates of the roles its stages name. A design loop also records `phase: design`, adopted sessions, and the author's host and tool. A task loop also records `phase: task` and its starting commit as `base`. Neither holds finish settings.

#### Scenario: Reviewer is filled in later
- **WHEN** an implementation loop has just started and no review has happened yet
- **THEN** `loop.yaml` lists the implementer and leaves the reviewer session and worktree empty

#### Scenario: Templates are fixed per loop
- **WHEN** the repository's role templates are edited while a loop is running
- **THEN** that loop keeps using the templates recorded in its `loop.yaml`

#### Scenario: Workflow is fixed per loop
- **WHEN** `workflows.yaml` is edited while a loop is running
- **THEN** that loop keeps using the stage settings recorded in its `loop.yaml`

#### Scenario: Implement template is recorded
- **WHEN** `handoff-start` opens a Pi implementer from `roles.yaml` or from an override
- **THEN** `loop.yaml` records the implement template's harness, provider, model, effort, and billing

#### Scenario: Host of each role is recorded
- **WHEN** a loop starts with the implementer on `host: xirp` and the reviewer on `host: herdr`
- **THEN** `loop.yaml` records `xirp` for the implementer and `herdr` with its herdr session for the reviewer

#### Scenario: New loop records no delivery setting
- **WHEN** `handoff-start` creates an implementation loop
- **THEN** `loop.yaml` holds the workflow name and stage settings, and no `delivery` key

#### Scenario: Stage worktree is recorded with the template
- **WHEN** a loop starts from a workflow whose review stage sets `worktree: new`
- **THEN** the review template recorded in `loop.yaml` has `worktree: new`

#### Scenario: Design loop configuration
- **WHEN** `handoff-start add-export --workflow design-review-flow` succeeds from a Herdr app terminal running Claude Code
- **THEN** `loop.yaml` records `phase: design`, the terminal as the adopted implementer with host `herdr-app` and harness `claude`, the design review template, the author's checkout as the reviewer worktree, and no finish section or finish template

#### Scenario: Task loop configuration
- **WHEN** `handoff-start --name fix-readme --prompt "tidy the README"` succeeds in a checkout whose `HEAD` is `abc1234`
- **THEN** `loop.yaml` records `change: fix-readme`, `phase: task`, `base` as that commit, the checkout as the implementer worktree, and no finish stage, finish section, or finish template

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

### Requirement: The writer is a command of the handoff runtime
The handoff runtime SHALL provide `handoff-write`, installed by the runtime installer at `~/.config/wk-workflow/handoff/handoff-write`, and it SHALL be the only writer of handoff records. Its arguments, validation, messages, exit codes, and the record it writes SHALL be those of the writer the skill shipped before. The `agent-handoff` skill SHALL ship no script; it SHALL document the command's path, when each role writes a record, and what each field means.

#### Scenario: Runtime installer provides the writer
- **WHEN** the runtime installer has run
- **THEN** `~/.config/wk-workflow/handoff/handoff-write` exists and is executable

#### Scenario: Record matches the earlier writer
- **WHEN** an implementer runs the runtime's `handoff-write --change add-export --role implement --status done --head HEAD --note "round one"` in a worktree with no records
- **THEN** `.agent-handoff/add-export/01-implement.yaml` holds `change`, `round: 1`, `role`, `status`, the full `head`, `note`, and `at`, in that order, and the command prints the record's path

#### Scenario: Rejection keeps the earlier message
- **WHEN** the runtime's `handoff-write` is called with `--role review --verdict approve`
- **THEN** it exits 1, prints `handoff-write: review verdict must be pass, changes-required or blocked` on stderr, and writes nothing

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
- **THEN** `01-implement.yaml` is written at `HEAD` and the round is routed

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
