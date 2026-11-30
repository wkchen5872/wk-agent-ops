# Spec Delta

## MODIFIED Requirements

### Requirement: Work associations use one recognizable form
A new post SHALL state a confirmed OpenSpec Change as the References line `- OpenSpec change: <change-id>` and work it directly addresses as `- Refs #N`, or `- Refs <full URL>` in another repository. A pull request description MAY instead state `- Closes #N` for an Issue of its base repository, which readers SHALL treat as directly addressed. Work it waits on SHALL be listed under Dependencies with the release condition. Any other mention SHALL be background, never an association or dependency.

#### Scenario: Reader resolves a Change from a new-format Issue
- **WHEN** a workflow reads an Issue whose References contain `- OpenSpec change: add-export`
- **THEN** it takes `add-export` as that Issue's confirmed Change

#### Scenario: Prose mention is background
- **WHEN** an Issue body says it follows up on `add-export` and has no References line for it
- **THEN** no workflow treats `add-export` as that Issue's Change

#### Scenario: Dependency is not a direct association
- **WHEN** a pull request lists Issue #21 under Dependencies and `- Refs #19` under References
- **THEN** only #19 is passed on as directly addressed work

#### Scenario: Closes line is a direct association
- **WHEN** a workflow reads a pull request description whose References contain `- Closes #19`
- **THEN** it takes Issue 19 of the pull request's base repository as directly addressed work

#### Scenario: Closing words outside References are background
- **WHEN** a pull request description's prose or a comment says "Closes #19" and its References name no Issue 19
- **THEN** no workflow treats Issue 19 as directly addressed

### Requirement: Closure preserves outcome evidence before state mutation
A close operation on an Issue or PR SHALL first publish and confirm a Closure and Next actions summary, with the trailer if Agent-assisted. Closure SHALL explain outcome, scope, verification, remaining work and references, and SHALL NOT attest unperformed actions. Only then SHALL the state change run and be read back. An Issue the platform closes on a merge SHALL need no Issue Closure: the pull request's record precedes it, and the closing event behind its current closed state is its evidence.

#### Scenario: Summary succeeded but close failed
- **WHEN** Closure was confirmed but the state operation failed
- **THEN** the result preserves the summary URL and actual state, and retry reuses unchanged valid evidence

#### Scenario: Summary result is uncertain
- **WHEN** the closure comment times out or cannot be verified
- **THEN** the skill reconciles the comment before closing or posting again

#### Scenario: New work arrives before closing
- **WHEN** the target changes after summary preparation
- **THEN** the skill reconciles scope or version and publishes new closure evidence when needed

#### Scenario: Issue closed by a merge has no Issue Closure
- **WHEN** a pull request whose description names Issue #19 with `Closes` is merged and the platform closes #19
- **THEN** no Closure comment is required on #19, and the pull request's description, review record, and ready-to-merge Closure are the record of the outcome

#### Scenario: Skill-run close still posts its Closure first
- **WHEN** an Issue is closed through the Issue close operation, or a pull request through the pull request close operation
- **THEN** the Closure is published and read back before the state changes
