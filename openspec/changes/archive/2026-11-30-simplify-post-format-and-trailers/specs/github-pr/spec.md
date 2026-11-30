# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: PR Author includes native and Xirp session identifiers independently
**Reason**: Pull request posts no longer carry an Author block or session identifiers; attribution is the two-line trailer defined by the attribution-trailers capability.
**Migration**: New posts end with the shared trailer. Earlier posts keep their Author block and are not rewritten.

### Requirement: Session discovery actively checks the current runtime before falling back
**Reason**: No post records a session identifier, so nothing is looked up before posting.
**Migration**: None; the lookup step is deleted from the skill.

### Requirement: Consumers preserve session namespaces and legacy Author compatibility
**Reason**: No workflow reads session identifiers from a post any more; change-review no longer locates an implementer from them.
**Migration**: A person who needs an earlier post's session identifier reads it from that post directly. A repair is handed over through the handoff loop, or to a session the user names.

### Requirement: A delegated PR post names the posting agent
**Reason**: `Posted-By` is removed; a delegated post carries only the caller's tool and model.
**Migration**: The PR agent writes the caller-supplied trailer and adds no line of its own. Earlier posts that contain `Posted-By` are not rewritten.

### Requirement: A PR post written by the session itself has no Posted-By
**Reason**: No post contains `Posted-By` any more, so the distinction it drew no longer exists.
**Migration**: None; the attribution-trailers capability forbids a posting-agent line in the default trailer.

### Requirement: Posted-By never identifies an author or a handoff target
**Reason**: Posts are no longer read to find an implementer or a session to notify, and `Posted-By` is no longer written.
**Migration**: None; the consumer that read these fields is removed from change-review.
