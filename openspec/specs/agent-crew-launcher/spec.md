# agent-crew-launcher Specification

## Purpose

Start an implement–review–finish crew for one OpenSpec Change from repository role templates, by preparing worktrees and opening Xirp sessions with the configured tool, model, effort, name, and prompt.

## Requirements

### Requirement: Role templates are per repository and untracked
Role templates SHALL be read from `.agent-handoff/roles.yaml` in the repository's main worktree, including when the command runs from a linked worktree. The file MUST NOT be tracked by Git. When it is missing, the command SHALL stop and explain how to create it.

#### Scenario: Command runs from a linked worktree
- **WHEN** `handoff-start` runs inside a linked worktree of the repository
- **THEN** it reads `roles.yaml` from the main worktree

#### Scenario: Templates are missing
- **WHEN** `.agent-handoff/roles.yaml` does not exist in the main worktree
- **THEN** the command exits non-zero without opening any session and names the expected path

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

### Requirement: A Codex template may name a Codex profile
A Codex template MAY set `profile` to a Codex configuration profile, which SHALL be passed to the new session; a Claude template that sets `profile` SHALL be refused before any session opens.

#### Scenario: Codex finish needs network for PR delivery
- **WHEN** the finish template sets `harness: codex` and `profile: handoff-net`
- **THEN** the finish session is opened with that Codex profile

#### Scenario: Claude template sets a profile
- **WHEN** a Claude template sets `profile`
- **THEN** the command refuses and opens no session

### Requirement: Sessions are opened with explicit model, effort, and name
Every session the core opens SHALL be created through the role's host, as specified by `agent-handoff-hosts`, with the template's harness, model, and effort set explicitly, with the template's provider set explicitly for a Pi role (through the host and through the Pi settings written into the role's worktree, as specified by `agent-handoff-pi`), and with a pinned custom name, so that provider defaults saved by `/model` or `/effort` do not apply. The default name pattern SHALL be `<tool> - <label> - <change-id>`, with labels `impl`, `review`, and `finish`.

#### Scenario: Provider default differs from the template
- **WHEN** the user's saved Claude Code default model is Fable and the implement template sets Opus
- **THEN** the implementer session runs Opus

#### Scenario: Name stays as configured
- **WHEN** the implementer session for `add-export` is opened
- **THEN** its name is `claude - impl - add-export` and is not replaced by an automatic title

#### Scenario: Pi session runs on the declared provider
- **WHEN** Pi's saved default is `openai/gpt-6.2-sol` and the implement template declares `provider: openai-codex`, `model: gpt-6.2-sol`
- **THEN** the implementer session runs `openai-codex/gpt-6.2-sol`

#### Scenario: herdr session uses the template, not the saved default
- **WHEN** the implement role uses `host: herdr`, the user's saved Claude Code default is Fable, and the template sets Opus at `high`
- **THEN** the implementer's herdr tab runs Claude Code on Opus at `high`

### Requirement: Start verifies the change and its branch
`handoff-start <change-id>` SHALL verify that the OpenSpec change exists and that `feature/<change-id>` exists before opening anything. It MUST NOT create OpenSpec artifacts or branches.

#### Scenario: Change does not exist
- **WHEN** `handoff-start add-export` runs and no active change `add-export` exists
- **THEN** it exits non-zero without creating a worktree or session

### Requirement: The implementer gets its own worktree by default
By default `handoff-start` SHALL prepare a new worktree checked out on `feature/<change-id>`; `--worktree here` SHALL use the current checkout only if it is already on that branch. If the branch is checked out in another worktree, the command SHALL stop and name that path. This applies to an implementation loop. `handoff-start <change-id> --workflow design-review-flow` SHALL use the current checkout and MUST NOT create a worktree.

#### Scenario: Default keeps the main worktree on its branch
- **WHEN** `handoff-start add-export` runs from the main worktree on `main`
- **THEN** the implementer works in a new worktree on `feature/add-export` and the main worktree stays on `main`

#### Scenario: Branch is already in use
- **WHEN** `feature/add-export` is checked out in another worktree
- **THEN** the command exits non-zero and prints that worktree's path

#### Scenario: Design start uses the current checkout
- **WHEN** `handoff-start add-export --workflow design-review-flow` runs in a checkout on `feature/add-export`
- **THEN** no worktree is created and the loop's implementer worktree is that checkout

### Requirement: Start opens only the implementer and records the loop
In an implementation loop, `handoff-start` SHALL open only the implementer session, with the implement stage's prompt followed by its role's instructions, and write `loop.yaml` with the implementer's host, session, and worktree, the round limit, the finish settings, and the review and finish templates. A design loop starts as `agent-handoff-design-loop` specifies and opens no implementer session.

#### Scenario: Loop is recorded after start
- **WHEN** `handoff-start add-export` succeeds
- **THEN** exactly one session exists for the loop and `loop.yaml` names it as the implementer

#### Scenario: herdr implementer is recorded
- **WHEN** `handoff-start add-export` succeeds with the implement role on `host: herdr`
- **THEN** `loop.yaml` records `host: herdr`, the herdr session, and the implementer's pane ID

