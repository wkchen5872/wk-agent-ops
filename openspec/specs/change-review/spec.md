# change-review Specification

## Purpose

Let an agent review an OpenSpec Change selected directly or through a GitHub Issue or PR, produce attributable evidence for the requested purpose, and hand failed PR findings to a verified implementer for a version-aware repair and re-review cycle.

## Requirements

### Requirement: A PR review is bound to its actual implementation version
With a PR, the workflow SHALL read its actual base and head, diff, description and relevant implementation, repair and review comments, and an optional expected head. Checks SHALL identify the tested content and exclude unpublished local work from a remote-head pass. An expected-head mismatch MUST stop progression for that target, a moving head MUST NOT inherit an earlier result, and the review tool's source SHALL be kept distinct from the reviewed content.

#### Scenario: Several Changes are linked
- **WHEN** a PR links multiple plausible Changes without selecting the review target
- **THEN** the reviewer reports the ambiguity and obtains a target before reviewing
- **AND** it does not pick the first Change or infer it from a local Work Item

#### Scenario: A target is selected while another linked Change is unfinished
- **WHEN** the caller selects one Change and the PR also contains planning for another unfinished Change
- **THEN** the review evaluates the selected Change and its actual dependencies
- **AND** unrelated unfinished tasks do not become missing implementation in the selected scope

#### Scenario: Checkout is dirty or mismatched
- **WHEN** the available checkout differs from the PR head or contains unpublished changes
- **THEN** the reviewer obtains a safe matching review context or reports the version limitation
- **AND** it does not discard local work, commit it, or attribute its test results to the published head

#### Scenario: Head moves during review
- **WHEN** the PR head changes after the reviewed snapshot was selected
- **THEN** the report remains attributed to its actual reviewed revision and is marked stale
- **AND** it cannot represent that result as a pass for the new head without rechecking the affected scope

#### Scenario: Caller supplies a head different from the current PR
- **WHEN** an explicit expected head does not match the actual PR head
- **THEN** the reviewer reports the mismatch to the caller and obtains a corrected target before proceeding
- **AND** it does not silently review the latest branch revision, post the mismatch to the PR, or notify anyone

#### Scenario: A new Skill is tested against an earlier PR revision
- **WHEN** the Review Skill source is newer than or uncommitted relative to the selected target
- **THEN** the evidence separately identifies the Skill source revision or fingerprint and the actual reviewed checkout
- **AND** a dirty Skill-development checkout does not attest tests of a different published target head

### Requirement: Design review checks implementability and acceptance
Design review SHALL assess requirements, scope, interfaces, dependencies, feasibility, material risks, and executable acceptance criteria. It MUST NOT fail solely because implementation tasks are not yet complete. A technical design pass SHALL remain distinct from human design approval and implementation acceptance.

#### Scenario: Spec-only Draft PR
- **WHEN** a PR contains complete proposed artifacts but no implementation
- **THEN** design review evaluates the proposal and testability without treating unimplemented tasks as implementation failures
- **AND** pass does not authorize Apply without applicable human design approval

#### Scenario: Material acceptance gap
- **WHEN** a required external-data acceptance condition has no defined observation window or pass criterion
- **THEN** design review identifies the concrete acceptance gap with the affected requirement
- **AND** it requests a specification correction rather than inventing a runtime test result

#### Scenario: Approval has date-only precision
- **WHEN** the human approval date is known but its time is not
- **THEN** the reviewer follows the approval record format and preserves YYYY-MM-DD without fabricating a time or replacing it with recorded_at
- **AND** an honestly dated instruction is not rejected for lacking an exact time or a human GitHub account; unknown optional identifiers are omitted

#### Scenario: Approval recorder has access but lacks authorization
- **WHEN** a comment author can write the repository but the content provides no identifiable user instruction authorizing the selected design
- **THEN** repository access and a self-declared recorder name do not authorize Apply
- **AND** review and separately authorized report publication remain possible without introducing a recorder allowlist

#### Scenario: Explicit user instruction already covers implementation
- **WHEN** the current user or a traceable handoff explicitly requests implementation of the identified unchanged design
- **THEN** the workflow recognizes that instruction without requiring another approval phrase, human-account match or PR event
- **AND** it keeps the technical review verdict distinct from the instruction authorizing implementation

### Requirement: Integration separates dependency readiness from acceptance
Integration SHALL require an obtainable version of the pull request reply entry the skill publishes through, not a prior final pass from the Skill being introduced. Reviewing the upstream PR MAY serve as a real integration case. The upstream verdict and the Review Skill's own acceptance SHALL remain separate; neither an automatic pass nor an artificial defect is required to exercise the workflow.

