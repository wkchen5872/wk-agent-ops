## MODIFIED Requirements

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

## ADDED Requirements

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