#### Scenario: Design start opens the reviewer
- **WHEN** `handoff-start add-export --workflow design-review-flow` succeeds with no reviewer session given
- **THEN** no implementer session is opened and the design reviewer is opened for round 1

### Requirement: Start options override templates for one loop
`handoff-start` SHALL accept per-loop overrides for the implement and review tool, model, and effort, the implementer worktree mode, the workflow, and an existing reviewer session to reuse. A Pi override SHALL take the form `pi:<provider>/<model>:<effort>:<billing>` and be verified like a Pi template. Overrides SHALL be recorded in `loop.yaml`, never in `roles.yaml` or `workflows.yaml`. For a design loop, only `--review` and `--reviewer-session` SHALL be accepted.

#### Scenario: Reuse an existing reviewer
- **WHEN** `handoff-start add-export --reviewer-session <id>` runs and the review role's host confirms the session exists
- **THEN** `loop.yaml` records that session as the reviewer and no new reviewer session is opened later

#### Scenario: Pi override without billing
- **WHEN** `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high` runs
- **THEN** it exits non-zero, shows the expected override form, and opens nothing

#### Scenario: Implementation override refused for a design loop
- **WHEN** `handoff-start add-export --workflow design-review-flow --impl claude:opus:high` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

#### Scenario: Workflow refused for a design loop
- **WHEN** `handoff-start add-export --workflow design-review-flow --worktree here` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

### Requirement: Finish requires a current passing review
`handoff-finish <change-id>` SHALL open the finish session only when the newest record across the loop's worktrees is a `review`/`done`/`pass` record whose `head` equals the clean implementer worktree's `HEAD` and no `finish` record exists. Otherwise, and always for a design loop (`phase: design`), it SHALL exit non-zero, state the failed condition, and open nothing.

#### Scenario: Finish after a current passing review
- **WHEN** the newest record is a `pass` review of commit X and the clean worktree is at X
- **THEN** one finish session is opened with the finish prompt

#### Scenario: Finish without a passing review
- **WHEN** the newest review record is `changes-required` or has `status: blocked`
- **THEN** `handoff-finish` exits non-zero and opens nothing

#### Scenario: Pass is stale after a new commit
- **WHEN** X passed review and the worktree has since moved to commit Y
- **THEN** `handoff-finish` refuses and names both commits

#### Scenario: Pass is superseded by a new implement record
- **WHEN** an implement record was written after the `pass` review
- **THEN** `handoff-finish` refuses because the newest record is not the passing review

#### Scenario: Worktree has uncommitted changes
- **WHEN** the passing review's head equals `HEAD` but tracked or untracked non-ignored files are modified
- **THEN** `handoff-finish` refuses and opens nothing

#### Scenario: Loop already finished
- **WHEN** a `finish` record with `status: done` exists for the loop
- **THEN** `handoff-finish` refuses and reports the existing finish record

#### Scenario: Pass recorded in a separate review worktree
- **WHEN** the review worktree B holds the newest record, a `pass` of commit X, and the clean implementer worktree A is at X
- **THEN** `handoff-finish` run from A opens the finish session

#### Scenario: Finish on a design loop
- **WHEN** `handoff-finish add-export` runs while the loop of `add-export` is a design loop
- **THEN** it exits non-zero, says the loop is a design loop, and opens no session

### Requirement: Separate finish worktree takes over the branch
When the finish template sets `worktree: new`, the finish entry SHALL first confirm the implementer worktree is clean at the passing head, then detach that worktree at the same commit, create a new worktree on `feature/<change-id>`, record it in `loop.yaml`, and open the finish session there. It MUST NOT delete the implementer worktree or discard any change.

#### Scenario: Finish in its own worktree
- **WHEN** a passing review of X exists and the finish template sets `worktree: new`
- **THEN** the implementer worktree is detached at X, a finish worktree is created on `feature/<change-id>` at X, and the finish session opens there

#### Scenario: Implementer worktree is not clean
- **WHEN** the implementer worktree has uncommitted changes
- **THEN** nothing is detached or created and the command exits non-zero

### Requirement: Cleanup acts only on a finished, clean loop
`handoff-cleanup <change-id>` SHALL act only when the loop is finished or `--abandon` is given, and every worktree it would remove, plus the checkout of a design or task loop, is clean; otherwise it SHALL report why and change nothing. An implementation or task loop is finished when complete as `agent-handoff-workflows` defines; a design loop at a `review`/`done`/`pass` record. Without `--yes` it SHALL only list what it would do.

#### Scenario: Plan only without --yes
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes`
- **THEN** it lists the sessions and worktrees it would remove and changes nothing

#### Scenario: Loop is not finished
- **WHEN** the newest record of a `coding-auto-flow` loop is not `finish`/`done`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: Review flow is finished at the passing review
- **WHEN** the newest record of a `coding-review-flow` loop is `review`/`done`/`pass`, no finish session was opened, and `handoff-cleanup <change-id> --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch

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

#### Scenario: Task loop checkout has uncommitted changes
- **WHEN** the checkout of a passed task loop has uncommitted non-ignored changes and `handoff-cleanup <loop-name> --yes` runs
- **THEN** cleanup refuses, names the checkout, archives nothing, and closes no session

