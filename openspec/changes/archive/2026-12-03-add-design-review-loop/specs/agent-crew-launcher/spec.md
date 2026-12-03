# Spec Delta

## MODIFIED Requirements

### Requirement: The implementer gets its own worktree by default
By default `handoff-start` SHALL prepare a new worktree checked out on `feature/<change-id>`; `--worktree here` SHALL use the current checkout only if it is already on that branch. If the branch is checked out in another worktree, the command SHALL stop and name that path. This applies to an implementation loop. `handoff-start <change-id> --design` SHALL use the current checkout and MUST NOT create a worktree.

#### Scenario: Default keeps the main worktree on its branch
- **WHEN** `handoff-start add-export` runs from the main worktree on `main`
- **THEN** the implementer works in a new worktree on `feature/add-export` and the main worktree stays on `main`

#### Scenario: Branch is already in use
- **WHEN** `feature/add-export` is checked out in another worktree
- **THEN** the command exits non-zero and prints that worktree's path

#### Scenario: Design start uses the current checkout
- **WHEN** `handoff-start add-export --design` runs in a checkout on `feature/add-export`
- **THEN** no worktree is created and the loop's implementer worktree is that checkout

### Requirement: Start opens only the implementer and records the loop
In an implementation loop, `handoff-start` SHALL open only the implementer session, with the implement template's prompt, and write `loop.yaml` with the implementer's host, session, and worktree, the round limit, the finish settings, and the review and finish templates. A design loop starts as `agent-handoff-design-loop` specifies and opens no implementer session.

#### Scenario: Loop is recorded after start
- **WHEN** `handoff-start add-export` succeeds
- **THEN** exactly one session exists for the loop and `loop.yaml` names it as the implementer

#### Scenario: herdr implementer is recorded
- **WHEN** `handoff-start add-export` succeeds with the implement role on `host: herdr`
- **THEN** `loop.yaml` records `host: herdr`, the herdr session, and the implementer's pane ID

#### Scenario: Design start opens the reviewer
- **WHEN** `handoff-start add-export --design` succeeds with no reviewer session given
- **THEN** no implementer session is opened and the design reviewer is opened for round 1

### Requirement: Start options override templates for one loop
`handoff-start` SHALL accept per-loop overrides for the implement and review tool, model, and effort, the implementer worktree mode, the finish trigger, and an existing reviewer session to reuse. A Pi override SHALL take the form `pi:<provider>/<model>:<effort>:<billing>` and be verified like a Pi template. Overrides SHALL be recorded in `loop.yaml`, never in `roles.yaml`. With `--design`, only `--review` and `--reviewer-session` SHALL be accepted.

#### Scenario: Reuse an existing reviewer
- **WHEN** `handoff-start add-export --reviewer-session <id>` runs and the review role's host confirms the session exists
- **THEN** `loop.yaml` records that session as the reviewer and no new reviewer session is opened later

#### Scenario: Pi override without billing
- **WHEN** `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high` runs
- **THEN** it exits non-zero, shows the expected override form, and opens nothing

#### Scenario: Implementation override refused for a design loop
- **WHEN** `handoff-start add-export --design --impl claude:opus:high` runs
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

### Requirement: Cleanup archives records, then removes sessions and worktrees
For an implementation loop with `--yes`, cleanup SHALL copy each worktree's records and the reports they reference to `<main worktree>/.agent-handoff/archive/<change-id>/<worktree name>/`, delete or close the loop's sessions, remove each loop worktree except the main worktree, and remove a `.pi/settings.json` the loop wrote in a kept main worktree. It MUST NOT delete the feature branch or force-remove a worktree. A design loop is cleaned up as `agent-handoff-design-loop` specifies.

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

### Requirement: A role that has not opened can be changed during the loop
In an implementation loop, `handoff-role <change-id> <review|finish> <override>` SHALL replace that role's tool, model, effort, provider and billing in `loop.yaml` while its session has not opened, after the checks `handoff-start` applies. A failed check, or an open session without `--replace`, SHALL exit non-zero and leave `loop.yaml` unchanged; `roles.yaml` is never modified. On a design loop (`phase: design`) `handoff-role` SHALL refuse every role and change nothing.

#### Scenario: Reviewer changed before the first handoff
- **WHEN** no reviewer has opened and `handoff-role add-export review pi:openai/gpt-6.2-sol:high:api` runs with that model listed and an API-key credential ready
- **THEN** `loop.yaml` holds a Pi review template with those values, and the hook later opens the reviewer from it

#### Scenario: Reviewer already open
- **WHEN** `loop.yaml` records a reviewer session and `handoff-role add-export review codex:gpt-6.2-sol:high` runs without `--replace`
- **THEN** it exits non-zero naming that session and suggesting `--replace`, and `loop.yaml` is unchanged

