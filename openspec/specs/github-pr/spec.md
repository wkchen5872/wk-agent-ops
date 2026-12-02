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
Update, reply and close SHALL retain their existing operation scope and MUST NOT stage, commit or push merely because create can publish Git. They SHALL end applicable current content with the shared trailer, preserve unrelated text and history, and retain their write-confirmation and close-scope guarantees. The removed publish operation SHALL remain removed.

#### Scenario: Reviewer posts a reply from a dirty checkout
- **WHEN** repo-pr reply is requested while local code changes exist
- **THEN** it appends the requested comment with the shared trailer and no Git publication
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
Close SHALL use the shared Closure-before-state-change sequence and close only the selected PR without merging. Closing without merging MUST NOT close any Issue, including one the description names with `Closes`, and the Closure SHALL say such Issues stay open. Linked Issues, dependencies, other PRs and branches SHALL remain unchanged. Already closed or merged PRs SHALL report actual state and receive only missing explicitly authorized summary work.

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
- **AND** an Issue that a merge did not close requires its own explicit close operation and authorization

#### Scenario: Abandoned PR named an Issue with Closes
- **WHEN** close targets an unmerged PR whose description has `- Closes #19`
- **THEN** only the PR is closed, Issue #19 stays open, and the Closure says #19 was not closed

### Requirement: Every operation verifies stored results and uncertain writes
The skill SHALL use the tool selected by the shared tool order with explicit host, owner, repository, target, and authorized operation. Each write SHALL be confirmed at the level its kind requires: read back by its returned identifier and checked for target and content or state, or, for a Changes or progress reply, confirmed from the returned result. Uncertain writes SHALL be reconciled before retrying, and known denial SHALL stop the affected action without credential changes or probe writes.

#### Scenario: Reply returns a URL
- **WHEN** comment creation reports success for a Review, Closure, or approval reply
- **THEN** the skill reads that specific comment and verifies its parent PR, repository, and stored content

#### Scenario: A create, update, reply, or close response is uncertain
- **WHEN** a write times out or readback fails
- **THEN** the skill checks the target's actual content, recent records, or state before any retry
- **AND** it reports unresolved uncertainty instead of resending through either channel

#### Scenario: Changes or progress reply returns a URL
- **WHEN** comment creation reports success for a Changes or progress reply and returns its URL
- **THEN** the skill confirms that the URL names the target host, owner, repository, and pull request, and reports the URL without fetching the comment again

#### Scenario: Returned reply URL names another target
- **WHEN** the tool reports success for a Changes or progress reply but returns no URL, or a URL whose host, owner, repository, or pull request number differs from the target
- **THEN** the skill treats the result as uncertain and looks up the pull request's actual comments before reporting or retrying

#### Scenario: Reply kind is unclear
- **WHEN** a reply cannot be classified as a Changes or progress reply
- **THEN** the skill reads it back as it would a Review reply

#### Scenario: Reply serves two purposes
- **WHEN** one reply reports fixes and also carries a Review, a Closure, or an approval record
- **THEN** the skill reads it back, because the stricter level applies

### Requirement: Shared review and approval integrations retain their meaning
The repo-pr skill SHALL hold the PR description and reply templates, including approval records, and the two review skills SHALL use compatible presentation without changing their criteria. Version binding, finding identity, technical verdicts and human approval SHALL retain their evidence and authority. Approval replies SHALL be independently discoverable and SHALL NOT require a human GitHub identifier or recorder qualification. Whether work is authorized SHALL be decided by the workflow that owns the lifecycle.

#### Scenario: Local record policy is independent of GitHub publication
- **WHEN** GitHub skills read a Work Item as source material
- **THEN** the Work Item policy remains usable without GitHub workflow rules, contract links, or publication fields
- **AND** the GitHub entries define their own remote review schema and finding states without importing the local record policy

#### Scenario: change-review publishes a new round
- **WHEN** a design or implementation review round posts to a PR that its request specified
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

#### Scenario: Review identity rules are held in three places
- **WHEN** the review identity and finding-state rules are compared across repo-pr, change-design-review and change-impl-review
- **THEN** the three copies are identical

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
The repo-pr skill and its own references SHALL contain everything needed to create, update, reply to, and close a pull request, including the description and reply layouts, the trailer rules, the review identity rules those replies use, the target resolver, the tool order, and one reference per supported tool. Completing an authorized operation MUST NOT require reading the workflow handoff document or another skill's files.

