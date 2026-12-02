## ADDED Requirements

### Requirement: Implementation review loads procedures for the requested situation
The reviewer SHALL complete a first review of a clean named commit delivered in chat without loading procedures specific to PR publication, handoff, snapshots, notifications or re-review. It SHALL recognize inputs affecting the reviewed version before executing checks and preserve the existing version, verdict and delivery contracts.

#### Scenario: Clean commit and reply only
- **WHEN** the user names one Change and a clean commit and requests the report in chat
- **THEN** the session reads the ordinary review and verdict guidance, runs the applicable gates in order, and replies with the reviewed commit and verdict without consulting special-case procedures

#### Scenario: Handoff instruction also names a PR
- **WHEN** the round is a handoff at X and names a PR
- **THEN** the reviewer selects the handoff instructions before running checks, verifies X and worktree cleanliness, and follows handoff delivery without querying the PR

#### Scenario: Expected PR head differs
- **WHEN** a non-loop PR request includes an expected head that differs from the observed head
- **THEN** the reviewer stops before checking the implementation and reports the mismatch only to the caller
