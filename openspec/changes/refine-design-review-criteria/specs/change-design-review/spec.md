## ADDED Requirements

### Requirement: Required findings explain a material design consequence
For trade-offs, risk and architectural quality, the reviewer SHALL tie each required finding to the affected design location, a concrete consequence and a checkable outcome. An unresolved choice warrants correction when it materially affects requirements, cost, risk or feasibility. The reviewer SHALL distinguish demonstrated defects from implementation preferences.

#### Scenario: One viable approach meets the constraints
- **WHEN** cost and operating ownership are settled, the selected approach meets the constraints, and all other checks pass
- **THEN** the reviewer returns a technical pass without demanding alternative designs or a comparison table

#### Scenario: Operating responsibility determines feasibility
- **WHEN** the same approach depends on customer maintenance and the otherwise complete design leaves that material responsibility undecided
- **THEN** the reviewer returns changes-required, identifies the decision and its impact, and leaves the choice to the responsible parties

#### Scenario: Authorization boundary is missing
- **WHEN** a report is restricted to project members but the design grants access to every authenticated user
- **THEN** the finding identifies the affected rule, who could read the report and the authorization outcome needed before implementation

#### Scenario: Coupled responsibilities break a contract
- **WHEN** a delivery failure overwrites the technical verdict that the review contract requires the report to retain
- **THEN** the reviewer requires independent recording of the verdict and delivery outcome and explains the failing case

#### Scenario: Structural preference has no demonstrated cost
- **WHEN** a reviewer prefers splitting a component but identifies no effect on an existing contract or known requirement
- **THEN** that preference alone does not require a revision

### Requirement: Ordinary design reviews load guidance for their actual scope
A first design review of a named Change at a clean commit delivered in chat SHALL complete the input checks, six methods and technical verdict without loading operational instructions specific to snapshots, PRs, re-review or session notification. The reviewer SHALL identify version-specific inputs before checking the design.

#### Scenario: Chat-only first review
- **WHEN** the caller names a Change at a clean commit and requests the result in chat
- **THEN** the reviewer uses the ordinary guidance, reports the version and method results, and returns the verdict in chat without consulting special delivery procedures

#### Scenario: Uncommitted design
- **WHEN** the planning artifacts being reviewed contain uncommitted edits
- **THEN** the reviewer records and verifies the snapshot under the existing version rules before claiming coverage