### Requirement: Cleanup archives records, then removes sessions and worktrees
For an implementation loop with `--yes`, cleanup SHALL copy each worktree's records and the reports they reference to `<main worktree>/.agent-handoff/archive/<change-id>/<worktree name>/`, delete or close the loop's sessions, remove each loop worktree except the main worktree, and remove a `.pi/settings.json` the loop wrote in a kept main worktree. It MUST NOT delete the feature branch or force-remove a worktree. Design and task loops follow their own capabilities' cleanup rules.

#### Scenario: Finished loop is cleaned up
- **WHEN** the loop is finished and clean and `handoff-cleanup <change-id> --yes` runs
- **THEN** the records and review reports are in the main worktree's archive, the sessions are deleted, the loop worktrees are removed, and `feature/<change-id>` still exists

#### Scenario: Implementer used the main worktree
- **WHEN** the loop was started with `--worktree here` in the main worktree
- **THEN** cleanup deletes the sessions and other worktrees but keeps the main worktree

#### Scenario: Pi implementer used the main worktree
- **WHEN** a Pi implementer worked in the main worktree and the loop is cleaned up
- **THEN** the main worktree no longer has the `.pi/settings.json` the loop wrote

#### Scenario: Loop used both hosts
- **WHEN** a loop whose implementer ran on Xirp and whose reviewer ran on herdr is cleaned up
- **THEN** the Xirp session is deleted and the herdr workspace or tab the loop opened is closed

#### Scenario: Design loop uses its own cleanup rules
- **WHEN** `handoff-cleanup add-export --yes` runs on a passed design loop
- **THEN** the author session and the author's checkout are kept

#### Scenario: Task loop uses its own cleanup rules
- **WHEN** `handoff-cleanup fix-readme --yes` runs on a passed task loop that worked in a worktree other than the main one
- **THEN** that worktree and its branch are kept

### Requirement: A blocked finish can be retried
When the newest record is `finish` with `status: blocked`, `handoff-finish <change-id>` SHALL retry instead of refusing, provided the Change is still unarchived, the finish worktree is clean, and its `HEAD` contains the head of the newest passing review. It SHALL message the existing finish session to run the completion workflow again and write a new finish record, or open a new finish session when that one is gone. Otherwise it SHALL refuse and change nothing.

#### Scenario: Retry with the finish session still open
- **WHEN** the newest record is a blocked finish, the Change is unarchived, and the finish session exists
- **THEN** that session is messaged to run the completion workflow again and write a new finish record, and no session is opened

#### Scenario: Retry after the finish session is gone
- **WHEN** the newest record is a blocked finish, the Change is unarchived, and the finish session no longer exists
- **THEN** a new finish session opens in the finish worktree and `loop.yaml` records it

#### Scenario: Retry is not safe
- **WHEN** the finish worktree has uncommitted changes or its `HEAD` does not contain the passing review's head
- **THEN** `handoff-finish` refuses and names the reason

#### Scenario: Change is already archived
- **WHEN** the newest record is a blocked finish and the Change's directory is no longer under `openspec/changes/` in the finish worktree
- **THEN** `handoff-finish` refuses, messages or opens no session, and says to complete the remaining steps by hand and end the loop with `handoff-cleanup <change-id> --abandon`

### Requirement: Start verifies every Pi role before opening any session
`handoff-start` SHALL verify the model, credential, and billing of every Pi role in effect for the loop, including the review and finish roles that open later, before opening the implementer session. When any Pi role fails, it SHALL exit non-zero, name the role and the failed check, and open no session and create no worktree. In a design loop (`phase: design`) the only role verified this way is the design review role, before any file is written or the reviewer is opened.

#### Scenario: Finish role fails while implement role passes
- **WHEN** the implement role passes verification and the Pi finish role declares `billing: subscription` while its provider uses an API key
- **THEN** `handoff-start` exits non-zero naming the finish role, and no session or worktree is created

#### Scenario: Every Pi role passes
- **WHEN** all Pi roles of an implementation loop pass verification
- **THEN** `handoff-start` opens only the implementer session, as before

#### Scenario: Pi design reviewer passes
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs with a Pi `design_review` template that passes verification
- **THEN** no implementer session is opened and the Pi reviewer is opened in the author's checkout for round 1

#### Scenario: Pi design reviewer fails
- **WHEN** the Pi `design_review` template names a model not listed under its provider
- **THEN** design start exits non-zero naming the review role, writes no file, and opens no session

### Requirement: Cleanup keeps the Work Items of removed worktrees
Before it removes a loop worktree other than the main worktree, cleanup with `--yes` SHALL copy every `work-items/WI-*` directory in that worktree, with all its files, to `<main worktree>/.agent-handoff/archive/<change-id>/<worktree name>/work-items/`. If a copy fails, cleanup SHALL remove nothing. Without `--yes`, cleanup SHALL list those directories. Work Items in a kept main worktree SHALL stay where they are.

