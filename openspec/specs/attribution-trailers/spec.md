# attribution-trailers Specification

## Purpose
Defines the attribution trailer an agent writes at the end of a commit message, an Issue post, or a pull request post: the default two lines, how the tool's email is chosen, how a repository overrides the format, and how the skills that write trailers stay consistent.

## Requirements

### Requirement: Agent-written content ends with the default two-line trailer
New commit messages, Issue bodies and comments, and pull request descriptions and replies that an agent composes or posts SHALL end with `Co-Authored-By: <tool> <email>` followed by `AI-Assisted-By: <model>`, unless a valid repository override applies. The tool is the one writing now and the model is the current root session's. Issue and pull request posts SHALL place the trailer as the last block of the post without a heading.

#### Scenario: Claude Code posts an Issue comment
- **WHEN** a Claude Code root session running `Claude Opus 5.5` adds an Issue comment
- **THEN** the comment ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: Claude Opus 5.5`
- **AND** the comment has no `## Author` heading

#### Scenario: Same session commits and opens a pull request
- **WHEN** one session makes a commit and then writes the pull request description
- **THEN** the commit message and the description end with the same attribution lines

#### Scenario: Existing pull request description is updated
- **WHEN** an agent updates a pull request description that already exists
- **THEN** the trailer follows the pull request entry's update rules: only an existing trailing trailer is replaced, and none is added to an earlier-format or plain description

### Requirement: Human-direct content carries no trailer
Content a human writes and posts with no agent involved SHALL carry no trailer. Content an agent composes or posts at a human's request SHALL carry the trailer of that agent.

#### Scenario: Human writes an Issue directly
- **WHEN** a human writes and publishes an Issue without agent participation
- **THEN** the Issue has no trailer lines and no invented agent fields

#### Scenario: Agent posts for a human
- **WHEN** a human asks an agent to prepare and publish a comment
- **THEN** the comment ends with that agent's trailer

### Requirement: Tool email follows the verified mapping
The `Co-Authored-By` line SHALL include an email only for a tool in the verified mapping: Codex maps to `noreply@openai.com` and Claude Code maps to `noreply@anthropic.com`. Any other tool, including Pi, SHALL be written by name alone. The same mapping SHALL apply to commits, Issues, and pull requests, and an address MUST NOT be guessed.

#### Scenario: Codex posts a pull request reply
- **WHEN** a Codex session posts a pull request reply
- **THEN** the first trailer line is `Co-Authored-By: Codex <noreply@openai.com>`

#### Scenario: Tool has no verified mapping
- **WHEN** a session in a tool outside the mapping posts an Issue
- **THEN** the first trailer line is `Co-Authored-By: <tool name>` with no email

### Requirement: The model is the one the session knows when it writes
The model SHALL be the current root session's as known at write time. A model its launcher stated when starting the session SHALL count as known only while the session has no later information about its model. When no model is known, the writer SHALL omit the whole `AI-Assisted-By` line, report the omission, and still complete the write. It MUST NOT use a tool name, a placeholder, or a model taken from source records or another agent.

#### Scenario: Model cannot be established
- **WHEN** the posting session cannot establish its current model and no launcher stated one
- **THEN** the post ends with the `Co-Authored-By` line alone and the report names the omitted line

#### Scenario: Launcher stated a model and nothing changed
- **WHEN** a session was started with a prompt stating its model is `gpt-6.1-sol` and it has no other model information
- **THEN** its trailer has `AI-Assisted-By: gpt-6.1-sol`

#### Scenario: Session knows its model changed
- **WHEN** a session was started with a stated model `opus` and knows it now runs `Claude Fable 5.2`
- **THEN** its trailer has `AI-Assisted-By: Claude Fable 5.2`

### Requirement: Trailers carry attribution only
The trailer MUST NOT contain session identifiers, a posting-agent line, a role, a machine alias, a time, an absolute local path, a hostname, or a credential, with or without an override. Each write SHALL describe the session writing now and MUST NOT accumulate earlier rounds' attribution.

#### Scenario: Default trailer on a review reply
- **WHEN** a review session posts a reply with the default format
- **THEN** the reply contains no `SESSION-ID`, `XIRP-SESSION-ID`, or `Posted-By` line

### Requirement: A repository can override the trailer format
When the working tree the write is made from contains `docs/agent-trailers.md` with exactly one fenced code block, and the write targets that checkout's repository, the writer SHALL use that block as the trailer template for commits, Issues, and pull requests in place of the default. The file as it is in the working tree SHALL be used, and it is repository-owned and tracked in version control.

#### Scenario: Repository adds a fixed line
- **WHEN** the override template holds `Co-Authored-By: {tool} {email}`, `AI-Assisted-By: {model}`, and a literal third line `Team: platform`
- **THEN** commits and posts written in that repository end with all three lines in the template's order

#### Scenario: Repository drops the email
- **WHEN** the override template's first line is `Co-Authored-By: {tool}`
- **THEN** a Claude Code session writes `Co-Authored-By: Claude Code` with no email

#### Scenario: No override file
- **WHEN** `docs/agent-trailers.md` does not exist
- **THEN** the writer uses the default two lines without reporting anything

