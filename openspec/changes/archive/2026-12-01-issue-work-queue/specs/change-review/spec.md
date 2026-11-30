# Spec Delta

## MODIFIED Requirements

### Requirement: Review resolves a Change from the selected target
The workflow SHALL accept a Change name, GitHub Issue URL or number, and an explicit PR reference. It SHALL resolve the repository, selected Change and relevant records from their content and confirmed links. Missing or ambiguous required associations MUST be clarified or reported as blocked; unavailable optional Work Items MUST NOT prevent review.

#### Scenario: User selects a Change
- **WHEN** the user asks to review a named Change
- **THEN** the workflow reads that Change and searches confirmed associations for its PR
- **AND** it does not require an Issue or Work Item to exist

#### Scenario: User selects an Issue
- **WHEN** the user provides an Issue URL or number in an unambiguous repository
- **THEN** the workflow reads its body and relevant comments to resolve the Change, implementation context and PR
- **AND** a bare number is qualified with the confirmed repository before remote operations

#### Scenario: Required association is missing or ambiguous
- **WHEN** the Issue has no resolvable Change, the repository is unclear, or multiple plausible Changes or PRs remain
- **THEN** the workflow reports the missing selection or asks for clarification before reviewing an arbitrary target or writing remotely
- **AND** it does not invent a Change, pick the first candidate, or require restoration of optional local records

#### Scenario: Issue names its Change under References
- **WHEN** the selected Issue's References contain `- OpenSpec change: add-export`
- **THEN** the workflow resolves `add-export` from that line

#### Scenario: Issue written in the earlier format
- **WHEN** the selected Issue has an earlier-format Handoff block with `openspec-change: add-export`
- **THEN** the workflow resolves `add-export` from that block

#### Scenario: Issue only mentions a Change in passing
- **WHEN** the selected Issue mentions `add-export` in prose and states no association for it
- **THEN** the workflow does not take it as the Change and reports that the Issue has no resolvable Change

#### Scenario: Pull request names its Issue with Closes
- **WHEN** the user asks to review Issue #19 and an open pull request's References contain `- Closes #19`
- **THEN** that pull request is taken as directly addressing the Issue, the same as one that states `- Refs #19`
