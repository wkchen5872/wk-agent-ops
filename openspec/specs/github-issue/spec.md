# github-issue Specification

## Purpose

讓使用者把指定 Work Item、OpenSpec Change 或目前 Session 的工作內容整理成清楚的 GitHub Issue，並用新增留言保存後續變化。此能力定義 Issue 專屬的來源、格式、關聯與更新行為，同時保留目標核對、授權及結果查核要求。

## Requirements

### Requirement: Source selection follows explicit input before branch context
The skill SHALL use explicitly selected Work Items and/or Changes before branch context, inspect their actual contents, and incorporate relevant current-session discussion. Without explicit selection it SHALL inspect the current branch and related local records. It MUST NOT select the newest or first candidate as a substitute for a verified association.

#### Scenario: Explicit Work Item without Change
- **WHEN** the user selects an existing Work Item without an associated Change
- **THEN** the skill summarizes that Work Item and relevant discussion and omits unavailable optional associations while retaining legacy null compatibility
- **AND** it does not substitute the current branch's unrelated Change

#### Scenario: Explicit Change or combined sources
- **WHEN** the user selects a Change, or a Work Item and Change for the same work
- **THEN** the skill reads the selected artifacts and summarizes their applicable goal, work, decisions, and limitations

#### Scenario: Branch supplies an unambiguous association
- **WHEN** no source is specified and the current branch uniquely corresponds to a Change and related Work Item
- **THEN** the skill reads those records and uses their confirmed identifiers

#### Scenario: Multiple or conflicting source candidates
- **WHEN** source discovery finds multiple plausible candidates or selected sources materially conflict
- **THEN** the skill reports the relevant ambiguity and asks for selection or clarification before writing remotely

#### Scenario: Explicit source does not exist
- **WHEN** an explicitly selected local source cannot be found or read
- **THEN** the skill reports the unavailable source rather than silently switching to session-only creation

### Requirement: Session-only work does not require local tracking artifacts
The skill SHALL allow creation from relevant session discussion without local tracking artifacts. A new Issue SHALL list only confirmed relevant associations and remain readable without any. The skill MUST NOT create Work Items, Changes, branches or PRs to fill metadata. Unconfirmed ideas SHALL remain open questions.

#### Scenario: No local association exists
- **WHEN** no source is specified and branch discovery finds no related Work Item or Change
- **THEN** the skill composes the Issue from relevant current-session content without manufacturing Change or Work Item identifiers
- **AND** a PR reference is included only when verified

#### Scenario: Session lacks a concrete subject
- **WHEN** no local source exists and the current discussion does not identify the work to register
- **THEN** the skill asks for the missing subject before creating an Issue

### Requirement: Initial Issue prioritizes work content
A new Issue SHALL open with its Goal, which explains the problem and result, and, when Agent-assisted, end with the shared trailer. Pure human-direct content SHALL carry no trailer or Agent metadata. Supported completion conditions SHALL use Acceptance criteria or another meaningful heading. Next actions SHALL state how the work continues. Optional references, dependencies and associations SHALL appear only when supported.

#### Scenario: Sources include detailed implementation tasks
- **WHEN** a Change contains a long tasks document
- **THEN** the Issue explains the meaningful work and completion conditions without copying the entire document
- **AND** its middle sections adapt to the work without empty placeholder sections

#### Scenario: References are local only
- **WHEN** useful source artifacts have not been published
- **THEN** references use repository-relative paths explicitly marked local-only or unpublished
- **AND** no private absolute path or invented remote revision link is published

### Requirement: Current-session decisions are merged with selected records
The skill SHALL merge relevant current-session discussion with whichever records are selected. A decision the user confirmed in the session after a record was written SHALL replace the recorded value. The skill SHALL ask only when it cannot determine which statement is current, and unconfirmed suggestions SHALL remain open questions.

#### Scenario: Session confirms a newer decision than the record
- **WHEN** a selected Work Item records "retry at most 5 times" and the user has since confirmed "at most 3 times" in the current session
- **THEN** the Issue states 3 retries as the current decision without presenting 5 as current
- **AND** the skill does not stop to ask, because the newer confirmation is unambiguous

### Requirement: Issue content is a rewritten handoff-ready task
The skill SHALL rewrite its sources into one task a reader without them can act on, covering problem, impact, scope, work, completion conditions, and open questions as far as the material supports. These are content standards, not mandatory headings. Content MUST NOT keep a record's layout, paste a shortened internal list, substitute identifiers for explanation, or invent decisions, numbers, owners, or dates.

