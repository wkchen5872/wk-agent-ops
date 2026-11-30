# github-pr Specification

## Purpose

讓 Agent 將 Work Item、OpenSpec Change、分支差異與相關對話整理成人類能理解的 PR，並用精簡回覆交接審查或修正。提供涵蓋必要發布的 create 操作，以及不變動 Git 的 update、reply、close 操作，保留正確目標、真實版本、歷史內容與逐項結果查核。

## Requirements

### Requirement: PR sources combine selected records with relevant discussion
The skill SHALL read explicitly selected Work Items, Changes, or both; otherwise it SHALL identify the current branch and related records. It SHALL always merge relevant current-session discussion and confirmed newer decisions. Missing explicit sources and ambiguous associations MUST be reported before writing, without silently substituting another source.

#### Scenario: Work Item or Change is explicitly selected
- **WHEN** the user selects a Work Item, a Change, or both
- **THEN** the skill reads the selected content and relevant discussion without borrowing unrelated branch records
- **AND** a later confirmed session decision replaces a superseded recorded value

#### Scenario: Only branch and session content exists
- **WHEN** no local tracking record is available
- **THEN** the skill can compose a PR from the actual branch changes and relevant discussion without creating a Work Item, Change, or Issue

#### Scenario: Source selection is missing or ambiguous
- **WHEN** an explicitly selected source is unreadable or several plausible records cannot be uniquely associated
- **THEN** the skill asks for the missing selection or correction before any remote write

### Requirement: PR descriptions distinguish published changes from plans
The skill SHALL inspect the actual selected PR or published base-to-head changes before describing implementation. Source documents and local discussion SHALL explain purpose but MUST NOT prove unpublished implementation, tests, deployment, or acceptance. A PR with design-only changes SHALL be describable without claiming implementation completion.

#### Scenario: Local work is newer than the PR
- **WHEN** local changes or discussion describe a fix absent from the selected remote head
- **THEN** the PR describes it as pending or unpublished, not delivered
- **AND** tests of that local work are not attributed to the published head

#### Scenario: Source contains a detailed internal work log
- **WHEN** records contain Sessions, coordinator fields, decision IDs, or grouped implementation tasks
- **THEN** the PR explains the problem, scope, design or actual changes, checkable results, and relevant open questions in its own words
- **AND** it does not paste or merely shorten the internal record layout

### Requirement: PR formatting uses a minimal frame with optional associations
PR bodies and replies SHALL explain their purpose first and include concise Next actions. New Agent-assisted descriptions and replies SHALL end with the shared trailer; pure human-direct content SHALL carry none, and update follows its own trailer rule. Confirmed work and dependency links SHALL be optional, and Work Items SHALL NOT be named. Bodies SHALL explain purpose, published changes and actual verification. Review, repair and Closure replies SHALL use corresponding shared content.

#### Scenario: PR begins without local identifiers
- **WHEN** a published branch has no associated Change or Issue
- **THEN** the description contains no empty association fields
- **AND** the body still explains the work without relying on identifiers

#### Scenario: Associations are supplied later
- **WHEN** a later update confirms a Change or directly corresponding Issue
- **THEN** the description can add those associations without creating another PR
- **AND** dependency links remain distinguishable from Issues whose work this PR addresses

#### Scenario: Description follows a newer published version
- **WHEN** an authorized update describes a newer remote head
- **THEN** changes, verification and Next actions match that published version while unrelated human notes and historical reports are preserved

### Requirement: Creating a PR includes necessary Git publication without repeated approval
A request to create a PR SHALL authorize the necessary checks, scoped commit, normal push, Draft PR creation and readback for the selected work. The workflow MUST NOT request separate approval solely because work is uncommitted, unpushed or its head branch is absent remotely. It SHALL resolve routine target and base choices from repository and session evidence and proceed when permitted.

#### Scenario: Work is uncommitted and the branch is unpublished
- **WHEN** the user requests a PR for identifiable local work with usable repository access
- **THEN** the workflow checks the work, commits the relevant changes, publishes the required branch and creates a Draft PR without another permission question
- **AND** it verifies the stored PR before reporting completion

