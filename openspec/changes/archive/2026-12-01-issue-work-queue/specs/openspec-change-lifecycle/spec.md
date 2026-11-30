# Spec Delta

## MODIFIED Requirements

### Requirement: Lifecycle stages retain their own evidence and authority
The workflow SHALL distinguish design review, human design approval, implementation review, archive, commit, merge, deployment, real-data acceptance, and Issue closure, and MUST NOT infer a later stage from an earlier one. One exception: authorizing the merge of a pull request whose description states `Closes #N` lets the platform close that Issue. A failed review SHALL return the work to revision. Archive MUST NOT be brought forward to close work whose required acceptance is incomplete.

#### Scenario: Design passes
- **WHEN** a design review reports pass
- **THEN** implementation still requires an explicit user instruction covering it
- **AND** the design result is not represented as implementation acceptance

#### Scenario: Review does not pass
- **WHEN** a design or implementation review reports changes-required or blocked
- **THEN** the work returns to specification revision or repair
- **AND** it does not proceed to the next stage on the implementer's statement alone

#### Scenario: Design pull request is merged
- **WHEN** a pull request containing only the design is merged
- **THEN** the later implementation still needs its own review and acceptance

#### Scenario: Acceptance waits for real data
- **WHEN** required acceptance depends on data that becomes available after a future interval
- **THEN** delivery status and acceptance status are reported separately
- **AND** a review pass, a merge, or the date arriving does not mark acceptance complete, close the Issue, or justify an early archive

#### Scenario: Merge closes the Issue the pull request resolves
- **WHEN** the user authorizes merging a pull request whose description states `Closes #19`
- **THEN** the platform closing Issue #19 with that merge needs no separate authorization

#### Scenario: Pull request names the Issue only with Refs
- **WHEN** a merged pull request's description refers to Issue #19 only with `Refs #19` and the Issue is open
- **THEN** the merge is not authorization to close it, and closing it through the workflow needs its own authorization and evidence

#### Scenario: Work still needs acceptance after merge
- **WHEN** a pull request addresses an Issue whose required acceptance happens after merge
- **THEN** its description does not state `Closes` for that Issue

#### Scenario: Merge did not close the Issue
- **WHEN** a pull request stating `Closes #19` is merged and Issue #19 is read as still open
- **THEN** the workflow reports the Issue as open and does not close it on the strength of the merge authorization