#### Scenario: Sources are rewritten into a handoff-ready task
- **WHEN** a Work Item contains Sessions, coordinator, decision IDs, and per-agent next actions, or a Change contains a grouped implementation task list
- **THEN** the Issue explains the problem, impact, scope, completion conditions, and open questions in its own words
- **AND** it contains no record-only metadata, no task-list numbering or groups copied from the source, and no decision the material does not contain

### Requirement: Existing Issue association is verified within the target repository
The skill SHALL prefer an explicit Issue or verify candidate work associations and actual repository metadata, reading bodies and relevant comments. It SHALL reuse one confirmed work and resolve real ambiguity. Local Work Item IDs SHALL be source hints and SHALL NOT alone prove global identity or conflict. A Change counts as an association only when a body or comment states it as a References line or in an earlier post's Handoff block.

#### Scenario: Repeated create has one exact association
- **WHEN** create finds one Issue for the same confirmed source identifiers
- **THEN** it returns that Issue without creating another, rewriting the body, or silently adding a comment

#### Scenario: Repeated create for a Change named under References
- **WHEN** create runs for Change `add-export` and one Issue's References line names `add-export`
- **THEN** it returns that Issue without creating another

#### Scenario: Earlier Issue names the Change in a Handoff block
- **WHEN** create runs for Change `add-export` and one existing Issue, written in the earlier format, names `add-export` in its Handoff block
- **THEN** it returns that Issue without creating another and without rewriting its body

#### Scenario: Several matches or conflicting identifiers
- **WHEN** multiple Issues match or an Issue carries contradictory non-null source identifiers
- **THEN** the skill reports the candidates or conflict and does not write until the target is resolved

#### Scenario: Session-only candidates share null fields
- **WHEN** candidate Issues name no Change, or carry null Change and Work Item fields from an earlier format
- **THEN** the absence of an association is not treated as proof they are the same work
- **AND** a known explicit URL is reused, a plausible but uncertain match requires clarification, and otherwise a new session-only Issue can be created

#### Scenario: Association was added in an update comment
- **WHEN** an Issue began session-only and a later comment records its confirmed Change as a References line
- **THEN** discovery considers that comment when verifying the association without requiring a body rewrite

#### Scenario: Comment only mentions a Change in passing
- **WHEN** a comment says the work is waiting for `add-export` without a References line naming it
- **THEN** that mention is background and does not associate the Issue with `add-export`

#### Scenario: Different local records represent the same work
- **WHEN** verified Change and work scope match but local Work Item IDs differ
- **THEN** the difference alone does not block reuse and the local records remain source hints

#### Scenario: Same local ID represents unrelated work
- **WHEN** independent directories contain the same Work Item ID for different work
- **THEN** that ID alone does not authorize reuse or a remote update

### Requirement: Updates append an iteration comment without rewriting history
Update SHALL append one progress comment holding substantive content, Next actions and, when Agent-assisted, the shared trailer. Progress SHALL explain this iteration. A comment written for a pause or transfer SHALL also state the current state, confirmed decisions, open questions, and the published version or unavailable work. Update SHALL preserve body, title, state, labels, assignees and prior comments. A requested Issue reply SHALL use this append-only behavior.

#### Scenario: Work has progressed
- **WHEN** the user requests an update for an existing Issue
- **THEN** one new comment explains the new decisions, progress, results, or remaining work as applicable
- **AND** the Issue body, title, state, labels, assignees, and previous comments remain unchanged

#### Scenario: Work is paused for someone else
- **WHEN** the user asks for an update because the work is being handed to another person
- **THEN** the comment states the current state, the confirmed decisions, the open questions, and what is published, under no separate Checkpoint post type

#### Scenario: Target uses legacy or handwritten formatting
- **WHEN** the specified Issue has old managed markers, incomplete markers, or no markers
- **THEN** the update is appended as a new comment without rewriting or adopting its body

#### Scenario: Explicit Issue uses different local branch context
- **WHEN** the user specifies an Issue and the current branch relates to different work
- **THEN** the skill follows the explicit Issue's verified association and does not add unrelated branch identifiers

