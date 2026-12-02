# github-change-handoff Specification

## Purpose

Provide durable, versioned handoff between OpenSpec changes and GitHub Issues and pull requests so agents on different sessions or machines can recover the work, next action, and evidence without local discussion records.

## Requirements

### Requirement: Formal requirements have one authority
Issue and pull request content SHALL NOT decide requirements, design, tasks, or acceptance criteria; editing them alone MUST NOT approve a change to those. Issues SHALL hold work tracking and links; PRs SHALL hold published changes and review evidence. Required handoff information MUST remain usable without the conversation or a local Work Item.

#### Scenario: New machine has no Work Item
- **WHEN** an agent opens a linked Issue or PR on another machine
- **THEN** it can identify the Change, available artifact revision, current scope, unresolved work, and next action without a local Work Item
- **AND** a local-only specification is identified as unpublished instead of presented as remotely available

#### Scenario: Acceptance criteria need changing
- **WHEN** an Issue or pull request is edited to describe acceptance criteria that differ from the formal specification
- **THEN** the edit is treated as a record of discussion, not as approval of the new criteria
- **AND** the workflow that owns the specification decides how the criteria change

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

### Requirement: Operation checks use native clients without credential reconstruction
The workflow SHALL reuse native Git, gh, or an available GitHub MCP for operation-scoped checks and result verification. Local tool installation, SSH or HTTPS authentication, keys, and credential helpers SHALL remain local configuration. The workflow MUST NOT reconstruct the push principal by parsing credential helpers or SSH greetings, expose credentials, or require a custom identity script or trusted script-blob bootstrap. One tool's login MUST NOT attest another tool's execution identity.

#### Scenario: Git uses an existing SSH or HTTPS configuration
- **WHEN** an authorized publication uses a native Git push route with the verified destination repository and ref
- **THEN** Git performs authentication and reports the push result, and the workflow verifies the actual remote head
- **AND** no helper parser, credential fill, or SSH principal test is required

#### Scenario: Only another tool is authenticated
- **WHEN** gh is authenticated but the selected MCP cannot perform the operation, or the reverse
- **THEN** the other tool's login is not treated as proof that the selected connection works
- **AND** a tool may be selected before a write only within the same existing authorization and after its own target and capability checks

#### Scenario: No custom identity policy or script exists
- **WHEN** the native tool is configured and no explicit account restriction applies
- **THEN** the workflow can proceed with its normal target, authorization, and operation checks
- **AND** it does not require creating an identity policy, installing an identity script, or pinning its blob

#### Scenario: Diagnostic evidence is recorded
- **WHEN** an operation reports its tool, actor, connection, or failure evidence
- **THEN** only non-secret metadata is included and unknown actors are honestly marked unavailable
- **AND** credential configuration, token values, keys, and helper command contents are not copied into output or handoff records

### Requirement: Account restrictions are explicit and optional
The workflow SHALL allow a configured account unless a user or trusted project policy explicitly restricts the operation. An applicable restriction SHALL be checked in the executing context; conflict or unknown compliance SHALL stop that operation. Candidate PR content MUST NOT authorize relaxing trusted restrictions. The workflow MUST NOT require proof that an API account is the human requester or a separate recorder allowlist for an otherwise authorized handoff.

#### Scenario: API, commit, and push use different identities
- **WHEN** the configured identities differ and no applicable explicit restriction forbids the arrangement
- **THEN** the workflow does not block solely because they differ
- **AND** it records known identities with their sources without inventing unavailable principals

#### Scenario: A project requires a particular account
- **WHEN** an explicit trusted restriction requires a specific account and the selected operation uses another account or cannot establish compliance
- **THEN** that operation stops and reports the restriction and missing or conflicting evidence
- **AND** the workflow does not switch accounts or invent a custom credential parser to obtain a pass

#### Scenario: Candidate changes an account restriction
- **WHEN** the reviewed head changes an existing trusted account restriction
- **THEN** the candidate change is not itself permission to bypass that restriction
- **AND** adopting the changed restriction requires the applicable independent user authorization

