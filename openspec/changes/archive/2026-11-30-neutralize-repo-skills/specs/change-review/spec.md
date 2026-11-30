## RENAMED Requirements

- FROM: `### Requirement: Failed PR reviews are appended through github-pr reply`
- TO: `### Requirement: Failed PR reviews are appended through repo-pr reply`

## MODIFIED Requirements

### Requirement: Agent verdicts do not impersonate platform approval
The report SHALL distinguish pass, changes-required, and blocked from GitHub review events and repository merge rules. A remote report SHALL be a repo-pr reply conversation comment unless the user separately requests a platform review event the account may submit. Multiple agents sharing one account MUST NOT be described as separate platform approvers.

#### Scenario: Default report publication
- **WHEN** an authorized reviewer publishes a report without a separate request for platform approval or request changes
- **THEN** it posts a repo-pr reply that states the reviewed version and verdict
- **AND** the Agent verdict remains in the report and does not imply a required platform approval

#### Scenario: Reviewer uses the PR author's account
- **WHEN** the selected GitHub actor is the PR author
- **THEN** the agent publishes a report using an allowed form without claiming an independent platform approval
- **AND** a technical pass is not reported as satisfying required-review rules

### Requirement: Failed PR reviews are appended through repo-pr reply
For an identified PR, remote review invocation SHALL authorize a Review reply for pass, changes-required or blocked unless local-only or another explicit restriction excludes publication. The workflow SHALL read back reports and preserve PR history. Verdict, publication and notification SHALL remain separate. Pass SHALL NOT trigger repair notification.

#### Scenario: PR review does not pass
- **WHEN** a confirmed PR receives changes-required or blocked and publication is permitted
- **THEN** repo-pr reply appends the reviewed version, findings, checks and limits using the shared frame and trailer
- **AND** the workflow reads back the specific report and does not modify the PR body or earlier comments

#### Scenario: PR review passes or publication was excluded
- **WHEN** review passes during authorized remote review, or the user explicitly requests local-only review
- **THEN** remote pass is posted and read back, while a local-only result is returned directly
- **AND** neither path exceeds the publication restriction or sends a repair notification for pass

#### Scenario: Report publication fails or is uncertain
- **WHEN** reply is denied, unavailable, times out, or cannot be confirmed by readback
- **THEN** the technical verdict remains recorded separately from publication status and the report is returned with the concrete limit
- **AND** no blind duplicate reply or notification claiming confirmed publication is sent

### Requirement: Deferred PR publication reconciles original review evidence
A later request to post a local report SHALL verify the selected PR and compare its published content with the original review evidence before claiming coverage. It SHALL preserve the original report identity, provenance and baseline. Unverified differences MUST NOT inherit an earlier pass. Publication SHALL use existing repo-pr reply and readback; creating a PR MUST NOT trigger automatic report publication.

#### Scenario: Published content matches the local evidence
- **WHEN** an authorized later publication can prove the PR head matches the reviewed scope and content
- **THEN** the reply preserves the local baseline and report identity and explains the verified mapping to the published head

#### Scenario: Published content differs
- **WHEN** the current PR includes changes not covered by the saved report
- **THEN** the workflow identifies the difference and requires a new review for a current-head verdict
- **AND** an explicitly requested historical report remains labeled with its original scope rather than becoming a pass for the new head

#### Scenario: Comparison evidence is missing
- **WHEN** the original reviewed content cannot be reconstructed or matched
- **THEN** the workflow reports the limitation and does not attest current-head acceptance from the old report