#### Scenario: Work Item in a removed worktree is archived
- **WHEN** the implementer worktree holds `work-items/WI-20261119-x/agents/drill.md` and `handoff-cleanup <change-id> --yes` runs on the finished loop
- **THEN** `<main worktree>/.agent-handoff/archive/<change-id>/<implementer worktree name>/work-items/WI-20261119-x/agents/drill.md` exists and the implementer worktree is removed

#### Scenario: Preview names the Work Items
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes` and a loop worktree holds `work-items/WI-20261119-x/`
- **THEN** the output names that Work Item directory and nothing is changed

#### Scenario: Work Item in the main worktree stays
- **WHEN** the loop was started with `--worktree here` in the main worktree, which holds `work-items/WI-20261119-x/`, and cleanup runs with `--yes`
- **THEN** `work-items/WI-20261119-x/` is still in the main worktree

### Requirement: A role that has not opened can be changed during the loop
In an implementation loop, `handoff-set <change-id> <review|finish> <override>` SHALL replace that role's tool, model, effort, provider and billing in `loop.yaml` while its session has not opened, after the checks `handoff-start` applies. A failed check, or an open session without `--replace`, SHALL exit non-zero and leave `loop.yaml` unchanged; `roles.yaml` is never modified. On a design loop `handoff-set` SHALL refuse every role change.

#### Scenario: Reviewer changed before the first handoff
- **WHEN** no reviewer has opened and `handoff-set add-export review pi:openai/gpt-6.2-sol:high:api` runs with that model listed and an API-key credential ready
- **THEN** `loop.yaml` holds a Pi review template with those values, and the hook later opens the reviewer from it

#### Scenario: Reviewer already open
- **WHEN** `loop.yaml` records a reviewer session and `handoff-set add-export review codex:gpt-6.2-sol:high` runs without `--replace`
- **THEN** it exits non-zero naming that session and suggesting `--replace`, and `loop.yaml` is unchanged

#### Scenario: Pi role fails verification
- **WHEN** `handoff-set add-export review pi:openai/not-a-model:high:api` runs and the model is not listed under `openai`
- **THEN** it exits non-zero naming the check, and `loop.yaml` is unchanged

#### Scenario: Second Pi role in one worktree
- **WHEN** the implementer is a Pi role, the review role uses the implementer's worktree, and `handoff-set add-export review pi:openai/gpt-6.2-sol:high:api` runs
- **THEN** it exits non-zero explaining that a worktree holds one Pi role, and `loop.yaml` is unchanged

#### Scenario: Role change on a design loop
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high` runs while the loop of `add-export` is a design loop
- **THEN** it exits non-zero, `loop.yaml` is unchanged, and no session is opened or closed

### Requirement: A record waiting for a replaced role goes to the new role
`handoff-set` SHALL hand waiting records to the new role at once and log the hand-off. With no waiting record, the new role SHALL open when its turn comes. A passing review with a prior finish session SHALL reopen finish. If the newest record is `finish/blocked` and the Change is absent from `openspec/changes/` in the recorded finish worktree, `handoff-set` SHALL refuse any finish role change before mutation and direct manual completion with `handoff-cleanup <change-id> --abandon`.

#### Scenario: Pending review goes to the new reviewer
- **WHEN** the newest record is an `implement`/`done` record already sent to the old reviewer and the reviewer is replaced
- **THEN** the new reviewer opens, receives the review prompt for that round, and the routing log records the hand-off

#### Scenario: Blocked finish goes to the new finish role
- **WHEN** the newest record is `finish`/`blocked`, the Change is unarchived in the recorded finish worktree, and the finish role is replaced
- **THEN** a new finish session opens and receives the finish prompt

#### Scenario: Archived blocked finish refuses a role change
- **WHEN** the newest record is `finish`/`blocked`, the Change is already archived in the recorded finish worktree, and `handoff-set` is asked to change the finish role with or without `--replace`
- **THEN** it exits non-zero whether or not a finish session is recorded. Before any worktree, session, loop, or retry claim mutation, it directs the user to complete the remaining steps by hand and use `handoff-cleanup <change-id> --abandon` once the worktrees are clean. The manual guidance takes precedence over the `--replace` check

#### Scenario: Nothing is waiting
- **WHEN** the reviewer is replaced while the implementer is still working on its round
- **THEN** no session opens now, and the hook opens the new reviewer when the next `implement`/`done` record is processed

#### Scenario: Hand-off fails after replacement
- **WHEN** the replacement succeeds but the new reviewer cannot be opened
- **THEN** the record stays unprocessed, the user gets one attention notice, and `handoff-route --foreground` retries it

### Requirement: A review or finish role can move to its own worktree
`handoff-set` SHALL accept `--worktree new` to make a review or finish role that uses the implementer's worktree work in a worktree of its own, applied with the other new settings and checked by the one-Pi-role-per-worktree rule. Moving a role back to the implementer's worktree SHALL be refused. This applies to an implementation loop; `handoff-set` refuses a design loop and refuses `--worktree new` in a task loop.

#### Scenario: Pi reviewer next to a Pi finish role
- **WHEN** the finish role is a shared Pi role and `handoff-set add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new` runs
- **THEN** the check passes, `loop.yaml` sets the review worktree to `new`, and the reviewer later opens in its own worktree