#### Scenario: Repository access is mistaken for approval authority
- **WHEN** an account can write a repository but there is no identifiable user instruction approving the selected work
- **THEN** repository access alone does not authorize Apply or an approval attestation
- **AND** when an explicit instruction is available the workflow does not add a separate recorder-identity check

#### Scenario: Requester account is unknown or differs from API login
- **WHEN** the user explicitly authorizes the selected work and no applicable account restriction exists
- **THEN** an unknown human GitHub account or a different API login does not block the authorized work
- **AND** the workflow does not ask whether the API account is the user or infer that identity

### Requirement: Issue operations preserve work identity
The Issue entry SHALL offer create, update and close. It SHALL reuse a uniquely verified work association in the selected repository, treat local Work Item IDs as source hints, and resolve genuine scope conflicts before writing. Parent work, direct work and dependencies SHALL remain distinct with release conditions.

#### Scenario: Repeated create invocation
- **WHEN** create is invoked again and one Issue is positively associated with the same Change
- **THEN** the existing Issue is returned without creating a duplicate or silently replacing its body

#### Scenario: Similar titles do not prove association
- **WHEN** search returns an Issue with a similar title
- **THEN** the workflow reads its confirmed associations in body and comments and actual repository metadata and verifies the selected target before reuse
- **AND** a search match alone is not accepted as a positive association

#### Scenario: Several matching Issues
- **WHEN** discovery finds multiple plausible Issues without a unique explicit association
- **THEN** the workflow reports the candidates and does not choose the first or create another Issue

#### Scenario: Work splits into dependent Changes
- **WHEN** a parent objective is split into several Changes
- **THEN** the tracking links identify each child Change and its Issue or PR
- **AND** dependencies state whether they require design approval, merge, deployment, or acceptance instead of only naming another task

### Requirement: PR operations separate publication from description updates
The PR entry SHALL expose create, update, reply and close. Create SHALL retain necessary scoped Git publication. Other operations SHALL use only their authorized metadata or state scope. Publishing new commits to an existing PR SHALL remain an authorized Git action followed by an optional update. Reuse SHALL verify repository, branch and work association.

#### Scenario: Reviewer needs to add a report link
- **WHEN** an authorized caller invokes update for an existing PR
- **THEN** only the requested description section is updated
- **AND** no staging, commit, push, merge, base change, or closure is triggered

#### Scenario: Same PR receives implementation
- **WHEN** the selected PR already contains the design revision and its authorized branch receives implementation
- **THEN** authorized Git publication updates that same branch and verifies its new remote head, and update describes the published content
- **AND** it does not open a second PR automatically

### Requirement: Publication inspects the full change before committing
Create and separately authorized Git publication SHALL inspect staged, unstaged, untracked, and base-to-head changes before any commit delegation. The workflow MUST stop when a stage-all writer would include unauthorized work. It SHALL reuse valid existing commits, invoke the existing writer only for authorized uncommitted content, respect its input contract and checks, then verify the pushed head before publishing a matching PR description.

#### Scenario: Unrelated dirty file exists
- **WHEN** the selected Change has uncommitted work and another agent has an unrelated dirty file
- **THEN** the workflow stops before invoking a writer that stages all files
- **AND** it preserves the unrelated work without stash, reset, discard, or force staging

#### Scenario: Active Change is not archived
- **WHEN** publication delegates a commit for an active Change
- **THEN** it uses the writer's valid standalone association rules
- **AND** it does not fabricate an archive path, pass an incomplete archive argument pair, or archive the Change to enable committing

#### Scenario: Existing commit or failed push
- **WHEN** the required content is already committed but push fails
- **THEN** no replacement or empty commit is created
- **AND** the result distinguishes the local commit from the unavailable remote revision and does not claim successful publication

### Requirement: Shared content is updated without erasing other authors
Issue updates SHALL append comments. PR description updates SHALL read current content and change only authorized sections while preserving unrelated text and history. New bodies SHALL use shared headings without mandatory managed markers. Legacy sections SHALL remain readable. Concurrent shared-body writers SHALL resolve ownership before replacement.

