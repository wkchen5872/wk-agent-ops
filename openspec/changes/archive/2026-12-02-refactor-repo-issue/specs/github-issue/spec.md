## ADDED Requirements

### Requirement: Issue operations route to their own reading group
The Issue entry SHALL expose all eight operations with their authorized effects and completion evidence. Direct and delegated callers SHALL load lifecycle or queue instructions according to the operation. The entry description SHALL agree with the confirmation level for the requested write.

#### Scenario: Reply to an Issue
- **WHEN** a caller requests an ordinary progress reply
- **THEN** update uses lifecycle instructions without loading the queue guide and confirms success from a returned URL naming the correct host, owner, repository and parent Issue
- **AND** an absent or mismatched URL requires reconciliation before any resend

#### Scenario: Release uses queue instructions
- **WHEN** a caller delegates release of a held Issue
- **THEN** queue instructions require read-back of the prepared comment on that Issue with its author and time before removal, followed by verification of the assignee change

#### Scenario: The entry selects the group
- **WHEN** the user chooses create, update or close, or chooses next, claim, release, triage or block
- **THEN** the entry points respectively to its lifecycle or queue reference, and both groups can use the entry's shared rules and the selected tool reference
