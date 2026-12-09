## MODIFIED Requirements

### Requirement: A worktree hosts at most one Pi role
`handoff-start` SHALL refuse a loop in which two or more stages with a Pi role would work in the same worktree, counting each stage in the worktree it works in: the loop's start worktree for the start stage and every stage without `worktree: new`, and its own worktree for a stage with `worktree: new`. The message SHALL name the stages and tell the user to set `worktree: new` for a Pi stage other than the start stage. A Pi role MAY share a worktree with Claude Code and Codex roles.

#### Scenario: Pi implementer and shared Pi reviewer
- **WHEN** in an example coding workflow the templates of `implement` and `review` are both Pi and `review` works with `worktree: shared`
- **THEN** `handoff-start` exits non-zero naming `implement` and `review`, and opens no session and creates no worktree

#### Scenario: Pi implementer with Codex reviewer in the same worktree
- **WHEN** the template of `implement` is Pi and the template of `review` is Codex with `worktree: shared`
- **THEN** the loop starts as usual

#### Scenario: Second Pi role in a new worktree
- **WHEN** the templates of `implement` and `review` are both Pi and `review` works with `worktree: new`
- **THEN** the loop starts as usual

#### Scenario: Two Pi stages with other names
- **WHEN** in the workflow `deployment → log → end` both stages have a Pi role and neither sets `worktree: new`
- **THEN** `handoff-start` exits non-zero naming `deployment` and `log`
