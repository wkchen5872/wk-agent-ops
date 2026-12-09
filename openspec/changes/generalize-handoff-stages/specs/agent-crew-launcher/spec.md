## ADDED Requirements

### Requirement: Start prepares the loop's start worktree
By default `handoff-start` SHALL prepare a new worktree checked out on `feature/<change-id>` as the loop's start worktree, where the start stage and every stage without `worktree: new` work; `--worktree here` SHALL use the current checkout only if it is already on that branch. If the branch is checked out in another worktree, the command SHALL stop and name that path. A design loop SHALL use the current checkout and MUST NOT create a worktree.

#### Scenario: Default keeps the main worktree on its branch
- **WHEN** `handoff-start add-export --workflow auto-deployment` runs from the main worktree on `main`
- **THEN** the `deployment` stage works in a new worktree on `feature/add-export` and the main worktree stays on `main`

#### Scenario: Current checkout as the start worktree
- **WHEN** `handoff-start add-export --worktree here` runs in a checkout on `feature/add-export`
- **THEN** no worktree is created and `loop.yaml` records that checkout as the start worktree

#### Scenario: Branch is already in use
- **WHEN** `feature/add-export` is checked out in another worktree
- **THEN** the command exits non-zero and prints that worktree's path

#### Scenario: Design start uses the current checkout
- **WHEN** `handoff-start add-export --workflow design-review-flow` runs in a checkout on `feature/add-export`
- **THEN** no worktree is created and the loop's start worktree is that checkout

### Requirement: Start opens only the start stage and records the loop
`handoff-start` SHALL open only the session of the workflow's start stage, with that stage's prompt followed by its role's instructions, and write `loop.yaml` with the workflow, its `start`, every stage's settings and role template, the start stage's host and session, and the start worktree, in the sections `agent-handoff-records` defines. A design loop starts as `agent-handoff-design-loop` specifies and opens no session for its start stage.

#### Scenario: Loop is recorded after start
- **WHEN** `handoff-start add-export --workflow auto-deployment` succeeds
- **THEN** exactly one session exists for the loop, `loop.yaml` records it as the session of `deployment`, and `loop.yaml` holds the settings and role template of both `deployment` and `log`

#### Scenario: Later stages are not opened
- **WHEN** the same command succeeds
- **THEN** no session is opened for `log` until a record is handed to it

#### Scenario: herdr start stage is recorded
- **WHEN** `handoff-start add-export` succeeds with the start stage's role on `host: herdr`
- **THEN** `loop.yaml` records `host: herdr`, the herdr session, and the pane ID for that stage

#### Scenario: Design start opens the next stage
- **WHEN** `handoff-start add-export --workflow design-review-flow` succeeds with no session given for the review stage
- **THEN** no session is opened for the start stage and the design reviewer is opened for round 1

### Requirement: Start options override stages for one loop
`handoff-start` SHALL accept per-loop overrides: `--set <stage>=<override>` (repeatable) for a stage's tool, model, and effort, `--session <stage>=<session>` to reuse an existing session for a stage other than the start stage, the start worktree mode, and the workflow. A Pi override SHALL take the form `pi:<provider>/<model>:<effort>:<billing>` and be verified like a Pi template. Overrides SHALL be recorded in `loop.yaml`, never in `roles.yaml` or `workflows.yaml`.

#### Scenario: Two stages overridden
- **WHEN** `handoff-start add-export --workflow auto-deployment --set deployment=claude:opus:high --set log=codex:gpt-6.2-sol:medium` runs
- **THEN** `loop.yaml` holds those settings in the templates of `deployment` and `log`, and `roles.yaml` is unchanged

#### Scenario: Reuse an existing session
- **WHEN** `handoff-start add-export --workflow auto-deployment --session log=<id>` runs and the `log` role's host confirms the session exists
- **THEN** `loop.yaml` records that session for `log` and no new session is opened for `log` later

#### Scenario: Stage is not in the workflow
- **WHEN** `handoff-start add-export --workflow auto-deployment --set review=claude:opus:high` runs
- **THEN** it exits non-zero naming `review` and the workflow's stages, and opens nothing

#### Scenario: Session for the start stage
- **WHEN** `handoff-start add-export --workflow auto-deployment --session deployment=<id>` runs
- **THEN** it exits non-zero saying the start stage's session is opened by the command, and opens nothing

#### Scenario: Pi override without billing
- **WHEN** `handoff-start add-export --set review=pi:openai-codex/gpt-6.2-sol:high` runs
- **THEN** it exits non-zero, shows the expected override form, and opens nothing

#### Scenario: Starter stage override refused
- **WHEN** `handoff-start add-export --workflow design-review-flow --set implement=claude:opus:high` runs and the `implement` stage's role is `starter`
- **THEN** it exits non-zero naming the refused option and writes nothing

#### Scenario: Worktree mode refused for a design loop
- **WHEN** `handoff-start add-export --workflow design-review-flow --worktree here` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

### Requirement: Start refuses the old override options
`handoff-start` SHALL refuse `--impl`, `--review`, and `--reviewer-session` before anything is created or opened, with a message that names the replacement: `--set <stage>=<override>` for `--impl` and `--review`, and `--session <stage>=<session>` for `--reviewer-session`. No alias for the old options SHALL be kept.

#### Scenario: Old implement override
- **WHEN** `handoff-start add-export --impl claude:opus:high` runs
- **THEN** it exits non-zero naming `--set <stage>=<override>`, and creates no worktree, session, or loop file

#### Scenario: Old review override
- **WHEN** `handoff-start add-export --review codex:gpt-6.2-sol:high` runs
- **THEN** it exits non-zero naming `--set <stage>=<override>`, and creates nothing

