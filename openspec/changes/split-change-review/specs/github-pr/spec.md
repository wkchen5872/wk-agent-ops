# Spec Delta

## MODIFIED Requirements

### Requirement: Shared review and approval integrations retain their meaning
The repo-pr skill SHALL hold the PR description and reply templates, including approval records, and the two review skills SHALL use compatible presentation without changing their criteria. Version binding, finding identity, technical verdicts and human approval SHALL retain their evidence and authority. Approval replies SHALL be independently discoverable and SHALL NOT require a human GitHub identifier or recorder qualification. Whether work is authorized SHALL be decided by the workflow that owns the lifecycle.

#### Scenario: Local record policy is independent of GitHub publication
- **WHEN** GitHub skills read a Work Item as source material
- **THEN** the Work Item policy remains usable without GitHub workflow rules, contract links, or publication fields
- **AND** the GitHub entries define their own remote review schema and finding states without importing the local record policy

#### Scenario: change-review publishes a new round
- **WHEN** a design or implementation review round posts to a PR that its request specified
- **THEN** it can publish the simplified reply with the required reviewed version and findings while preserving earlier rounds
- **AND** it does not invoke create, update the PR body, close work, or perform Git writes

#### Scenario: A recorded design approval is needed
- **WHEN** a workflow asks whether the PR carries a published design approval
- **THEN** the lookup reads the PR's approval events for their actual source, approved scope and revision without a separate recorder-account qualification
- **AND** a technical pass, a body edit, and the absence of a mandatory approval block are not reported as an approval record

#### Scenario: Approval reply is requested with an unknown human account
- **WHEN** the user authorizes recording an explicit instruction but their GitHub account is unknown
- **THEN** reply records source, scope, revision and posting metadata without asking whether the API login is the user
- **AND** it omits the unknown human identifier, reads back the result and preserves earlier events

#### Scenario: Apply is requested without publication
- **WHEN** the current user explicitly requests implementation but has not requested a GitHub approval reply
- **THEN** no approval reply is posted and the missing PR event is not reported as a blocker
- **AND** permission to implement does not implicitly authorize platform writes

#### Scenario: Review identity rules are held in three places
- **WHEN** the review identity and finding-state rules are compared across repo-pr, change-design-review and change-impl-review
- **THEN** the three copies are identical
