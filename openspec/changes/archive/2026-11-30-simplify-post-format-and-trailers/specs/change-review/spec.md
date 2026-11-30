# Spec Delta

## ADDED Requirements

### Requirement: Review never locates an implementer from post metadata
The workflow MUST NOT read an Issue or pull request post, including an earlier post's Author block, to identify an implementer session, and MUST NOT message a session it discovered itself. A review result SHALL reach the implementer through the published PR reply or the returned report, through the handoff hook when a loop is active, or through a session the user names.

#### Scenario: Failed PR review without a loop or a named session
- **WHEN** a confirmed PR receives `changes-required`, no loop is active, and the user named no session
- **THEN** the workflow publishes and reads back the Review reply and sends no session message
- **AND** its report gives the reply URL as the place the implementer reads the result

#### Scenario: Earlier post still carries session identifiers
- **WHEN** an implementation reply written in an earlier format contains `SESSION-ID`
- **THEN** the workflow does not use it to select or notify a session

### Requirement: Local review reports use the reply layout
A review report saved locally, inside or outside a handoff loop, SHALL use the same Review layout as a pull request reply: the reviewed version or snapshot, review ID, verdict, findings under stable IDs, Verification and Next actions, ending with the reviewer's attribution trailer. It MUST NOT require a Handoff block, an Author block or session identifiers. Fields the Work Item convention asks of a local review record SHALL be kept.

#### Scenario: Local review without a loop
- **WHEN** a no-PR review saves its report
- **THEN** the report has the snapshot baseline and fingerprint, stable finding IDs and the Work Item convention's scope fields, ends with the two trailer lines, and has no `## Author` or `SESSION-ID`

#### Scenario: Loop review saves its report
- **WHEN** a reviewer in a handoff loop saves the report its review record points to
- **THEN** the report follows the same layout and its trailer follows the shared rules for that role

#### Scenario: Local report is later posted to a PR
- **WHEN** a saved local report is posted after its version is compared with the PR head
- **THEN** it can be posted without removing session identifiers, because it has none

## MODIFIED Requirements

### Requirement: Failed PR reviews are appended through github-pr reply
For an identified PR, remote review invocation SHALL authorize a Review reply for pass, changes-required or blocked unless local-only or another explicit restriction excludes publication. The workflow SHALL read back reports and preserve PR history. Verdict, publication and notification SHALL remain separate. Pass SHALL NOT trigger repair notification.

#### Scenario: PR review does not pass
- **WHEN** a confirmed PR receives changes-required or blocked and publication is permitted
- **THEN** github-pr reply appends the reviewed version, findings, checks and limits using the shared frame and trailer
- **AND** the workflow reads back the specific report and does not modify the PR body or earlier comments

#### Scenario: PR review passes or publication was excluded
- **WHEN** review passes during authorized remote review, or the user explicitly requests local-only review
- **THEN** remote pass is posted and read back, while a local-only result is returned directly
- **AND** neither path exceeds the publication restriction or sends a repair notification for pass

#### Scenario: Report publication fails or is uncertain
- **WHEN** reply is denied, unavailable, times out, or cannot be confirmed by readback
- **THEN** the technical verdict remains recorded separately from publication status and the report is returned with the concrete limit
- **AND** no blind duplicate reply or notification claiming confirmed publication is sent

### Requirement: Explicit local repair handoff does not require a PR
Outside a handoff loop, with or without a PR, an explicit user request naming the session that receives the result SHALL permit sending one result message to that session. The message SHALL identify a report whose location is confirmed, the reviewed version, the verdict, stable findings and next action. Without a named session or a confirmed report location the workflow SHALL NOT notify. Notification exclusions SHALL remain binding, and PR publication failures MUST NOT enter this exception.

#### Scenario: User requests a local handoff
- **WHEN** the user explicitly asks to return local findings to a session they name and the report is saved
- **THEN** the workflow sends one message to that session with the report path and reviewed content evidence, recording sent separately from read or repair started

#### Scenario: User names the session for a PR review
- **WHEN** a PR review is published and read back and the user named the session that receives the result
- **THEN** the workflow sends one message with the verdict, the confirmed report URL, the PR and the reviewed head

#### Scenario: Named session and a passing result
- **WHEN** the user named a session and the review passes
- **THEN** the one message reports the pass and asks for no repair

#### Scenario: Blocked by the reviewer's own environment
- **WHEN** the user named a session and the review is blocked only because the reviewer lacks a test environment
- **THEN** the one message reports the block and its cause and asks the recipient for no repair

#### Scenario: No notification request or unverified author
- **WHEN** no handoff is requested, or the user asks to notify the implementer without naming a session
- **THEN** the workflow sends no session message and returns the report or a transferable message as applicable

#### Scenario: Named session cannot be reached
- **WHEN** no available session tool can resolve the identifier exactly as the user gave it to one session
- **THEN** the workflow returns the complete message and explains why it was not delivered
- **AND** it does not convert the identifier to another kind, create a replacement agent or claim delivery

#### Scenario: Named session together with an exclusion
- **WHEN** the same request names a session and also says not to notify anyone
- **THEN** the workflow points out the conflict, asks, and sends nothing until the user answers

#### Scenario: Named session with a bare local-only request
- **WHEN** the request asks for a local-only review and names a session without saying whether sending locally is allowed
- **THEN** the workflow points out the conflict, asks, and sends nothing until the user answers

#### Scenario: Skip GitHub but send to the named session
- **WHEN** the request explicitly says not to post to GitHub but to send the result to a named session, and the local report is saved
- **THEN** nothing is posted and the workflow sends one message with the local report path