#### Scenario: Old reviewer session option
- **WHEN** `handoff-start add-export --reviewer-session <id>` runs
- **THEN** it exits non-zero naming `--session <stage>=<session>`, and creates nothing

### Requirement: handoff-finish opens the closer role as a shortcut
`handoff-finish <change-id>` SHALL open the `closer` role in the worktree where git reports the loop's branch checked out, as `handoff-start --role closer --prompt <change-id>` run there opens a role; it creates no worktree and moves no branch, and refuses when no worktree has the branch. It SHALL NOT check the loop's records or worktrees, and the role it opens is not part of the loop. When `roles.yaml` has no `closer` section it SHALL exit non-zero saying so and open nothing.

#### Scenario: Finish after the loop completed
- **WHEN** the newest record of a `coding-review-flow` loop for `add-export` is `review`/`done` and `handoff-finish add-export` runs
- **THEN** one agent opens from the `closer` template in the loop's start worktree, which is on `feature/add-export`, its first message is the `closer` instructions followed by `add-export`, and `loop.yaml` is unchanged

#### Scenario: Branch is in the last stage's worktree
- **WHEN** the last stage of the loop set `worktree: new`, so git reports `feature/add-export` checked out in `<start worktree>-<stage>`, and `handoff-finish add-export` runs
- **THEN** the `closer` role opens in that worktree, on `feature/add-export`, and the start worktree stays detached

#### Scenario: Loop started in a checkout of the user's choice
- **WHEN** the loop was started with `--worktree here` in a checkout that is not the default worktree path of the branch, and `handoff-finish add-export` runs
- **THEN** the `closer` role opens in that checkout, and no other worktree is created

#### Scenario: Loop state is not checked
- **WHEN** the newest record of the loop is a `failure` or `blocked` record, or the start worktree has uncommitted changes, and `handoff-finish add-export` runs
- **THEN** the `closer` role opens all the same

#### Scenario: Closer stops
- **WHEN** the agent opened by `handoff-finish` ends its turn
- **THEN** no handoff record is required of it, nothing is routed, and no handoff notification is sent

#### Scenario: No worktree has the branch
- **WHEN** `feature/add-export` is checked out in no worktree and `handoff-finish add-export` runs
- **THEN** it exits non-zero saying so and naming the branch, and opens nothing

#### Scenario: No closer role
- **WHEN** `roles.yaml` defines no `closer` section and `handoff-finish add-export` runs
- **THEN** it exits non-zero saying `roles.yaml` has no `closer` role, and opens nothing

#### Scenario: No loop for the change
- **WHEN** no loop exists for `add-export` in the repository's worktrees and `handoff-finish add-export` runs
- **THEN** it exits non-zero saying there is no loop and names `handoff-start --role closer --prompt add-export`, and opens nothing

### Requirement: A blocked stage has no resend command
After a `blocked` record of any stage, no command SHALL send that stage's task again: `handoff-finish` SHALL NOT retry anything. The loop continues when the user tells that stage's session to continue and it writes a new record, which is routed like any record, or when the user replaces the stage's role with `handoff-set <change-id> <stage> <override> --replace`. A design loop, where roles cannot be replaced, is abandoned and started again instead.

#### Scenario: Session continues after the user's answer
- **WHEN** the newest record is `deployment`/`blocked`, the user tells the `deployment` session to continue, and it writes a `deployment`/`done` record
- **THEN** that record is routed to `log` as usual

#### Scenario: Session is gone
- **WHEN** the newest record is `deployment`/`blocked`, its session no longer exists, and `handoff-set add-export deployment codex:gpt-6.2-sol:high --replace` runs
- **THEN** a new `deployment` role opens and receives the stage's task, as "A record waiting for a replaced role is handed to the new role" specifies

#### Scenario: Session of a design loop is gone
- **WHEN** the newest record of a design loop is `blocked` and the session of its stage no longer exists
- **THEN** `handoff-set --replace` is refused as for any design loop, and the loop is recovered with `handoff-cleanup <change-id> --abandon --yes` followed by a new design start

#### Scenario: handoff-finish after a blocked last stage
- **WHEN** the newest record of a `coding-auto-flow` loop is `finish`/`blocked` and `handoff-finish add-export` runs
- **THEN** it opens the `closer` role as its shortcut does and sends nothing to the loop's `finish` session

### Requirement: Cleanup acts only on a complete, clean loop
`handoff-cleanup <change-id>` SHALL act only when the loop is complete or `--abandon` is given, and every worktree it would remove, plus the checkout of a design or task loop, is clean; otherwise it SHALL report why and change nothing. A loop of any kind is complete when its newest record is `done` and the `next` of that record's stage is `end`. Without `--yes` it SHALL only list what it would do.

#### Scenario: Plan only without --yes
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes`
- **THEN** it lists the sessions and worktrees it would remove and changes nothing

#### Scenario: Newest record is not from the last stage
- **WHEN** the newest record of an `auto-deployment` loop is `deployment`/`done`, whose `next` is `log`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: Last stage is done
- **WHEN** the newest record of an `auto-deployment` loop is `log`/`done`, whose `next` is `end`, and `handoff-cleanup <change-id> --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch

#### Scenario: Last stage did not record done
- **WHEN** the newest record of an `auto-deployment` loop is `log`/`failure` or `log`/`blocked`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: Review flow is complete at the review
- **WHEN** the newest record of a `coding-review-flow` loop is `review`/`done`, `handoff-finish` has opened a `closer` session, and `handoff-cleanup <change-id> --yes` runs on clean worktrees
- **THEN** cleanup proceeds without `--abandon`, and does not close the `closer` session, which the loop did not open