### Requirement: Native operations verify authorization and stored results
The skill SHALL use the tool selected by the shared tool order with full host/owner/repository and authorized operation, confirm each write at the level its kind requires, and reconcile uncertain writes before retrying. It MUST NOT install clients, change authentication, perform probe writes, or treat read permission as write permission. A capability that no tool allowed by the shared tool order provides, and any denial, SHALL stop the affected operation with an accurate report.

#### Scenario: Comment permission exists without body-edit capability
- **WHEN** the selected client can read the Issue and create comments but cannot edit Issue bodies
- **THEN** an authorized update can proceed using comment capability and the confirmation its kind requires

#### Scenario: Comment creation returns successfully
- **WHEN** the client reports success for a progress comment and returns its URL
- **THEN** the skill confirms that the URL names the target host, owner, repository, and parent Issue, and reports the URL without fetching the comment again
- **AND** it does not report successful creation of an Issue when it only posted a comment

#### Scenario: Create or comment result is uncertain
- **WHEN** a remote write times out or returns an inconclusive result
- **THEN** the skill reads recent Issues or target comments and checks the intended content and available authorship evidence before retrying
- **AND** if the result remains uncertain it reports uncertainty instead of resending or switching tools to resend

#### Scenario: Returned comment URL names another target
- **WHEN** the client reports success for a progress comment but returns no URL, or a URL whose host, owner, repository, or Issue number differs from the target
- **THEN** the skill treats the result as uncertain and looks up the Issue's actual comments before reporting or retrying

#### Scenario: Closure comment is posted before closing
- **WHEN** close posts its Closure comment
- **THEN** the skill reads that comment back and confirms its repository, parent Issue, and content before changing the Issue's state

#### Scenario: Issue is created
- **WHEN** the client returns the new Issue's URL or number
- **THEN** the skill reads the Issue back and confirms its repository and body before reporting it as created

### Requirement: Issue-specific rules coexist with shared PR and Review contracts
The repo-issue skill SHALL hold Issue bodies, progress and Closure templates. Issue close SHALL own Issue state changes while PR close SHALL own its PR target. Native safeguards and lifecycle evidence SHALL remain applicable. Formal requirements SHALL stay in OpenSpec, with Issue summaries linking published artifacts and retaining unresolved acceptance work.

#### Scenario: PR description is updated
- **WHEN** repo-pr updates its description after this capability is installed
- **THEN** its shared content frame and human or Agent attribution remain in effect

#### Scenario: Acceptance still waits for real data
- **WHEN** the work requires future data for acceptance
- **THEN** the work explanation or update identifies the necessary window, evidence, owner, and next step as relevant
- **AND** a date arriving, a review pass, or a merge does not imply acceptance or close the Issue

### Requirement: The Issue close operation is authorized and evidenced
Close SHALL require a selected Issue and a supported completed or not-planned reason, use the shared Closure-before-state-change sequence, verify state and reason, and preserve linked PRs, dependencies and parent work. Unmet required acceptance SHALL prevent a completed verdict. Cancellation SHALL explain replacement or remaining work. Retries SHALL reconcile without duplicate writes or reopening. An Issue that is already closed SHALL be reported as it is, not closed again.

#### Scenario: Completed work
- **WHEN** required acceptance has evidence and close is authorized
- **THEN** Closure links results and remaining independent work, then only the selected Issue is closed completed and verified

#### Scenario: Validation pending
- **WHEN** a PR is merged but required real-data acceptance is unavailable
- **THEN** the skill reports pending acceptance without closing the Issue as completed

#### Scenario: Cancellation
- **WHEN** the user authorizes cancelling an Issue
- **THEN** Closure explains why and the Issue is closed not planned without closing linked PRs

#### Scenario: Retry after partial failure
- **WHEN** the comment or state change may have succeeded
- **THEN** readback resolves existing steps, reuses valid evidence and reports any reason mismatch

#### Scenario: Issue was closed by a merged pull request
- **WHEN** close is requested for an Issue that is already closed, and the closing event behind its current closed state names a merged pull request
- **THEN** the skill reports the closed state and that pull request, and writes nothing unless a missing Closure was explicitly requested

#### Scenario: Closing pull request cannot be read
- **WHEN** close is requested for an already closed Issue and the tool returns no closing event, only pull requests linked to the Issue
- **THEN** the skill reports only the Issue's actual state and reason and does not say which pull request closed it