#### Scenario: Human edits outside managed section
- **WHEN** the latest PR body contains a human note outside the managed section
- **THEN** the updated body preserves the note and other reviewers' records
- **AND** a missing or ambiguous section boundary is reported before a destructive replacement

#### Scenario: Another summary writer is active
- **WHEN** two agents claim the same PR summary section concurrently
- **THEN** the workflow requires one designated writer or reports the conflict before replacement
- **AND** read-before-write alone is not reported as a concurrency lock

### Requirement: Provenance records known event participants safely
Agent posts SHALL record only the posting agent's own tool and known model, as the trailer defined by the attribution-trailers capability. They MUST NOT record session identifiers, a separate posting-agent or delegating-session line, an Author mode, a human account, or a machine. An unknown model SHALL be omitted and reported. Pure human-direct posts SHALL carry no trailer or Agent metadata. Earlier records SHALL remain readable without rewriting history.

#### Scenario: Model or session is unavailable
- **WHEN** the current model is unknown or not approved for disclosure
- **THEN** the workflow omits the model line and reports the omission
- **AND** it does not infer a model from history

#### Scenario: Machine information is recorded
- **WHEN** an agent composes a post on any machine
- **THEN** the post names no machine and contains no raw hostname, private absolute Work Item path, credential, or invented provider email

#### Scenario: Default remote provenance disclosure
- **WHEN** a new Agent-assisted Issue, PR, or Review record is published without a stricter explicit project or user restriction
- **THEN** it ends with the executing tool and the known model in the shared trailer
- **AND** unknown values are not guessed and no session identifier is recorded

#### Scenario: Agent posts with reduced Author fields
- **WHEN** an agent creates an Issue or PR body, adds an Issue comment, or publishes a review, repair, progress or Closure reply
- **THEN** the post ends with `Co-Authored-By` and the known `AI-Assisted-By`, under no `## Author` heading
- **AND** it has no `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`, `Committed-By`, mode or human-account line

#### Scenario: Agent updates an existing PR description
- **WHEN** an agent updates a pull request description that already exists
- **THEN** the trailer follows the pull request entry's update classes: an earlier-format description keeps its Author block byte-identical and gets no trailer, a current-format description has its trailing trailer replaced, and a plain description gets no trailer
- **AND** no session identifier or `Posted-By` line is written in any class

#### Scenario: A human directly publishes without an agent
- **WHEN** the content is written and published directly by a human without Agent assistance
- **THEN** it has no trailer or fabricated Agent fields and retains meaningful work content and Next actions

#### Scenario: Agent publishes on behalf of a human
- **WHEN** a human asks an agent to prepare or publish content
- **THEN** the new content carries that posting Agent's trailer rather than using the human-direct exception

#### Scenario: A substantive report is relayed
- **WHEN** an agent posts a review or implementation report that another session wrote
- **THEN** the post carries the posting agent's trailer and links the verified source of the report when one is published
- **AND** it records no original-author line, and the body is understandable without unreadable local paths

#### Scenario: A delegated agent posts for a session
- **WHEN** a session delegates a post to a lighter posting agent
- **THEN** the post's trailer names the posting agent's tool and model, not the delegating session's

#### Scenario: Old Author contains removed fields
- **WHEN** a reader opens an existing record with an Author block, session identifiers, `Posted-By`, or mode and human-account fields
- **THEN** that record is left as written and none of those fields is copied into new output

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

### Requirement: Review reports expose the Git baseline explicitly
Remote Review replies SHALL use version-bound Review, Verification, Next actions and the shared trailer. Full Scope and Baseline, Findings, Summary and Limitations records SHALL remain available as supplementary evidence. Reports SHALL identify reviewed and checked content and expose unpublished or mismatched versions without fabricating evidence.

#### Scenario: Local checks differ from the published Git revision
- **WHEN** the checkout HEAD, comparison baseline, or unpublished content differs from the selected PR revision
- **THEN** Scope and Baseline identifies those differences and the actual content checked
- **AND** neither the branch name nor a HEAD-only reference is used to imply that all local evidence verifies the published PR