#### Scenario: Design loop has not passed
- **WHEN** the newest record of a design loop is `blocked` or `failure`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: A worktree has uncommitted changes
- **WHEN** any worktree cleanup would remove has uncommitted non-ignored changes
- **THEN** cleanup refuses, names the worktree, and deletes no session or worktree

#### Scenario: Author checkout has uncommitted changes
- **WHEN** the author's checkout of a complete design loop has uncommitted non-ignored changes and `handoff-cleanup <change-id> --yes` runs
- **THEN** cleanup refuses, names the checkout, archives nothing, and closes no session

#### Scenario: Abandoned loop
- **WHEN** a loop will not complete and `handoff-cleanup <change-id> --abandon --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch

#### Scenario: Abandoned design loop
- **WHEN** a design loop will not pass and `handoff-cleanup <change-id> --abandon --yes` runs on a clean author checkout
- **THEN** cleanup archives the records, closes only the sessions the loop opened, keeps the author session, a reused session, the author's checkout, and the branch

#### Scenario: Task loop checkout has uncommitted changes
- **WHEN** the checkout of a complete task loop has uncommitted non-ignored changes and `handoff-cleanup <loop-name> --yes` runs
- **THEN** cleanup refuses, names the checkout, archives nothing, and closes no session

### Requirement: handoff-set changes the role of any stage
`handoff-set <change-id> <stage> <override>` SHALL accept any stage of the loop's workflow and replace that stage's tool, model, effort, provider and billing in `loop.yaml`, after the checks `handoff-start` applies. When the stage's session is open it SHALL require `--replace`, then close the old session through its host and clear the stage's session. A failed check SHALL change and close nothing; `roles.yaml` is never modified. On a design loop every role change SHALL be refused.

#### Scenario: Stage changed before it opens
- **WHEN** no `log` session has opened and `handoff-set add-export log pi:openai/gpt-6.2-sol:high:api` runs with that model listed and an API-key credential ready
- **THEN** `loop.yaml` holds a Pi template for `log` with those values, and the hand-over later opens `log` from it

#### Scenario: Stage is not in the loop's workflow
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high` runs on an `auto-deployment` loop
- **THEN** it exits non-zero naming `review` and the loop's stages, and `loop.yaml` is unchanged

#### Scenario: Session already open
- **WHEN** `loop.yaml` records a session for `log` and `handoff-set add-export log codex:gpt-6.2-sol:high` runs without `--replace`
- **THEN** it exits non-zero naming that session and suggesting `--replace`, and `loop.yaml` is unchanged

#### Scenario: Open role replaced
- **WHEN** a Codex `log` session is open and `handoff-set add-export log pi:openai/gpt-6.2-sol:medium:api --replace` passes its checks
- **THEN** the Codex session is deleted, `loop.yaml` holds the Pi template for `log` with no session, and `roles.yaml` is unchanged

#### Scenario: Start stage replaced
- **WHEN** a Claude `deployment` session is open and `handoff-set add-export deployment codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the Claude session is deleted and `loop.yaml` holds the Codex template for `deployment`; the state of the old session's work is not checked

#### Scenario: Pi role fails verification
- **WHEN** `handoff-set add-export log pi:openai/not-a-model:high:api --replace` runs and the model is not listed under `openai`
- **THEN** it exits non-zero naming the check, the old `log` session still exists, and `loop.yaml` is unchanged

#### Scenario: Second Pi role in one worktree
- **WHEN** the `deployment` role is a Pi role, `log` uses the start worktree, and `handoff-set add-export log pi:openai/gpt-6.2-sol:high:api` runs
- **THEN** it exits non-zero explaining that a worktree holds one Pi role, and `loop.yaml` is unchanged

#### Scenario: Role change on a design loop
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high` runs while the loop of `add-export` is a design loop
- **THEN** it exits non-zero, `loop.yaml` is unchanged, and no session is opened or closed

### Requirement: A record waiting for a replaced role is handed to the new role
After `handoff-set --replace`, the loop's newest record SHALL be handed to the stage's new role at once, through the single hand-over `agent-handoff-routing` defines, when it had been handed to the old role or is that stage's own `blocked` record; with no record yet, a new start-stage role SHALL open for round 1. A record stopped at a round limit SHALL NOT be handed over. Otherwise the new role opens when its turn comes. The command SHALL NOT read stage names out of `routing.log`.

#### Scenario: Pending work goes to the new role
- **WHEN** the newest record is a `deployment`/`done` record already sent to the old `log` session and the `log` role is replaced
- **THEN** the new `log` role opens, receives the `log` stage's message for that record, and the routing log records `log:opened`

#### Scenario: Returned work goes to the new role
- **WHEN** the newest record is the second `log`/`failure` record, already sent to the old `deployment` session, and the `deployment` role is replaced
- **THEN** the new `deployment` role opens in the start worktree and receives the `deployment` stage's message for round 3 with that record's report

#### Scenario: Blocked record goes to the new role
- **WHEN** the newest record is `log`/`blocked` and the `log` role is replaced
- **THEN** the new `log` role opens and receives the `log` stage's message, with `{record}` the absolute path of that blocked record

#### Scenario: First round in progress
- **WHEN** the loop has no record yet and the `deployment` role is replaced
- **THEN** the new `deployment` role opens with the `deployment` stage's message for round 1

#### Scenario: Nothing is waiting
- **WHEN** the `log` role is replaced while `deployment` is still working on its round
- **THEN** no session opens now, and the new `log` role opens when the next `deployment`/`done` record is handed over

