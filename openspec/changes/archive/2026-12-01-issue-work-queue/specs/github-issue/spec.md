# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Issue closure is independently authorized and evidenced`
- TO: `### Requirement: The Issue close operation is authorized and evidenced`

## MODIFIED Requirements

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
- **WHEN** close is requested for an Issue that a pull request closed, that was reopened, and that a person closed again
- **THEN** the skill does not name the pull request as the source of the current closed state

### Requirement: Issue entry holds its own format and write checks
The repo-issue skill and its own files SHALL contain everything needed to create, update, close, triage, claim, release, and link an Issue and to list the takeable ones: the content frame, trailer rules, association and duplicate checks, queue rules, the target resolver, the tool order and one reference per supported tool, target and authorization checks, explicit account restrictions, and write confirmation. No operation MUST require the workflow handoff document or another skill's files.

#### Scenario: Only the Issue skill is available
- **WHEN** an agent has the repo-issue skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, or close with the frame, trailer, checks, and write confirmation this capability defines
- **AND** it does not stop to look for an external format document

#### Scenario: A special case needs a complete example
- **WHEN** the post involves a human author, an unknown model, or a repository trailer override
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

### Requirement: A dedicated Issue agent can execute Issue operations for a caller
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

#### Scenario: Delegated release needs the caller's tool
- **WHEN** a session delegates a release without supplying its tool
- **THEN** the agent writes nothing and returns that the tool is missing