#### Scenario: Native session ID is supplied by the user
- **WHEN** the reviewer knows a native session ID from explicit user input
- **THEN** the Review reply still states only the reviewed head and ends with the shared trailer
- **AND** it records no session identifier or local alias

### Requirement: Human design approval is recoverable and versioned
Published approval records SHALL preserve source, scope, revision and honest recording metadata without requiring a human GitHub account or recorder allowlist. They SHALL be discoverable from the pull request and comparable against the actual current design content. A record's author SHALL identify only the publisher. Reading or publishing a record MUST NOT require a prior PR event; whether an instruction authorizes implementation is defined by the workflow that owns the lifecycle. The pull request entry skill SHALL hold the record format and its reading rules.

#### Scenario: New session starts implementation
- **WHEN** a new session relies on a published approval record for the Change it is about to implement
- **THEN** it reads the latest valid record and compares its scope and revision with the actual current design content, including uncommitted and untracked files
- **AND** an unavailable baseline or a failed comparison is reported as unverifiable rather than treated as unchanged

#### Scenario: Approval is relayed from the user
- **WHEN** publication of an existing explicit user instruction is authorized
- **THEN** the reply preserves the instruction source, approved scope and revision, recording identity and honest time precision; unknown human GitHub identifiers are omitted
- **AND** a receiving session checks the source and content without an additional recorder allowlist or requiring the private original conversation

#### Scenario: Body claims an authorized recorder without matching authorship
- **WHEN** a body merely claims a recorder or approval without an identifiable user instruction covering the design
- **THEN** that claim is not accepted as an approval record
- **AND** the actual comment author is recorded as the publisher rather than used as proof of human identity or intent

#### Scenario: Explicit implementation instruction has no PR event
- **WHEN** implementation has been explicitly requested and the pull request has no approval record
- **THEN** the lookup reports that no record was found without demanding that one be published
- **AND** no approval record is published unless remote publication is separately requested

#### Scenario: Only planning or a technical verdict exists
- **WHEN** the only evidence on the pull request is a planning request or an agent's technical pass
- **THEN** neither is reported as an approval record

#### Scenario: Design or authorization changes materially
- **WHEN** the approved design later changes materially or the instruction is withdrawn, and publishing that fact is requested
- **THEN** a new superseding record is appended that points at the earlier one
- **AND** historical records remain intact and are neither edited nor deleted

#### Scenario: Legacy approval is read
- **WHEN** an existing event has the old approved_by field, marker or source kinds
- **THEN** it remains readable with its actual source and version, without rewriting history or demanding another account confirmation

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

### Requirement: Team publication uses one shared content frame
Issue and PR entries SHALL use one shared content frame for bodies, progress, reviews, fixes and closure. Each entry skill SHALL hold the copy of that frame it needs, and the shared parts of those copies SHALL be identical. New posts SHALL explain their purpose first and include concise Next actions, with no Handoff block. Agent-assisted posts SHALL end with the shared trailer; pure human-direct posts SHALL carry none. Unknown optional associations and empty optional sections SHALL be omitted. Next actions SHALL state genuine continuation, waiting or no remaining action.

#### Scenario: Human opens unplanned work
- **WHEN** a human publishes a concrete request without a Change or branch
- **THEN** the post has a readable goal, supported completion conditions and Next actions, without a trailer, Agent metadata or manufactured tracking records

#### Scenario: Agent publishes linked work
- **WHEN** an agent posts with a confirmed Change and a related Issue or PR
- **THEN** the post names the Change under References and the related work as a reference, and names no Work Item or branch

#### Scenario: Next step is unknown
- **WHEN** the sources establish no owner or actionable next step
- **THEN** the post states what needs confirmation without inventing an assignee or deadline

#### Scenario: The frame differs between the two entries
- **WHEN** the shared frame rules held by the Issue entry and the PR entry are not identical
- **THEN** the project's checks report the difference before the skills are released

### Requirement: Pause and transfer summaries stay recoverable
A pause, transfer or substantial multi-round discussion SHALL be summarized in an ordinary progress comment through Issue update or PR reply, with no separate Checkpoint post type. The summary SHALL identify current state, confirmed decisions or results, open questions, published version or unavailable work, evidence and Next actions. Routine progress SHALL stay concise. Receivers SHALL reconcile later events and current versions. Summaries SHALL link formal tasks instead of duplicating them.

