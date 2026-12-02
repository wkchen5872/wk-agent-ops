# Spec Delta

## ADDED Requirements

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

## REMOVED Requirements

### Requirement: A commit made by create uses the shared trailer
**Reason**: It described the repository override and the absence of `Committed-By` for root sessions; both concepts are removed.
**Migration**: See "A commit made by create ends with the shared trailer".

### Requirement: Delegated operations keep the caller's identity
**Reason**: Reversed. The agent that performs the write is the one recorded, for commits, Issues, and pull requests alike.
**Migration**: Callers stop passing `tool` and `model`. Posts made through the PR agent carry the PR agent's tool and model. See "Delegated operations name the agent that posts".