#### Scenario: Only the PR skill is available
- **WHEN** an agent has the repo-pr skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, reply, or close with the frame, trailer, checks, and write confirmation this capability defines
- **AND** association with existing pull requests, base and head checks, explicit account restrictions, and description update rules come from the skill's own files
- **AND** it does not stop to look for an external format document

#### Scenario: First-round review reply with only the PR skill
- **WHEN** the repo-pr skill alone is used to post a first-round review reply with findings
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

#### Scenario: The tool reference is read once the tool is chosen
- **WHEN** the skill has selected its tool for an operation
- **THEN** it reads the reference for that tool, which is one of the skill's own files, and no reference for another tool

### Requirement: A dedicated PR agent can execute PR operations for a caller
A dedicated PR agent named `repo-pr-agent` SHALL be available for Claude Code and Codex to perform `repo-pr` operations on behalf of a calling session, following this capability's format, write checks, and write confirmation. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates a reply
- **WHEN** a review session asks the PR agent to post a saved report as a reply on a confirmed PR
- **THEN** the agent verifies the full repository and PR target, posts once, reads the comment back, and returns its URL and publication state
- **AND** its result is `confirmed` with the level `read-back`

#### Scenario: Caller needs the reply as evidence
- **WHEN** a caller will base a review record, a ready-to-merge claim, or a close on a delegated reply
- **THEN** it accepts the reply as that evidence only when the agent's result is `confirmed` and states the level `read-back`
- **AND** a result that is `confirmed` at the level `returned-url` is not treated as that evidence

### Requirement: PR posts have no Handoff or Author block
A new pull request description or reply MUST NOT contain a `## Handoff` or `## Author` section, the head branch, a Work Item identifier, or session identifiers. Under References, a directly addressed Issue SHALL be one line, `- Refs #N` or, in a description that qualifies, `- Closes #N`, and a confirmed OpenSpec Change `- OpenSpec change: <change-id>`; a dependency goes under Dependencies with its release condition. Agent-assisted posts SHALL end with the shared attribution trailer.

#### Scenario: Description for a Change that addresses an Issue
- **WHEN** an agent creates a pull request for Change `add-export` that directly addresses Issue #19 in the same repository
- **THEN** the description's References contain `- OpenSpec change: add-export` and exactly one line for Issue 19, `- Refs #19` or `- Closes #19` as the closing eligibility decides
- **AND** it has no `## Handoff` or `## Author` heading, no branch line, and ends with the two trailer lines

#### Scenario: Reply on a pull request
- **WHEN** an agent posts a Review, Changes, progress or Closure reply
- **THEN** the reply does not restate the pull request URL, branch, or Change in a Handoff block and ends with the two trailer lines

#### Scenario: Addressed Issue is in another repository
- **WHEN** the pull request directly addresses an Issue in a different repository
- **THEN** the reference is written as `Refs` followed by that Issue's full URL

#### Scenario: Description never closes an Issue by keyword
- **WHEN** the pull request directly addresses an Issue that does not qualify for closing on merge
- **THEN** the description uses `Refs` and contains no `Closes` or `Fixes` keyword for it
- **AND** no description uses `Fixes` or `Resolves` for any Issue

#### Scenario: New reply follows a legacy description
- **WHEN** a reply is added to a pull request whose description has earlier Handoff and Author blocks
- **THEN** the description is unchanged and the new reply has neither block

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

### Requirement: PR operations take their base repository from the resolved target
The skill SHALL obtain the base repository for create, update, reply, and close from the shared target resolution when the request does not name one, and MUST NOT require the user to state a repository that local git configuration already identifies. A pull request named by full URL SHALL fix the target by that URL. The head repository SHALL still be established from where the head branch is published, and the base and head checks for forks SHALL apply unchanged.

#### Scenario: Create without a named repository
- **WHEN** the user asks to open a PR in a checkout whose remotes identify one repository and whose only push destination is that same repository
- **THEN** the skill uses that repository as both base and head without asking which repository is meant

#### Scenario: Fork with a recorded default
- **WHEN** the checkout has a fork remote and a parent remote, and the parent is the recorded default repository
- **THEN** the skill uses the parent as the base and the remote the head branch is published to as the head
- **AND** it verifies both repository identities before creating and when reading the result back