#### Scenario: Commit exists but has not been pushed
- **WHEN** selected work is already committed but the intended head is not published
- **THEN** the workflow publishes the existing commit and creates the PR without creating a redundant commit or asking whether to push

#### Scenario: Target and base can be determined
- **WHEN** remotes, branch ancestry, existing PRs or the conversation identify the repository, head and appropriate base
- **THEN** the workflow verifies those choices and proceeds without requiring the user to repeat them
- **AND** it does not silently publish to a conflicting target

### Requirement: Necessary publication preserves unrelated work and existing Git controls
Git preparation SHALL commit only the selected PR work and preserve unrelated tracked, untracked and staged content. It SHALL use normal project checks, hooks and attribution and verify the actual push repository and ref. PR creation MUST NOT force-push, discard work, bypass hooks, manufacture empty differences or merge work as an implicit prerequisite.

#### Scenario: Checkout contains unrelated changes
- **WHEN** the intended PR files coexist with unrelated dirty or staged files
- **THEN** only identified PR changes enter the commit and unrelated file content and staging state remain intact
- **AND** a whole-worktree commit helper is not invoked blindly

#### Scenario: Required checks fail or push cannot proceed normally
- **WHEN** a necessary test or hook fails, or publication encounters a non-fast-forward conflict
- **THEN** the workflow reports the failed step and any completed stages with the real cause
- **AND** it does not bypass the check, force-push, or claim the PR was created

#### Scenario: Selected work has no real difference
- **WHEN** the selected head has no actual changes relative to the verified base
- **THEN** the workflow reports that no meaningful PR can be created
- **AND** it does not add an empty commit or placeholder file to produce one

### Requirement: Publication and PR results are verified before completion claims
The workflow SHALL verify remote base and head repositories, refs, published SHA and a nonempty comparison after necessary publication. It SHALL compose the final PR from that published content and read back its returned identifier, target, head and body. Local plans or checks MUST NOT attest unrelated remote content; design-only PRs MUST remain described as design.

#### Scenario: Publication succeeds and creation follows
- **WHEN** a selected commit is pushed successfully
- **THEN** the workflow verifies the remote SHA and actual base-to-head difference before finalizing the PR description
- **AND** the created PR readback matches the selected base, head owner, head repository, SHA and body

#### Scenario: Base is an unpublished predecessor branch
- **WHEN** a verified predecessor base is needed to isolate the selected work from unrelated earlier changes
- **THEN** the create workflow can publish that existing base ref as necessary preparation and verifies both refs
- **AND** it reports the resulting base without manufacturing new predecessor changes or requesting approval merely for the missing ref

#### Scenario: Only planning artifacts are published
- **WHEN** the selected difference contains proposal, design, specs, tasks or diagrams but no implementation
- **THEN** the PR explains the proposed behavior and actual planning checks without claiming implementation acceptance

### Requirement: Existing targets and partial results are reconciled without duplicate publication
Create SHALL return one verified existing open PR without duplicate creation or an implicit description update. Before retrying a partial or uncertain execution, it SHALL reconcile local commits, remote refs and actual PR state, reuse completed stages and report uncertainty. Authentication or permission denial SHALL stop the affected action without credential changes or blind retries through another tool.

#### Scenario: Forks contain identically named branches
- **WHEN** PR candidates have the same branch name in different head repositories
- **THEN** discovery and creation verify head owner and repository as well as base and refs before selecting a PR

#### Scenario: A matching PR already exists
- **WHEN** initial discovery finds one open PR matching the selected base and full head identity
- **THEN** create returns its URL without creating a duplicate, committing additional dirty work or rewriting the body

#### Scenario: Push succeeded but PR creation failed
- **WHEN** a previous attempt published the selected SHA but PR creation failed or timed out
- **THEN** a retry checks the remote ref and existing PRs and performs only the remaining operation
- **AND** it does not create a second commit or duplicate PR to repeat the attempt