#### Scenario: Moving back to the shared worktree
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high --worktree shared` runs
- **THEN** it exits non-zero saying only `--worktree new` is supported, and `loop.yaml` is unchanged

#### Scenario: Task loop reviewer
- **WHEN** `handoff-set fix-readme review --worktree new` runs on a task loop
- **THEN** it exits non-zero and `loop.yaml` is unchanged

### Requirement: Existing role templates are not overwritten
The installer SHALL keep creating `.agent-handoff/roles.yaml` from the example only when that file does not exist, and the handoff documentation SHALL tell users with an existing file how to update it: rename the role sections or point a project `workflows.yaml` at them, delete each `prompt`, and move custom prompt text to the stage's `prompt`.

#### Scenario: Existing roles.yaml is kept
- **WHEN** the project installer runs and `.agent-handoff/roles.yaml` already exists
- **THEN** the file is left unchanged
- **AND** the handoff documentation explains how to move its prompts to `instructions` and stage prompts

### Requirement: Finish template defines its trigger and has no delivery setting
A role template in `roles.yaml` MUST NOT set `trigger` or `worktree`, and `roles.yaml` MUST NOT set a top-level `max_rounds`; each SHALL be refused with a message naming the key and where it moved in `workflows.yaml`. The `design_review` template keeps its `worktree` rule (`agent-handoff-design-loop`). A `finish` template that sets `delivery`, or whose name or prompt contains the `{delivery}` placeholder, SHALL be refused with a message naming what to delete.

#### Scenario: Finish template still sets delivery
- **WHEN** the finish template sets `delivery: local` or `delivery: pr`
- **THEN** `handoff-start` exits non-zero, says that `finish.delivery` was removed and must be deleted, and opens nothing

#### Scenario: Finish prompt still uses the delivery placeholder
- **WHEN** the finish template's prompt contains `{delivery}`
- **THEN** `handoff-start` exits non-zero, names the placeholder to delete, and opens nothing

#### Scenario: Role replacement uses an old finish template
- **WHEN** `handoff-set` is asked to replace the finish role with a template that sets `delivery`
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

### Requirement: A loop that recorded the removed delivery setting cannot finish
A loop whose `loop.yaml` holds a `finish.delivery` key, or a finish template whose name or prompt contains `{delivery}`, SHALL be refused by `handoff-finish` (first finish and retry), by the hook's automatic finish, and by a finish role replacement. The refusal SHALL happen before any session is closed, opened or messaged, before `loop.yaml` is rewritten and before a worktree is moved, and SHALL name what to delete from `loop.yaml`.

#### Scenario: Old loop with only the key
- **WHEN** `handoff-finish` runs for a loop whose `loop.yaml` has `finish.delivery: local` and a finish prompt without the placeholder
- **THEN** it exits non-zero, names the key to delete, and opens or messages no session

#### Scenario: Old loop with only the placeholder
- **WHEN** `handoff-finish` runs for a loop whose saved finish prompt contains `{delivery}` and no `finish.delivery` key
- **THEN** it exits non-zero, names the placeholder to delete, and opens or messages no session

#### Scenario: Retry of an old loop
- **WHEN** the newest record is a blocked finish and `loop.yaml` has `finish.delivery`
- **THEN** `handoff-finish` exits non-zero with the same message and messages or opens no session

#### Scenario: Automatic finish of an old loop
- **WHEN** a review passes for a loop with `finish.trigger: auto` whose `loop.yaml` has `finish.delivery`
- **THEN** the hook opens no finish session, reports the refusal to the user as a stop, and exits successfully

#### Scenario: Finish role replacement in an old loop
- **WHEN** `handoff-set` is asked to replace the open finish role of a loop whose `loop.yaml` has `finish.delivery`
- **THEN** it exits non-zero, the existing finish session is not closed, and `loop.yaml` is unchanged

#### Scenario: Loop started after the upgrade
- **WHEN** `handoff-finish` runs for a loop whose `loop.yaml` has neither the key nor the placeholder
- **THEN** the finish session opens as before

#### Scenario: Valid blocked loop still retries
- **WHEN** a loop without the removed setting has a blocked finish, an unarchived Change and a clean finish worktree
- **THEN** `handoff-finish` retries as before

### Requirement: Handoff commands take a feature branch or a change id
`handoff-start` in loop mode, `handoff-cleanup`, `handoff-finish`, `handoff-set`, and `handoff-doctor` SHALL accept `feature/<change-id>` or the bare `<change-id>` and treat them identically: the change id is the argument with one leading `feature/` removed. Any other branch prefix MUST be refused before anything is created, changed, or opened, saying which forms are accepted. `handoff-start --role` SHALL resolve its optional branch as `agent-start` does instead.

#### Scenario: Full branch name starts the loop
- **WHEN** `handoff-start feature/add-export` runs and `feature/add-export` holds the active change `add-export`
- **THEN** it starts the same loop as `handoff-start add-export`: the implementer worktree is checked out on `feature/add-export` and `loop.yaml` records `change: add-export`

#### Scenario: Bare change id still works
- **WHEN** `handoff-start add-export` runs
- **THEN** it behaves as before this change

#### Scenario: Full branch name starts a design loop
- **WHEN** `handoff-start feature/add-export --workflow design-review-flow` runs from a clean checkout on `feature/add-export`
- **THEN** it starts the design loop of `add-export`, as `handoff-start add-export --workflow design-review-flow` does

#### Scenario: Other prefix is refused
- **WHEN** `handoff-start fix/add-export`, `handoff-cleanup session/add-export`, `handoff-finish fix/add-export`, `handoff-set fix/add-export review`, or `handoff-doctor fix/add-export` runs
- **THEN** it exits non-zero, says only `feature/<change-id>` or a change id is accepted, and creates no worktree, session, or loop file and removes nothing

#### Scenario: Empty or nested name after the prefix is refused
- **WHEN** `handoff-start feature/` or `handoff-start feature/a/b` runs
- **THEN** it exits non-zero as for a change id that is not kebab-case, and creates nothing

#### Scenario: Cleanup by branch name
- **WHEN** the loop of `add-export` is finished and clean and `handoff-cleanup feature/add-export --yes` runs
- **THEN** it cleans up that loop exactly as `handoff-cleanup add-export --yes` does, and `feature/add-export` still exists

#### Scenario: Finish, role, and doctor by branch name
- **WHEN** `handoff-finish feature/add-export`, `handoff-set feature/add-export review <override>`, or `handoff-doctor feature/add-export` runs
- **THEN** each acts on the change `add-export` exactly as it does when given `add-export`

#### Scenario: Other prefix with a role
- **WHEN** `handoff-start fix/typo --role reviewer --prompt "review"` runs
- **THEN** the role opens in a worktree on `fix/typo`, which is created when it does not exist, as `agent-start fix/typo --worktree` does

#### Scenario: Bare name with a role
- **WHEN** `handoff-start typo --role reviewer --prompt "review"` runs and `fix/typo` is the only local branch `agent-start` resolves `typo` to
- **THEN** the role opens in a worktree on `fix/typo`, and the same command without `--role` treats `typo` as a change id

### Requirement: A role template must not set prompt
A role template in `roles.yaml` that sets `prompt` SHALL be refused before any session opens, with a message that names the role and says to move standing duties to `instructions` and a round's task to the stage's `prompt` in `workflows.yaml`. This applies to every role, `design_review` included. The two spellings SHALL NOT both be accepted.

#### Scenario: Old roles file
- **WHEN** the `reviewer` template sets `prompt: "$change-impl-review {change}…"`
- **THEN** `handoff-start` exits non-zero naming `reviewer.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Design review template sets prompt
- **WHEN** the `design_review` template sets `prompt`
- **THEN** `handoff-start --workflow design-review-flow` exits non-zero naming `design_review.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks that roles file
- **THEN** it prints a `fail` line with the same message

### Requirement: handoff-set changes the round limit of a running loop
`handoff-set <branch> <implement|review> --max-round <n>` SHALL write `<n>` as that stage's round limit in every copy of the loop's `loop.yaml`, as a role change does, and change nothing else. `<n>` SHALL be an integer from 1 to 40, as in `workflows.yaml`; any other value SHALL be refused, leaving `loop.yaml` unchanged. It SHALL NOT be combined with an override, `--worktree`, or `--replace`, and SHALL be refused for `finish`.

#### Scenario: Limit raised while the loop runs
- **WHEN** `handoff-set add-export implement --max-round 8` runs for a loop in round 2 with limit 5
- **THEN** `loop.yaml` holds limit 8 for the implement stage, no session is opened or messaged, and the command prints the old and new limit

#### Scenario: Reviewer in its own worktree
- **WHEN** the reviewer works in a worktree of its own and `handoff-set add-export implement --max-round 8` runs from either worktree
- **THEN** the loop's `loop.yaml` in both worktrees holds limit 8

#### Scenario: Value out of range
- **WHEN** `handoff-set add-export implement --max-round 0`, `41`, or `ten` runs
- **THEN** it exits non-zero naming the allowed range and `loop.yaml` is unchanged

#### Scenario: Combined with a role change
- **WHEN** `handoff-set add-export review claude:opus:high --max-round 4` runs
- **THEN** it exits non-zero saying to run the two changes separately, and `loop.yaml` is unchanged

#### Scenario: Finish stage
- **WHEN** `handoff-set add-export finish --max-round 2` runs
- **THEN** it exits non-zero saying the finish stage has no round limit

### Requirement: Raising the limit resumes a loop stopped at it
When the routing log shows that the loop's newest record, in whichever worktree holds it, was stopped at a round limit and the limit now in `loop.yaml` allows another round, `handoff-set --max-round` SHALL route that record again from its own directory, once. When the limit still does not allow another round, it SHALL say so and route nothing. Running the same command again after a failure before routing started SHALL complete the remaining steps.

#### Scenario: Loop stopped at the implement limit
- **WHEN** round 5 of a loop with implement limit 5 ended in `changes-required`, the user was told the limit was reached, and `handoff-set add-export implement --max-round 7` runs
- **THEN** the implementer is messaged to start round 6 with that review report, and the routing log records the hand-off

#### Scenario: New limit is still reached
- **WHEN** the same loop is stopped at round 5 and `handoff-set add-export implement --max-round 5` runs
- **THEN** the command says round 5 has already reached the limit and messages no one

#### Scenario: Review record is in the reviewer's worktree
- **WHEN** the reviewer has its own worktree, its round 5 review was stopped at limit 5 there, and `handoff-set add-export implement --max-round 7` runs from the implementer's worktree
- **THEN** that review is routed from the reviewer's worktree and the implementer is messaged once for round 6

#### Scenario: Command repeated after a failure
- **WHEN** the new limit was written and the record's processed mark was already removed, but the command stopped before routing, and the same command runs again
- **THEN** the stopped record is routed once under the limit already in `loop.yaml`

#### Scenario: Sending failed during the resume
- **WHEN** the resumed routing could not send to the implementer
- **THEN** the record stays unprocessed with one attention notice, and `handoff-route --foreground` retries it; running `handoff-set --max-round` again routes nothing

#### Scenario: Loop not stopped at the limit
- **WHEN** the newest record is an implement record waiting for review
- **THEN** only `loop.yaml` changes

### Requirement: The handoff-role command no longer exists
The runtime installer SHALL install `handoff-set` and remove an installed `handoff-role`. No `handoff-role` alias SHALL be kept. Notices and error messages SHALL name `handoff-set`.

#### Scenario: Upgrade
- **WHEN** `scripts/handoff/install.sh` runs on a machine that has `handoff-role` installed
- **THEN** `handoff-set` is installed and `handoff-role` is gone from the install directories

### Requirement: An open role can be replaced
In an implementation loop, with `--replace`, `handoff-set` SHALL replace the open role of any stage: `implement`, `review`, or `finish`. It SHALL check the new settings first and change nothing when any check fails; otherwise it SHALL close the old session through its host, clear the role's session in `loop.yaml`, and write the new settings. No stage is exempt, and the state of the old session's work is not checked.

#### Scenario: Reviewer replaced
- **WHEN** a Codex reviewer is open and `handoff-set add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new --replace` passes its checks
- **THEN** the Codex session is deleted, `loop.yaml` holds the Pi review template with no reviewer session, and `roles.yaml` is unchanged

#### Scenario: Replacement fails its checks
- **WHEN** `--replace` is given and the new Pi model is not listed under its provider
- **THEN** it exits non-zero, the old reviewer session still exists, and `loop.yaml` is unchanged

#### Scenario: Implementer replaced
- **WHEN** a Claude implementer is open and `handoff-set add-export implement codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the Claude session is deleted and `loop.yaml` holds the Codex implement template

