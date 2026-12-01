# change-design-review Specification

## Purpose
Let an agent review the planning artifacts of an OpenSpec Change before implementation, using methods that expose contradictions, unworkable rules and untestable tasks, and report a technical verdict that stays separate from human design approval.

## Requirements

### Requirement: Design review confirms its inputs before checking
Before its checks, a design review SHALL confirm that the Change can be found, that the artifacts its schema requires for implementation are present, that the Change passes structural validation, and SHALL record task progress as a count. When any of these inputs is missing or invalid the verdict SHALL be `blocked` with the missing input named. A design review MUST NOT compare an implementation against the requirements or list unimplemented tasks as defects.

#### Scenario: Inputs are complete
- **WHEN** the Change has its proposal, design, spec deltas and tasks, and structural validation passes
- **THEN** the review records the artifacts found and the task count, and proceeds to its methods

#### Scenario: A required artifact is missing
- **WHEN** the Change has no tasks artifact
- **THEN** the verdict is `blocked`, the report names the missing artifact, and no method is run

#### Scenario: Structural validation fails
- **WHEN** structural validation of the Change reports an error
- **THEN** the verdict is `blocked` with the validation output as evidence

#### Scenario: No task is implemented yet
- **WHEN** none of the Change's seven tasks is done
- **THEN** the report records `0/7` once and raises no finding for the unimplemented tasks

### Requirement: A first design review applies six methods
A first-round design review SHALL apply each of these methods to the Change, and SHALL report each as run with its result, not applicable with a reason, or not run with the cause: merged-specification comparison, caller and reader consistency, failure-path walkthrough, adjacent counterexamples, task Red validity, and external tool facts. A method that was not run MUST NOT be reported as passed.

#### Scenario: Merged specification holds a contradiction
- **WHEN** a delta adds a requirement that permits `Closes` in a pull request description and the existing specification still holds an unmodified requirement that forbids it
- **THEN** applying the deltas to a temporary copy of the specifications exposes both requirements side by side and the review reports the contradiction
- **AND** the repository's specifications are not modified

#### Scenario: Two callers apply different rules
- **WHEN** a rule is used when a pull request is created and when it is updated, and the design states it for creation only
- **THEN** the review lists every caller and reader of the rule and reports the one the design leaves inconsistent

#### Scenario: A rerun removes a newer state
- **WHEN** an operation's design allows a rerun after a partial success
- **THEN** the review walks the concurrent write, partial success, failed readback and rerun paths and reports any path that undoes a later legitimate state

#### Scenario: Boundary has a neighbouring case
- **WHEN** the review demonstrates a defect with an event three seconds before a boundary
- **THEN** it also evaluates the opposite side of that boundary and the value just outside the window, and reports each that fails in the same finding

#### Scenario: A task's Red would pass before the change
- **WHEN** a task lists an assertion as an expected Red that already passes on the current code
- **THEN** the review reports that the Red is not valid for that assertion

#### Scenario: Design relies on a tool behaviour
- **WHEN** the design assumes that editing assignees adds one account
- **THEN** the review checks the tool's actual behaviour for the version in use and reports a mismatch with its source

#### Scenario: A method does not apply
- **WHEN** the Change introduces no write operation
- **THEN** the failure-path walkthrough is reported as not applicable with that reason

### Requirement: A design pass is a technical verdict only
A design review verdict SHALL be `pass`, `changes-required` or `blocked` for the reviewed version of the planning artifacts. A `pass` MUST NOT be reported as human design approval, as permission to implement, or as evidence that any test was executed. Whether implementation is authorized SHALL be decided by the workflow that owns the Change lifecycle.

#### Scenario: Design passes
- **WHEN** the methods find no blocking defect in the reviewed artifacts
- **THEN** the report states `pass` for that version and states that implementation still needs the user's instruction

#### Scenario: Material acceptance gap
- **WHEN** a required external-data acceptance condition has no defined observation window or pass criterion
- **THEN** the review identifies the concrete acceptance gap with the affected requirement
- **AND** it requests a specification correction rather than inventing a runtime test result

#### Scenario: Approval has date-only precision
- **WHEN** the human approval date is known but its time is not
- **THEN** the reviewer follows the approval record format and preserves YYYY-MM-DD without fabricating a time or replacing it with recorded_at
- **AND** an honestly dated instruction is not rejected for lacking an exact time or a human GitHub account; unknown optional identifiers are omitted

#### Scenario: Approval recorder has access but lacks authorization
- **WHEN** a comment author can write the repository but the content provides no identifiable user instruction authorizing the selected design
- **THEN** repository access and a self-declared recorder name do not authorize Apply
- **AND** review and separately specified report delivery remain possible without introducing a recorder allowlist

#### Scenario: Explicit user instruction already covers implementation
- **WHEN** the current user or a traceable handoff explicitly requests implementation of the identified unchanged design
- **THEN** the workflow recognizes that instruction without requiring another approval phrase, human-account match or PR event
- **AND** it keeps the technical review verdict distinct from the instruction authorizing implementation