#### Scenario: Actual authentication or permission failure
- **WHEN** commit, push or PR creation cannot proceed because the configured environment denies the operation or lacks usable authentication
- **THEN** the workflow reports the specific failed operation, completed stages and remaining work
- **AND** it does not keep asking for approval already given, alter authentication or claim that granting conversational permission repairs the credentials

### Requirement: Metadata operations do not inherit create publication side effects
Update, reply and close SHALL retain their existing operation scope and MUST NOT stage, commit or push merely because create can publish Git. They SHALL use dual session Author fields when writing applicable current content, preserve unrelated text and history, and retain existing readback and close-scope guarantees. The removed publish operation SHALL remain removed.

#### Scenario: Reviewer posts a reply from a dirty checkout
- **WHEN** github-pr reply is requested while local code changes exist
- **THEN** it appends the requested comment with both Author session fields and no Git publication
- **AND** the current posting identity remains distinct from the implementer referenced in the report

#### Scenario: Description update or close is requested
- **WHEN** the user requests only PR description changes or closure
- **THEN** the operation preserves its existing authorized scope without creating commits or pushing
- **AND** close affects only its PR, preserves branches and leaves linked Issue states unchanged

### Requirement: Update preserves unrelated content and historical records
Update SHALL read the latest description and change authorized content or confirmed associations while preserving unrelated human text, earlier replies, and approval evidence. Managed markers SHALL NOT be required for new PRs. Legacy managed content SHALL remain readable, and unclear section ownership or concurrent summary writers MUST be resolved before replacement.

#### Scenario: Plain or legacy PR contains human notes
- **WHEN** an update targets a description with human notes, with or without legacy markers
- **THEN** the authorized sections are updated and unrelated text and previous comments remain intact
- **AND** uncertain boundaries cause clarification rather than whole-body replacement

#### Scenario: Two writers claim the same summary
- **WHEN** another known writer is concurrently updating the same PR description
- **THEN** the skill obtains a single writer before modifying that shared content

### Requirement: Reply adds actionable review or fix evidence
Reply SHALL append one shared-frame Review, Changes, progress or Closure comment with Next actions. Reviews SHALL identify actual version, verdict, findings, checks and limits. Repair replies SHALL map changes to stable Finding IDs and fixing evidence. Only Reviewer verification SHALL resolve findings. Prior comments SHALL remain intact. Progress and closure content SHALL retain their distinct evidence requirements.

#### Scenario: Reviewer reports a defect
- **WHEN** an agent posts a changes-required review
- **THEN** its reply identifies the actual reviewed head and actionable items with impact, evidence or location, and a way to check the fix
- **AND** a todo list is understandable without opening the local Work Item

#### Scenario: Implementer reports fixes
- **WHEN** an implementer posts a repair reply
- **THEN** it maps each addressed finding to what changed, a fixing revision, test results, or an evidenced disagreement
- **AND** pending items remain explicit and no tests are invented

#### Scenario: Review has no findings or cannot finish
- **WHEN** review finds no demonstrated defect or required verification is unavailable
- **THEN** the reply reports pass for the checked scope or blocked with concrete limits, without manufacturing tasks or platform approval

#### Scenario: Work is paused for someone else
- **WHEN** the user asks for a reply because the pull request is being handed to another person
- **THEN** the reply states the current state, the confirmed decisions, the open questions and the published head, under no separate Checkpoint reply type

### Requirement: Closing a PR affects only confirmed corresponding Issues
Close SHALL use the shared Closure-before-state-change sequence and close only the selected PR without merging. Direct Issue links SHALL convey work association without closure authority. Linked Issues, dependencies, other PRs and branches SHALL remain unchanged. Already closed or merged PRs SHALL report actual state and receive only missing explicitly authorized summary work.

#### Scenario: PR links both task and dependency Issues
- **WHEN** close targets a PR directly addressing Issue A and depending on Issue B or another PR
- **THEN** only the selected PR is closed after its Closure summary is verified
- **AND** Issues A and B and the dependency PR remain unchanged