#### Scenario: Fork without a recorded default
- **WHEN** the checkout has remotes for two different repositories and no default is recorded or stated
- **THEN** the skill lists the candidates and asks which is the base before any remote call or push

### Requirement: Create confirms every push destination before it commits or pushes
Before create stages, commits, or pushes, the skill SHALL establish every destination git would actually push the head branch to, and SHALL proceed only when there is exactly one, its host is confirmed, and it is the resolved base or a repository the user named as the head in this task. The location its existence check and readback will read SHALL be confirmed on its own and be that same repository; otherwise the skill SHALL stop. The skill MUST NOT change remote configuration to get past this.

#### Scenario: Remote pushes somewhere else
- **WHEN** the only remote is read from `acme/widgets` but pushes to `me/widgets`, and nothing confirms `me/widgets` as the head
- **THEN** the skill reports both repositories and asks before any commit or push

#### Scenario: Remote has two push destinations
- **WHEN** the remote the head branch would be pushed to has push URLs for two repositories
- **THEN** the skill stops before any commit or push and reports both destinations
- **AND** it does not push to one of them and describe the result as published

#### Scenario: Confirmed fork head
- **WHEN** the user states that the head is their fork `me/widgets` and the push remote's single destination is `me/widgets`
- **THEN** the skill pushes there and verifies the remote head as before

#### Scenario: Remote has two URLs and no push URL
- **WHEN** the remote the head branch would be pushed to has two URLs for different repositories and no push URL of its own
- **THEN** the skill keeps the first as the base, reports both push destinations, and stops before any stage, commit, or push

#### Scenario: Push destination cannot be confirmed
- **WHEN** the single push destination is reached through an SSH host the resolver reports as unconfirmed
- **THEN** the skill asks which repository it is and performs no commit or push until answered

#### Scenario: Remote is read from the base and pushes to the confirmed fork
- **WHEN** the user confirms their fork as the head, and the chosen remote is read from the base while its single push destination is the fork
- **THEN** the skill checks whether the head ref already exists, pushes, and reads the published commit back at the fork
- **AND** the create succeeds with the fork as head and the resolved repository as base

#### Scenario: Only the base holds a ref of the same name and commit
- **WHEN** the base repository has a branch with the head branch's name and commit, and the fork does not have it yet
- **THEN** the skill does not report the head as already published, and reads the fork back after pushing

#### Scenario: Predecessor base branch is published
- **WHEN** create needs to publish an existing predecessor base branch that is not on the remote yet
- **THEN** the skill confirms the base destination the same way and reads that branch back at the base repository

#### Scenario: Passing the push URL directly would be rewritten
- **WHEN** the remote has an explicit push URL for the confirmed fork and a push-only URL rewrite would send that same URL, given directly to git, to another repository
- **THEN** the skill pushes through the remote, whose reported destination is the fork, and the commit arrives at the fork and nowhere else

#### Scenario: Push-only rewrite on a remote with one URL
- **WHEN** the remote has one URL and no push URL of its own, and a push-only URL rewrite sends pushes to another repository
- **THEN** the skill treats that other repository as the push destination and stops before any stage, commit, or push unless it is the confirmed head

#### Scenario: Read and write cannot be shown to reach the same repository
- **WHEN** the address the skill would read the head ref from resolves, after git's URL rewrites, to a repository other than the verified push destination
- **THEN** the skill stops before any stage, commit, or push and reports both repositories

#### Scenario: Read side has the same name but an unconfirmed host
- **WHEN** the push destination is confirmed over HTTPS, and the location git would read it from is the same host, owner, and repository by name but over an SSH connection whose host cannot be confirmed
- **THEN** the skill asks before going on and performs no remote read, stage, commit, or push until answered

#### Scenario: Predecessor base read side is unconfirmed
- **WHEN** a predecessor base branch must be published and the location git would read the base destination from cannot be confirmed
- **THEN** the skill stops before any remote read, stage, commit, or push

### Requirement: Closes requires evidence that the merge resolves the Issue
A description SHALL name a confirmed directly addressed Issue with `- Closes #N` only when the published work includes implementation and evidence shows it completes the Issue's whole scope: every acceptance criterion of the Issue matches a published change and its verification, or the user confirms that the work completes the Issue. A request to use the closing form, or a lack of mentioned remaining work, MUST NOT count as that evidence. An Issue requiring acceptance after merge MUST be `Refs`.