#### Scenario: Upstream final review is deferred to the new Skill
- **WHEN** the upstream reply entry is delivered and its final review is the selected integration case
- **THEN** the Skill can be implemented and tested without pretending that upstream review has already passed
- **AND** a report about the upstream target does not certify the Review Skill's own implementation

#### Scenario: The real target has no demonstrated defect
- **WHEN** the live integration target satisfies the selected review scope
- **THEN** its report reflects that evidence without inventing a finding or changing the target to force a repair round
- **AND** deterministic repair-loop coverage uses fixtures or a separately authorized disposable target, with any untested live branch disclosed

### Requirement: Findings require evidence and stable identity
Every finding SHALL identify a concrete impact, requirement or location, evidence, severity, stable ID, and status. Blocking findings SHALL concern demonstrated defects, security or data risks, unmet requirements, or required verification gaps. Style preferences and out-of-scope extensions MUST remain nonblocking. Repeated rounds SHALL preserve finding identity and the evidence for status changes.

#### Scenario: Optional stylistic suggestion
- **WHEN** a reviewer prefers a different naming or layout but identifies no relevant defect or requirement gap
- **THEN** the suggestion does not require changes or prevent acceptance

#### Scenario: Implementer claims a fix
- **WHEN** an implementer replies that a finding has been fixed
- **THEN** the finding remains unresolved until the reviewer verifies the correction or a supported rejection
- **AND** the reviewer records the fixing revision and validation evidence when resolving it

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

### Requirement: Agent verdicts do not impersonate platform approval
The report SHALL distinguish pass, changes-required, and blocked from GitHub review events and repository merge rules. A remote report SHALL be a repo-pr reply conversation comment unless the user separately requests a platform review event the account may submit. Multiple agents sharing one account MUST NOT be described as separate platform approvers.

#### Scenario: Default report publication
- **WHEN** an authorized reviewer publishes a report without a separate request for platform approval or request changes
- **THEN** it posts a repo-pr reply that states the reviewed version and verdict
- **AND** the Agent verdict remains in the report and does not imply a required platform approval

#### Scenario: Reviewer uses the PR author's account
- **WHEN** the selected GitHub actor is the PR author
- **THEN** the agent publishes a report using an allowed form without claiming an independent platform approval
- **AND** a technical pass is not reported as satisfying required-review rules

### Requirement: Re-review verifies the new version and affected behavior
Re-review SHALL use the implementer's per-finding replies, fixing commits, test evidence, and the new version. The reviewer SHALL run the mandatory verification and verify fixes and affected behavior before updating findings and reporting a new conclusion. A previous pass MUST NOT automatically apply to changed scope; prior rounds SHALL remain traceable.

#### Scenario: New head includes a repair and a related regression
- **WHEN** a new revision fixes a reported line but changes connected behavior
- **THEN** the reviewer checks the affected behavior and records any evidenced regression
- **AND** it does not resolve the original handoff solely from the implementer's statement

### Requirement: Review execution is bounded and preserves scope
One invocation SHALL perform one review round and report the result and next action. Repeated repair rounds SHALL resume explicitly after new evidence or revision is available. Repeated disagreement without new evidence, requirement conflict, missing environment, or required future data SHALL stop progression as blocked with an owner and next action. Review SHALL not silently expand scope, poll, or merge, deploy, archive, or close work.

#### Scenario: Same disagreement has no new evidence
- **WHEN** a re-review finds the same unresolved dispute without a changed revision or new evidence
- **THEN** it records the dispute as blocked for human resolution
- **AND** it does not keep repeating automatic requests or invent additional requirements

#### Scenario: Repair passes the selected scope
- **WHEN** the reviewed revision satisfies the selected review scope with sufficient evidence
- **THEN** the reviewer reports pass for that purpose and revision, publishing it for an authorized confirmed PR unless excluded, and otherwise returning the local result
- **AND** any remaining human approval, deployment, acceptance, or closure action remains explicit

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

### Requirement: Review works with or without a PR
A PR SHALL NOT be required to review a resolved Change. Without a corresponding PR, the workflow SHALL review the selected local content and return its findings and limits directly. A confirmed no-PR result SHALL be distinguished from unavailable PR discovery. Review MUST NOT create an Issue, PR or Work Item to satisfy its entry conditions.