#### Scenario: No corresponding Issue or ambiguous relationships
- **WHEN** no corresponding Issue exists
- **THEN** close can close only the PR without creating an Issue
- **AND** uncertain optional Issue links are disclosed and remain untouched

#### Scenario: PR closure fails or Issue closure partially succeeds
- **WHEN** the summary or PR closure cannot be confirmed
- **THEN** no Issue is mutated and summary publication and PR state are reported separately
- **AND** a later invocation reconciles state and attempts only the remaining authorized work

#### Scenario: Target is already closed or merged
- **WHEN** close is requested for an already closed or merged PR
- **THEN** the skill reports its actual existing state without reopening, merging, or repeating a completed closure
- **AND** Issue closure requires its own explicit operation and authorization

### Requirement: Every operation verifies stored results and uncertain writes
The skill SHALL use configured gh or GitHub MCP with explicit host, owner, repository, target, and authorized operation. Each write SHALL be read back by its returned identifier and checked for target and content or state. Uncertain writes SHALL be reconciled before retrying, and known denial SHALL stop the affected action without credential changes or probe writes.

#### Scenario: Reply returns a URL
- **WHEN** comment creation reports success
- **THEN** the skill reads that specific comment and verifies its parent PR, repository, and stored content

#### Scenario: A create, update, reply, or close response is uncertain
- **WHEN** a write times out or readback fails
- **THEN** the skill checks the target's actual content, recent records, or state before any retry
- **AND** it reports unresolved uncertainty instead of resending through either channel

### Requirement: Shared review and approval integrations retain their meaning
The github-pr skill SHALL hold the PR description and reply templates, including approval records, and change-review SHALL use compatible presentation without changing its review criteria. Version binding, finding identity, technical verdicts, and human approval SHALL retain their evidence and authority. Authorized approval replies SHALL be independently discoverable. Recording or reading an approval SHALL NOT require a human GitHub identifier or separate recorder qualification. Whether work is authorized SHALL be decided by the workflow that owns the lifecycle, not by this capability.

#### Scenario: Local record policy is independent of GitHub publication
- **WHEN** GitHub skills read a Work Item as source material
- **THEN** the Work Item policy remains usable without GitHub workflow rules, contract links, or publication fields
- **AND** the GitHub entries define their own remote review schema and finding states without importing the local record policy

#### Scenario: change-review publishes a new round
- **WHEN** an authorized change-review round posts to a PR
- **THEN** it can publish the simplified reply with the required reviewed version and findings while preserving earlier rounds
- **AND** it does not invoke create, update the PR body, close work, or perform Git writes

#### Scenario: A recorded design approval is needed
- **WHEN** a workflow asks whether the PR carries a published design approval
- **THEN** the lookup reads the PR's approval events for their actual source, approved scope and revision without a separate recorder-account qualification
- **AND** a technical pass, a body edit, and the absence of a mandatory approval block are not reported as an approval record

#### Scenario: Approval reply is requested with an unknown human account
- **WHEN** the user authorizes recording an explicit instruction but their GitHub account is unknown
- **THEN** reply records source, scope, revision and posting metadata without asking whether the API login is the user
- **AND** it omits the unknown human identifier, reads back the result and preserves earlier events

#### Scenario: Apply is requested without publication
- **WHEN** the current user explicitly requests implementation but has not requested a GitHub approval reply
- **THEN** no approval reply is posted and the missing PR event is not reported as a blocker
- **AND** permission to implement does not implicitly authorize platform writes

### Requirement: PR closure summary distinguishes merged and abandoned changes
PR Closure SHALL state published or reviewed revision, intended or existing outcome, delivered changes, verification, unresolved findings and follow-up references. Successful implementation handoff SHALL distinguish ready-to-merge from merged. Close MUST NOT merge. A replaced or abandoned PR SHALL explain its replacement or cancellation without treating its underlying Issue as finished.