#### Scenario: Record was stopped at the round limit
- **WHEN** the third `log`/`failure` record was stopped at `deployment` limit 3 and the `deployment` role is replaced
- **THEN** the new settings are written, no session opens, and the command says to raise the limit with `handoff-set add-export deployment --max-round <n>`, which then opens the new role for round 4

#### Scenario: Hand-over fails after replacement
- **WHEN** the replacement succeeds but the new role cannot be opened
- **THEN** the record stays unprocessed, the user gets one attention notice, and `handoff-route --foreground` retries it

### Requirement: Any stage after the start stage can move to its own worktree
`handoff-set` SHALL accept `--worktree new` for any stage other than the start stage, to make a stage that uses the start worktree work in `<start worktree>-<stage>`, applied with the other new settings and checked by the one-Pi-role-per-worktree rule. It SHALL be refused for the start stage, and moving a stage back to the start worktree SHALL be refused. `handoff-set` SHALL refuse `--worktree new` in a design loop and in a task loop.

#### Scenario: Pi stage next to another Pi stage
- **WHEN** the `deployment` role is a Pi role and `handoff-set add-export log pi:openai/gpt-6.2-sol:medium:api --worktree new` runs
- **THEN** the check passes, `loop.yaml` sets the worktree of `log` to `new`, and `log` later opens in `<start worktree>-log`

#### Scenario: Start stage
- **WHEN** `handoff-set add-export deployment codex:gpt-6.2-sol:high --worktree new --replace` runs
- **THEN** it exits non-zero saying the start stage keeps the loop's start worktree, and nothing changes

#### Scenario: Moving back to the shared worktree
- **WHEN** `handoff-set add-export log codex:gpt-6.2-sol:high --worktree shared` runs
- **THEN** it exits non-zero saying only `--worktree new` is supported, and `loop.yaml` is unchanged

#### Scenario: Task loop stage
- **WHEN** `handoff-set fix-readme review --worktree new` runs on a task loop
- **THEN** it exits non-zero and `loop.yaml` is unchanged

### Requirement: handoff-set changes a stage's round limit
`handoff-set <branch> <stage> --max-round <n>` SHALL write `<n>` as the round limit of any stage of the loop's workflow, including one that had no limit, in every copy of the loop's `loop.yaml`, and change nothing else. `<n>` SHALL be an integer from 1 to 40, as in `workflows.yaml`; any other value SHALL be refused, leaving `loop.yaml` unchanged. It SHALL NOT be combined with an override, `--worktree`, or `--replace`.

#### Scenario: Limit raised while the loop runs
- **WHEN** `handoff-set add-export deployment --max-round 8` runs for a loop whose `deployment` stage has written 2 records under limit 5
- **THEN** `loop.yaml` holds limit 8 for `deployment`, no session is opened or messaged, and the command prints the old and new limit

#### Scenario: Stage without a limit
- **WHEN** `log` sets no `max_round` and `handoff-set add-export log --max-round 4` runs
- **THEN** `loop.yaml` holds limit 4 for `log` and the command prints that it had none

#### Scenario: Stage in its own worktree
- **WHEN** `log` works in a worktree of its own and `handoff-set add-export deployment --max-round 8` runs from either worktree
- **THEN** the loop's `loop.yaml` in both worktrees holds limit 8

#### Scenario: Value out of range
- **WHEN** `handoff-set add-export deployment --max-round 0`, `41`, or `ten` runs
- **THEN** it exits non-zero naming the allowed range and `loop.yaml` is unchanged

#### Scenario: Combined with a role change
- **WHEN** `handoff-set add-export log claude:opus:high --max-round 4` runs
- **THEN** it exits non-zero saying to run the two changes separately, and `loop.yaml` is unchanged

#### Scenario: Stage is not in the loop's workflow
- **WHEN** `handoff-set add-export review --max-round 4` runs on an `auto-deployment` loop
- **THEN** it exits non-zero naming `review` and the loop's stages, and `loop.yaml` is unchanged

### Requirement: A role template must not set workflow settings
A role template in `roles.yaml` MUST NOT set `trigger` or `worktree`, and `roles.yaml` MUST NOT set a top-level `max_rounds`; each SHALL be refused before any session opens, by `handoff-start`, `handoff-set`, and `handoff-doctor` alike, with a message naming the key and saying it belongs to the stages of `workflows.yaml`. A rule `agent-handoff-design-loop` gives for a role template's `worktree` is not changed by this requirement.

#### Scenario: Role sets a trigger
- **WHEN** the `closer` template sets `trigger: auto`
- **THEN** `handoff-start` exits non-zero, says `trigger` moved to the workflow, and opens nothing

#### Scenario: Role sets a worktree
- **WHEN** the `reviewer` template sets `worktree: new`
- **THEN** `handoff-start` exits non-zero, says `worktree` is set on a stage of `workflows.yaml`, and opens nothing

#### Scenario: Roles file still sets max_rounds
- **WHEN** `roles.yaml` sets a top-level `max_rounds: 10`
- **THEN** `handoff-start` exits non-zero, says it moved to `max_round` of a stage of `workflows.yaml`, and opens nothing

#### Scenario: Doctor reports a moved setting
- **WHEN** `handoff-doctor` checks a `roles.yaml` that sets `max_rounds`
- **THEN** it prints a `fail` line with the same message and exits non-zero

#### Scenario: Delivery setting is no longer checked
- **WHEN** the `closer` template sets `delivery: local`
- **THEN** no check names `delivery`; the key is handled like any other key a role template does not define

