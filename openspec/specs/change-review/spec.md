# change-review Specification

## Purpose

Let an agent review an OpenSpec Change selected directly or through a GitHub Issue or PR, produce attributable evidence for the requested purpose, and hand failed PR findings to a verified implementer for a version-aware repair and re-review cycle.

## Requirements

### Requirement: A PR review is bound to its actual implementation version
With a specified PR outside a handoff loop round, the workflow SHALL read its actual base and head, diff, description and relevant implementation, repair and review comments, and an optional expected head. Checks SHALL identify the tested content and exclude unpublished local work from a remote-head pass. An expected-head mismatch MUST stop progression for that target, a moving head MUST NOT inherit an earlier result, and the review tool's source SHALL be kept distinct from the reviewed content.

#### Scenario: Several Changes are linked
- **WHEN** a specified PR carries planning for several Changes and neither the request nor the automatic selection rules determine the Change
- **THEN** the reviewer reports the ambiguity and obtains a target before reviewing
- **AND** it does not pick the first Change or infer it from the PR's content or a local Work Item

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
Review reports SHALL follow the format held by the review skill that wrote them. For a pull request specified outside a handoff loop round the report SHALL be published through the pull request reply entry, which supplies the frame, operation checks, account restrictions and ownership rules; a configured gh or GitHub MCP SHALL perform PR operations. Each round SHALL record phase, revision, scope, verdict, checks, limits, findings, Next actions, the shared trailer and publication results. The reviewer MUST NOT overwrite others' records or invoke PR create or publish.

#### Scenario: Publishing feedback
- **WHEN** review feedback is ready and the request specifies a pull request
- **THEN** the reviewer uses the selected available tool after confirming the target, authorization, required capability, and any applicable explicit account restriction
- **AND** it does not stage, commit, push, change product code, or call the PR create or publish path

#### Scenario: Blocked review can still be reported
- **WHEN** necessary verification is blocked but the specified PR is identified and report publication is available
- **THEN** the reviewer publishes the blocked verdict with the known revision, missing evidence, owner, and next action
- **AND** an inability to complete verification is not silently treated as an inability to publish a report

#### Scenario: Remote publication fails
- **WHEN** a completed report cannot be posted because of tool, identity, or permission failure
- **THEN** the reviewer returns the report in its reply and records publication as incomplete
- **AND** it does not fabricate a report URL, write the report to an unspecified location, or announce that remote handoff completed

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
- **THEN** the complete report examples it follows are among that review skill's own references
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
Re-review SHALL use the author's per-finding replies, fixing commits or revised artifacts, test evidence, and the new version. The reviewer SHALL run the checks its phase requires and verify fixes and affected behavior before updating findings and reporting a new conclusion. Content added or rewritten since the previous round SHALL be reviewed with the same methods as a first round. A previous pass MUST NOT automatically apply to changed scope; prior rounds SHALL remain traceable.

#### Scenario: New head includes a repair and a related regression
- **WHEN** a new revision fixes a reported line but changes connected behavior
- **THEN** the reviewer checks the affected behavior and records any evidenced regression
- **AND** it does not resolve the original handoff solely from the author's statement

#### Scenario: A fix adds a new rule
- **WHEN** a revision resolves a finding by adding a rule or a code path that the previous round never saw
- **THEN** the reviewer applies its phase's first-round methods to that rule or path, in addition to confirming the original finding
- **AND** a defect in the added content is reported in this round

#### Scenario: Unchanged inputs
- **WHEN** a re-review can show by comparison that an input is unchanged since the previous round
- **THEN** the earlier result for that input may be reused with the comparison stated as the reason

### Requirement: Review execution is bounded and preserves scope
One invocation SHALL perform one review round and report the result and next action. Repeated repair rounds SHALL resume explicitly after new evidence or revision is available. Repeated disagreement without new evidence, requirement conflict, missing environment, or required future data SHALL stop progression as blocked with an owner and next action. Review SHALL not silently expand scope, poll, or merge, deploy, archive, or close work.

#### Scenario: Same disagreement has no new evidence
- **WHEN** a re-review finds the same unresolved dispute without a changed revision or new evidence
- **THEN** it records the dispute as blocked for human resolution
- **AND** it does not keep repeating automatic requests or invent additional requirements