#### Scenario: Implementation awaits merge
- **WHEN** the reviewed head passes but no merge occurred
- **THEN** Closure says ready for authorized merge without claiming merged or closing the PR as a substitute

#### Scenario: Replaced proposal
- **WHEN** PR A is replaced by PR B while its Issue remains necessary
- **THEN** Closure links PR B, closes only authorized PR A and leaves the Issue open

#### Scenario: Already merged target
- **WHEN** a summary is explicitly requested after merge
- **THEN** the reply records actual merge evidence without another close or invented acceptance

### Requirement: PR creation commits retain only references known at commit time
When create needs a new scoped commit, it SHALL preserve confirmed directly addressed Issue and already-existing PR associations using the shared commit reference policy. It MUST NOT guess the new PR number, amend existing commits after creation, or create a redundant commit solely to add references. Reusing an existing PR or commit SHALL preserve existing no-extra-write and scoped-publication guarantees.

#### Scenario: New PR has only a known Issue
- **WHEN** create commits selected work for confirmed Issue #19 before the new PR exists
- **THEN** the commit includes `Refs: #19` and omits the unknown future PR number
- **AND** creating the PR later does not trigger an amend or extra commit

#### Scenario: Selected work is already committed
- **WHEN** create finds the selected work already committed without a reference now available
- **THEN** it publishes the existing commit when authorized without rewriting it to backfill metadata

#### Scenario: Existing open PR is found
- **WHEN** create discovers one matching open PR
- **THEN** it returns that PR without committing additional work or changing history to add references

#### Scenario: Mixed checkout needs a scoped commit
- **WHEN** create commits selected PR files while unrelated staged or dirty files exist
- **THEN** reference formatting applies to the scoped commit without including unrelated work or invoking a whole-worktree writer unsafely

#### Scenario: Metadata operation has no Git write
- **WHEN** update, reply or close writes GitHub metadata
- **THEN** it makes no commit or push merely to record the Issue or PR number

### Requirement: PR entry holds its own format and write checks
The github-pr skill and its own references SHALL contain everything needed to create, update, reply to, and close a pull request, including the description and reply layouts, the trailer rules, and the review identity rules those replies use. Completing an authorized operation MUST NOT require reading the workflow handoff document or another skill's files.

#### Scenario: Only the PR skill is available
- **WHEN** an agent has the github-pr skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, reply, or close with the frame, trailer, checks, and readback this capability defines
- **AND** association with existing pull requests, base and head checks, explicit account restrictions, and description update rules come from the skill's own files
- **AND** it does not stop to look for an external format document

#### Scenario: First-round review reply with only the PR skill
- **WHEN** the github-pr skill alone is used to post a first-round review reply with findings
- **THEN** the reply carries the reviewed head, a review ID assigned before publication, the verdict, the phase when it is a design review, and each finding under an `<origin-review-id>/F-NN` ID
- **AND** the agent does not read the review skill or the workflow handoff document to find those rules

#### Scenario: Re-review and fix replies keep finding identity
- **WHEN** a later reply reports fixes or a re-review of earlier findings
- **THEN** each finding keeps its original ID and the stated status follows the Open, Accepted, Rejected, and Resolved meanings
- **AND** an implementer's fix reply does not mark a finding Resolved

#### Scenario: An approval record is recorded or read
- **WHEN** a reply records a design approval or a published approval is looked up
- **THEN** the skill states that its approval-record reference is to be read for that operation
- **AND** other operations do not need that reference

#### Scenario: Another skill publishes through this entry
- **WHEN** a review or completion workflow publishes a reply, an update, or a Closure
- **THEN** it invokes this entry, which supplies the reply frame and write checks
- **AND** the calling skill does not carry a second copy of the reply layout

### Requirement: A dedicated PR agent can execute PR operations for a caller
A dedicated PR agent SHALL be available for Claude Code and Codex to perform `github-pr` operations on behalf of a calling session, following this capability's format, write checks, and readback. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates a reply
- **WHEN** a review session asks the PR agent to post a saved report as a reply on a confirmed PR
- **THEN** the agent verifies the full repository and PR target, posts once, reads the comment back, and returns its URL and publication state