#### Scenario: No corresponding PR exists
- **WHEN** discovery confirms the selected Change has no PR
- **THEN** the workflow reviews and tests the local target and returns a report without GitHub publication or default implementer notification; only an explicitly requested local handoff can notify under the local-handoff requirement
- **AND** the report identifies the local version and relevant uncommitted differences

#### Scenario: PR discovery is unavailable
- **WHEN** the workflow cannot determine whether a PR exists
- **THEN** it reports discovery as unknown and can perform supported local checks with that limit stated
- **AND** it does not equate failed lookup with no PR or claim a full remote-version verification

### Requirement: OpenSpec verification is mandatory and quality extensions are optional
The workflow SHALL invoke the installed openspec-verify-change skill for a resolved, accessible Change and record its actual results. It SHALL select only available quality-review skills suitable for the target. Missing mandatory verification MUST prevent an unqualified pass; absent optional extensions MUST NOT by themselves block review or cause fabricated execution claims.

#### Scenario: Optional quality skills are available
- **WHEN** an installed ponytail-review, code-review or another review skill fits the selected target
- **THEN** the workflow invokes the suitable extension and records its checks separately from OpenSpec verification
- **AND** invocation follows the host tool's supported skill mechanism

#### Scenario: Optional extension is absent or incompatible
- **WHEN** no optional review skill is installed or a PR-specific extension cannot review a no-PR target
- **THEN** necessary verification and applicable project tests still run and the extension is reported as not executed
- **AND** the workflow does not install a plugin or pretend it ran

#### Scenario: Mandatory verification is unavailable
- **WHEN** openspec-verify-change is unavailable or its required Change artifacts cannot be accessed
- **THEN** the affected acceptance is blocked with the missing prerequisite and next action stated
- **AND** other supported review results remain reportable without substituting an invented successful verification

#### Scenario: Necessary tests cannot run
- **WHEN** required tests lack credentials, environment, or real data
- **THEN** the report identifies the missing checks and marks the affected acceptance scope blocked
- **AND** the absence of an observed bug does not become a passing result

#### Scenario: Real-data acceptance is still pending
- **WHEN** implementation checks pass but the Change requires an observation period that is not complete
- **THEN** the report distinguishes the passing checks from pending formal acceptance
- **AND** the workflow does not report the whole Change accepted, close its Issue, or mark required tasks complete

### Requirement: Review purpose controls the interpretation of evidence
The workflow SHALL determine the purpose from the request without requiring a phase argument on every invocation. Implementation acceptance SHALL assess actual implementation and required tests. Explicit design review SHALL remain supported; verifier results SHALL retain their original grading, with purpose-specific applicability explained rather than silently rewritten.

#### Scenario: User requests implementation acceptance
- **WHEN** the request asks to review, accept and test the implemented Change
- **THEN** the workflow performs implementation verification without asking for an already clear phase
- **AND** required unexecuted checks prevent a claim that full acceptance passed

#### Scenario: User requests design review
- **WHEN** the request explicitly concerns design feasibility before implementation
- **THEN** mandatory verification results are preserved and implementation-only incompleteness is explained as outside the design verdict
- **AND** design pass does not imply human approval or completed implementation

### Requirement: Review results explain evidence and retain finding identity
Each round SHALL report scope, actual reviewed version, verdict, concrete findings, executed checks and limits. Findings SHALL be actionable without private Work Item content and retain stable IDs across rounds. The workflow MUST distinguish pass, changes-required and blocked, optional suggestions, and technical review from approval, deployment or closure.

#### Scenario: Concrete defect or missing required evidence
- **WHEN** review demonstrates a defect or cannot obtain necessary verification evidence
- **THEN** the report identifies the impact, location or evidence, severity and checkable next action
- **AND** it distinguishes a demonstrated failure from a blocked check

#### Scenario: No demonstrated defect
- **WHEN** the selected scope has sufficient passing evidence and no blocking finding
- **THEN** the report gives pass only for that scope and version without filler tasks
- **AND** unavailable checks and pending external acceptance remain explicit

### Requirement: Failed PR reviews are appended through repo-pr reply
For an identified PR, remote review invocation SHALL authorize a Review reply for pass, changes-required or blocked unless local-only or another explicit restriction excludes publication. The workflow SHALL read back reports and preserve PR history. Verdict, publication and notification SHALL remain separate. Pass SHALL NOT trigger repair notification.

#### Scenario: PR review does not pass
- **WHEN** a confirmed PR receives changes-required or blocked and publication is permitted
- **THEN** repo-pr reply appends the reviewed version, findings, checks and limits using the shared frame and trailer
- **AND** the workflow reads back the specific report and does not modify the PR body or earlier comments

