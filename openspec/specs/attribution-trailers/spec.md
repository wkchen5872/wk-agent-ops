# attribution-trailers Specification

## Purpose
Defines the attribution trailer an agent writes at the end of a commit message, an Issue post, or a pull request post: the default two lines, how the tool's email is chosen, how a repository overrides the format, and how the skills that write trailers stay consistent.

## Requirements

### Requirement: Agent-written content ends with the default two-line trailer
New commit messages, Issue bodies and comments, and pull request descriptions and replies that an agent composes or posts SHALL end with the bundled script’s `Co-Authored-By` line and any `AI-Assisted-By` line, in that order. The tool and the model are those of the agent writing now. Issue and pull request posts SHALL place the trailer as the last block of the post without a heading.

#### Scenario: Claude Code posts an Issue comment
- **WHEN** a Claude Code session running `Claude Opus 5.5` adds an Issue comment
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
The model SHALL be the writing session's own as known at write time. A model its launcher stated when starting the session SHALL count as known only while the session has no later information about its model. When no model is known, the writer SHALL omit the whole `AI-Assisted-By` line, report the omission, and still complete the write. It MUST NOT use a tool name, a placeholder, a definition alias, or a model taken from source records, its caller, or another agent.

#### Scenario: Model cannot be established
- **WHEN** the posting session cannot establish its current model and no launcher stated one
- **THEN** the post ends with the `Co-Authored-By` line alone and the report names the omitted line

#### Scenario: Launcher stated a model and nothing changed
- **WHEN** a session was started with a prompt stating its model is `gpt-6.1-sol` and it has no other model information
- **THEN** its trailer has `AI-Assisted-By: gpt-6.1-sol`

#### Scenario: Session knows its model changed
- **WHEN** a session was started with a stated model `opus` and knows it now runs `Claude Fable 5.2`
- **THEN** its trailer has `AI-Assisted-By: Claude Fable 5.2`

#### Scenario: Agent definition names an alias
- **WHEN** an agent whose definition says `model: haiku` knows from its runtime that it runs `claude-haiku-4-5`
- **THEN** its trailer has `AI-Assisted-By: claude-haiku-4-5`, not `haiku`

### Requirement: Trailers carry attribution only
The trailer MUST NOT contain session identifiers, a posting-agent line, a role, a machine alias, a time, an absolute local path, a hostname, or a credential. Each write SHALL describe the session writing now and MUST NOT accumulate earlier rounds' attribution.

#### Scenario: Default trailer on a review reply
- **WHEN** a review session posts a reply
- **THEN** the reply contains no `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`, or `Committed-By` line

### Requirement: Trailer rules are identical in every skill that writes them
The commit, Issue, and pull request skills SHALL each ship their own copy of the trailer script, and those copies SHALL be identical. The project's checks SHALL report a difference before release.

#### Scenario: One copy is edited alone
- **WHEN** the trailer script in one of the three skills differs from another
- **THEN** the project's checks fail and name the differing files

### Requirement: A bundled script prints the trailer
Each skill that writes a trailer SHALL ship a script that prints the trailer lines for a given tool and an optional model, and nothing else. The writer SHALL append the script's output unchanged as the last lines of the content. The script SHALL print `Co-Authored-By` first and `AI-Assisted-By` second, SHALL omit the second line when neither an explicit model nor the Pi runtime fallback supplies one, and SHALL exit non-zero without output when no tool is given.

#### Scenario: Tool and model are given
- **WHEN** the script is run with tool `Claude Code` and model `Claude Opus 5.5`
- **THEN** it prints exactly `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: Claude Opus 5.5`

#### Scenario: Model is not given
- **WHEN** the script is run outside Pi with tool `Codex` and no model
- **THEN** it prints only `Co-Authored-By: Codex <noreply@openai.com>`

#### Scenario: Tool is not given
- **WHEN** the script is run without a tool
- **THEN** it prints no trailer line and exits non-zero

#### Scenario: Tool has no verified mapping
- **WHEN** the script is run with tool `Antigravity` and model `Gemini 3`
- **THEN** it prints `Co-Authored-By: Antigravity` and `AI-Assisted-By: Gemini 3`

### Requirement: The trailer names the agent that performs the write
The tool and the model in a trailer SHALL be those of the agent session that performs the write. When a subagent or a delegated agent performs the write, the trailer SHALL name that agent's own tool and model, not its caller's. No trailer line SHALL distinguish a delegating session from the executing one, and `Committed-By` MUST NOT be written.

#### Scenario: Delegated commit agent on a lighter model
- **WHEN** a Claude Code session running `Claude Fable 5.2` delegates a commit to an agent running `claude-haiku-4-5`
- **THEN** the commit ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: claude-haiku-4-5`
- **AND** it has no `Committed-By` line and does not name `Claude Fable 5.2`

#### Scenario: Root session writes for itself
- **WHEN** a Codex session running `gpt-6.1-terra` posts an Issue comment itself
- **THEN** the comment ends with `Co-Authored-By: Codex <noreply@openai.com>` and `AI-Assisted-By: gpt-6.1-terra`

#### Scenario: Pi session without a stated model
- **WHEN** a Pi session, root or subagent, whose runtime publishes `PI_MODEL=gpt-6-luna` writes a commit and passes no model to the script
- **THEN** the commit ends with `Co-Authored-By: Pi` and `AI-Assisted-By: gpt-6-luna`

#### Scenario: Pi model variable outside Pi
- **WHEN** the script runs outside a Pi session with no model given and `PI_MODEL` present in the environment
- **THEN** it prints the `Co-Authored-By` line alone