#### Scenario: PR resolves its Issue
- **WHEN** create publishes implementation for confirmed Issue #19, whose three acceptance criteria each match a published change with a passing verification, and the other conditions hold
- **THEN** the description's References contain `- Closes #19` and no `- Refs #19`

#### Scenario: Design-only pull request
- **WHEN** create publishes a pull request that contains only the design for Issue #19
- **THEN** the description contains `- Refs #19`

#### Scenario: Evidence of full coverage is missing
- **WHEN** Issue #19 has no checkable acceptance criteria and the user did not say the pull request completes it
- **THEN** the description contains `- Refs #19` and the report says which evidence is missing

#### Scenario: User only asks for the closing form
- **WHEN** the published work covers part of Issue #19 and the user asks only that the pull request close #19 on merge
- **THEN** the line stays `- Refs #19`, and the skill asks whether the user confirms that the work completes the Issue

#### Scenario: PR covers part of the Issue
- **WHEN** the material says the PR delivers the first of two parts of Issue #19
- **THEN** the description contains `- Refs #19` and the report says #19 will stay open because the work is partial

#### Scenario: Acceptance is required after merge
- **WHEN** Issue #19 requires a check against real data after deployment
- **THEN** the description contains `- Refs #19` and no `Closes`, even when the user asks for the Issue to close on merge

### Requirement: The basis for Closes is recorded and checked again
A description that names an Issue with `Closes` SHALL state, under Verification, the basis and the full published head it applies to, and for a user confirmation also a fingerprint of the Issue text read at that time. A later check SHALL re-evaluate a criteria basis against the Issue's current text and head. A user confirmation SHALL stay valid only while the head and the Issue text's fingerprint both equal the recorded ones; otherwise, or with no recorded basis, the line no longer qualifies.

#### Scenario: Confirmation still applies at ready-to-merge
- **WHEN** the description records the user's confirmation with a head and an Issue-text fingerprint, and the current head and the current Issue text's fingerprint equal them
- **THEN** the `Closes` line still qualifies and the ready-to-merge Closure can be posted

#### Scenario: Issue scope changed after the confirmation
- **WHEN** the description records the user's confirmation and Issue #19's current text has a different fingerprint from the recorded one
- **THEN** the line no longer qualifies on that confirmation, and the skill asks the user to confirm again or shows the criteria are met

#### Scenario: Issue was edited before the confirmation
- **WHEN** Issue #19 was edited, the user then confirmed completion, the recorded fingerprint is of the edited text, and the text is unchanged since
- **THEN** the confirmation is still valid, whatever the Issue's last edit time is

#### Scenario: Pull request description was edited after the Issue changed
- **WHEN** the user confirmed, Issue #19's text then changed, and the pull request description was later edited for another reason without a new confirmation
- **THEN** the recorded fingerprint still differs from the current text and the confirmation is not valid

#### Scenario: Head moved after the confirmation
- **WHEN** the description records the user's confirmation for head `abc1234` and the current head is `def5678`
- **THEN** the confirmation is not carried over to the new head

#### Scenario: Closes line has no recorded basis
- **WHEN** a description has `- Closes #19` and no basis line for Issue 19
- **THEN** a later check treats the line as not qualifying until a basis is established

#### Scenario: Confirmation line lacks its fingerprint
- **WHEN** the basis line says the user confirmed and records no Issue-text fingerprint, or the Issue text cannot be read
- **THEN** the confirmation is treated as no longer valid

### Requirement: Closes is written only where the platform would act on it as intended
In addition to the evidence, `- Closes #N` SHALL require that the Issue is in the base repository, the base is that repository's default branch, the repository's automatic closing of linked Issues is not shown as disabled, and the user did not ask to keep the Issue open; otherwise the line SHALL be `Refs`. One Issue SHALL have one form. When more than ten Issues qualify, the skill SHALL ask before writing.

#### Scenario: Base is not the default branch
- **WHEN** the PR's base is `release/2.x` and the repository's default branch is `main`
- **THEN** the description contains `- Refs #19` and the report says the platform would not close it from this base

#### Scenario: Issue is in another repository
- **WHEN** the directly addressed Issue is in a repository other than the base
- **THEN** the description contains `- Refs <full URL>` and no `Closes`