#### Scenario: PR review passes or publication was excluded
- **WHEN** review passes during authorized remote review, or the user explicitly requests local-only review
- **THEN** remote pass is posted and read back, while a local-only result is returned directly
- **AND** neither path exceeds the publication restriction or sends a repair notification for pass

#### Scenario: Report publication fails or is uncertain
- **WHEN** reply is denied, unavailable, times out, or cannot be confirmed by readback
- **THEN** the technical verdict remains recorded separately from publication status and the report is returned with the concrete limit
- **AND** no blind duplicate reply or notification claiming confirmed publication is sent

### Requirement: Each invocation ends after one review round
The workflow SHALL perform one bounded round. Re-review SHALL resume on explicit request with new revision or evidence, verify fixes and affected behavior, and preserve prior reports and finding IDs. It MUST NOT edit the product, stage, commit, push, merge, archive, close Issues or PRs, or wait and poll autonomously for repair.

#### Scenario: Implementer reports a fix
- **WHEN** the user requests another round after the implementer supplies fixing revision and evidence
- **THEN** the reviewer verifies the correction and affected behavior before marking the original finding Resolved
- **AND** the implementer's assertion alone does not resolve it

#### Scenario: Notification was sent
- **WHEN** a failed review has been published and its repair message sent
- **THEN** the workflow reports the completed round and next action and ends
- **AND** it does not start an automatic repair, polling or re-review loop

### Requirement: Review announces its execution mode and report destination
Before substantive checks, the workflow SHALL announce the selected Change, purpose, reviewed version, PR discovery state and intended report destination. Confirmed no PR and unknown discovery SHALL stay distinct. An informative announcement MUST NOT add an approval gate when the target and authorization are already clear.

#### Scenario: Review starts without a PR
- **WHEN** discovery confirms no corresponding PR
- **THEN** the reviewer states that this round checks local content and will return or save a local report before starting required checks

#### Scenario: Lookup is unknown
- **WHEN** the PR lookup is unavailable
- **THEN** the announcement states unknown discovery and the supported local scope without implying that no PR exists

### Requirement: Local reports preserve recoverable content evidence
Local Review reports SHALL follow existing Work Item ownership and storage rules without requiring a pre-existing Work Item or a new permanent tracker. Uncommitted content SHALL have an included-path inventory, comparison baseline, fingerprint and algorithm sufficient to verify the reviewed content. Exclusions and source-skill identity SHALL remain separate and explicit.

#### Scenario: Existing Work Item and dirty checkout
- **WHEN** the same work has a Work Item in this directory and the review includes uncommitted files
- **THEN** the report is saved under the existing local convention with staged, unstaged and untracked inclusion, baseline and content fingerprints
- **AND** another agent's report is not overwritten

#### Scenario: No local history exists
- **WHEN** no applicable Work Item exists in this checkout
- **THEN** review continues using the accessible formal artifacts and current evidence, with recording handled under existing local rules
- **AND** it does not restore records from another worktree or create a permanent registry

#### Scenario: Content moves during the round
- **WHEN** included local content changes after the reviewed snapshot is fixed
- **THEN** the report identifies its actual snapshot and the change in scope instead of declaring the new content passed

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

### Requirement: Deferred PR publication reconciles original review evidence
A later request to post a local report SHALL verify the selected PR and compare its published content with the original review evidence before claiming coverage. It SHALL preserve the original report identity, provenance and baseline. Unverified differences MUST NOT inherit an earlier pass. Publication SHALL use existing repo-pr reply and readback; creating a PR MUST NOT trigger automatic report publication.

#### Scenario: Published content matches the local evidence
- **WHEN** an authorized later publication can prove the PR head matches the reviewed scope and content
- **THEN** the reply preserves the local baseline and report identity and explains the verified mapping to the published head

#### Scenario: Published content differs
- **WHEN** the current PR includes changes not covered by the saved report
- **THEN** the workflow identifies the difference and requires a new review for a current-head verdict
- **AND** an explicitly requested historical report remains labeled with its original scope rather than becoming a pass for the new head

#### Scenario: Comparison evidence is missing
- **WHEN** the original reviewed content cannot be reconstructed or matched
- **THEN** the workflow reports the limitation and does not attest current-head acceptance from the old report

### Requirement: Final-version review narrows only with diff evidence
A review of a head produced after an earlier pass by archive, spec synchronization, or documentation updates SHALL narrow its scope only when the difference from the reviewed head is shown to be limited to moves, spec synchronization, and the matching documentation. Any semantic change in that difference SHALL receive the necessary broader verification. The report SHALL bind to the new head and leave the earlier report attributed to its own head.

