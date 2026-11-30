# Spec Delta

## MODIFIED Requirements

### Requirement: Commit references identify confirmed directly addressed GitHub work
The writer skill and provider-native commit agents SHALL include confirmed GitHub Issues and PRs directly addressed by the staged work in a single `Refs: ...` line before attribution trailers. They MUST exclude background references and dependencies unless independently confirmed as directly addressed. Unknown or conflicting associations SHALL be omitted with a reported reason, without blocking an otherwise authorized commit.

#### Scenario: Only an Issue is confirmed
- **WHEN** staged work directly addresses Issue #19 in the commit repository and no PR exists
- **THEN** the message includes `Refs: #19` and no guessed PR number

#### Scenario: Issue and PR are confirmed
- **WHEN** staged work directly addresses confirmed Issue #19 and PR #20 in the commit repository
- **THEN** the message includes `Refs: #19, #20` once before the unchanged attribution trailers

#### Scenario: Multiple direct Issues share one commit
- **WHEN** the staged work directly addresses two confirmed Issues
- **THEN** both are retained without silently choosing only the first

#### Scenario: Nearby links are background only
- **WHEN** a Change references completed Issues #13 and #17 as context but directly addresses only #19
- **THEN** the commit lists only #19 unless the staged work independently establishes another direct association

#### Scenario: Association is absent or unresolved
- **WHEN** no association is confirmed or conflicting records cannot identify a direct target
- **THEN** the writer proceeds with the authorized commit without inventing a reference
- **AND** reports unavailable or conflicting associations separately

#### Scenario: Evidence is a Closes line in a pull request description
- **WHEN** the session has read a pull request description whose References contain `- Closes #19`, and the commit is made in that pull request's base repository
- **THEN** the message includes `Refs: #19` and contains no `Closes`

#### Scenario: Closes line names an Issue of another repository than the commit's
- **WHEN** the pull request's base repository is `upstream/project`, its description has `- Closes #19`, and the commit is made in the fork `me/project`
- **THEN** the message refers to that Issue by its full URL in `upstream/project`, not as `#19`

#### Scenario: Closing words in prose are background
- **WHEN** a comment the session read says "this closes #19" and no References line names Issue 19
- **THEN** the commit does not list #19 on that evidence