### Requirement: The example closer role handles an archived change itself
The example `closer` role's `instructions` SHALL say to finish through the `openspec-commit` skill and, when the Change is no longer under `openspec/changes/` because it is already archived, not to archive it again but to report the steps that remain. The runtime SHALL make no archive check of its own for any stage or for `handoff-finish`.

#### Scenario: Closer opened for an archived change
- **WHEN** `handoff-finish add-export` runs after `add-export` was archived in the start worktree
- **THEN** the command opens the `closer` role without checking the archive, and the role, following its instructions, does not archive again and reports what remains

#### Scenario: Example workflows keep a closer
- **WHEN** the project installer creates `roles.yaml` and `workflows.yaml` from the examples
- **THEN** `roles.yaml` defines `closer`, the example `coding-review-flow` has only the `implement` and `review` stages, and the `finish` stage of `coding-auto-flow` names `closer` like any other stage names its role

## MODIFIED Requirements

### Requirement: Templates define how each role is opened
Each role template a workflow stage names SHALL define the harness (`claude`, `codex`, `pi`, or `agy`), model, effort, and session name pattern, and MAY define `instructions`; a `pi` template SHALL also define `provider` and `billing` as specified by `agent-handoff-pi`, and an `agy` template SHALL use a host allowed by `agent-handoff-antigravity`. A template MAY use any section name; the example workflows name `engineer`, `reviewer`, and `closer`.

#### Scenario: Template omits model or effort
- **WHEN** a template does not set both model and effort
- **THEN** the command refuses to open that role and names the missing field

#### Scenario: Unknown worktree mode
- **WHEN** a workflow stage sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

#### Scenario: Unknown harness
- **WHEN** a template sets `harness: gemini`
- **THEN** `handoff-start` exits non-zero, names the allowed values `claude`, `codex`, `pi`, and `agy`, and opens nothing

#### Scenario: Antigravity in every role
- **WHEN** the `engineer`, `reviewer`, and `closer` templates each set `harness: agy` with `host: herdr-app`
- **THEN** `handoff-doctor` reports all three roles as `ok` and `handoff-start` opens the start stage's role running `agy`

#### Scenario: Stage names a custom role
- **WHEN** the `deployment` stage sets `role: deployer` and `roles.yaml` defines `deployer`
- **THEN** `handoff-start` opens the `deployment` stage from the `deployer` template

#### Scenario: Template without instructions
- **WHEN** the `deployer` template sets no `instructions`
- **THEN** `handoff-start` opens the `deployment` stage with that stage's prompt alone

### Requirement: A Codex template may name a Codex profile
A Codex template MAY set `profile` to a Codex configuration profile, which SHALL be passed to the new session; a Claude template that sets `profile` SHALL be refused before any session opens.

#### Scenario: Codex finish needs network for PR delivery
- **WHEN** the `closer` template sets `harness: codex` and `profile: handoff-net`
- **THEN** a session opened from the `closer` template, by a stage or by `handoff-finish`, is opened with that Codex profile

#### Scenario: Claude template sets a profile
- **WHEN** a Claude template sets `profile`
- **THEN** the command refuses and opens no session

### Requirement: Sessions are opened with explicit model, effort, and name
Every session the core opens SHALL be created through the role's host, as specified by `agent-handoff-hosts`, with the template's harness, model, and effort set explicitly, the provider too for a Pi role (as `agent-handoff-pi` specifies), and a pinned custom name from the configured name pattern, so that provider defaults saved by `/model` or `/effort` do not apply. The example roles use the pattern `<tool> - <label> - {change}`.

#### Scenario: Provider default differs from the template
- **WHEN** the user's saved Claude Code default model is Fable and the start stage's role template sets Opus
- **THEN** the start stage's session runs Opus

#### Scenario: Name stays as configured
- **WHEN** the example `engineer` role's session for `add-export` is opened
- **THEN** its name is `claude - impl - add-export` and is not replaced by an automatic title

#### Scenario: Pi session runs on the declared provider
- **WHEN** Pi's saved default is `openai/gpt-6.2-sol` and the start stage's role template declares `provider: openai-codex`, `model: gpt-6.2-sol`
- **THEN** the start stage's session runs `openai-codex/gpt-6.2-sol`

#### Scenario: herdr session uses the template, not the saved default
- **WHEN** the start stage's role uses `host: herdr`, the user's saved Claude Code default is Fable, and the template sets Opus at `high`
- **THEN** the start stage's herdr tab runs Claude Code on Opus at `high`

### Requirement: Cleanup archives records, then removes sessions and worktrees
For an implementation loop with `--yes`, cleanup SHALL copy each worktree's records and the reports they reference to `<main worktree>/.agent-handoff/archive/<change-id>/<worktree name>/`, delete or close the loop's sessions, remove each loop worktree except the main worktree, and remove a `.pi/settings.json` the loop wrote in a kept main worktree. It MUST NOT delete the feature branch or force-remove a worktree. Design and task loops follow their own capabilities' cleanup rules.

#### Scenario: Finished loop is cleaned up
- **WHEN** the loop is complete and clean and `handoff-cleanup <change-id> --yes` runs
- **THEN** the records and the reports they reference are in the main worktree's archive, the sessions are deleted, the start worktree and every `<start worktree>-<stage>` worktree are removed, and `feature/<change-id>` still exists

#### Scenario: Implementer used the main worktree
- **WHEN** the loop was started with `--worktree here` in the main worktree
- **THEN** cleanup deletes the sessions and other worktrees but keeps the main worktree

#### Scenario: Pi implementer used the main worktree
- **WHEN** a Pi role worked in the main worktree and the loop is cleaned up
- **THEN** the main worktree no longer has the `.pi/settings.json` the loop wrote