#### Scenario: Difference is limited to finalization
- **WHEN** the difference between the previously reviewed head and the new head contains only archive moves, spec synchronization, and documentation updates
- **THEN** the reviewer may review the narrowed scope and reports the evidence that the difference is limited to finalization
- **AND** the earlier pass is not claimed to cover the new head

#### Scenario: Finalization includes a semantic change
- **WHEN** the same difference also changes the behavior of code or scripts
- **THEN** the reviewer runs the necessary tests and a full review of that change and lists the checks actually rerun
- **AND** it neither narrows the scope as archive-only nor reuses the earlier head's test results

### Requirement: Loop reviews are pinned to the handed-over commit
When the review target has an active handoff loop and the review is an implementation-round review, the review SHALL be bound to the `head` of the newest implement record. Before reviewing, the workflow SHALL confirm that the worktree's `HEAD` equals that commit and that the worktree has no uncommitted non-ignored changes; otherwise the result SHALL be `blocked` with the mismatch as evidence.

#### Scenario: Review starts on the handed-over commit
- **WHEN** the newest implement record names commit X and the shared worktree is clean at X
- **THEN** the review records X as the reviewed version without computing a file snapshot

#### Scenario: Worktree moved after the handoff
- **WHEN** the worktree's `HEAD` differs from the implement record's `head`
- **THEN** the review result is `blocked` and states both commits

### Requirement: Loop reviews end with a handoff record
At the end of an implementation-round review in an active loop, the workflow SHALL record the result with `handoff-write` as a `review` record carrying the verdict, the reviewed `head`, and the saved report path, after the report is saved and, when a PR is confirmed, after its publication state is known.

#### Scenario: Changes required with a PR
- **WHEN** a loop review on a confirmed PR returns `changes-required`
- **THEN** the report is posted and read back through the PR reply entry before the review record is written
- **AND** the record's `report` points to the saved local report

### Requirement: Unconfirmed publication blocks routing
In an active loop on a confirmed PR, if posting the report is denied, times out, or its readback does not match, the review record SHALL have `status: blocked`, keep the technical verdict, and state the publication state in `note`. The workflow MUST NOT resend blindly or turn the failure into a local handoff.

#### Scenario: Reply times out
- **WHEN** a loop review's technical verdict is `changes-required` and the PR reply times out without a matching readback
- **THEN** the review record is `status: blocked`, `verdict: changes-required`, and its note says publication is unconfirmed

#### Scenario: Reply is denied
- **WHEN** posting the reply is denied
- **THEN** the review record is `status: blocked` and no second posting tool is tried

### Requirement: Loop routing honours local-only and notification exclusions
Starting a loop SHALL NOT override a round's explicit instruction. A review marked local-only, or with notification excluded, SHALL save the report locally and write `status: blocked` with the reason in `note`. Local-only combined with a handoff request SHALL be treated the same until the user resolves the conflict. Only an explicit instruction to skip GitHub but hand the result to the implementer SHALL write `status: done` with the local report path.

#### Scenario: Local-only review in a loop
- **WHEN** a loop is running and the user asks for a local-only review that returns `changes-required`
- **THEN** nothing is posted, the record is `status: blocked` with local-only in its note, and the implementer receives no message

#### Scenario: Local-only with an unresolved handoff request
- **WHEN** the user asks for a local-only review and also asks to hand it over without saying whether local handoff is allowed
- **THEN** the conflict is reported, the record is `status: blocked`, and the implementer receives no message

#### Scenario: Skip GitHub but hand over locally
- **WHEN** the user explicitly says not to post to GitHub but to hand the result to the implementer
- **THEN** nothing is posted, the record is `status: done`, and its `report` is the local report path

#### Scenario: Notification excluded
- **WHEN** the user tells the reviewer not to notify anyone for this review
- **THEN** the record is `status: blocked` and its note states that notification was excluded

### Requirement: Final-version review is bound to the delivered head
A final-version review invoked by the completion workflow during PR delivery SHALL be bound to the delivered head supplied by the caller, SHALL NOT apply the implement-record pin, and SHALL NOT write a handoff record; its verdict and evidence SHALL be returned to the caller.

#### Scenario: Final review of the archive commit
- **WHEN** X passed its loop review and completion produced and pushed commit Y
- **THEN** the final-version review reviews Y without being blocked by the implement record's head X
- **AND** no `review` record is written, so the hook cannot treat it as a new pass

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
