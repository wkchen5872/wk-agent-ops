## ADDED Requirements

### Requirement: A role template must not set prompt
A role template in `roles.yaml` that sets `prompt` SHALL be refused before any session opens, with a message that names the role and says to move standing duties to `instructions` and a round's task to the stage's `prompt` in `workflows.yaml`; for `design_review`, whose task is built in and cannot be replaced, it names only `instructions`. The two spellings SHALL NOT both be accepted.

#### Scenario: Old roles file
- **WHEN** the `reviewer` template sets `prompt: "$change-impl-review {change}…"`
- **THEN** `handoff-start` exits non-zero naming `reviewer.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Design review template sets prompt
- **WHEN** the `design_review` template sets `prompt`
- **THEN** `handoff-start --design` exits non-zero naming `design_review.prompt`, says the design review task is built in and that standing text goes to `instructions`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks that roles file
- **THEN** it prints a `fail` line with the same message

## MODIFIED Requirements

### Requirement: Templates define how each role is opened
Each role template a workflow stage names SHALL define the harness (`claude`, `codex`, `pi`, or `agy`), model, effort, and session name pattern, and MAY define `instructions`; a `pi` template SHALL also define `provider` and `billing` as specified by `agent-handoff-pi`, and an `agy` template SHALL use a host allowed by `agent-handoff-antigravity`. A template MAY use any section name; the built-in workflows name `engineer`, `reviewer`, and `closer`.

#### Scenario: Template omits model or effort
- **WHEN** a template does not set both model and effort
- **THEN** the command refuses to open that role and names the missing field

#### Scenario: Unknown worktree mode
- **WHEN** the workflow's review stage sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

#### Scenario: Unknown harness
- **WHEN** a template sets `harness: gemini`
- **THEN** `handoff-start` exits non-zero, names the allowed values `claude`, `codex`, `pi`, and `agy`, and opens nothing

#### Scenario: Antigravity in every role
- **WHEN** the `engineer`, `reviewer`, and `closer` templates each set `harness: agy` with `host: herdr-app`
- **THEN** `handoff-doctor` reports all three roles as `ok` and `handoff-start` opens the implementer running `agy`

#### Scenario: Stage names a custom role
- **WHEN** the workflow's implement stage sets `role: builder` and `roles.yaml` defines `builder`
- **THEN** `handoff-start` opens the implementer from the `builder` template

#### Scenario: Template without instructions
- **WHEN** the `engineer` template sets no `instructions`
- **THEN** `handoff-start` opens the implementer with the implement stage's prompt alone

### Requirement: Start opens only the implementer and records the loop
In an implementation loop, `handoff-start` SHALL open only the implementer session, with the implement stage's prompt followed by its role's instructions, and write `loop.yaml` with the implementer's host, session, and worktree, the round limit, the finish settings, and the review and finish templates. A design loop starts as `agent-handoff-design-loop` specifies and opens no implementer session.

#### Scenario: Loop is recorded after start
- **WHEN** `handoff-start add-export` succeeds
- **THEN** exactly one session exists for the loop and `loop.yaml` names it as the implementer

#### Scenario: herdr implementer is recorded
- **WHEN** `handoff-start add-export` succeeds with the implement role on `host: herdr`
- **THEN** `loop.yaml` records `host: herdr`, the herdr session, and the implementer's pane ID

#### Scenario: Design start opens the reviewer
- **WHEN** `handoff-start add-export --design` succeeds with no reviewer session given
- **THEN** no implementer session is opened and the design reviewer is opened for round 1

### Requirement: An override that changes the tool also changes its skill call and session name
A stage's prompt SHALL start with the skill call syntax of the tool that runs it — `/<skill>` for Claude Code, `$<skill>` for Codex, `/skill:<skill>` for Pi, `/<skill>` for Antigravity — when it starts with a skill call: a built-in stage prompt follows the role's tool, and an override from `handoff-start` or `handoff-role` that sets a different tool switches the call. A session name that starts with the old tool's name SHALL start with the new tool's name.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}`, the review stage sets no prompt, and `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds a review prompt starting `/skill:change-impl-review {change}` and name `pi - review - {change}`

#### Scenario: Codex review overridden with Antigravity at start
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}`, the review stage sets no prompt, the review host is `herdr-app`, and `handoff-start add-export --review agy:gemini-4-neon-high:high` runs
- **THEN** `loop.yaml` holds a review prompt starting `/change-impl-review {change}` and name `agy - review - {change}`

#### Scenario: Same tool keeps its prompt
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged

#### Scenario: Built-in prompt follows the role's tool
- **WHEN** the reviewer template is `codex` and the review stage sets no prompt
- **THEN** `loop.yaml` holds a review prompt starting `$change-impl-review {change}`

### Requirement: The example implement template commits through git-commit-writer
The built-in implement stage prompt SHALL commit each round through the `git-commit-writer` skill instead of running `git commit` directly, passing the round's subject as the skill's `subject` input: `feat(<change>): <summary>` for the first round and `fix(<change>): address <review-id>` for a repair round.

#### Scenario: Claude implementer finishes a repair round
- **WHEN** an implementer opened from the example `claude` template with the built-in implement prompt finishes round 2 after review `codex-add-export-r01`
- **THEN** its commit is made through `git-commit-writer` with subject `fix(add-export): address codex-add-export-r01`
- **AND** the commit has `Co-Authored-By: Claude Code <noreply@anthropic.com>` and an `AI-Assisted-By` trailer, not a model name in `Co-Authored-By`

### Requirement: Existing role templates are not overwritten
The installer SHALL keep creating `.agent-handoff/roles.yaml` from the example only when that file does not exist, and the handoff documentation SHALL tell users with an existing file how to update it: rename the role sections or point a project `workflows.yaml` at them, delete each `prompt`, and move custom prompt text to the stage's `prompt`.

#### Scenario: Existing roles.yaml is kept
- **WHEN** the project installer runs and `.agent-handoff/roles.yaml` already exists
- **THEN** the file is left unchanged
- **AND** the handoff documentation explains how to move its prompts to `instructions` and stage prompts

### Requirement: Handoff commands take a feature branch or a change id
`handoff-start` in loop mode, `handoff-cleanup`, `handoff-finish`, `handoff-role`, and `handoff-doctor` SHALL accept `feature/<change-id>` or the bare `<change-id>` and treat them identically: the change id is the argument with one leading `feature/` removed. Any other branch prefix MUST be refused before anything is created, changed, or opened, saying which forms are accepted. `handoff-start --role` SHALL resolve its optional branch as `agent-start` does instead.

#### Scenario: Full branch name starts the loop
- **WHEN** `handoff-start feature/add-export` runs and `feature/add-export` holds the active change `add-export`
- **THEN** it starts the same loop as `handoff-start add-export`: the implementer worktree is checked out on `feature/add-export` and `loop.yaml` records `change: add-export`

#### Scenario: Bare change id still works
- **WHEN** `handoff-start add-export` runs
- **THEN** it behaves as before this change

#### Scenario: Full branch name starts a design loop
- **WHEN** `handoff-start feature/add-export --design` runs from a clean checkout on `feature/add-export`
- **THEN** it starts the design loop of `add-export`, as `handoff-start add-export --design` does

#### Scenario: Other prefix is refused
- **WHEN** `handoff-start fix/add-export`, `handoff-cleanup session/add-export`, `handoff-finish fix/add-export`, `handoff-role fix/add-export review`, or `handoff-doctor fix/add-export` runs
- **THEN** it exits non-zero, says only `feature/<change-id>` or a change id is accepted, and creates no worktree, session, or loop file and removes nothing

#### Scenario: Empty or nested name after the prefix is refused
- **WHEN** `handoff-start feature/` or `handoff-start feature/a/b` runs
- **THEN** it exits non-zero as for a change id that is not kebab-case, and creates nothing

#### Scenario: Cleanup by branch name
- **WHEN** the loop of `add-export` is finished and clean and `handoff-cleanup feature/add-export --yes` runs
- **THEN** it cleans up that loop exactly as `handoff-cleanup add-export --yes` does, and `feature/add-export` still exists

#### Scenario: Finish, role, and doctor by branch name
- **WHEN** `handoff-finish feature/add-export`, `handoff-role feature/add-export review <override>`, or `handoff-doctor feature/add-export` runs
- **THEN** each acts on the change `add-export` exactly as it does when given `add-export`

#### Scenario: Other prefix with a role
- **WHEN** `handoff-start fix/typo --role reviewer --prompt "review"` runs
- **THEN** the role opens in a worktree on `fix/typo`, which is created when it does not exist, as `agent-start fix/typo --worktree` does

#### Scenario: Bare name with a role
- **WHEN** `handoff-start typo --role reviewer --prompt "review"` runs and `fix/typo` is the only local branch `agent-start` resolves `typo` to
- **THEN** the role opens in a worktree on `fix/typo`, and the same command without `--role` treats `typo` as a change id