#### Scenario: Repair passes the selected scope
- **WHEN** the reviewed revision satisfies the selected review scope with sufficient evidence
- **THEN** the reviewer reports pass for that purpose and revision and delivers it to the destinations the request specified, or in the reply when none was specified
- **AND** any remaining human approval, deployment, acceptance, or closure action remains explicit

### Requirement: OpenSpec verification is mandatory and quality extensions are optional
An implementation review of an active Change SHALL invoke openspec-verify-change and record its actual results; a design review SHALL NOT, and neither does a review performed after the Change is archived. Quality-review skills are optional: the reviewer decides whether one fits, and none is a fixed step. Missing mandatory verification MUST prevent an unqualified implementation pass; absent optional extensions MUST NOT block review or cause fabricated execution claims.

#### Scenario: Optional quality skills are available
- **WHEN** an installed ponytail-review, code-review or another review skill fits the selected target
- **THEN** the reviewer may invoke it and records its checks separately from OpenSpec verification
- **AND** a review that does not invoke it is still complete, and invocation follows the host tool's supported skill mechanism

#### Scenario: Optional extension is absent or incompatible
- **WHEN** no optional review skill is installed or an extension cannot review the selected target
- **THEN** necessary verification and applicable project tests still run and the extension is reported as not executed
- **AND** the workflow does not install a plugin or pretend it ran

#### Scenario: Mandatory verification is unavailable
- **WHEN** an implementation review of an active Change finds openspec-verify-change unavailable or its required Change artifacts inaccessible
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
For a PR the request specifies outside a handoff loop round, a review SHALL post a Review reply for pass, changes-required or blocked. The workflow SHALL read back reports and preserve PR history. Verdict, publication and notification SHALL remain separate. Pass SHALL NOT trigger repair notification.

#### Scenario: PR review does not pass
- **WHEN** a specified PR receives changes-required or blocked
- **THEN** repo-pr reply appends the reviewed version, findings, checks and limits using the shared frame and trailer
- **AND** the workflow reads back the specific report and does not modify the PR body or earlier comments

#### Scenario: PR review passes or publication was excluded
- **WHEN** review passes with a specified PR, or the request specifies no PR
- **THEN** the pass is posted to the specified PR and read back, while a review without a specified PR posts nothing
- **AND** neither path sends a repair notification for pass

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
When a review is launched as an implementation round of a handoff loop, it SHALL be bound to the handed-over commit named by its instruction. Before reviewing, the workflow SHALL confirm that the worktree's `HEAD` equals that commit and that the worktree has no uncommitted non-ignored changes; otherwise the result SHALL be `blocked` with the mismatch as evidence.

#### Scenario: Review starts on the handed-over commit
- **WHEN** the instruction names commit X and the worktree is clean at X
- **THEN** the review records X as the reviewed version without computing a file snapshot

#### Scenario: Worktree moved after the handoff
- **WHEN** the worktree's `HEAD` differs from the commit the instruction names
- **THEN** the review result is `blocked` and states both commits

### Requirement: Final-version review is bound to the delivered head
A final-version review invoked by the completion workflow during PR delivery SHALL be bound to the delivered head supplied by the caller, SHALL NOT apply the implement-record pin, and SHALL NOT write a handoff record; its verdict and evidence SHALL be returned to the caller.

#### Scenario: Final review of the archive commit
- **WHEN** X passed its loop review and completion produced and pushed commit Y
- **THEN** the final-version review reviews Y without being blocked by the implement record's head X
- **AND** no `review` record is written, so the hook cannot treat it as a new pass

### Requirement: An active loop replaces direct implementer notification
In a review launched as a handoff loop round, the workflow SHALL NOT message the implementer itself; routing to the implementer is performed by the handoff hook from the review record. Outside a loop round, the workflow sends a result only to a session the request specifies.

#### Scenario: Failed review inside a loop
- **WHEN** a loop round review returns `changes-required`
- **THEN** the workflow writes the review record and sends no session message itself

#### Scenario: Failed review without a loop
- **WHEN** a review was not launched as a loop round
- **THEN** it sends the result to a session only when the request specifies one, and otherwise sends nothing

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

### Requirement: The reviewed Change is specified or unambiguous
The request SHALL name the Change to review. Without a named Change, a review SHALL select one only when exactly one active Change exists, or, for an implementation review, when the current branch carries the name of an active Change as created with it. In every other case the review SHALL stop and ask which Change to review. It MUST NOT derive the Change from an Issue or pull request post, a title, or a Work Item.

