## MODIFIED Requirements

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