#### Scenario: PR lookup is unknown
- **WHEN** the user named a session, did not ask to skip GitHub, the PR lookup failed so that neither a PR nor its absence is confirmed, and the local report is saved
- **THEN** the workflow sends one message with the local report path that states the PR lookup is unknown, and it does not describe the result as a no-PR review or as published

#### Scenario: Local report cannot be saved
- **WHEN** the user named a session and local delivery is allowed, but the report cannot be saved or read back
- **THEN** the workflow sends no session message, returns the report content to the user, and reports that there is no reliable report location

#### Scenario: Notification excluded and no session named
- **WHEN** the user says not to notify anyone and names no session
- **THEN** the workflow sends nothing and does not ask

#### Scenario: Restrictions or failed publication prevent sending
- **WHEN** notification is excluded or an identified PR report is denied, times out or remains unconfirmed
- **THEN** the workflow does not send a local repair handoff as a workaround

#### Scenario: Named session while a loop is active
- **WHEN** the user names a session for a Change that has an active handoff loop
- **THEN** the workflow sends no message itself and the loop requirements decide the record, its status and the routing, unchanged

### Requirement: An active loop replaces direct implementer notification
When a handoff loop is active for the reviewed Change, the workflow SHALL NOT message the implementer itself; routing to the implementer is performed by the handoff hook from the review record. Without an active loop, the workflow notifies only a session the user names.

#### Scenario: Failed review inside a loop
- **WHEN** a review with an active loop returns `changes-required` and the PR reply is confirmed
- **THEN** the workflow writes the review record and sends no session message itself

#### Scenario: Failed review without a loop
- **WHEN** no `loop.yaml` exists for the Change
- **THEN** the workflow follows the named-session requirement and otherwise sends nothing

### Requirement: PR publication may be delegated to the PR agent
The workflow SHALL be allowed to delegate its PR reply to the dedicated PR agent within the same review run, passing the full repository and PR target, the report path, the review ID, the reviewed version, and the reviewer's own tool and model. Publication evidence and readback requirements SHALL apply unchanged.

#### Scenario: Delegated reply keeps the reviewer as Author
- **WHEN** the reviewer delegates the reply to the PR agent
- **THEN** the posted reply's trailer names the reviewer's tool and model, not the PR agent's model

### Requirement: Reports use the review format and the PR reply entry
Review reports SHALL follow the review format held by the review skill and SHALL be published through the pull request reply entry, which supplies the reply frame, native-tool operation checks, optional account restrictions, provenance, and ownership rules. An available configured gh or GitHub MCP SHALL perform PR operations without a custom identity script or blob. Each round SHALL record phase, revision, scope, verdict, checks, limits, findings, Next actions, the shared trailer and verified publication results. The reviewer MUST NOT overwrite others' records or invoke PR create or publish.

#### Scenario: Publishing feedback
- **WHEN** review feedback is ready and remote publication is authorized
- **THEN** the reviewer uses the selected available tool after confirming the target, authorization, required capability, and any applicable explicit account restriction
- **AND** it does not stage, commit, push, change product code, or call the PR create or publish path

#### Scenario: Blocked review can still be reported
- **WHEN** necessary verification is blocked but the PR is identified and report publication is authorized and available
- **THEN** the reviewer publishes the blocked verdict with the known revision, missing evidence, owner, and next action
- **AND** an inability to complete verification is not silently treated as an inability to publish a report

#### Scenario: Remote publication fails
- **WHEN** a completed report cannot be posted because of tool, identity, or permission failure
- **THEN** the reviewer preserves an authorized local draft or returns the report and records publication as incomplete
- **AND** it does not fabricate a report URL or announce that remote handoff completed

#### Scenario: gh is unavailable but MCP can publish
- **WHEN** gh is unavailable but a configured MCP can perform the authorized review publication
- **THEN** the reviewer may use that MCP after its own target and operation checks
- **AND** the absence of a custom identity script or account policy does not block publication

#### Scenario: Required capability or explicit account compliance is unavailable
- **WHEN** no configured tool can publish, the write is explicitly denied, or a mandatory account restriction cannot be satisfied
- **THEN** the report remains unpublished with the concrete limitation recorded
- **AND** a different tool's login is not substituted for evidence about the selected connection

#### Scenario: Publication times out and another channel is available
- **WHEN** the first write has an unknown result
- **THEN** the reviewer reconciles the actual PR report state before retrying through any channel
- **AND** it does not duplicate the report or invent a successful URL

#### Scenario: Write reports success but readback cannot confirm it
- **WHEN** a tool returns success and a report URL but readback fails or the stored target, review ID, phase, head, or content differs
- **THEN** publication is recorded as possibly completed but unconfirmed, separately from the technical verdict
- **AND** the reviewer reconciles state before retrying and does not announce verified remote handoff

#### Scenario: A complete report is written
- **WHEN** the reviewer writes a full report, with or without a pull request
- **THEN** the complete report examples it follows are among the review skill's own references
- **AND** it does not depend on acceptance cases or on a separate format document for the report layout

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

## REMOVED Requirements

### Requirement: Implementer identity is verified from implementation Author context
**Reason**: Posts no longer record session identifiers, and a review result is read from the PR rather than pushed to a discovered session.
**Migration**: Use the handoff loop for automatic routing on one machine, or name the session to notify when invoking the review.

### Requirement: Confirmed PR feedback precedes local implementer notification
**Reason**: The workflow no longer notifies an implementer by default after a failed PR review.
**Migration**: The published Review reply is the result. Notification happens only through an active handoff loop or to a session the user names; publication must still be confirmed first.