#### Scenario: User asks to keep the Issue open
- **WHEN** the user asks for the PR without closing Issue #19 automatically
- **THEN** the description contains `- Refs #19`

#### Scenario: Automatic closing is disabled
- **WHEN** the tool shows that the repository does not close linked Issues on merge
- **THEN** the description contains `- Refs #19` and the report says the setting is disabled

#### Scenario: Setting cannot be read
- **WHEN** every other condition holds and the tool cannot show the repository's automatic-closing setting
- **THEN** the description contains `- Closes #19` and the report says the close depends on that setting

### Requirement: Create and update apply the same closing eligibility
Update SHALL change an Issue's line to `Closes` only on the user's explicit request and only when every condition create applies holds; the request itself is not evidence that the work is complete. Update SHALL change a line to `Refs` on request, and, when it describes a newer published version, SHALL re-check every existing `Closes` line and change one that no longer qualifies to `Refs`, reporting it. Otherwise both forms SHALL be left as they are.

#### Scenario: User asks to stop the automatic close
- **WHEN** the user asks update to keep Issue #19 open after merge and the description has `- Closes #19`
- **THEN** that line becomes `- Refs #19`, the rest of the description follows the existing update rules, and the result is read back

#### Scenario: Switch to Closes from a non-default base
- **WHEN** the user asks update to close Issue #19 on merge and the PR's base is not the default branch
- **THEN** the line stays `- Refs #19` and the report gives the reason

#### Scenario: Switch to Closes while acceptance is pending
- **WHEN** the user asks update to close Issue #19 on merge and #19 requires acceptance after deployment
- **THEN** the line stays `- Refs #19` and the report says acceptance after merge is still required

#### Scenario: Newer head no longer completes the Issue
- **WHEN** an authorized update describes a newer head from which part of Issue #19's scope was removed, and the description has `- Closes #19`
- **THEN** the line becomes `- Refs #19` and the report says why

#### Scenario: Update without a closing request and with unchanged eligibility
- **WHEN** an authorized update describes a newer head, the user said nothing about closing, and every `Closes` line still qualifies
- **THEN** existing `Refs` and `Closes` lines are unchanged
- **AND** no `Refs` line is changed to `Closes`

### Requirement: Closing keywords appear only in a pull request description
`Closes` SHALL appear only as a References line of a pull request description. Issue posts, pull request replies, and commit messages, including the commit create makes, MUST use `Refs` and MUST NOT pair a closing keyword with an Issue reference. A reply that mentions the expected close SHALL do so in plain words.

#### Scenario: Commit made by create
- **WHEN** create commits work whose description will say `- Closes #19`
- **THEN** the commit message contains `Refs: #19` and no `Closes`

#### Scenario: Ready-to-merge reply
- **WHEN** a reply reports that the reviewed head is ready to merge and the current description has a `- Closes #19` line that still qualifies
- **THEN** the reply says in plain words that merging is expected to close Issue 19 and contains no `Closes #19`

### Requirement: An expected close is not reported as a close
Reports and replies SHALL describe a `Closes` line as an expected close. After a merge they SHALL report the pull request's and the Issue's states separately, and SHALL say the pull request closed the Issue only when the closing event behind the Issue's current closed state names it. A ready-to-merge Closure SHALL re-check every `Closes` line first and MUST NOT be posted while one no longer qualifies. A merged pull request whose Issue is still open SHALL be reported so, without closing it.

#### Scenario: Create reports the expectation
- **WHEN** create writes `- Closes #19`
- **THEN** the report says merging is expected to close #19 and lists every Issue written as `Refs` with its reason

#### Scenario: Closing line no longer qualifies at ready-to-merge
- **WHEN** a ready-to-merge Closure is requested and Issue #19, named with `Closes`, has gained a required post-merge acceptance
- **THEN** no ready-to-merge Closure is posted and the report says the description must be updated first

#### Scenario: Merged but the Issue is still open
- **WHEN** a summary is requested after merge, the description has `- Closes #19`, and the read-back shows the pull request merged and Issue #19 open
- **THEN** the reply records both facts and the skill does not close #19

#### Scenario: Closing event names this pull request
- **WHEN** the pull request is merged, Issue #19 is closed, and the closing event of #19 names this pull request
- **THEN** the reply may state that this pull request closed #19

