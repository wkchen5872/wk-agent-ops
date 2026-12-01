# Spec Delta

## ADDED Requirements

### Requirement: Review and finish templates choose their worktree
The `review` and `finish` templates SHALL define `worktree` as `shared` (the implementer's worktree) or `new` (a separate worktree), defaulting to `shared`; any other value SHALL be refused.

#### Scenario: Worktree is not set
- **WHEN** the review template sets no `worktree`
- **THEN** the reviewer is opened in the implementer's worktree

### Requirement: Finish template defines its trigger and has no delivery setting
The `finish` template SHALL define `trigger` (`ask` or `auto`, default `ask`). A `finish` template that sets `delivery`, or whose name or prompt contains the `{delivery}` placeholder, SHALL be refused with a message naming what to delete.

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
- **THEN** `handoff-start` exits non-zero, names the allowed values `ask` and `auto`, and opens nothing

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
- **WHEN** `handoff-role` is asked to replace the open finish role of a loop whose `loop.yaml` has `finish.delivery`
- **THEN** it exits non-zero, the existing finish session is not closed, and `loop.yaml` is unchanged

#### Scenario: Loop started after the upgrade
- **WHEN** `handoff-finish` runs for a loop whose `loop.yaml` has neither the key nor the placeholder
- **THEN** the finish session opens as before

#### Scenario: Valid blocked loop still retries
- **WHEN** a loop without the removed setting has a blocked finish, an unarchived Change and a clean finish worktree
- **THEN** `handoff-finish` retries as before

## MODIFIED Requirements

### Requirement: Templates define how each role is opened
Each of the `implement`, `review`, and `finish` templates SHALL define the harness (`claude`, `codex`, or `pi`), model, effort, session name pattern, and prompt; a `pi` template SHALL also define `provider` and `billing` as specified by `agent-handoff-pi`.

#### Scenario: Template omits model or effort
- **WHEN** a template does not set both model and effort
- **THEN** the command refuses to open that role and names the missing field

#### Scenario: Unknown worktree mode
- **WHEN** the review template sets `worktree: separate`
- **THEN** `handoff-start` exits non-zero, names the allowed values `shared` and `new`, and opens nothing

#### Scenario: Unknown harness
- **WHEN** a template sets `harness: gemini`
- **THEN** `handoff-start` exits non-zero, names the allowed values `claude`, `codex`, and `pi`, and opens nothing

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

### Requirement: A record waiting for a replaced role goes to the new role
`handoff-role` SHALL hand waiting records to the new role at once and log the hand-off. With no waiting record, the new role SHALL open when its turn comes. A passing review with a prior finish session SHALL reopen finish. If the newest record is `finish/blocked` and the Change is absent from `openspec/changes/` in the recorded finish worktree, `handoff-role` SHALL refuse any finish role change before mutation and direct manual completion with `handoff-cleanup <change-id> --abandon`.

#### Scenario: Pending review goes to the new reviewer
- **WHEN** the newest record is an `implement`/`done` record already sent to the old reviewer and the reviewer is replaced
- **THEN** the new reviewer opens, receives the review prompt for that round, and the routing log records the hand-off

#### Scenario: Blocked finish goes to the new finish role
- **WHEN** the newest record is `finish`/`blocked`, the Change is unarchived in the recorded finish worktree, and the finish role is replaced
- **THEN** a new finish session opens and receives the finish prompt

#### Scenario: Archived blocked finish refuses a role change
- **WHEN** the newest record is `finish`/`blocked`, the Change is already archived in the recorded finish worktree, and `handoff-role` is asked to change the finish role with or without `--replace`
- **THEN** it exits non-zero whether or not a finish session is recorded. Before any worktree, session, loop, or retry claim mutation, it directs the user to complete the remaining steps by hand and use `handoff-cleanup <change-id> --abandon` once the worktrees are clean. The manual guidance takes precedence over the `--replace` check

#### Scenario: Nothing is waiting
- **WHEN** the reviewer is replaced while the implementer is still working on its round
- **THEN** no session opens now, and the hook opens the new reviewer when the next `implement`/`done` record is processed

#### Scenario: Hand-off fails after replacement
- **WHEN** the replacement succeeds but the new reviewer cannot be opened
- **THEN** the record stays unprocessed, the user gets one attention notice, and `handoff-route --foreground` retries it
