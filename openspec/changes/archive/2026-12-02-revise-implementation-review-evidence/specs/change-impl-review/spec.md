## MODIFIED Requirements

### Requirement: Implementation review runs its checks in a fixed order
For an active or archived Change the reviewer SHALL check completeness, required test evidence and probing methods in order. Failure of either of the first two gates ends the round. Checks required per revision SHALL run on the reviewed version. Other evidence may be reused under the implementation re-review requirement.

#### Scenario: Tests fail
- **WHEN** the completeness check passes and a required test fails on the reviewed version
- **THEN** the verdict is `changes-required` with the failing test as evidence, and the report states that the probing methods were not run this round

#### Scenario: Completeness check finds an unimplemented requirement
- **WHEN** the completeness check finds a requirement with no corresponding implementation
- **THEN** the round ends with that finding before the tests and probing methods

#### Scenario: New version after a repair
- **WHEN** a repair produces a new commit that changes only two files
- **THEN** the reviewer obtains new evidence for the affected behavior and lists checks rerun and earlier results reused with their comparison basis

### Requirement: The completeness check uses openspec-verify-change
The completeness check of an active Change SHALL invoke openspec-verify-change and SHALL use its result to establish which tasks are done, which requirements and scenarios have a corresponding implementation, and which acceptance evidence is missing. Its original grading SHALL be recorded. A task that remains open only because it is deferred to final acceptance SHALL be handled by the final-acceptance requirement and not as an incomplete implementation.

#### Scenario: All tasks done
- **WHEN** openspec-verify-change reports every task done and every requirement mapped
- **THEN** the review records that result and continues to the required tests

#### Scenario: Verifier lists a deferred manual task
- **WHEN** openspec-verify-change grades an unchecked real-environment task as critical and that task is deferred to final acceptance
- **THEN** the report records the verifier's grading as given and lists the task under pending final acceptance
- **AND** the review verdict is not `changes-required` or `blocked` on account of that task alone

#### Scenario: First review of archived B
- **WHEN** the named Change is archived in B
- **THEN** the reviewer SHALL compare its archived tasks, requirements and scenarios at B with implementation and evidence at B before continuing; an unimplemented requirement ends the round as changes-required and unavailable necessary evidence blocks the affected scope

## ADDED Requirements

### Requirement: Implementation re-review accounts for evidence by behavior
The reviewer SHALL compare reviewed A with requested B, identify affected behavior including changes to agent instructions, explain evidence reused and obtained, and bind the new verdict to B. Without comparable prior evidence it SHALL obtain the evidence needed for a first review of that scope.

#### Scenario: Agent instruction changes
- **WHEN** B changes when an agent must perform a required check
- **THEN** the reviewer verifies a real agent using B's rule in the affected situation and compares its recorded action to the expected action

#### Scenario: Archive move with identical content
- **WHEN** comparison establishes that only an archive move occurred and the inputs to a prior check are unchanged
- **THEN** the reviewer may reuse its result, recording A, B and the comparison; a check required per revision still runs on B
