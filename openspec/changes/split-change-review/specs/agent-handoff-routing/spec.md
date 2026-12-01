# Spec Delta

## MODIFIED Requirements

### Requirement: Messages point to evidence instead of restating it
Messages sent to an agent SHALL identify the change, the round, the commit to act on, and the absolute path of the report when one exists, and MUST NOT copy or paraphrase the review report's content. A message or prompt asking a reviewer to review a round SHALL also give the loop round, the directory in which to save the report and the handoff writer, and from the second round on the absolute path of the previous review report.

#### Scenario: Repair request carries only references
- **WHEN** the hook asks the implementer to fix a `changes-required` review
- **THEN** the message names the change, round, reviewed `head`, and report path, and contains no summary of the findings

#### Scenario: Second round to an open reviewer
- **WHEN** the hook asks the open reviewer to review round 2
- **THEN** the message names the change, round 2, the handed-over commit, the report directory, the handoff writer, and the absolute path of the round 1 report
- **AND** it names the same report directory as round 1

#### Scenario: Reviewer session supplied at start
- **WHEN** the loop was started with an existing reviewer session and round 1 is routed to it by message
- **THEN** that message names the change, round 1, the handed-over commit, the report directory and the handoff writer, without relying on any earlier prompt

#### Scenario: Reviewer replaced with another tool
- **WHEN** the review role was replaced and the new reviewer is opened for round 3
- **THEN** its prompt comes from the review template with the round and commit filled in, and names the absolute path of the round 2 report even when that report lies in another worktree

#### Scenario: Previous report is missing
- **WHEN** a replaced reviewer is opened for round 3 and the round 2 report file no longer exists
- **THEN** the prompt says that the previous report is unavailable, so the reviewer reviews the round as a first round and says so in its report