#### Scenario: Transfer without local records
- **WHEN** another environment lacks the original Work Item
- **THEN** the summary explains known facts, unavailable work and continuation using published references

#### Scenario: Later event supersedes summary
- **WHEN** a fix or decision was posted after the last summary
- **THEN** the receiver reconciles that event and current version instead of assuming the latest summary proves freshness

#### Scenario: Parallel summaries disagree
- **WHEN** overlapping summaries claim conflicting state
- **THEN** the conflict is exposed for coordination rather than silently resolved by timestamp or a claimed read-before-write lock

#### Scenario: Only part of the work is published
- **WHEN** a summary is written while some work is still local
- **THEN** it names the published head and says which work is not published

#### Scenario: Earlier Checkpoint post is read
- **WHEN** the newest summary on a thread is an earlier-format Checkpoint post
- **THEN** the receiver reads it as a summary and reconciles later events the same way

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

### Requirement: Reference examples demonstrate the full publication lifecycle
Skill references SHALL provide coherent examples of create, update, review, fix, pass and closure with the shared frame. Synthetic identities, revisions and results SHALL be labeled. Examples SHALL cover human authors, an unknown model, local-only records, cancellation and partial failure. They SHALL be the complete examples for their own skill and SHALL agree with the frame that skill holds, without depending on a separate format document.

#### Scenario: Full PR lifecycle
- **WHEN** a reader follows the PR reference through repair and closure
- **THEN** Finding IDs, versions, trailers and Next actions remain consistent across rounds

#### Scenario: Human and unknown metadata
- **WHEN** a human posts directly or the model is unknown
- **THEN** the human example carries no trailer and the Agent example omits the model line

### Requirement: Integration guide describes workflow touchpoints instead of post formats
The managed GitHub handoff document SHALL explain only how the development workflow connects to GitHub collaboration: at which points an Issue or pull request is involved, which entry skill and operation is invoked, what information is passed in and returned, and which points are optional. It MUST NOT contain post templates or field rules; for those it SHALL name the entry skill that holds them. Reading it MUST NOT be a prerequisite for running an entry skill.

#### Scenario: Reader looks for a post format
- **WHEN** an agent opens the handoff document to learn how a pull request description or an Issue comment is written
- **THEN** the document names the entry skill that holds that format and where the skill is installed
- **AND** the document itself contains no body template, reply template, or Author field layout

#### Scenario: Reader coordinates a Change with GitHub
- **WHEN** an agent needs to know when the define, implement, review, or finish stage touches GitHub
- **THEN** the document lists, for that stage, the entry skill and operation, the information handed over, the result returned, and whether the step is optional

#### Scenario: Tool loads only AGENTS.md
- **WHEN** a tool that does not load skills follows the root instruction file to the managed protocol and then to the handoff document
- **THEN** the paths the document gives for the entry skills resolve to installed files
- **AND** the tool can reach the format and write rules without a provider-specific rules directory

#### Scenario: Existing project still points at the document
- **WHEN** a project's own instruction file, installed before this change, tells the agent to read the handoff document before using Issues or pull requests
- **THEN** the document at that unchanged path directs the agent to the entry skills

### Requirement: Define stage accepts Issue-first and Change-first entry
Planning SHALL be able to start either from an existing Issue or from a locally created Change. Starting from an Issue, the agent SHALL read its problem statement, acceptance information, and open questions, then create or reuse the corresponding Change. Starting from a Change, an Issue SHALL be created or reused only when tracking is wanted, and MAY be omitted. An existing Issue for the same work MUST NOT be duplicated. Both entries SHALL hand the same outputs to implementation.

#### Scenario: A colleague opened the Issue first
- **WHEN** another person has opened an Issue and the user takes it over for planning
- **THEN** the agent reads the Issue's problem, impact, acceptance information, and open questions and creates or reuses the corresponding Change, which cites that Issue
- **AND** no second Issue is created and the original Issue body is not rewritten