#### Scenario: Implementer without replace
- **WHEN** `handoff-set add-export implement codex:gpt-6.2-sol:high` runs while the implementer session is open
- **THEN** it exits non-zero saying the role is open and `--replace` is needed, as for an open reviewer

### Requirement: A replaced implementer's round goes to the new implementer
After the implementer is replaced, the new implementer SHALL open in the implementer's worktree as follows: when the newest record is a `changes-required` review that was not stopped at the round limit, at once with the repair task for the next round; when the loop has no record yet, at once with the implement stage's prompt for round 1; when the newest record is an `implement` record, when the review hands the work back. `--worktree new` SHALL be refused for the implement stage.

#### Scenario: Review is waiting for a repair
- **WHEN** the newest record is the round 2 review with `changes-required` and the implementer is replaced
- **THEN** the new implementer opens and is given the round 3 repair task with that review report, and the routing log records the hand-off

#### Scenario: Review was stopped at the round limit
- **WHEN** the round 3 review with `changes-required` was stopped at implement limit 3 and the implementer is replaced
- **THEN** the new settings are written, no implementer opens, and the command says to raise the limit with `handoff-set add-export implement --max-round <n>`, which then opens the new implementer for round 4

#### Scenario: First round in progress
- **WHEN** the loop has no record yet and the implementer is replaced
- **THEN** the new implementer opens with the implement prompt for round 1

