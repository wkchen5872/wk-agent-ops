# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

### Requirement: Issue-specific rules coexist with shared PR and Review contracts
The github-issue skill SHALL hold Issue bodies, progress and Closure templates. Issue close SHALL own Issue state changes while PR close SHALL own its PR target. Native safeguards and lifecycle evidence SHALL remain applicable. Formal requirements SHALL stay in OpenSpec, with Issue summaries linking published artifacts and retaining unresolved acceptance work.

#### Scenario: PR description is updated
- **WHEN** github-pr updates its description after this capability is installed
- **THEN** its shared content frame and human or Agent attribution remain in effect

#### Scenario: Acceptance still waits for real data
- **WHEN** the work requires future data for acceptance
- **THEN** the work explanation or update identifies the necessary window, evidence, owner, and next step as relevant
- **AND** a date arriving, a review pass, or a merge does not imply acceptance or close the Issue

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

## REMOVED Requirements

### Requirement: Author identifies the current posting agent
**Reason**: Issue posts no longer carry an Author block or session identifiers; attribution is the two-line trailer defined by the attribution-trailers capability.
**Migration**: New posts end with the shared trailer. Earlier posts keep their Author block and are not rewritten.

### Requirement: A delegated Issue post names the posting agent
**Reason**: `Posted-By` is removed; a delegated post carries only the caller's tool and model.
**Migration**: The Issue agent writes the caller-supplied trailer and adds no line of its own. Earlier posts that contain `Posted-By` are not rewritten.

### Requirement: An Issue post written by the session itself has no Posted-By
**Reason**: No post contains `Posted-By` any more, so the distinction it drew no longer exists.
**Migration**: None; the attribution-trailers capability forbids a posting-agent line in the default trailer.
