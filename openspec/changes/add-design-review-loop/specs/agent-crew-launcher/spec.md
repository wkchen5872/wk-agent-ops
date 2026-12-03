# Spec Delta

## MODIFIED Requirements

### Requirement: Cleanup acts only on a finished, clean loop
`handoff-cleanup <change-id>` SHALL act only when the loop is finished or `--abandon` is given, and every loop worktree to remove has no uncommitted non-ignored changes; otherwise it SHALL report why and change nothing. An implementation loop is finished when its newest record is `finish` with `status: done`; a design loop (`phase: design`) is finished when its newest record is `review` with `verdict: pass`. Without `--yes` it SHALL only list what it would remove.

#### Scenario: Plan only without --yes
- **WHEN** `handoff-cleanup <change-id>` runs without `--yes`
- **THEN** it lists the sessions and worktrees it would remove and changes nothing

#### Scenario: Loop is not finished
- **WHEN** the newest record of an implementation loop is not `finish`/`done`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: Design loop has not passed
- **WHEN** the newest record of a design loop is not `review` with `verdict: pass`
- **THEN** cleanup refuses, names the newest record, and changes nothing

#### Scenario: A worktree has uncommitted changes
- **WHEN** any loop worktree has uncommitted non-ignored changes
- **THEN** cleanup refuses, names the worktree, and deletes no session or worktree

#### Scenario: Abandoned loop
- **WHEN** the loop will not finish and `handoff-cleanup <change-id> --abandon --yes` runs on clean worktrees
- **THEN** cleanup archives the records, deletes the sessions and loop worktrees, and keeps the branch