#### Scenario: The Issue lacks acceptance information
- **WHEN** the Issue taken over does not state how completion is judged
- **THEN** the planning artifacts record the missing acceptance information as an open question
- **AND** the agent neither invents acceptance criteria nor edits the Issue to add them without a request

#### Scenario: The Change association is recorded on the Issue
- **WHEN** the Change exists and the user asks to record it on the Issue that started the work
- **THEN** the Issue update operation appends a comment with the confirmed Change and branch
- **AND** nothing is written to the Issue without that request

#### Scenario: The Change is created first
- **WHEN** the user creates a Change locally with no Issue
- **THEN** planning completes without an Issue
- **AND** an Issue is created afterward only when the user wants tracking, reusing an existing Issue for the same work when one is found

#### Scenario: Either entry hands over to implementation
- **WHEN** planning from either entry has been confirmed by the user
- **THEN** implementation receives the Change, the branch, the confirmed scope, and the implementation authorization
- **AND** an Issue is included only when one exists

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

### Requirement: Readers accept earlier-format associations
A workflow that resolves a Change, a directly addressed Issue or a pull request from a post SHALL also accept the `openspec-change`, `issue` and `pull-request` lines of an earlier-format Handoff block as confirmed associations. The earlier `branch`, `work-item` and `depends-on` lines MUST NOT be relied on by any workflow. Conflicting associations between formats SHALL be reported and resolved before writing.

#### Scenario: Review starts from an earlier-format Issue
- **WHEN** a review is started from an Issue whose Handoff block has `openspec-change: add-export`
- **THEN** the review resolves `add-export` without asking

#### Scenario: Completion reads an earlier-format pull request
- **WHEN** completion reads a pull request whose Handoff block has `issue: <URL of #19>`
- **THEN** #19 is passed to the commit writer as a directly addressed Issue

#### Scenario: Earlier dependency line
- **WHEN** an earlier-format Handoff block has a `depends-on` line
- **THEN** no workflow passes that target on as directly addressed work

#### Scenario: Formats disagree
- **WHEN** an Issue's earlier Handoff block names one Change and a later References line names another
- **THEN** the workflow reports both and asks before writing

### Requirement: New approval records carry no session reference
A design approval or superseding record published after this change SHALL keep status, scope, revision, source, recording tool, recording time and the superseded record, and MUST NOT contain a session reference, a session type or a machine alias. It SHALL end with the shared trailer of the recording session. An earlier record that carries a session reference SHALL remain valid evidence, judged by its source, scope, revision and supersession alone.

#### Scenario: New approval record
- **WHEN** an approval is recorded on a pull request
- **THEN** `recorded_by` names only the recording tool, the body has no session reference or machine alias, and the reply ends with the shared trailer

#### Scenario: Superseding record
- **WHEN** a withdrawal or material design change is recorded
- **THEN** the new record points at the earlier one and carries no session reference

#### Scenario: Earlier record carries a session reference
- **WHEN** the latest valid record was written with a session reference in `recorded_by`
- **THEN** it is still read by its source, scope, revision and supersession, and its validity does not depend on that reference

#### Scenario: Earlier and new records coexist
- **WHEN** a pull request has an earlier-format approval and a newer superseding record in the current format
- **THEN** the newer record is the effective one and the earlier record is not edited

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

### Requirement: The closing event behind a closed state is chosen by one rule
The source of an Issue's current closed state SHALL be taken from one read that returns the Issue's state, its close time, and its close and reopen events together. The last of those events SHALL count only when the Issue is closed, the event is a close, and its time is not earlier than the close time and at most five seconds later. Otherwise the source SHALL be unknown, and an earlier event MUST NOT be used. The time window is a heuristic, and the tool reference SHALL state its known limit.

#### Scenario: Event recorded one second after the close time
- **WHEN** one read returns the Issue closed at 22:54:40Z and a single close event at 22:54:41Z that names pull request #8
- **THEN** pull request #8 is the source of the current closed state