### Requirement: The override applies only to its own repository
A post or commit that targets a repository other than the one checked out in the working tree, or that is written with no working tree of the target repository, SHALL use the default format. The writer MUST NOT fetch an override over the network. For a pull request, the target repository is the base or the head repository.

#### Scenario: Issue in another repository
- **WHEN** a session working in repository A, which has an override, creates an Issue in repository B
- **THEN** the Issue ends with the default two lines

#### Scenario: Pull request from a fork checkout
- **WHEN** a session in a fork's working tree that has an override opens a pull request whose head is that fork
- **THEN** the description uses the override from that working tree

### Requirement: An override must keep both attribution lines unaltered
An override template SHALL contain exactly one `Co-Authored-By` line whose value is `{tool} {email}` or `{tool}`, and exactly one `AI-Assisted-By` line whose value is `{model}`. Keys SHALL be compared without regard to letter case. Otherwise the writer SHALL use the default format, report the override as invalid with the reason, and still complete the write.

#### Scenario: Override drops the model line
- **WHEN** the override template contains only a `Co-Authored-By` line
- **THEN** the post ends with the default two lines
- **AND** the report states that the override was ignored because `AI-Assisted-By` is missing

#### Scenario: Override hard-codes the tool
- **WHEN** the override's first line is `Co-Authored-By: Claude Code <noreply@anthropic.com>` with no placeholder
- **THEN** a Codex session writes the default two lines with its own tool and reports the override as invalid

#### Scenario: Override repeats an attribution key
- **WHEN** the template has `Co-Authored-By: {tool} {email}` and also `co-authored-by: {tool}`
- **THEN** the writer uses the default two lines and reports the duplicated key

#### Scenario: File has no block or several
- **WHEN** `docs/agent-trailers.md` has no fenced code block, or more than one
- **THEN** the writer uses the default two lines and reports the reason

### Requirement: An override adds only literal lines
Any other template line SHALL be literal `Key: value` text. A template SHALL be invalid, and handled as an invalid override, when a line uses a placeholder other than `{tool}`, `{email}`, and `{model}`, or uses a reserved key in any letter case: `Committed-By`, `Refs`, `Closes`, `Fixes`, `Resolves`, `SESSION-ID`, `XIRP-SESSION-ID`, or `Posted-By`.

#### Scenario: Literal team line is accepted
- **WHEN** the template's only extra line is `Team: platform`
- **THEN** the override is valid and that line is written as given

#### Scenario: Override tries to add a session line
- **WHEN** the template has a line `SESSION-ID: example-id`
- **THEN** the writer uses the default two lines and reports the reserved key

#### Scenario: Override uses an unknown placeholder
- **WHEN** the template has a line `Reviewed-By: {reviewer}`
- **THEN** the writer uses the default two lines and reports the unsupported placeholder

#### Scenario: Override duplicates a commit trailer
- **WHEN** the template has a line beginning `Refs:` or `Committed-By:`
- **THEN** the writer uses the default two lines and reports the reserved key

#### Scenario: Reserved key in another letter case
- **WHEN** the template has a line `refs: #33`
- **THEN** the writer uses the default two lines and reports the reserved key

### Requirement: An override line never carries data a trailer may not disclose
A literal template line whose value contains an absolute local path, a hostname, a credential, or a session identifier SHALL make the override invalid, handled as any invalid override. So SHALL a value that pairs a closing keyword (any form of close, fix or resolve) with an Issue or pull request reference, because the rule against closing keywords in commits and posts takes precedence over an override.

#### Scenario: Literal line holds a local path
- **WHEN** the template has a line `Source: /Users/example/private`
- **THEN** the writer uses the default two lines and reports that the line holds data a trailer may not disclose

#### Scenario: Literal line holds a closing keyword
- **WHEN** the template has a line `Note: Fixes #19` and a session writes a pull request description that addresses Issue #19
- **THEN** the description ends with the default two lines, still uses `Refs` for the Issue, and contains no `Fixes #19`

#### Scenario: Harmless literal text still passes
- **WHEN** the template's extra line is `Team: platform fixes squad`
- **THEN** the override is valid, since the value pairs no closing keyword with a reference

### Requirement: An invalid override changes nothing else about the write
When an override is invalid or cannot be read, the writer SHALL fall back to the default trailer only; the target, the content, the references, and every other decision of the write SHALL be the same as with no override file.

#### Scenario: Invalid override on a commit with references
- **WHEN** a commit that carries `Refs: #19` is written in a repository whose override is invalid
- **THEN** the message has `Refs: #19` followed by the default two lines, and the commit is not blocked

### Requirement: The installer never writes the override file
The installer MUST NOT create, overwrite, or delete `docs/agent-trailers.md` in a target repository.

#### Scenario: Reinstall over an existing override
- **WHEN** the installer runs in a repository that already has `docs/agent-trailers.md`
- **THEN** the file's content is unchanged afterwards

#### Scenario: First install
- **WHEN** the installer runs in a repository without the file
- **THEN** no `docs/agent-trailers.md` exists afterwards

### Requirement: Trailer rules are identical in every skill that writes them
The commit, Issue, and pull request skills SHALL each hold the trailer rules they need, and those copies SHALL be identical. The project's checks SHALL report a difference before release.

#### Scenario: One copy is edited alone
- **WHEN** the trailer rules in one of the three skills differ from another
- **THEN** the project's checks fail and name the differing files
