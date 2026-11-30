## MODIFIED Requirements

### Requirement: Writes verify the target and operation context
Before a write, the workflow SHALL verify the full repository target, intended operation, user-authorized scope, and available evidence from the executing tool. It SHALL stop on a known conflict or denial and confirm the result at the level the kind of write requires. Read access MUST NOT imply write permission; incomplete permission metadata alone SHALL NOT require a probe write or block an otherwise authorized operation.

#### Scenario: Repository is readable but the write is denied
- **WHEN** the tool can read a repository but its token or App cannot create the requested Issue or PR
- **THEN** the workflow reports the actual denial and does not claim the write succeeded
- **AND** it does not change authentication or treat read access as write permission

#### Scenario: Permission metadata is incomplete
- **WHEN** the target and authorization are clear and there is no known denial but the native tool cannot fully preflight endpoint permissions
- **THEN** the workflow may perform the requested authorized operation, validate its response, and confirm the result at the level the kind of write requires
- **AND** it does not create extra Issues, PRs, commits, or pushes solely to probe permission

#### Scenario: The host matches but the repository does not
- **WHEN** an intended operation targets another owner or repository on the same host
- **THEN** the workflow stops before that write and reports the full target mismatch
- **AND** matching github.com alone is not accepted

#### Scenario: A fork has the same branch name
- **WHEN** base and head repositories differ and another repository contains the same head branch name or SHA
- **THEN** discovery, creation, publication, and readback verify the actual base and head repository identities and refs
- **AND** a tool unable to express the selected fork reports the limitation instead of guessing

### Requirement: Remote review records extend a shared local baseline
The review identity rules (verdict, phase, review ID, finding ID, and finding states) SHALL be held identically by the review skill and the pull request entry, reusing local review field and finding-status semantics; the review skill SHALL also hold the full review baseline and provenance. Verdict SHALL be pass, changes-required, or blocked. A review ID SHALL be assignable before publication and unique within the PR; each finding SHALL retain its origin-review ID and local finding number across later rounds.

#### Scenario: Report has not been published yet
- **WHEN** a reviewer prepares its first report before a report URL exists
- **THEN** it assigns a unique reviewer-session alias plus round identifier and uses that origin identifier for its findings
- **AND** later reports retain the original finding IDs instead of deriving them from a nonexistent or changing URL

#### Scenario: The pull request entry writes a review reply on its own
- **WHEN** repo-pr reply is invoked directly to post a first-round review or a fix reply that refers to findings
- **THEN** it applies the verdict, phase, review ID, finding ID, and finding-state rules from its own files
- **AND** those rules are identical to the ones the review skill holds

### Requirement: Execution channels preserve equivalent handoff guarantees
Issue, PR, Review, and comment operations SHALL use an available, already configured gh or GitHub MCP with explicit target and operation context. Commit and push SHALL use native Git. Shared templates, duplicate reconciliation, ownership, version evidence, and user authorization SHALL remain equivalent across execution channels without requiring a new adapter framework. Missing capability SHALL be reported honestly; installation and authentication configuration MUST NOT be changed automatically.

#### Scenario: gh is unavailable but MCP is usable
- **WHEN** an authorized operation can be performed by an available configured MCP and gh is unavailable
- **THEN** the workflow may select that MCP after verifying its own target and capability
- **AND** gh or a custom preflight script is not an additional prerequisite

#### Scenario: Neither channel can perform the operation
- **WHEN** no available configured client has the required capability or the operation is explicitly denied
- **THEN** the workflow reports the missing prerequisite or denial and stops the affected operation
- **AND** it does not install a tool, change authentication, or claim success

#### Scenario: Request is retried after uncertain remote response
- **WHEN** a write times out without a confirmed remote result
- **THEN** the workflow reconciles existing Issue, PR, review, or remote-ref state before any retry, including a retry through another channel
- **AND** an unresolved result is reported instead of blindly repeating the write

#### Scenario: Managed documentation includes a diagram
- **WHEN** the shared handoff documentation and its referenced workflow SVG change
- **THEN** reinstalling updates both managed assets while preserving unrelated project-owned files
- **AND** a copied-once diagram is not reported as an updated managed artifact

#### Scenario: Existing custom preflight is retired
- **WHEN** the new workflow is installed for a new or existing project
- **THEN** the old identity-check script is no longer installed or required by Skills, rules, or the protocol
- **AND** unrelated or locally modified project scripts and authentication configuration are preserved rather than indiscriminately deleted

#### Scenario: Both channels are usable
- **WHEN** gh and a GitHub MCP can both perform an authorized operation and no instruction names one
- **THEN** the workflow uses gh
- **AND** it considers the MCP only when gh is unavailable before the write, never after gh denied the operation or left its result uncertain

## ADDED Requirements

### Requirement: Write confirmation depends on the kind of write
The workflow SHALL confirm every write at one of two levels. Only a comment classified as an Issue progress comment, a PR Changes reply, or a PR progress reply SHALL be confirmed from the tool's own result: reported success and a returned URL naming the intended repository and parent. Every other write, including a comment that cannot be classified or that fits both levels, SHALL be read back from the platform. An unconfirmed result SHALL be reconciled against the actual state before any retry.

#### Scenario: Progress comment is confirmed from the returned URL
- **WHEN** a progress comment is posted and the tool returns a URL under the intended Issue
- **THEN** the workflow reports the comment as posted without a second read

#### Scenario: Evidence-bearing comment is read back
- **WHEN** a Review, Closure, or approval record is posted
- **THEN** the workflow reads that comment back and checks its target and content before any step that depends on it

#### Scenario: Returned result does not name the intended parent
- **WHEN** a comment write reports success but the returned URL is missing or names another repository, Issue, or pull request
- **THEN** the workflow looks up the actual comments on the intended target before reporting or retrying
- **AND** it does not resend the comment while the result is unsettled

#### Scenario: One comment serves two purposes
- **WHEN** a single comment reports fixes and also carries a Closure, a Review, or an approval record
- **THEN** the workflow reads it back as it would the evidence-bearing kind

#### Scenario: Readback of an evidence-bearing comment does not match
- **WHEN** a Review or Closure reply returns a URL under the intended pull request but the stored content differs from what was sent
- **THEN** the post is not confirmed, and no review record, ready-to-merge claim, or close that depends on it is produced

#### Scenario: Comment cannot be classified
- **WHEN** a comment is neither clearly a progress comment nor clearly a Changes reply
- **THEN** the workflow reads it back

#### Scenario: Delegated result names the level
- **WHEN** a dedicated agent reports a write as `confirmed`
- **THEN** the report also states the level that was applied, `read-back` or `returned-url`
- **AND** `confirmed` means the write passed the level that applies to its kind
