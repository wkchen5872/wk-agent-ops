## ADDED Requirements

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

### Requirement: A host that cannot close a session cannot replace a role
When the role's host cannot close a session (the `herdr-app` host, for now), `handoff-set --replace` SHALL be refused for every stage after the checks and before anything changes, with a message saying the host does not support replacing a role yet. The old session and `loop.yaml` SHALL stay as they were.

#### Scenario: Host that cannot replace a role
- **WHEN** the loop's roles use the `herdr-app` host and `handoff-set add-export implement codex:gpt-6.2-sol:high --replace` or `handoff-set add-export review codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** it exits non-zero saying the `herdr-app` host cannot replace a role yet, without naming an unknown host; the old session is not closed and `loop.yaml` is unchanged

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

## MODIFIED Requirements

### Requirement: A role that has not opened can be changed during the loop
In an implementation loop, `handoff-set <change-id> <review|finish> <override>` SHALL replace that role's tool, model, effort, provider and billing in `loop.yaml` while its session has not opened, after the checks `handoff-start` applies. A failed check, or an open session without `--replace`, SHALL exit non-zero and leave `loop.yaml` unchanged; `roles.yaml` is never modified. On a design loop (`phase: design`) `handoff-set` SHALL refuse every role and change nothing.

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
`handoff-set` SHALL accept `--worktree new` to make a review or finish role that uses the implementer's worktree work in a worktree of its own, applied with the other new settings and checked by the one-Pi-role-per-worktree rule. Moving a role back to the implementer's worktree SHALL be refused. This applies to an implementation loop; `handoff-set` refuses a design loop (`phase: design`).

#### Scenario: Pi reviewer next to a Pi finish role
- **WHEN** the finish role is a shared Pi role and `handoff-set add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new` runs
- **THEN** the check passes, `loop.yaml` sets the review worktree to `new`, and the reviewer later opens in its own worktree

#### Scenario: Moving back to the shared worktree
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high --worktree shared` runs
- **THEN** it exits non-zero saying only `--worktree new` is supported, and `loop.yaml` is unchanged

### Requirement: An override that changes the tool also changes its skill call and session name
A stage's prompt SHALL start with the skill call syntax of the tool that runs it — `/<skill>` for Claude Code, `$<skill>` for Codex, `/skill:<skill>` for Pi, `/<skill>` for Antigravity — when it starts with a skill call: a built-in stage prompt follows the role's tool, and an override from `handoff-start` or `handoff-set` that sets a different tool switches the call. A session name that starts with the old tool's name SHALL start with the new tool's name.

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
- **WHEN** `handoff-start feature/add-export --design` runs from a clean checkout on `feature/add-export`
- **THEN** it starts the design loop of `add-export`, as `handoff-start add-export --design` does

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

## REMOVED Requirements

### Requirement: An open review or finish role can be replaced
**Reason**: Replaced by "An open role can be replaced": the command treats every stage the same, so the implementer is no longer exempt.
**Migration**: None; the review and finish behavior is unchanged under the new requirement.
