# Spec Delta

## ADDED Requirements

### Requirement: Work associations use one recognizable form
A new post SHALL state a confirmed OpenSpec Change as the References line `- OpenSpec change: <change-id>` and work it directly addresses as `- Refs #N`, or `- Refs <full URL>` in another repository. Work it waits on SHALL be listed under Dependencies with the release condition. Any other mention of a Change, Issue or pull request SHALL be background and MUST NOT be read as a direct association or a dependency.

#### Scenario: Reader resolves a Change from a new-format Issue
- **WHEN** a workflow reads an Issue whose References contain `- OpenSpec change: add-export`
- **THEN** it takes `add-export` as that Issue's confirmed Change

#### Scenario: Prose mention is background
- **WHEN** an Issue body says it follows up on `add-export` and has no References line for it
- **THEN** no workflow treats `add-export` as that Issue's Change

#### Scenario: Dependency is not a direct association
- **WHEN** a pull request lists Issue #21 under Dependencies and `- Refs #19` under References
- **THEN** only #19 is passed on as directly addressed work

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

## RENAMED Requirements

- FROM: `### Requirement: Review reports expose session and Git baseline explicitly`
- TO: `### Requirement: Review reports expose the Git baseline explicitly`
- FROM: `### Requirement: Checkpoint summarizes recoverable published context`
- TO: `### Requirement: Pause and transfer summaries stay recoverable`

## MODIFIED Requirements

### Requirement: Provenance records known event participants safely
Agent posts SHALL record only the current tool and the known root-session model, as the trailer defined by the attribution-trailers capability. They MUST NOT record session identifiers, a posting agent, an Author mode, a human account, or a machine. An unknown model SHALL be omitted and reported. Pure human-direct posts SHALL carry no trailer or Agent metadata. Earlier records SHALL remain readable without rewriting history.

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
- **AND** it has no `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`, mode or human-account line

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

#### Scenario: Old Author contains removed fields
- **WHEN** a reader opens an existing record with an Author block, session identifiers, `Posted-By`, or mode and human-account fields
- **THEN** that record is left as written and none of those fields is copied into new output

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

### Requirement: Closure preserves outcome evidence before state mutation
Closing an Issue or PR SHALL first publish and confirm a Closure and Next actions summary, with the shared trailer for Agent-assisted content and none for pure human-direct content. Closure SHALL explain intended outcome, delivered or cancelled scope, verification, remaining work and references. Only then SHALL the authorized state change run and be read back. Summaries SHALL NOT attest unperformed close or merge actions. Partial results and retries SHALL be reconciled independently.

#### Scenario: Summary succeeded but close failed
- **WHEN** Closure was confirmed but the state operation failed
- **THEN** the result preserves the summary URL and actual state, and retry reuses unchanged valid evidence

#### Scenario: Summary result is uncertain
- **WHEN** the closure comment times out or cannot be verified
- **THEN** the skill reconciles the comment before closing or posting again

#### Scenario: New work arrives before closing
- **WHEN** the target changes after summary preparation
- **THEN** the skill reconciles scope or version and publishes new closure evidence when needed

### Requirement: Reference examples demonstrate the full publication lifecycle
Skill references SHALL provide coherent examples of create, update, review, fix, pass and closure with the shared frame. Synthetic identities, revisions and results SHALL be labeled. Examples SHALL cover human authors, an unknown model, a repository trailer override, local-only records, cancellation and partial failure. They SHALL be the complete examples for their own skill and SHALL agree with the frame that skill holds, without depending on a separate format document.

#### Scenario: Full PR lifecycle
- **WHEN** a reader follows the PR reference through repair and closure
- **THEN** Finding IDs, versions, trailers and Next actions remain consistent across rounds

#### Scenario: Human and unknown metadata
- **WHEN** a human posts directly or the model is unknown
- **THEN** the human example carries no trailer and the Agent example omits the model line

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