#### Scenario: Change is named
- **WHEN** the request names the Change `add-export`
- **THEN** the review reads that Change and reviews it without consulting any Issue, pull request or Work Item to confirm the choice

#### Scenario: One active Change and none named
- **WHEN** the request names no Change and exactly one active Change exists
- **THEN** the review selects it and states in its opening announcement that it was selected because it is the only active Change

#### Scenario: Implementation review on the Change's branch
- **WHEN** an implementation review names no Change, three active Changes exist, and the current branch is `feature/add-export` where `add-export` is one of them
- **THEN** the review selects `add-export` and states that it was taken from the branch name

#### Scenario: Design review with several active Changes
- **WHEN** a design review names no Change and two active Changes exist
- **THEN** the review asks which Change to review and performs no check until it is answered
- **AND** it does not use the branch name to choose

#### Scenario: Only an Issue or pull request is given
- **WHEN** the request gives pull request #12 and names no Change, and neither automatic rule selects one
- **THEN** the review asks which Change to review
- **AND** it does not read the pull request's References or files to pick one

### Requirement: Sources and destinations come from the request
A review SHALL read a pull request only when the request specifies it, and SHALL deliver its report only to the destinations the request specifies: a pull request, a Work Item or file path, a session, or a handoff record. A specified pull request is also the version to review: the review reviews that pull request's head. It MUST NOT look for a pull request, a Work Item or a session on its own, and MUST NOT create an Issue, pull request or Work Item to make a review or a delivery possible.

#### Scenario: Pull request specified
- **WHEN** the request specifies pull request #12
- **THEN** the review reads that pull request, reviews its head, and posts the report to it through the pull request reply entry, reading it back

#### Scenario: Pull request specified together with a different version
- **WHEN** the request specifies pull request #12 and also asks to review a commit that is not its head, or uncommitted local content
- **THEN** the review points out that the two do not match and asks which one to review, performing no check and posting nothing until it is answered

#### Scenario: Work Item or path specified
- **WHEN** the request specifies a Work Item or a file path for the report
- **THEN** the report is written there and no other location is written
- **AND** another reviewer's report at that location is not overwritten

#### Scenario: Session specified
- **WHEN** the request specifies a session to receive the result
- **THEN** the review sends the result to that session using the identifier exactly as given

#### Scenario: Specified directory does not exist yet
- **WHEN** the request specifies a report path whose directory does not exist
- **THEN** the review creates that directory and writes only the report file in it
- **AND** it creates no Work Item record such as a README, context or decisions file

#### Scenario: Several destinations specified
- **WHEN** the request specifies a Work Item and a session
- **THEN** the report is written to the Work Item and the result is sent to the session, each reported separately

#### Scenario: Nothing specified
- **WHEN** the request specifies no destination
- **THEN** the complete report is delivered in the reply only
- **AND** no pull request lookup, file write or session message is performed

#### Scenario: Pull request exists but was not specified
- **WHEN** the reviewed branch has an open pull request and the request specifies none
- **THEN** the review neither reads nor posts to that pull request

### Requirement: Pull request rules apply only outside a loop round
Every rule about reading, reviewing or posting to a pull request SHALL apply only to a review that is not a handoff loop round. A loop round SHALL NOT read or post to a pull request, even when its instruction names one.

#### Scenario: Loop round instruction names a pull request
- **WHEN** a review launched as a handoff loop round for commit X receives an instruction that also names pull request #12
- **THEN** the review reviews X, neither reads nor posts to pull request #12, saves its report where the instruction names, and states in the report that the pull request was not used

#### Scenario: Final-version review at completion
- **WHEN** the completion workflow requests a final-version review and specifies the pull request
- **THEN** the review is not a loop round, so it reads that pull request and posts its report to it

### Requirement: A failed delivery is reported and not rerouted
When a specified destination cannot be written, reached or confirmed, the review SHALL report that destination's failure with the concrete cause and SHALL keep the complete report available in its reply. It MUST NOT deliver to a destination the request did not specify as a substitute, and the technical verdict SHALL stay separate from the delivery result.

#### Scenario: Pull request write is denied
- **WHEN** the request specifies pull request #12 and the reply is denied
- **THEN** the review reports the denial, returns the complete report in its reply, and writes no local file as a substitute

