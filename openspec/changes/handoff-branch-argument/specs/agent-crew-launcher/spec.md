# Spec Delta

## ADDED Requirements

### Requirement: Start and cleanup take a feature branch or a change id
`handoff-start` and `handoff-cleanup` SHALL accept either the full branch name `feature/<change-id>` or the bare `<change-id>` as their argument, and SHALL treat the two forms identically: the change id is the argument with one leading `feature/` removed. Any other branch prefix MUST be refused before anything is created, changed, or opened, with a message saying that only `feature/<change-id>` or a change id is accepted.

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
- **WHEN** `handoff-start fix/add-export` or `handoff-cleanup session/add-export` runs
- **THEN** it exits non-zero, says only `feature/<change-id>` or a change id is accepted, and creates no worktree, session, or loop file and removes nothing

#### Scenario: Empty or nested name after the prefix is refused
- **WHEN** `handoff-start feature/` or `handoff-start feature/a/b` runs
- **THEN** it exits non-zero as for a change id that is not kebab-case, and creates nothing

#### Scenario: Cleanup by branch name
- **WHEN** the loop of `add-export` is finished and clean and `handoff-cleanup feature/add-export --yes` runs
- **THEN** it cleans up that loop exactly as `handoff-cleanup add-export --yes` does, and `feature/add-export` still exists
