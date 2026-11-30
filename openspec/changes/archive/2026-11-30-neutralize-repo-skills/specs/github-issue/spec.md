## MODIFIED Requirements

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

### Requirement: Issue entry holds its own format and write checks
The repo-issue skill and its own files SHALL contain everything needed to create, update, and close an Issue: the content frame, trailer rules, association and duplicate checks, the target resolver, the tool order and one reference per supported tool, target and authorization checks before writing, explicit account restrictions, and write confirmation. Completing an authorized operation MUST NOT require reading the workflow handoff document or another skill's files.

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

### Requirement: A dedicated Issue agent can execute Issue operations for a caller
A dedicated Issue agent named `repo-issue-agent` SHALL be available for Claude Code and Codex to perform `repo-issue` operations on behalf of a calling session, following this capability's format, write checks, and write confirmation. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates an Issue update
- **WHEN** a session asks the Issue agent to add a progress comment to a confirmed Issue
- **THEN** the agent verifies the full repository and Issue target, appends one comment, confirms the returned URL names that Issue, and returns the URL
- **AND** its result is `confirmed` with the level `returned-url`, meaning the comment passed the level that applies to it and was not read back

#### Scenario: Caller delegates a close
- **WHEN** a session asks the Issue agent to close a confirmed Issue
- **THEN** the agent reads the Closure comment back before closing and its result states that the Closure and the final state were read back

## ADDED Requirements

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