#### Scenario: Issue was closed by hand before the merge
- **WHEN** Issue #19 was closed by a person before pull request #12 was merged, and #12's description has `- Closes #19`
- **THEN** the reply reports #12 as merged and #19 as closed, and does not say #12 closed it

#### Scenario: Another pull request closed the Issue
- **WHEN** the closing event of Issue #19 names pull request #11 and the summary is for pull request #12
- **THEN** the reply names #11 as what closed the Issue

#### Scenario: Issue was reopened and closed again by hand
- **WHEN** pull request #12 closed Issue #19 on merge, #19 was reopened, a person closed it again, and the read returns the reopen and the manual close after the pull request's close
- **THEN** the event behind the current closed state is the manual close, and the reply does not say #12 closed it

#### Scenario: Closing source cannot be read
- **WHEN** the pull request is merged, the Issue is closed, and the tool cannot return the Issue's closing event
- **THEN** the reply reports the two states and gives the source of the close as unknown

#### Scenario: Other closing links exist
- **WHEN** the tool shows that the pull request is linked to close Issue #21, which the description names only with `Refs`
- **THEN** the report says #21 may also close on merge through a link the skill did not write

#### Scenario: Closing event is recorded a second after the close time
- **WHEN** Issue #19's close time is 22:54:40Z and its last close or reopen event is a close at 22:54:41Z that names this pull request
- **THEN** the event counts under the shared closing-event rule, and the reply may state that this pull request closed #19

#### Scenario: Stale closing event names this pull request
- **WHEN** Issue #19's close time is 10:00:03Z and both reads of its closing event return only a close at 10:00:00Z that names this pull request
- **THEN** the reply reports the two states and gives the source of the close as unknown

#### Scenario: Issue was reopened while its closing event was read
- **WHEN** the earlier read showed Issue #19 closed and the read its closing event was decided on shows it open
- **THEN** the reply reports the pull request as merged and #19 as open, and names no source

### Requirement: Delegated operations name the agent that posts
When operating for a caller, the PR agent SHALL write the trailer with its own tool and model, and SHALL accept no tool or model from the caller. An unknown own model SHALL omit the model line and be reported without blocking. When the supplied content already ends with a trailer, the agent SHALL replace it with its own and MUST NOT write two.

#### Scenario: PR agent posts a reply
- **WHEN** a review session running `Claude Opus 5.5` delegates a reply to the Claude PR agent, which runs on `claude-sonnet-4-6`
- **THEN** the reply ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: claude-sonnet-4-6`
- **AND** it does not name `Claude Opus 5.5`

#### Scenario: Agent's own model is unknown
- **WHEN** the PR agent cannot establish its own model
- **THEN** it posts with the `Co-Authored-By` line alone and reports the omitted model line

#### Scenario: Supplied content already has a trailer
- **WHEN** the caller's prepared text ends with the caller's own trailer
- **THEN** the posted reply ends with exactly one trailer, the PR agent's

### Requirement: A commit made by create ends with the shared trailer
When create makes a scoped commit, its message SHALL end with the attribution trailer defined by the attribution-trailers capability, after any `Refs:` line. The commit and the description written in the same run SHALL carry the same attribution lines, and the commit SHALL have no `Committed-By`.

#### Scenario: Scoped commit and description
- **WHEN** create commits selected files for Issue #19 in a mixed working tree
- **THEN** the commit trailers are, in order, `Refs: #19` and the two attribution lines, with no `Committed-By`
- **AND** the description ends with the same two attribution lines and the unrelated files stay uncommitted

#### Scenario: Direct Issue is confirmed from a current-format post
- **WHEN** the only evidence for the work's Issue is that Issue #19's References name this Change, and Issue #21 appears only under Dependencies or in prose
- **THEN** the scoped commit has `Refs: #19` and does not list #21

#### Scenario: Direct Issue is confirmed from an earlier-format post
- **WHEN** an already read earlier-format Handoff block has `issue: <URL of #19>`
- **THEN** the scoped commit has `Refs: #19`

#### Scenario: Posts disagree about the direct Issue
- **WHEN** the posts read give conflicting direct Issues for this work
- **THEN** the commit carries no guessed reference and the conflict is reported without blocking the commit

#### Scenario: Repository has an override file
- **WHEN** create commits in a repository that contains `docs/agent-trailers.md`
- **THEN** the file is ignored and the commit and the description both end with the default two lines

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