#### Scenario: Session cannot be resolved
- **WHEN** no available session tool resolves the specified identifier to exactly one session
- **THEN** the review reports that the result was not delivered and why, and returns the complete message in its reply
- **AND** it does not convert the identifier to another kind or pick a different session

#### Scenario: One of two destinations fails
- **WHEN** the request specifies a file path and a session, the file is written and the session cannot be reached
- **THEN** the review reports the written path and the undelivered session separately and does not retry through another channel

### Requirement: Review announces what it will review and where the report goes
Before its checks, a review SHALL state the Change and how it was determined, the phase, the version it will review, the pull request it will read if one was specified outside a loop round, and the destinations specified for the report. The announcement MUST NOT add an approval gate when the target is already clear.

#### Scenario: Named Change with a specified path
- **WHEN** the request names the Change and a report path
- **THEN** the announcement lists the Change as named, the phase, the version and that path, and the review continues without waiting

#### Scenario: No destination specified
- **WHEN** the request specifies no destination
- **THEN** the announcement states that the report will be delivered in the reply only

### Requirement: Uncommitted content is reviewed as a recorded snapshot
When the reviewed content includes uncommitted files, the report SHALL record the comparison baseline, the included staged, unstaged and untracked paths, the excluded paths, and a fingerprint with its algorithm sufficient to verify the reviewed bytes. Before the report is finished the fingerprints SHALL be taken again, and content that moved during the round MUST NOT be reported as passed. The review skill's own source identity SHALL be kept separate from the reviewed content.

#### Scenario: Design artifacts are untracked
- **WHEN** a design review covers artifacts that are not yet committed
- **THEN** the report lists the baseline commit, each included file with its fingerprint, and one digest over the list

#### Scenario: Content moves during the round
- **WHEN** an included file changes after the snapshot is fixed
- **THEN** the report names the snapshot actually checked and the file that changed, and does not declare the changed content passed

#### Scenario: Content is a clean commit
- **WHEN** the reviewed content is a commit and the checkout is clean at it
- **THEN** the commit identifies the reviewed version and no file fingerprint is computed

### Requirement: Findings are written to be fixed in one round
A finding that is an instance of a class of problem SHALL list every affected location the reviewer found for that class. Its completion criteria SHALL be a list the author can check item by item before resubmitting. Its guidance SHALL state the result to reach and MUST NOT supply replacement rule text or code unless the reviewer has checked that text against the counterexamples in the same report.

#### Scenario: A premise is missing from several scenarios
- **WHEN** three scenarios lack the same precondition and the reviewer demonstrates the defect on one
- **THEN** the finding names all three scenarios and its completion criteria list each one

#### Scenario: Completion criteria are checkable
- **WHEN** a finding requires a change to a rule and to the cases that exercise it
- **THEN** its completion criteria are separate items, each stating a location or case and the result expected there

#### Scenario: Reviewer proposes replacement text
- **WHEN** a finding includes a proposed rule wording
- **THEN** the report shows that wording evaluated against each counterexample the finding raised

### Requirement: A loop round saves its report and writes a handoff record
A review launched as a handoff loop round SHALL save its report in the directory its instruction names, then record the result with `handoff-write` as a `review` record carrying the verdict, the reviewed `head` and the saved report's path. A loop round SHALL NOT read or post to a pull request. When the report cannot be saved, no review record SHALL be written.

#### Scenario: Changes required in a loop round
- **WHEN** a loop round returns `changes-required` and its instruction names the report directory
- **THEN** the report is saved in that directory and the review record's `report` is that path
- **AND** nothing is posted to any pull request

#### Scenario: Report cannot be saved
- **WHEN** a loop round's report cannot be written to the directory its instruction names
- **THEN** no review record is written, the review reports the failed write and its cause, and the complete report is returned in the reply
- **AND** it writes the report to no other location

#### Scenario: Passing round with pending final acceptance
- **WHEN** a loop round's verdict is `pass` and tasks remain pending final acceptance
- **THEN** the review record is written with `verdict: pass` and the saved report lists the pending tasks

#### Scenario: Branch has an open pull request
- **WHEN** a loop round reviews commit X and the branch has an open pull request
- **THEN** the round neither reads nor posts to that pull request, and the review record is written as usual
