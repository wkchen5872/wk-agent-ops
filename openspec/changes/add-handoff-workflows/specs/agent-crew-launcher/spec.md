# Spec Delta

## MODIFIED Requirements

### Requirement: Templates define how each role is opened
Each role template a workflow stage names SHALL define the harness (`claude`, `codex`, `pi`, or `agy`), model, effort, session name pattern, and prompt; a `pi` template SHALL also define `provider` and `billing` as specified by `agent-handoff-pi`, and an `agy` template SHALL use a host allowed by `agent-handoff-antigravity`. A template MAY use any section name; the built-in workflows name `implement`, `review`, and `finish`.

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
- **WHEN** the `implement`, `review`, and `finish` templates each set `harness: agy` with `host: herdr-app`
- **THEN** `handoff-doctor` reports all three roles as `ok` and `handoff-start` opens the implementer running `agy`

#### Scenario: Stage names a custom role
- **WHEN** the workflow's implement stage sets `role: engineer` and `roles.yaml` defines `engineer`
- **THEN** `handoff-start` opens the implementer from the `engineer` template

### Requirement: Start options override templates for one loop
`handoff-start` SHALL accept per-loop overrides for the implement and review tool, model, and effort, the implementer worktree mode, the workflow, and an existing reviewer session to reuse. A Pi override SHALL take the form `pi:<provider>/<model>:<effort>:<billing>` and be verified like a Pi template. Overrides SHALL be recorded in `loop.yaml`, never in `roles.yaml` or `workflows.yaml`. With `--design`, only `--review` and `--reviewer-session` SHALL be accepted.

#### Scenario: Reuse an existing reviewer
- **WHEN** `handoff-start add-export --reviewer-session <id>` runs and the review role's host confirms the session exists
- **THEN** `loop.yaml` records that session as the reviewer and no new reviewer session is opened later

#### Scenario: Pi override without billing
- **WHEN** `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high` runs
- **THEN** it exits non-zero, shows the expected override form, and opens nothing

#### Scenario: Implementation override refused for a design loop
- **WHEN** `handoff-start add-export --design --impl claude:opus:high` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

#### Scenario: Workflow refused for a design loop
- **WHEN** `handoff-start add-export --design --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

### Requirement: Cleanup acts only on a finished, clean loop
`handoff-cleanup <change-id>` SHALL act only when the loop is finished or `--abandon` is given, and every worktree it would remove, plus the author's checkout of a design loop, is clean; otherwise it SHALL report why and change nothing. An implementation loop is finished when it is complete as `agent-handoff-workflows` defines; a design loop (`phase: design`) at a `review`/`done`/`pass` record. Without `--yes` it SHALL only list what it would remove.

#### Scenario: Plan only without --yes
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes`
- **THEN** it lists the sessions and worktrees it would remove and changes nothing

#### Scenario: Loop is not finished
- **WHEN** the newest record of a `coding-auto-flow` loop is not `finish`/`done`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: Review flow is finished at the passing review
- **WHEN** the newest record of a `coding-review-flow` loop is `review`/`done`/`pass`, no finish session was opened, and `handoff-cleanup <change-id> --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch

#### Scenario: Finish opened but not recorded
- **WHEN** `handoff-finish` cannot write the finish session to `loop.yaml`
- **THEN** it opens no session when the write fails before opening, or exits non-zero naming the opened session when it fails after, and `handoff-cleanup` without `--abandon` keeps the loop

#### Scenario: Manual finish still running
- **WHEN** the newest record of a `coding-review-flow` loop is `review`/`done`/`pass`, `loop.yaml` records a finish session, and `handoff-cleanup <change-id> --yes` runs without `--abandon`
- **THEN** cleanup refuses, says the finish session has not written a record yet and names `--abandon`, and changes nothing

#### Scenario: Design loop has not passed
- **WHEN** the newest record of a design loop is `review` with `status: blocked` and `verdict: pass`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: A worktree has uncommitted changes
- **WHEN** any worktree cleanup would remove has uncommitted non-ignored changes
- **THEN** cleanup refuses, names the worktree, and deletes no session or worktree

#### Scenario: Author checkout has uncommitted changes
- **WHEN** the author's checkout of a passed design loop has uncommitted non-ignored changes and `handoff-cleanup <change-id> --yes` runs
- **THEN** cleanup refuses, names the checkout, archives nothing, and closes no session

#### Scenario: Abandoned loop
- **WHEN** an implementation loop will not finish and `handoff-cleanup <change-id> --abandon --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch

#### Scenario: Abandoned design loop
- **WHEN** a design loop will not pass and `handoff-cleanup <change-id> --abandon --yes` runs on a clean author checkout
- **THEN** cleanup archives the records, closes only the reviewer session the loop opened, keeps the author session, a reused reviewer session, the author's checkout, and the branch

### Requirement: Finish template defines its trigger and has no delivery setting
A role template in `roles.yaml` MUST NOT set `trigger` or `worktree`, and `roles.yaml` MUST NOT set a top-level `max_rounds`; each SHALL be refused with a message naming the key and where it moved in `workflows.yaml`. The `design_review` template keeps its `worktree` rule (`agent-handoff-design-loop`). A `finish` template that sets `delivery`, or whose name or prompt contains the `{delivery}` placeholder, SHALL be refused with a message naming what to delete.

#### Scenario: Finish template still sets delivery
- **WHEN** the finish template sets `delivery: local` or `delivery: pr`
- **THEN** `handoff-start` exits non-zero, says that `finish.delivery` was removed and must be deleted, and opens nothing

#### Scenario: Finish prompt still uses the delivery placeholder
- **WHEN** the finish template's prompt contains `{delivery}`
- **THEN** `handoff-start` exits non-zero, names the placeholder to delete, and opens nothing

#### Scenario: Role replacement uses an old finish template
- **WHEN** `handoff-role` is asked to replace the finish role with a template that sets `delivery`
- **THEN** it exits non-zero with the same message and changes nothing

#### Scenario: Doctor reports the removed setting
- **WHEN** `handoff-doctor` checks a `roles.yaml` whose finish template sets `delivery`
- **THEN** it reports the finish role as failed with the same message

#### Scenario: Unknown trigger
- **WHEN** the finish template sets `trigger: later`
- **THEN** `handoff-start` exits non-zero, says `trigger` moved to the workflow, and opens nothing

#### Scenario: Roles file still sets the finish trigger
- **WHEN** the finish template sets `trigger: auto`
- **THEN** `handoff-start` exits non-zero, says `trigger` moved to the workflow and names `--workflow coding-auto-flow`, and opens nothing

#### Scenario: Roles file still sets a role worktree
- **WHEN** the review template sets `worktree: new`
- **THEN** `handoff-start` exits non-zero, says `worktree` moved to the review stage of `workflows.yaml`, and opens nothing

#### Scenario: Roles file still sets max_rounds
- **WHEN** `roles.yaml` sets a top-level `max_rounds: 10`
- **THEN** `handoff-start` exits non-zero, says it moved to `max_round` of the implement stage, and opens nothing

#### Scenario: Doctor reports a moved setting
- **WHEN** `handoff-doctor` checks a `roles.yaml` that sets `max_rounds`
- **THEN** it prints a `fail` line with the same message and exits non-zero

## REMOVED Requirements

### Requirement: Review and finish templates choose their worktree
**Reason**: The worktree of the review and finish steps is a property of the workflow stage, not of the role.
**Migration**: Delete `worktree` from the `review` and `finish` sections of `roles.yaml`. To use a separate worktree, copy `workflows.example.yaml` to `.agent-handoff/workflows.yaml` and set `worktree: new` on that stage.
