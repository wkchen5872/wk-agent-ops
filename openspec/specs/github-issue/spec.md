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
The skill SHALL use available configured gh or GitHub MCP with full host/owner/repository and authorized operation, verify actual stored results, and reconcile uncertain writes before retrying. It MUST NOT install clients, change authentication, perform probe writes, or treat read permission as write permission. Missing capabilities and denials SHALL stop the affected operation with an accurate report.

#### Scenario: Comment permission exists without body-edit capability
- **WHEN** the selected client can read the Issue and create comments but cannot edit Issue bodies
- **THEN** an authorized update can proceed using comment capability and readback

#### Scenario: Comment creation returns successfully
- **WHEN** the client returns a comment URL or identifier
- **THEN** the skill reads back that specific comment, confirms its repository, parent Issue, and content, and reports its URL
- **AND** it does not report successful creation of an Issue when it only posted a comment

#### Scenario: Create or comment result is uncertain
- **WHEN** a remote write times out or returns an inconclusive result
- **THEN** the skill reads recent Issues or target comments and checks the intended content and available authorship evidence before retrying
- **AND** if the result remains uncertain it reports uncertainty instead of resending or switching tools to resend

### Requirement: Issue-specific rules coexist with shared PR and Review contracts
The github-issue skill SHALL hold Issue bodies, progress and Closure templates. Issue close SHALL own Issue state changes while PR close SHALL own its PR target. Native safeguards and lifecycle evidence SHALL remain applicable. Formal requirements SHALL stay in OpenSpec, with Issue summaries linking published artifacts and retaining unresolved acceptance work.

#### Scenario: PR description is updated
- **WHEN** github-pr updates its description after this capability is installed
- **THEN** its shared content frame and human or Agent attribution remain in effect

#### Scenario: Acceptance still waits for real data
- **WHEN** the work requires future data for acceptance
- **THEN** the work explanation or update identifies the necessary window, evidence, owner, and next step as relevant
- **AND** a date arriving, a review pass, or a merge does not imply acceptance or close the Issue

### Requirement: Issue closure is independently authorized and evidenced
Close SHALL require a selected Issue and supported completed or not-planned reason. It SHALL use the shared Closure-before-state-change sequence, verify state and reason, and preserve linked PRs, dependencies and parent work. Required unmet acceptance SHALL prevent a completed verdict. Cancellation SHALL explain replacement or remaining work. Retries SHALL reconcile existing comments and states without duplicate writes or implicit reopening.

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

### Requirement: Issue entry holds its own format and write checks
The github-issue skill and its own references SHALL contain everything needed to create, update, and close an Issue: the content frame, trailer rules, association and duplicate checks, target and authorization checks before writing, explicit account restrictions, and readback. Completing an authorized operation MUST NOT require reading the workflow handoff document or another skill's files.

#### Scenario: Only the Issue skill is available
- **WHEN** an agent has the github-issue skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, or close with the frame, trailer, checks, and readback this capability defines
- **AND** it does not stop to look for an external format document

#### Scenario: A special case needs a complete example
- **WHEN** the post involves a human author, an unknown model, or a repository trailer override
- **THEN** the skill states that its examples reference is to be read for that case
- **AND** the reference is one of the skill's own files

#### Scenario: Legacy Issue is updated
- **WHEN** an Issue written in an earlier format is updated
- **THEN** the skill appends a comment in the current format without rewriting the body

### Requirement: A dedicated Issue agent can execute Issue operations for a caller
A dedicated Issue agent SHALL be available for Claude Code and Codex to perform `github-issue` operations on behalf of a calling session, following this capability's format, write checks, and readback. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates an Issue update
- **WHEN** a session asks the Issue agent to add a progress comment to a confirmed Issue
- **THEN** the agent verifies the full repository and Issue target, appends one comment, reads it back, and returns its URL

### Requirement: Delegated Issue operations keep the caller's identity
When operating for a caller, the Issue agent SHALL write the trailer with the caller-supplied tool and model, and MUST NOT substitute or add its own. A missing tool SHALL stop the write and be reported. A missing model SHALL omit the model line and be reported without blocking.

#### Scenario: Caller identity is supplied
- **WHEN** a Codex session using `gpt-6.1-terra` delegates a progress comment to the Issue agent, whose definition uses `gpt-5.6-terra`
- **THEN** the comment ends with `Co-Authored-By: Codex <noreply@openai.com>` and `AI-Assisted-By: gpt-6.1-terra`
- **AND** it names neither the Issue agent nor `gpt-5.6-terra`

#### Scenario: Caller identity is missing
- **WHEN** the caller does not supply its tool
- **THEN** the agent writes nothing and returns that the tool is missing

#### Scenario: Caller model is missing
- **WHEN** the caller supplies its tool but not its model
- **THEN** the agent posts with the `Co-Authored-By` line alone and reports the omitted model line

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
