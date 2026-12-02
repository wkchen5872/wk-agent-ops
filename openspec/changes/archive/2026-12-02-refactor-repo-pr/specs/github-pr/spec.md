## ADDED Requirements

### Requirement: PR operations have independently readable instructions
The installed PR skill SHALL route direct and delegated callers from one entry to the requested operation. The entry SHALL state the scope of authorized side effects and completion evidence. Each route SHALL include its conditional references and remain usable without reading unrelated operations. The description and both delegated agents SHALL agree with the entry.

#### Scenario: A progress reply
- **WHEN** a caller asks to post ordinary progress on a known PR
- **THEN** the reply route needs no create, update, close or closing-eligibility guide and confirms a successful result by the returned URL naming the target PR
- **AND** a missing or mismatched URL requires reconciliation before retry

#### Scenario: A review or approval reply
- **WHEN** the requested reply contains a Review, approval record or Closure, even together with Changes
- **THEN** the reply route requires read-back of the parent and stored content; the approval reference is used for approval records

#### Scenario: Description includes a closing keyword
- **WHEN** a create or update evaluates a closing line
- **THEN** both routes use the same eligibility reference; only create may publish Git and update preserves unrelated body content

#### Scenario: Closure at merge
- **WHEN** a ready-to-merge Closure or a post-merge summary is requested
- **THEN** the reply route reaches the same reference for current eligibility or actual closing evidence, respectively; the reply does not itself close or merge anything

#### Scenario: Close a superseded PR
- **WHEN** a user authorizes closing that PR
- **THEN** the close route verifies the Closure, rechecks the PR and verifies the closed state; linked Issues and the branch remain outside that write
