# change-impl-review Specification

## Purpose
Let an agent review a finished implementation of an OpenSpec Change against its requirements and for defects, combining a completeness check, the project's tests and probing methods, and report a verdict that separates code-level acceptance from the final manual acceptance.

## Requirements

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

### Requirement: Implementation review applies five probing methods
A first-round implementation review SHALL apply these methods to the changed behaviour, each within its stated scope, and SHALL report each as run with its result, not applicable with a reason, or not run with the cause: running the affected command or tool, counterexamples and boundary inputs, fault injection, reverting the product to confirm that the new tests fail, and tracing the callers of each changed interface. A method that was not run MUST NOT be reported as passed.

#### Scenario: Documented command omits a field
- **WHEN** a skill step requires the comment author and the documented read command does not output it
- **THEN** running that command exposes the missing field and the review reports it with the actual output

#### Scenario: Same-second events
- **WHEN** a rule orders an assignment event against a comment by timestamp
- **THEN** the review evaluates events in the same second as the comment and reports a wrong decision

#### Scenario: Dependency fails midway
- **WHEN** an operation that writes the user's data decodes arguments through an external program
- **THEN** the review makes that program fail after partial output and reports whether the operation still proceeds

#### Scenario: Test passes against the old product
- **WHEN** the product is reverted to its previous version in a temporary copy and a newly added test still passes
- **THEN** the review reports that the test does not cover the changed behaviour

#### Scenario: A caller was not updated
- **WHEN** an interface gains a new return value
- **THEN** the review lists its callers and reports any caller that does not handle the new value

### Requirement: Tasks deferred to final acceptance do not block the review verdict
A task that needs a person or a real environment and is scheduled for final acceptance SHALL NOT prevent an implementation review from passing. When every other task is done, the code is correct and the required tests pass, the verdict SHALL be `pass` and the report SHALL list each task still pending final acceptance, without stating when completion starts. When a later task depends on such a task, the dependent work is not accepted until the earlier acceptance is done.

#### Scenario: Final manual drill is pending
- **WHEN** the only open task is a real-environment drill placed at the end of the task list
- **THEN** the verdict is `pass` and the report lists that task as pending final acceptance for the user to carry out

#### Scenario: Loop with the default finish trigger
- **WHEN** a loop round passes with a task pending final acceptance and the loop's finish trigger is `ask`
- **THEN** the report lists the pending task, and the loop notifies the user as for any pass

#### Scenario: Loop with an automatic finish trigger
- **WHEN** a loop round passes with a task pending final acceptance and the loop's finish trigger is `auto`
- **THEN** the report lists the pending task and makes no statement that completion waits for the user; the loop starts completion as for any pass

#### Scenario: Pending task is repeated across rounds
- **WHEN** a second round reviews a repair and the same final drill is still open
- **THEN** the task is listed as pending and does not cause that round's verdict

#### Scenario: Later tasks depend on a manual check
- **WHEN** task 2.5 is a manual check and tasks under group 3 are stated to depend on it, and 2.5 is not done
- **THEN** the review reports that group 3 cannot be accepted before 2.5 and the verdict is not `pass`

#### Scenario: Required automated test cannot run
- **WHEN** a required automated test lacks credentials in the review environment
- **THEN** the affected scope is `blocked` as a missing check, and it is not treated as a task deferred to final acceptance

#### Scenario: Every task accepted
- **WHEN** no task is open
- **THEN** the verdict is `pass` and the report states that nothing is pending final acceptance

### Requirement: Design gaps are marked and left to the user
A finding whose cause lies in the approved design itself SHALL be marked as a design gap. The review MUST NOT itself decide whether a design gap is a detail or a change of direction, nor send the Change back to design review; that decision is the user's.

#### Scenario: Defect comes from the approved design
- **WHEN** a defect follows a rule exactly as the approved design states it
- **THEN** the finding is marked as a design gap and names the design text

#### Scenario: Defect is in the implementation only
- **WHEN** the design states the behaviour correctly and the implementation departs from it
- **THEN** the finding is not marked as a design gap

### Requirement: Loop reviews do not look up pull requests or fingerprint a commit
In a review launched as a handoff loop round, the reviewed version SHALL be the handed-over commit, and the review SHALL NOT compute a fingerprint of the diff or the tree for it. A loop round SHALL NOT query for, read or post to a pull request, even when its instruction names one.

#### Scenario: Loop round on a clean commit
- **WHEN** a loop round reviews commit X in a clean worktree
- **THEN** the report identifies X as the reviewed version, contains no diff fingerprint, and records no pull request query

### Requirement: Counterexamples and fault injection are scoped by consequence
Counterexamples and fault injection SHALL be applied in full only to high-consequence behaviour: behaviour shipped outside its repository, or whose failure could lose or alter the user's files, Git history, remotes, permissions or data. This SHALL be judged by the effect of a failure, not by file type or location. For other behaviour, counterexamples SHALL be limited to inputs ordinary use produces, and fault injection SHALL be reported as not applicable with that reason.

#### Scenario: Development-time check that only reads
- **WHEN** the change adds a format check that only the repository's developers run and that writes nothing
- **THEN** the review runs it with the inputs ordinary use produces, and reports fault injection as not applicable with the reason

#### Scenario: Development-time instructions that commit
- **WHEN** the change adds documented steps, used only during development, that stage and commit in a checkout
- **THEN** the review applies counterexamples and fault injection in full to those steps, because their failure could alter the user's files and Git history

### Requirement: Rare recoverable cases outside high-consequence behaviour do not block
For behaviour that is not high-consequence, a case that needs an unusual condition and whose result can be undone by hand SHALL NOT be reported as a finding or affect the verdict; the reviewer MAY mention it as a non-blocking suggestion. A defect that occurs in ordinary use, or that loses or alters the user's files, Git history, remotes, permissions or data, SHALL remain a required finding wherever it occurs.

#### Scenario: Cleanup interrupted by a held lock
- **WHEN** a development-time helper leaves a temporary branch behind only when another process holds that branch's ref lock during cleanup, and the branch can be deleted by hand
- **THEN** the review reports no finding for it, at most a non-blocking suggestion, and the verdict does not depend on it

#### Scenario: Development-time step commits the user's changes
- **WHEN** a documented development-time step, after an earlier step fails, stages and commits the user's uncommitted files in their own checkout
- **THEN** the review reports it as a required finding and the verdict is `changes-required`

#### Scenario: Defect in ordinary use of a development-time tool
- **WHEN** a development-time helper fails on the input its own documentation tells the user to give
- **THEN** the review reports it as a required finding

### Requirement: Implementation re-review accounts for evidence by behavior
The reviewer SHALL compare reviewed A with requested B, identify affected behavior including changes to agent instructions, explain evidence reused and obtained, and bind the new verdict to B. Without comparable prior evidence it SHALL obtain the evidence needed for a first review of that scope.

#### Scenario: Agent instruction changes
- **WHEN** B changes when an agent must perform a required check
- **THEN** the reviewer verifies a real agent using B's rule in the affected situation and compares its recorded action to the expected action

#### Scenario: Archive move with identical content
- **WHEN** comparison establishes that only an archive move occurred and the inputs to a prior check are unchanged
- **THEN** the reviewer may reuse its result, recording A, B and the comparison; a check required per revision still runs on B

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