### Requirement: Delegated operations keep the caller's identity
When operating for a caller, the PR agent SHALL write the trailer with the caller-supplied tool and model, and MUST NOT substitute or add its own. A missing tool SHALL stop the write and be reported. A missing model SHALL omit the model line and be reported without blocking.

#### Scenario: Caller identity is supplied
- **WHEN** a review session supplies `Claude Code` and `Claude Opus 5.5`, and the Claude PR agent runs on `claude-sonnet-4-6`
- **THEN** the reply ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: Claude Opus 5.5`
- **AND** it names neither the PR agent nor `claude-sonnet-4-6`

#### Scenario: Caller identity is missing
- **WHEN** the caller does not supply its tool
- **THEN** the agent posts nothing and returns that the tool is missing

#### Scenario: Caller model is missing
- **WHEN** the caller supplies its tool but not its model
- **THEN** the agent posts with the `Co-Authored-By` line alone and reports the omitted model line

### Requirement: PR posts have no Handoff or Author block
A new pull request description or reply MUST NOT contain a `## Handoff` or `## Author` section, the head branch, a Work Item identifier, or session identifiers. Under References, a directly addressed Issue SHALL be `- Refs #N` and a confirmed OpenSpec Change `- OpenSpec change: <change-id>`; a dependency goes under Dependencies with its release condition. Agent-assisted posts SHALL end with the shared attribution trailer.

#### Scenario: Description for a Change that addresses an Issue
- **WHEN** an agent creates a pull request for Change `add-export` that directly addresses Issue #19 in the same repository
- **THEN** the description's References contain `- OpenSpec change: add-export` and `- Refs #19`
- **AND** it has no `## Handoff` or `## Author` heading, no branch line, and ends with the two trailer lines

#### Scenario: Reply on a pull request
- **WHEN** an agent posts a Review, Changes, progress or Closure reply
- **THEN** the reply does not restate the pull request URL, branch, or Change in a Handoff block and ends with the two trailer lines

#### Scenario: Addressed Issue is in another repository
- **WHEN** the pull request directly addresses an Issue in a different repository
- **THEN** the reference is written as `Refs` followed by that Issue's full URL

#### Scenario: Description never closes an Issue by keyword
- **WHEN** the pull request directly addresses an Issue
- **THEN** the description uses `Refs` and contains no `Closes` or `Fixes` keyword for it

#### Scenario: New reply follows a legacy description
- **WHEN** a reply is added to a pull request whose description has earlier Handoff and Author blocks
- **THEN** the description is unchanged and the new reply has neither block

### Requirement: A commit made by create uses the shared trailer
When create makes a scoped commit, its message SHALL end with the attribution trailer defined by the attribution-trailers capability, including a valid repository override, after any `Refs:` line. The commit and the description written in the same run SHALL carry the same attribution lines. A root session committing for itself SHALL add no `Committed-By`.

#### Scenario: Scoped commit and description under an override
- **WHEN** create commits selected files for Issue #19 in a mixed working tree whose repository override adds `Team: platform`
- **THEN** the commit trailers are, in order, `Refs: #19`, the two attribution lines and `Team: platform`, with no `Committed-By`
- **AND** the description ends with the same three attribution lines and the unrelated files stay uncommitted

#### Scenario: Direct Issue is confirmed from a current-format post
- **WHEN** the only evidence for the work's Issue is that Issue #19's References name this Change, and Issue #21 appears only under Dependencies or in prose
- **THEN** the scoped commit has `Refs: #19` and does not list #21

#### Scenario: Direct Issue is confirmed from an earlier-format post
- **WHEN** an already read earlier-format Handoff block has `issue: <URL of #19>`
- **THEN** the scoped commit has `Refs: #19`

