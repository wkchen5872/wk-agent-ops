## MODIFIED Requirements

### Requirement: OpenSpec verification is mandatory and quality extensions are optional
Active implementation reviews SHALL invoke openspec-verify-change and record its grading. Archived implementation reviews SHALL check completeness directly at the reviewed version. Design reviews skip the implementation verifier. Missing mandatory evidence precludes a pass. Quality extensions are optional and their execution status SHALL be reported accurately.

#### Scenario: Optional quality skills are available
- **WHEN** an installed ponytail-review, code-review or another review skill fits the selected target
- **THEN** the reviewer may invoke it and records its checks separately from OpenSpec verification
- **AND** a review that does not invoke it is still complete, and invocation follows the host tool's supported skill mechanism

#### Scenario: Optional extension is absent or incompatible
- **WHEN** no optional review skill is installed or an extension cannot review the selected target
- **THEN** necessary verification and applicable project tests still run and the extension is reported as not executed
- **AND** the workflow does not install a plugin or pretend it ran

#### Scenario: Mandatory verification is unavailable
- **WHEN** an implementation review of an active Change finds openspec-verify-change unavailable or its required Change artifacts inaccessible
- **THEN** the affected acceptance is blocked with the missing prerequisite and next action stated
- **AND** other supported review results remain reportable without substituting an invented successful verification

#### Scenario: Necessary tests cannot run
- **WHEN** required tests lack credentials, environment, or real data
- **THEN** the report identifies the missing checks and marks the affected acceptance scope blocked
- **AND** the absence of an observed bug does not become a passing result

#### Scenario: Real-data acceptance is still pending
- **WHEN** implementation checks pass but the Change requires an observation period that is not complete
- **THEN** the report distinguishes the passing checks from pending formal acceptance
- **AND** the workflow does not report the whole Change accepted, close its Issue, or mark required tasks complete

## ADDED Requirements

### Requirement: Requested PR reviews use ordinary routing outside handoff loops
Every rule about reading, reviewing or posting to a pull request SHALL apply only to a review that is not a handoff loop round. A loop round SHALL NOT read or post to a pull request, even when its instruction names one.

#### Scenario: Loop round instruction names a pull request
- **WHEN** a review launched as a handoff loop round for commit X receives an instruction that also names pull request #12
- **THEN** the review reviews X, neither reads nor posts to pull request #12, saves its report where the instruction names, and states in the report that the pull request was not used

#### Scenario: Requested PR contains the archived Change
- **WHEN** the user selects an archived Change and its PR outside a loop
- **THEN** the reviewer uses the ordinary PR head checks, completeness review and report delivery

## REMOVED Requirements

### Requirement: Pull request rules apply only outside a loop round
**Reason**: Its completion-caller scenario is obsolete.
**Migration**: Requested PR reviews use ordinary routing outside handoff loops, retaining the loop exception.

### Requirement: Final-version review is bound to the delivered head
**Reason**: Local completion has no PR delivery or review caller.
**Migration**: Explicitly requested PR reviews use the ordinary entry point.

### Requirement: Final-version review narrows only with diff evidence
**Reason**: Evidence reuse applies to ordinary re-review.
**Migration**: Apply the implementation-review comparison rules to the requested version.