#### Scenario: Loop used both hosts
- **WHEN** a loop with one stage's session on Xirp and another stage's session on herdr is cleaned up
- **THEN** the Xirp session is deleted and the herdr workspace or tab the loop opened is closed

#### Scenario: Design loop uses its own cleanup rules
- **WHEN** `handoff-cleanup add-export --yes` runs on a complete design loop
- **THEN** the author session and the author's checkout are kept

#### Scenario: Task loop uses its own cleanup rules
- **WHEN** `handoff-cleanup fix-readme --yes` runs on a complete task loop that worked in a worktree other than the main one
- **THEN** that worktree and its branch are kept

### Requirement: Start verifies every Pi role before opening any session
`handoff-start` SHALL verify the model, credential, and billing of every Pi role in effect for the loop, including the roles of stages that open later, before opening any session. When any Pi role fails, it SHALL exit non-zero, name the stage's role and the failed check, and open no session and create no worktree. In a design loop the start stage has no template; the Pi roles of its other stages are verified this way before any file is written or a session is opened.

#### Scenario: Finish role fails while implement role passes
- **WHEN** the start stage's role passes verification and the Pi role of a later stage declares `billing: subscription` while its provider uses an API key
- **THEN** `handoff-start` exits non-zero naming that later stage's role, and no session or worktree is created

#### Scenario: Every Pi role passes
- **WHEN** all Pi roles of the loop pass verification
- **THEN** `handoff-start` opens only the start stage's session, as before

#### Scenario: Pi design reviewer passes
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs with a Pi `design_review` template that passes verification
- **THEN** no session is opened for the start stage and the Pi reviewer is opened in the author's checkout for round 1

#### Scenario: Pi design reviewer fails
- **WHEN** the Pi `design_review` template names a model not listed under its provider
- **THEN** design start exits non-zero naming the review role, writes no file, and opens no session

### Requirement: Cleanup keeps the Work Items of removed worktrees
Before it removes a loop worktree other than the main worktree, cleanup with `--yes` SHALL copy every `work-items/WI-*` directory in that worktree, with all its files, to `<main worktree>/.agent-handoff/archive/<change-id>/<worktree name>/work-items/`. If a copy fails, cleanup SHALL remove nothing. Without `--yes`, cleanup SHALL list those directories. Work Items in a kept main worktree SHALL stay where they are.

#### Scenario: Work Item in a removed worktree is archived
- **WHEN** the start worktree holds `work-items/WI-20261119-x/agents/drill.md` and `handoff-cleanup <change-id> --yes` runs on the complete loop
- **THEN** `<main worktree>/.agent-handoff/archive/<change-id>/<start worktree name>/work-items/WI-20261119-x/agents/drill.md` exists and the start worktree is removed