#### Scenario: Posts disagree about the direct Issue
- **WHEN** the posts read give conflicting direct Issues for this work
- **THEN** the commit carries no guessed reference and the conflict is reported without blocking the commit

#### Scenario: Scoped commit without an override
- **WHEN** create commits in a repository with no override file
- **THEN** the commit and the description both end with the default two lines

### Requirement: Update never converts a description's format
Update SHALL classify the description before editing. One that has a Handoff heading, an Author heading or an earlier managed marker is earlier-format: those blocks SHALL stay byte-identical and no trailer is appended. One that ends with an attribution trailer and has none of those is current-format: its trailer SHALL be replaced with the updating session's. Any other description SHALL get no trailer. Unclear boundaries MUST be asked about, never resolved by replacing the body.

#### Scenario: Description in the current format is updated
- **WHEN** an authorized update targets a description that ends with an attribution trailer and has no Handoff heading, Author heading or managed marker
- **THEN** the authorized sections and References lines are updated and the trailer at its end is replaced with the updating session's

#### Scenario: Description has only managed markers
- **WHEN** the description has the earlier managed markers but no Handoff or Author heading
- **THEN** it is treated as earlier-format: content inside the markers that the update is authorized to change is edited there, everything else is byte-identical, and no trailer is appended

#### Scenario: Plain human description
- **WHEN** the description has no Handoff heading, Author heading, managed marker or trailing trailer
- **THEN** the authorized sections are updated, a newly confirmed association is added as a References line, and no trailer is appended

#### Scenario: Description in the earlier format is updated
- **WHEN** an authorized update targets a description that has earlier Handoff and Author blocks and a human note
- **THEN** the authorized work sections are edited where they are and a newly confirmed association is added as a References line
- **AND** the Handoff block, the Author block, the human note and any approval evidence are byte-identical to before, and no trailer is appended

#### Scenario: Earlier-format boundaries are unclear
- **WHEN** the description has broken or duplicate managed markers, repeated headings, or no clear end to its Author block
- **THEN** the skill asks before editing and never replaces the whole body to convert it

#### Scenario: Completion workflow updates an earlier-format description
- **WHEN** the completion workflow calls update on a description written in the earlier format
- **THEN** the same earlier-format rules apply and the result is read back

### Requirement: Update places a new References section deterministically
When update adds an association to a description that has no References section, it SHALL add the section inside the editable region: within the earlier managed markers when they exist, otherwise the whole body. The section SHALL go immediately before whichever of these comes earliest in that region's text: a Next actions heading, an Author heading, a trailing trailer; when none exists, at the end of the region. An existing References section in the region SHALL be extended instead.

#### Scenario: Marker-only description
- **WHEN** the description is one pair of valid managed markers with no Author or Next actions heading, and a Change is newly confirmed
- **THEN** the References section is added inside the markers at their end, nothing is written outside them, the earlier content is byte-identical, and the result is read back

#### Scenario: Description with only a Goal
- **WHEN** a human-written description has only a Goal section and no trailer, and a Change is newly confirmed
- **THEN** the References section is appended at the end of the body and no trailer is added

#### Scenario: Earlier-format description with an Author block
- **WHEN** the description has no markers, a Next actions section and an Author block
- **THEN** the References section is added immediately before Next actions

#### Scenario: References already exists
- **WHEN** the editable region already has a References section
- **THEN** the new line is added to it and no second section is created

### Requirement: Finding an existing PR still checks base, head and work
Removing the branch line from posts MUST NOT loosen how an existing pull request is matched: a candidate SHALL still be confirmed by its base branch, its full head (repository, owner and branch) and its association with the work, and several candidates SHALL be listed rather than one chosen. A post's text SHALL be supporting evidence only.

#### Scenario: Same head against two bases
- **WHEN** the head branch has one open pull request into `main` and another into `release`, and the selected base is `main`
- **THEN** only the pull request into `main` is the candidate

#### Scenario: Base is not selected
- **WHEN** the same head has open pull requests into two bases and the request names no base
- **THEN** both are listed and the skill asks, choosing neither
