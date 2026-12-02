## ADDED Requirements

### Requirement: Takeable queue decisions are replayable offline
The Issue skill SHALL provide a read-only local evaluator of queue observations with completeness evidence. Equivalent observations from either supported tool SHALL yield the same numeric order, list completeness, exclusions and reason counts under the existing takeability rules. Evaluation MUST NOT access the network or claim an Issue.

#### Scenario: Two eligible numbers and a bot assignment
- **WHEN** the same complete observations are supplied in different orders for eligible Issues 10 and 2 and a third assigned to a bot
- **THEN** the result lists 2 then 10 and accounts for the third as claimed

#### Scenario: Incomplete sets carry uncertainty
- **WHEN** labels lack complete coverage of the five triage labels or a blocker's state is unavailable on an otherwise eligible Issue
- **THEN** the evaluator excludes the affected Issue with unknown state or unknown dependency state respectively

#### Scenario: Interrupted outer pagination
- **WHEN** an Issue list ends without evidence of its last page
- **THEN** the known eligible Issues are reported as a partial list even when empty
- **AND** an unnamed claim cannot proceed from that list

#### Scenario: Candidate changes after evaluation
- **WHEN** the first candidate of a complete list is assigned after the observations were collected
- **THEN** the unnamed claim checks fresh eligibility before any assignment and skips the stale candidate
