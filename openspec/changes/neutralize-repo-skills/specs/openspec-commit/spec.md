## MODIFIED Requirements

### Requirement: Successful PR handoff uses the verified final published version
Authorized successful PR delivery SHALL confirm the intended head repository and ref, publish through normal Git push when needed, and read back the actual head before describing it. A ready-to-merge Closure SHALL require sufficient review evidence for the final published content. New content MUST NOT inherit an earlier pass. A missing or failed final review SHALL stop the ready-to-merge claim without undoing local completion.

#### Scenario: Final reviewed head is published
- **WHEN** authorized publication is confirmed and valid review evidence covers the actual PR head
- **THEN** the workflow updates the authorized PR description and posts a version-bound Closure through repo-pr reply with readback
- **AND** it leaves merge, deployment and independent Issue acceptance unperformed

#### Scenario: Archive or documentation changes the head
- **WHEN** completion creates content not covered by the prior review
- **THEN** the workflow obtains one authorized review round or reports that the final revision needs review before claiming ready to merge
- **AND** it does not auto-repair, poll or copy the old pass to the new head

#### Scenario: Push fails or head moves
- **WHEN** push is rejected or the observed PR head differs from the intended reviewed version
- **THEN** the workflow reports the confirmed commit and the publication or version limit
- **AND** it does not force push, describe unpushed content as published or attest readiness for a different head

#### Scenario: Original PR is already merged
- **WHEN** completion creates new commits after the original PR was merged
- **THEN** the workflow reports the PR's actual state and that the new commits need a separately authorized follow-up PR, or reports them as pending handoff
- **AND** pushing to the old branch is not reported as a completed review or merge, and the merged PR is not reopened

### Requirement: Abandoned PR closure delegates the existing close capability
For explicitly authorized cancellation or replacement, the workflow SHALL delegate repo-pr close for the confirmed selected PR and evidenced reason. That capability SHALL own Closure publication, readback and state mutation without a duplicate preliminary summary. Successful handoff MUST NOT use close. Closing SHALL NOT require or fabricate a successful implementation review, nor implicitly publish abandoned local work or close Issues.

#### Scenario: Cancelled or superseded PR
- **WHEN** local completion has succeeded and the user explicitly requests closing its cancelled or superseded PR
- **THEN** repo-pr close posts and verifies Closure before closing and reading the selected PR state
- **AND** linked Issues, dependencies and branches remain untouched and no unrequested push occurs

#### Scenario: Closure authorization is missing
- **WHEN** closing was not authorized or the reason is unsupported
- **THEN** the workflow retains the local result and reports what prevents closure without closing or merging

#### Scenario: PR is already merged or closed
- **WHEN** the selected PR has already ended
- **THEN** the workflow reports its actual state and only performs explicitly requested missing summary work allowed by repo-pr
- **AND** it does not reopen, close again or turn that state into acceptance evidence

### Requirement: PR delivery writes may be delegated to the PR agent
During authorized PR delivery, the completion workflow SHALL be allowed to delegate `repo-pr update` and the Closure reply to the dedicated PR agent, passing the target, the delivered head, and the caller's own tool and model; readback and final-head rules SHALL apply unchanged.

#### Scenario: Delegated Closure keeps the caller as Author
- **WHEN** the finish session delegates the Closure reply
- **THEN** the Closure's trailer names the finish session's tool and model, not the PR agent's