#### Scenario: Preview names the Work Items
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes` and a loop worktree holds `work-items/WI-20261119-x/`
- **THEN** the output names that Work Item directory and nothing is changed

#### Scenario: Work Item in the main worktree stays
- **WHEN** the loop was started with `--worktree here` in the main worktree, which holds `work-items/WI-20261119-x/`, and cleanup runs with `--yes`
- **THEN** `work-items/WI-20261119-x/` is still in the main worktree

### Requirement: Handoff commands take a feature branch or a change id
`handoff-start` in loop mode, `handoff-cleanup`, `handoff-finish`, `handoff-set`, and `handoff-doctor` SHALL accept `feature/<change-id>` or the bare `<change-id>` and treat them identically: the change id is the argument with one leading `feature/` removed. Any other branch prefix MUST be refused before anything is created, changed, or opened, saying which forms are accepted. `handoff-start --role` SHALL resolve its optional branch as `agent-start` does instead.

#### Scenario: Full branch name starts the loop
- **WHEN** `handoff-start feature/add-export` runs and `feature/add-export` holds the active change `add-export`
- **THEN** it starts the same loop as `handoff-start add-export`: the start worktree is checked out on `feature/add-export` and `loop.yaml` records `change: add-export`

#### Scenario: Bare change id still works
- **WHEN** `handoff-start add-export` runs
- **THEN** it behaves as before this change

#### Scenario: Full branch name starts a design loop
- **WHEN** `handoff-start feature/add-export --workflow design-review-flow` runs from a clean checkout on `feature/add-export`
- **THEN** it starts the design loop of `add-export`, as `handoff-start add-export --workflow design-review-flow` does

#### Scenario: Other prefix is refused
- **WHEN** `handoff-start fix/add-export`, `handoff-cleanup session/add-export`, `handoff-finish fix/add-export`, `handoff-set fix/add-export log`, or `handoff-doctor fix/add-export` runs
- **THEN** it exits non-zero, says only `feature/<change-id>` or a change id is accepted, and creates no worktree, session, or loop file and removes nothing

#### Scenario: Empty or nested name after the prefix is refused
- **WHEN** `handoff-start feature/` or `handoff-start feature/a/b` runs
- **THEN** it exits non-zero as for a change id that is not kebab-case, and creates nothing

#### Scenario: Cleanup by branch name
- **WHEN** the loop of `add-export` is complete and clean and `handoff-cleanup feature/add-export --yes` runs
- **THEN** it cleans up that loop exactly as `handoff-cleanup add-export --yes` does, and `feature/add-export` still exists

#### Scenario: Finish, role, and doctor by branch name
- **WHEN** `handoff-finish feature/add-export`, `handoff-set feature/add-export log <override>`, or `handoff-doctor feature/add-export` runs
- **THEN** each acts on the change `add-export` exactly as it does when given `add-export`

#### Scenario: Other prefix with a role
- **WHEN** `handoff-start fix/typo --role reviewer --prompt "review"` runs
- **THEN** the role opens in a worktree on `fix/typo`, which is created when it does not exist, as `agent-start fix/typo --worktree` does

#### Scenario: Bare name with a role
- **WHEN** `handoff-start typo --role reviewer --prompt "review"` runs and `fix/typo` is the only local branch `agent-start` resolves `typo` to
- **THEN** the role opens in a worktree on `fix/typo`, and the same command without `--role` treats `typo` as a change id

### Requirement: Raising the limit resumes a loop stopped at it
When the routing log shows that the loop's newest record, in whichever worktree holds it, was stopped at a round limit and the limit now in `loop.yaml` allows another round, `handoff-set --max-round` SHALL route that record again from its own directory, once. When the limit still does not allow another round, it SHALL say so and route nothing. Running the same command again after a failure before routing started SHALL complete the remaining steps.

#### Scenario: Loop stopped at the implement limit
- **WHEN** the fifth `log`/`failure` record of a loop with `deployment` limit 5 was stopped at that limit, the user was told the limit was reached, and `handoff-set add-export deployment --max-round 7` runs
- **THEN** the `deployment` session is messaged to start round 6 with that record's report, and the routing log records the hand-over

#### Scenario: New limit is still reached
- **WHEN** the same loop is stopped with 5 `deployment` records and `handoff-set add-export deployment --max-round 5` runs
- **THEN** the command says the `deployment` stage has already reached the limit and messages no one

#### Scenario: Review record is in the reviewer's worktree
- **WHEN** `log` has its own worktree, its fifth `failure` record was stopped at `deployment` limit 5 there, and `handoff-set add-export deployment --max-round 7` runs from the start worktree
- **THEN** that record is routed from the worktree of `log` and the `deployment` session is messaged once for round 6

#### Scenario: Command repeated after a failure
- **WHEN** the new limit was written and the record's processed mark was already removed, but the command stopped before routing, and the same command runs again
- **THEN** the stopped record is routed once under the limit already in `loop.yaml`

#### Scenario: Sending failed during the resume
- **WHEN** the resumed routing could not send to the `deployment` session
- **THEN** the record stays unprocessed with one attention notice, and `handoff-route --foreground` retries it; running `handoff-set --max-round` again routes nothing

#### Scenario: Loop not stopped at the limit
- **WHEN** the newest record is a `deployment`/`done` record waiting for `log`
- **THEN** only `loop.yaml` changes

### Requirement: A herdr-app role is closed by closing its own tab
For `handoff-set --replace` on the `herdr-app` host, the old session SHALL be closed by closing the role's own tab in the Herdr app and removing its terminal from herdr-core. The command SHALL NOT close the role's space or another role's tab. When the close is refused, nothing SHALL be closed, `loop.yaml` SHALL stay unchanged, and the message SHALL say why. A tab the app no longer shows and a terminal herdr-core no longer knows SHALL count as closed.

#### Scenario: Reviewer replaced on herdr-app
- **WHEN** the loop's roles use the `herdr-app` host, the `log` session is open, and `handoff-set add-export log codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the tab of `log` is closed, its terminal is removed from herdr-core, the tab of `deployment` stays open, and `loop.yaml` holds the new template for `log` with no session