#### Scenario: An earlier close came from a pull request
- **WHEN** close is requested for an Issue that a pull request closed, that was reopened, and that a person closed again, and the read returns the reopen and the manual close after the pull request's close
- **THEN** the skill does not name the pull request as the source of the current closed state

#### Scenario: Closing event is recorded a second after the close time
- **WHEN** close is requested for an already closed Issue whose close time is 22:54:40Z and whose last close or reopen event is a close at 22:54:41Z that names a merged pull request
- **THEN** the event counts under the shared closing-event rule, and the skill reports the closed state and that pull request as its source

#### Scenario: Issue was reopened while its closing event was read
- **WHEN** close is requested, the first read shows the Issue closed, and the read its closing event was decided on shows it open
- **THEN** the skill reports that the state changed, writes nothing, and does not treat the Issue as closed or close it on the earlier reading

#### Scenario: Issue was closed again with another reason while its closing event was read
- **WHEN** close is requested, the first read shows the Issue closed as completed, and the read its closing event was decided on shows it closed as not planned at a later close time by a person
- **THEN** the skill reports not planned, the later close time, and the manual close as the source, never the earlier completed reason, and writes nothing

### Requirement: Issue entry holds its own format and write checks
The repo-issue skill and its own files SHALL contain everything needed to create, update, close, triage, claim, release, and link an Issue and to list the takeable ones: the content frame, trailer rules, association and duplicate checks, queue rules, the target resolver, the tool order and one reference per supported tool, target and authorization checks, explicit account restrictions, and write confirmation. No operation MUST require the workflow handoff document or another skill's files.

#### Scenario: Only the Issue skill is available
- **WHEN** an agent has the repo-issue skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, or close with the frame, trailer, checks, and write confirmation this capability defines
- **AND** it does not stop to look for an external format document

#### Scenario: A special case needs a complete example
- **WHEN** the post involves a human author or an unknown model
- **THEN** the skill states that its examples reference is to be read for that case
- **AND** the reference is one of the skill's own files

#### Scenario: Legacy Issue is updated
- **WHEN** an Issue written in an earlier format is updated
- **THEN** the skill appends a comment in the current format without rewriting the body

#### Scenario: The tool reference is read once the tool is chosen
- **WHEN** the skill has selected its tool for an operation
- **THEN** it reads the reference for that tool, which is one of the skill's own files, and no reference for another tool

#### Scenario: Queue operation with only the Issue skill
- **WHEN** an agent has the repo-issue skill and its references but not the workflow handoff document
- **THEN** it can list the takeable Issues and complete an authorized claim, release, triage, or dependency write
- **AND** each action the skill names for those operations has a section in the selected tool's reference

### Requirement: Issue posts have no Handoff or Author block
A new Issue body or comment MUST NOT contain a `## Handoff` or `## Author` section, a branch, a Work Item identifier, or session identifiers. A confirmed OpenSpec Change SHALL appear only as the optional References line `- OpenSpec change: <change-id>`. A dependency SHALL appear under Dependencies with the condition that releases it. Agent-assisted posts SHALL end with the trailer defined by the attribution-trailers capability.

#### Scenario: Issue created from a Change
- **WHEN** an agent creates an Issue from OpenSpec Change `add-export` on branch `feature/add-export`
- **THEN** the body has the References line `- OpenSpec change: add-export`, no branch, and no `## Handoff` or `## Author` heading
- **AND** it ends with the two trailer lines

#### Scenario: Issue created before any Change exists
- **WHEN** an agent creates an Issue from session discussion with no Change
- **THEN** the body has no Change line and no sentence saying that none exists

#### Scenario: Issue depends on other work
- **WHEN** the work cannot start until another pull request is merged
- **THEN** the body's Dependencies section links that pull request and states that it must be merged

#### Scenario: New comment follows a legacy Issue
- **WHEN** an authorized update appends to an Issue whose body has earlier Handoff and Author blocks
- **THEN** the existing body is unchanged and the new comment has neither block

### Requirement: Issue operations take their repository from the resolved target
The skill SHALL obtain the repository for create, update, and close from the shared target resolution when the request does not name one, and MUST NOT require the user to state a repository that local git configuration already identifies. An Issue named by full URL SHALL fix the target by that URL. A bare Issue number SHALL be read against the resolved repository.

#### Scenario: Create without a named repository
- **WHEN** the user asks to open an Issue in a checkout whose remotes identify one repository
- **THEN** the skill creates the Issue in that repository without asking which repository is meant

