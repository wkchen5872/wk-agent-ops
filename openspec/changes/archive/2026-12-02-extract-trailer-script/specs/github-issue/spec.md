# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: Delegated Issue operations keep the caller's identity
**Reason**: Reversed. The agent that performs the write is the one recorded, for commits, Issues, and pull requests alike.
**Migration**: Callers stop passing `tool` and `model`. Posts made through the Issue agent carry the Issue agent's tool and model. See "Delegated Issue operations name the agent that posts".

### Requirement: A dedicated Issue agent can execute Issue operations for a caller
**Reason**: Its delegated release scenario still required the caller's tool.
**Migration**: See "A dedicated Issue agent handles delegated Issue operations", which preserves queue routing and readback while using the posting agent's identity for release.