#### Scenario: Implementer replaced on herdr-app
- **WHEN** the same loop has a `log`/`failure` record waiting for `deployment` and `handoff-set add-export deployment codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the tab of `deployment` is closed and a new `deployment` role opens in a new tab with that record's task

#### Scenario: Both roles of one space replaced in turn
- **WHEN** `deployment` and `log` share one space the loop opened, a `log`/`failure` record is waiting, the `log` role is replaced (and not reopened), and then the `deployment` role is replaced
- **THEN** the new `deployment` role opens in a new space with that record's task; no space is closed by the command

#### Scenario: Tab holds a terminal the loop did not open
- **WHEN** the tab of `log` also holds a terminal the loop did not open and the `log` role is replaced
- **THEN** the command exits non-zero naming that terminal; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Terminal runs another agent tool
- **WHEN** the terminal of `log` now runs a different agent tool than the role's
- **THEN** the command exits non-zero saying so; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Herdr app is not open
- **WHEN** the Herdr app gives no layout and the `log` role is replaced
- **THEN** the command exits non-zero saying the Herdr app is not open; `loop.yaml` is unchanged

#### Scenario: Command repeated after the terminal was not removed
- **WHEN** the tab was closed but herdr-core did not remove the terminal, so the command stopped, and the same command runs again
- **THEN** the terminal is removed and the role is replaced

#### Scenario: Session the loop did not open
- **WHEN** the session of `log` was reused with `--session log=<id>` and it is replaced
- **THEN** the command exits non-zero saying the loop did not open that session; nothing is closed

### Requirement: A design loop's round limit can be changed
On a design loop, `handoff-set <branch> <stage> --max-round <n>` SHALL behave as on any other loop, although every role change is refused there: it writes the stage's limit in `loop.yaml` and, when the loop was stopped at that limit and the new limit allows another round, routes the stopped record again, once, to the stage that was waiting to receive it.

#### Scenario: Design loop stopped at its limit
- **WHEN** the third review of an example `design-review-flow` loop with `implement` limit 3 recorded `failure`, the limit notice was sent, and `handoff-set add-export implement --max-round 5` runs
- **THEN** `loop.yaml` holds limit 5 and the author receives the repair request for that review once

#### Scenario: Reviewing stage of a design loop stopped at its limit
- **WHEN** the `review` stage has limit 1, the author's second `done` record stopped at that limit, and `handoff-set add-export review --max-round 2` runs
- **THEN** `loop.yaml` holds limit 2 for `review`, that record is handed to `review` once, and the author receives nothing

### Requirement: An override that changes the tool also changes the session name
When an override from `handoff-start` or `handoff-set` sets a different tool, a session name that starts with the old tool's name SHALL start with the new tool's name. The role's prompt SHALL NOT be changed: a prompt and instructions are sent as written, so text that must work across tools names a skill in words rather than in one tool's call syntax.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}` and `handoff-start add-export --set review=pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds the name `pi - review - {change}` and the same review prompt as without the override

#### Scenario: Same tool keeps its name
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged

#### Scenario: Prompt written for one tool
- **WHEN** a stage's prompt starts with `$change-impl-review {change}` and that stage's role is overridden with Claude Code
- **THEN** the recorded prompt still starts with `$change-impl-review {change}`

## REMOVED Requirements

### Requirement: The implementer gets its own worktree by default
**Reason**: The rule is bound to the `implementer` role and to the name `design-review-flow`; the worktree `handoff-start` prepares now belongs to the workflow's start stage, whatever its name.
**Migration**: See "Start prepares the loop's start worktree". The `--worktree` option and its behavior are unchanged.

### Requirement: Start opens only the implementer and records the loop
**Reason**: Bound to the `implementer` role and to the `implementer`, review and finish sections of `loop.yaml`, which are replaced by per-stage sections.
**Migration**: See "Start opens only the start stage and records the loop". A loop started before this change cannot continue; clean it up with `handoff-cleanup <change-id> --abandon` and start it again.

### Requirement: Start options override templates for one loop
**Reason**: `--impl`, `--review`, and `--reviewer-session` name fixed stages.
**Migration**: Use `--set <stage>=<override>` in place of `--impl` and `--review`, and `--session <stage>=<session>` in place of `--reviewer-session`; see "Start options override stages for one loop" and "Start refuses the old override options".

### Requirement: Finish requires a current passing review
**Reason**: `handoff-finish` is now only a shortcut that opens the `closer` role; it no longer checks the loop, and the role it opens is not part of the loop.
**Migration**: See "handoff-finish opens the closer role as a shortcut". For a finish that is checked and routed by the loop, use a workflow with a last stage, such as the example `coding-auto-flow`.

### Requirement: Separate finish worktree takes over the branch
**Reason**: The finish-only branch takeover is replaced by the general rule that the branch follows the work to any stage with `worktree: new`.
**Migration**: Set `worktree: new` on the stage in `workflows.yaml`; the move is specified by `agent-handoff-routing`. `handoff-finish` opens the `closer` role in the worktree that has the branch checked out, which is that stage's own worktree when it was the last to work.

### Requirement: Cleanup acts only on a finished, clean loop
**Reason**: "Finished" was defined per loop kind with fixed stage names and verdicts, and one scenario depended on a finish session recorded in `loop.yaml`, which no longer exists.
**Migration**: See "Cleanup acts only on a complete, clean loop": a loop is complete when its newest record is `done` and that stage's `next` is `end`.

### Requirement: A blocked finish can be retried
**Reason**: Retry by `handoff-finish` was a finish-only mechanism; a blocked stage of any name is now continued the same way.
**Migration**: Tell the blocked stage's session to continue and write a new record, or replace its role with `handoff-set <change-id> <stage> <override> --replace`; see "A blocked stage has no resend command".

### Requirement: A role that has not opened can be changed during the loop
**Reason**: Limited to the `review` and `finish` roles.
**Migration**: See "handoff-set changes the role of any stage".

### Requirement: A record waiting for a replaced role goes to the new role
**Reason**: Written per role (pending review, blocked finish, archived check) and decided by reading `reviewer:` actions from `routing.log`; the hand-over is now the single one for every stage, and the archive check is removed.
**Migration**: See "A record waiting for a replaced role is handed to the new role". The archive judgment is in the example `closer` role's `instructions`.

### Requirement: A review or finish role can move to its own worktree
**Reason**: Limited to the `review` and `finish` roles.
**Migration**: See "Any stage after the start stage can move to its own worktree".

### Requirement: Finish template defines its trigger and has no delivery setting
**Reason**: The checks for the removed `delivery` setting are dropped, and the remaining checks are not specific to a finish template.
**Migration**: See "A role template must not set workflow settings". Delete any `delivery` key and `{delivery}` placeholder from `roles.yaml`; they are no longer reported.

### Requirement: A loop that recorded the removed delivery setting cannot finish
**Reason**: The check guarded the finish-only path, which is removed; loops started before this change cannot continue at all.
**Migration**: Clean up such a loop with `handoff-cleanup <change-id> --abandon` and start it again.

### Requirement: handoff-set changes the round limit of a running loop
**Reason**: Limited to `implement` and `review` and refused for `finish`.
**Migration**: See "handoff-set changes a stage's round limit": `--max-round` applies to any stage of the loop's workflow.

### Requirement: An open role can be replaced
**Reason**: Lists the three fixed stages; merged into the generic role-change requirement.
**Migration**: See "handoff-set changes the role of any stage".

### Requirement: A replaced implementer's round goes to the new implementer
**Reason**: Written for the `implementer` role only; every stage now gets its waiting record through the same hand-over.
**Migration**: See "A record waiting for a replaced role is handed to the new role" and "Any stage after the start stage can move to its own worktree".

### Requirement: A finish retry sends the finish stage's message
**Reason**: The finish retry is removed.
**Migration**: See "A blocked stage has no resend command"; a replaced role receives the stage's message with `{record}` naming the blocked record.