#### Scenario: Pi role fails verification
- **WHEN** `handoff-role add-export review pi:openai/not-a-model:high:api` runs and the model is not listed under `openai`
- **THEN** it exits non-zero naming the check, and `loop.yaml` is unchanged

#### Scenario: Second Pi role in one worktree
- **WHEN** the implementer is a Pi role, the review role uses the implementer's worktree, and `handoff-role add-export review pi:openai/gpt-6.2-sol:high:api` runs
- **THEN** it exits non-zero explaining that a worktree holds one Pi role, and `loop.yaml` is unchanged

#### Scenario: Role change on a design loop
- **WHEN** `handoff-role add-export review codex:gpt-6.2-sol:high` runs while the loop of `add-export` is a design loop
- **THEN** it exits non-zero, `loop.yaml` is unchanged, and no session is opened or closed

### Requirement: An open review or finish role can be replaced
In an implementation loop, with `--replace`, `handoff-role` SHALL replace an open review or finish role. It SHALL check the new settings first and change nothing when any check fails; otherwise it SHALL close the old session through its host, clear the role's session in `loop.yaml`, and write the new settings. The implementer SHALL NOT be replaceable.

#### Scenario: Reviewer replaced
- **WHEN** a Codex reviewer is open and `handoff-role add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new --replace` passes its checks
- **THEN** the Codex session is deleted, `loop.yaml` holds the Pi review template with no reviewer session, and `roles.yaml` is unchanged

#### Scenario: Replacement fails its checks
- **WHEN** `--replace` is given and the new Pi model is not listed under its provider
- **THEN** it exits non-zero, the old reviewer session still exists, and `loop.yaml` is unchanged

#### Scenario: Implementer cannot be replaced
- **WHEN** `handoff-role add-export implement claude:opus:high --replace` runs
- **THEN** it exits non-zero saying only review and finish roles can be changed

### Requirement: A review or finish role can move to its own worktree
`handoff-role` SHALL accept `--worktree new` to make a review or finish role that uses the implementer's worktree work in a worktree of its own, applied with the other new settings and checked by the one-Pi-role-per-worktree rule. Moving a role back to the implementer's worktree SHALL be refused. This applies to an implementation loop; `handoff-role` refuses a design loop (`phase: design`).

#### Scenario: Pi reviewer next to a Pi finish role
- **WHEN** the finish role is a shared Pi role and `handoff-role add-export review pi:openai/gpt-6.2-sol:medium:api --worktree new` runs
- **THEN** the check passes, `loop.yaml` sets the review worktree to `new`, and the reviewer later opens in its own worktree

#### Scenario: Moving back to the shared worktree
- **WHEN** `handoff-role add-export review codex:gpt-6.2-sol:high --worktree shared` runs
- **THEN** it exits non-zero saying only `--worktree new` is supported, and `loop.yaml` is unchanged
### Requirement: Cleanup acts only on a finished, clean loop
`handoff-cleanup <change-id>` SHALL act only when the loop is finished or `--abandon` is given, and every worktree it would remove, plus the author's checkout of a design loop, is clean; otherwise it SHALL report why and change nothing. An implementation loop is finished at a `finish`/`done` record; a design loop (`phase: design`) at a `review`/`done`/`pass` record. Without `--yes` it SHALL only list what it would remove.

#### Scenario: Plan only without --yes
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes`
- **THEN** it lists the sessions and worktrees it would remove and changes nothing

#### Scenario: Loop is not finished
- **WHEN** the newest record of an implementation loop is not `finish`/`done`
- **THEN** cleanup refuses, names the newest record, and changes nothing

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

### Requirement: Start verifies every Pi role before opening any session
`handoff-start` SHALL verify the model, credential, and billing of every Pi role in effect for the loop, including the review and finish roles that open later, before opening the implementer session. When any Pi role fails, it SHALL exit non-zero, name the role and the failed check, and open no session and create no worktree. In a design loop (`phase: design`) the only role verified this way is the design review role, before any file is written or the reviewer is opened.

#### Scenario: Finish role fails while implement role passes
- **WHEN** the implement role passes verification and the Pi finish role declares `billing: subscription` while its provider uses an API key
- **THEN** `handoff-start` exits non-zero naming the finish role, and no session or worktree is created

#### Scenario: Every Pi role passes
- **WHEN** all Pi roles of an implementation loop pass verification
- **THEN** `handoff-start` opens only the implementer session, as before

#### Scenario: Pi design reviewer passes
- **WHEN** `handoff-start <id> --design` runs with a Pi `design_review` template that passes verification
- **THEN** no implementer session is opened and the Pi reviewer is opened in the author's checkout for round 1

#### Scenario: Pi design reviewer fails
- **WHEN** the Pi `design_review` template names a model not listed under its provider
- **THEN** design start exits non-zero naming the review role, writes no file, and opens no session