#### Scenario: Reviewer is working
- **WHEN** the newest record is `implement`/`done` and the implementer is replaced
- **THEN** no implementer opens now, and the new implementer opens when a review returns `changes-required`

#### Scenario: Implement stage in its own worktree
- **WHEN** `handoff-set add-export implement codex:gpt-6.2-sol:high --worktree new --replace` runs
- **THEN** it exits non-zero saying the implement stage keeps the loop's worktree, and nothing changes

### Requirement: A herdr-app role is closed by closing its own tab
For `handoff-set --replace` on the `herdr-app` host, the old session SHALL be closed by closing the role's own tab in the Herdr app and removing its terminal from herdr-core. The command SHALL NOT close the role's space or another role's tab. When the close is refused, nothing SHALL be closed, `loop.yaml` SHALL stay unchanged, and the message SHALL say why. A tab the app no longer shows and a terminal herdr-core no longer knows SHALL count as closed.

#### Scenario: Reviewer replaced on herdr-app
- **WHEN** the loop's roles use the `herdr-app` host, the reviewer is open, and `handoff-set add-export review codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the reviewer's tab is closed, its terminal is removed from herdr-core, the implementer's tab stays open, and `loop.yaml` holds the new review template with no reviewer session

#### Scenario: Implementer replaced on herdr-app
- **WHEN** the same loop has a `changes-required` review waiting and `handoff-set add-export implement codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the implementer's tab is closed and a new implementer opens in a new tab with the repair task

#### Scenario: Both roles of one space replaced in turn
- **WHEN** the implementer and the reviewer share one space the loop opened, a `changes-required` review is waiting, the reviewer is replaced (and not reopened), and then the implementer is replaced
- **THEN** the new implementer opens in a new space with the repair task; no space is closed by the command

#### Scenario: Tab holds a terminal the loop did not open
- **WHEN** the reviewer's tab also holds a terminal the loop did not open and the reviewer is replaced
- **THEN** the command exits non-zero naming that terminal; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Terminal runs another agent tool
- **WHEN** the reviewer's terminal now runs a different agent tool than the review role's
- **THEN** the command exits non-zero saying so; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Herdr app is not open
- **WHEN** the Herdr app gives no layout and the reviewer is replaced
- **THEN** the command exits non-zero saying the Herdr app is not open; `loop.yaml` is unchanged

#### Scenario: Command repeated after the terminal was not removed
- **WHEN** the tab was closed but herdr-core did not remove the terminal, so the command stopped, and the same command runs again
- **THEN** the terminal is removed and the role is replaced

#### Scenario: Session the loop did not open
- **WHEN** the reviewer is a session reused with `--reviewer-session` and it is replaced
- **THEN** the command exits non-zero saying the loop did not open that session; nothing is closed

### Requirement: A design loop's round limit can be changed
On a design loop, `handoff-set <branch> implement --max-round <n>` SHALL behave as on an implementation loop, and `review --max-round` SHALL be refused because a design loop's review stage has no limit: it writes the implement stage's limit in `loop.yaml` and, when the loop was stopped at that limit and the new limit allows another round, routes the stopped review again so the author is asked to continue.

#### Scenario: Design loop stopped at its limit
- **WHEN** the third review of a design loop with implement limit 3 returned `changes-required`, the limit notice was sent, and `handoff-set add-export implement --max-round 5` runs
- **THEN** `loop.yaml` holds limit 5 and the author receives the repair request for that review once

### Requirement: An override that changes the tool also changes the session name
When an override from `handoff-start` or `handoff-set` sets a different tool, a session name that starts with the old tool's name SHALL start with the new tool's name. The role's prompt SHALL NOT be changed: a prompt and instructions are sent as written, so text that must work across tools names a skill in words rather than in one tool's call syntax.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}` and `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds the name `pi - review - {change}` and the same review prompt as without the override

#### Scenario: Same tool keeps its name
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged

#### Scenario: Prompt written for one tool
- **WHEN** a stage's prompt starts with `$change-impl-review {change}` and the review role is overridden with Claude Code
- **THEN** the recorded prompt still starts with `$change-impl-review {change}`

### Requirement: The example engineer role commits through git-commit-writer
The example `engineer` role's `instructions` SHALL say to commit each round through the `git-commit-writer` skill instead of running `git commit` directly, passing the round's subject as the skill's `subject` input: `feat(<change>): <summary>` for the first round and `fix(<change>): address <review-id>` for a repair round, and not to push.

#### Scenario: Claude implementer finishes a repair round
- **WHEN** an implementer opened from the example `engineer` role and the example `coding-review-flow` finishes round 2 after review `codex-add-export-r01`
- **THEN** its commit is made through `git-commit-writer` with subject `fix(add-export): address codex-add-export-r01`
- **AND** the commit has `Co-Authored-By: Claude Code <noreply@anthropic.com>` and an `AI-Assisted-By` trailer, not a model name in `Co-Authored-By`

### Requirement: A finish retry sends the finish stage's message
When `handoff-finish` retries a blocked finish ("A blocked finish can be retried"), the finish session SHALL be given the finish stage's message, as `agent-handoff-workflows` composes it, with `{record}` the absolute path of that blocked record, whether the existing session is messaged or a new one is opened. The retry SHALL add no task text of its own and name no skill. Its conditions, and sending at most once per blocked record, are unchanged.

#### Scenario: Retry with the finish session still open
- **WHEN** the finish stage's prompt is `Finish {change}, see {record}`, the `closer` role has instructions `Use my-finish.`, the newest record is the blocked `05-finish.yaml`, and its session exists
- **THEN** that session is messaged `Finish add-export, see <absolute path of 05-finish.yaml>`, then `Use my-finish.`, then the record line with `--role finish`, and the message names no `openspec-commit`

#### Scenario: Retry after the finish session is gone
- **WHEN** the same retry runs and the finish session no longer exists
- **THEN** the new finish session's first message is that same text

#### Scenario: Retry run twice
- **WHEN** `handoff-finish` runs again for the same blocked record
- **THEN** nothing is sent again
