# Spec Delta

## MODIFIED Requirements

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

### Requirement: Reference examples demonstrate the full publication lifecycle
Skill references SHALL provide coherent examples of create, update, review, fix, pass and closure with the shared frame. Synthetic identities, revisions and results SHALL be labeled. Examples SHALL cover human authors, an unknown model, local-only records, cancellation and partial failure. They SHALL be the complete examples for their own skill and SHALL agree with the frame that skill holds, without depending on a separate format document.

#### Scenario: Full PR lifecycle
- **WHEN** a reader follows the PR reference through repair and closure
- **THEN** Finding IDs, versions, trailers and Next actions remain consistent across rounds

#### Scenario: Human and unknown metadata
- **WHEN** a human posts directly or the model is unknown
- **THEN** the human example carries no trailer and the Agent example omits the model line