#### Scenario: Issue named by URL in another repository
- **WHEN** the user asks to update an Issue by a URL whose repository differs from the checkout's resolved repository
- **THEN** the skill targets the repository in the URL and states that it differs from the checkout

#### Scenario: Bare number with an unresolved repository
- **WHEN** the user asks to close `#12` and the target resolution reports several candidate repositories
- **THEN** the skill lists the candidates and asks before any remote call

### Requirement: Delegated Issue operations name the agent that posts
When operating for a caller, the Issue agent SHALL write the trailer with its own tool and model, and SHALL accept no tool or model from the caller. An unknown own model SHALL omit the model line and be reported without blocking. When the supplied content already ends with a trailer, the agent SHALL replace it with its own and MUST NOT write two.

#### Scenario: Issue agent posts a progress comment
- **WHEN** a Codex session using `gpt-6.1-terra` delegates a progress comment to the Issue agent, which runs on `gpt-5.6-terra`
- **THEN** the comment ends with `Co-Authored-By: Codex <noreply@openai.com>` and `AI-Assisted-By: gpt-5.6-terra`
- **AND** it does not name `gpt-6.1-terra`

#### Scenario: Agent's own model is unknown
- **WHEN** the Issue agent cannot establish its own model
- **THEN** it posts with the `Co-Authored-By` line alone and reports the omitted model line

### Requirement: A dedicated Issue agent handles delegated Issue operations
A dedicated Issue agent named `repo-issue-agent` SHALL be available for Claude Code and Codex to perform `repo-issue` operations, including the queue operations, on behalf of a calling session, following this capability's format, write checks, and write confirmation. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates an Issue update
- **WHEN** a session asks the Issue agent to add a progress comment to a confirmed Issue
- **THEN** the agent verifies the full repository and Issue target, appends one comment, confirms the returned URL names that Issue, and returns the URL
- **AND** its result is `confirmed` with the level `returned-url`, meaning the comment passed the level that applies to it and was not read back

#### Scenario: Caller delegates a close
- **WHEN** a session asks the Issue agent to close a confirmed Issue
- **THEN** the agent reads the Closure comment back before closing and its result states that the Closure and the final state were read back

#### Scenario: Caller delegates a claim
- **WHEN** a session asks the Issue agent to claim a confirmed Issue that can be taken
- **THEN** the agent assigns the acting account, reads the Issue back, and returns `confirmed` with the level `read-back` and the claim status `claimed`

#### Scenario: Delegated claim collides
- **WHEN** the agent's read-back after assigning shows another assignee
- **THEN** it withdraws its own assignee and returns the claim status `collision` with the other account and the withdrawal's result

#### Scenario: Caller delegates the takeable list
- **WHEN** a session asks the Issue agent for the takeable Issues
- **THEN** the agent returns the ordered list, says whether it is complete, and writes nothing

#### Scenario: Queue operation without a post needs no caller identity
- **WHEN** a session delegates a claim, triage, or dependency write without supplying its tool or model
- **THEN** the agent performs it, because the operation posts nothing

#### Scenario: Delegated release uses the posting agent's identity
- **WHEN** a session delegates an authorized release without supplying a tool or model
- **THEN** the Issue agent posts the release summary with its own trailer and follows the release operation's existing readback and assignee rules

### Requirement: Issue operations route to their own reading group
The Issue entry SHALL expose all eight operations with their authorized effects and completion evidence. Direct and delegated callers SHALL load lifecycle or queue instructions according to the operation. The entry description SHALL agree with the confirmation level for the requested write.

#### Scenario: Reply to an Issue
- **WHEN** a caller requests an ordinary progress reply
- **THEN** update uses lifecycle instructions without loading the queue guide and confirms success from a returned URL naming the correct host, owner, repository and parent Issue
- **AND** an absent or mismatched URL requires reconciliation before any resend

#### Scenario: Release uses queue instructions
- **WHEN** a caller delegates release of a held Issue
- **THEN** queue instructions require read-back of the prepared comment on that Issue with its author and time before removal, followed by verification of the assignee change

#### Scenario: The entry selects the group
- **WHEN** the user chooses create, update or close, or chooses next, claim, release, triage or block
- **THEN** the entry points respectively to its lifecycle or queue reference, and both groups can use the entry's shared rules and the selected tool reference