#### Scenario: Event at the close time
- **WHEN** one read returns the Issue closed at 16:00:00Z and its last event is a close at 16:00:00Z by a person
- **THEN** the manual close by that person is the source

#### Scenario: Stale event from an earlier close
- **WHEN** one read returns the Issue closed at 10:00:03Z and the only event returned is a close at 10:00:00Z that names pull request #12
- **THEN** the event does not count, because it is earlier than the close time, and pull request #12 is not named as the source

#### Scenario: Known limit of the time window
- **WHEN** pull request #12 closed the Issue at 10:00:00Z, it was reopened at 10:00:01Z and closed by a person at 10:00:02Z, and one read returns the Issue closed at 10:00:02Z with only the pull request's close event, recorded late at 10:00:03Z
- **THEN** the event counts, because it is one second after the close time, and pull request #12 is reported as the source; this accepted limit is stated in the tool reference

#### Scenario: Late earlier event outside the window
- **WHEN** the same history is read as the Issue closed at 10:00:02Z with only the pull request's close event, recorded at 10:00:08Z
- **THEN** the event does not count and pull request #12 is not named as the source

#### Scenario: Event more than five seconds after the close time
- **WHEN** one read returns the Issue closed at 10:00:00Z and its last event is a close at 10:00:06Z
- **THEN** the event does not count

#### Scenario: Last event is a reopen
- **WHEN** one read returns the Issue closed and the last close or reopen event returned is a reopen
- **THEN** no event counts and no earlier close is used

### Requirement: A read without a qualifying closing event is repeated once
When a successful read shows the Issue closed but no event that counts, the same read SHALL be made once more after a short wait, and only the second reply SHALL decide — its state, its close time, and its events. A read that fails, and a tool that cannot read closing events, SHALL give an unknown source without a repeat. There MUST NOT be a third read. The result SHALL carry the state, close reason, and close time of the read it was decided on.

#### Scenario: Event appears on the second read
- **WHEN** the first read returns the Issue closed at 22:54:40Z with no events, and the second returns the same close time with a close at 22:54:41Z that names pull request #8
- **THEN** pull request #8 is the source, and two reads were made

#### Scenario: Neither read has a qualifying event
- **WHEN** both reads return the Issue closed at 10:00:03Z with only a close at 10:00:00Z that names pull request #12
- **THEN** the source is unknown, exactly two reads were made, and pull request #12 is not named

#### Scenario: Second read shows a later manual close
- **WHEN** the first read returns the Issue closed at 10:00:03Z with only a close at 10:00:00Z that names pull request #12, and the second returns that close, a reopen at 10:00:01Z, and a close at 10:00:03Z by a person
- **THEN** the manual close is the source

#### Scenario: Second read ends in a reopen
- **WHEN** the first read returns the Issue closed with no events, and the second returns the Issue open with a close followed by a reopen
- **THEN** the result carries the open state and names no source

#### Scenario: Second read shows a new close
- **WHEN** the first read returns the Issue closed at 10:00:00Z with no events, and the second returns it closed at 10:00:20Z with a last event that is a close at 10:00:20Z by a person
- **THEN** the result carries the 10:00:20Z close time and the manual close as its source, and nothing from the first read is used

#### Scenario: Second read is closed but ends in a reopen
- **WHEN** the first read returns the Issue closed at 10:00:02Z with no events, and the second returns it closed at 10:00:02Z with a close at 10:00:03Z that names pull request #12 followed by a reopen
- **THEN** the source is unknown, two reads were made, and the close before the reopen is not used

#### Scenario: Second read shows a new close with another reason
- **WHEN** the first read returns the Issue closed as completed with no events, and the second returns it closed as not planned at a later close time with a last event that is a close by a person at that time
- **THEN** the result carries not planned, the later close time, and the manual close as its source

#### Scenario: First read fails
- **WHEN** the first read ends in an error or a timeout
- **THEN** the source is unknown, the failure is reported, and no second read is made

#### Scenario: Tool cannot read closing events
- **WHEN** the selected tool has no way to read an Issue's close and reopen events
- **THEN** the source is unknown, the missing capability is reported, and no read is attempted or repeated
