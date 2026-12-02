# Spec Delta

## ADDED Requirements

### Requirement: The commit names the agent that executes it
The commit writer, whether run as the skill by a root session or as a provider-native commit agent, SHALL attribute the commit to itself: its own tool in `Co-Authored-By` and its own model in `AI-Assisted-By`. It SHALL accept no tool or model from its caller, MUST NOT ask the user for a model name, and SHALL NOT let attribution select or override its runtime model or reasoning effort. An unknown own model SHALL omit the model line and be reported without blocking the commit.

#### Scenario: Root session commits through the skill
- **WHEN** a Claude Code root session running `Claude Opus 5.5` runs the skill itself
- **THEN** the commit ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>` and `AI-Assisted-By: Claude Opus 5.5`

#### Scenario: Codex commit agent executes the commit
- **WHEN** a Codex root session using `gpt-6.1-terra` delegates the commit to `git-commit-writer-agent`, which runs on `gpt-5.6-luna`
- **THEN** the commit ends with `Co-Authored-By: Codex <noreply@openai.com>` and `AI-Assisted-By: gpt-5.6-luna`
- **AND** it does not name `gpt-6.1-terra`

#### Scenario: Caller still passes an identity
- **WHEN** a caller passes `assisting_model=Claude Opus 5.5` to a commit agent running on `claude-haiku-4-5`
- **THEN** the value is ignored and the commit has `AI-Assisted-By: claude-haiku-4-5`

#### Scenario: Own model is unknown
- **WHEN** the writer cannot establish its own model
- **THEN** it commits with the `Co-Authored-By` line alone and reports the omitted model line
- **AND** it does not ask the user for a model name

### Requirement: Commit messages end with the scripted trailer
The commit writer SHALL end each generated commit message with the output of the bundled trailer script for its own tool and model: `Co-Authored-By`, then `AI-Assisted-By` when its model is known. An unmapped tool keeps its name without an email. A `Refs:` line SHALL stay before the attribution trailers, no trailer SHALL follow them, and a repository `docs/agent-trailers.md` SHALL be ignored.

#### Scenario: Codex uses a verified mapping
- **WHEN** the writer runs in Codex on `GPT-5.6 Sol`
- **THEN** the trailers are `Co-Authored-By: Codex <noreply@openai.com>` and
  `AI-Assisted-By: GPT-5.6 Sol`

#### Scenario: Claude Code uses a verified mapping
- **WHEN** the writer runs in Claude Code on `Fable 5`
- **THEN** the trailers are
  `Co-Authored-By: Claude Code <noreply@anthropic.com>` and
  `AI-Assisted-By: Fable 5`

#### Scenario: Tool has no verified mapping
- **WHEN** the writer runs in `Antigravity`, whose email is not in the verified
  mapping allowlist
- **THEN** the trailers are `Co-Authored-By: Antigravity` and
  `AI-Assisted-By: <its model>`
- **AND** no email address is invented

#### Scenario: Commit with a reference
- **WHEN** the writer commits work that carries `Refs: #19`
- **THEN** the message ends with `Refs: #19` followed by the two attribution lines, and nothing after them

#### Scenario: Repository has an override file
- **WHEN** the repository contains `docs/agent-trailers.md`
- **THEN** the file is ignored and the commit ends with the default attribution lines

## REMOVED Requirements

### Requirement: Emit tool attribution and model metadata
**Reason**: The trailer is produced by the bundled script for the executing agent, and the repository override it described is removed.
**Migration**: See "Commit messages end with the scripted trailer".

### Requirement: Resolve tool and assisting-model identity without guessing
**Reason**: The writer no longer records its caller. It attributes the commit to itself, so the `tool_name` and `assisting_model` inputs and the rules for carrying a root-session model through a delegated commit are gone.
**Migration**: Callers stop passing `tool_name` and `assisting_model`; passed values are ignored. See "The commit names the agent that executes it".

### Requirement: Pi root sessions read the current model from Pi's runtime state
**Reason**: Root and subagent sessions now follow one rule, and reading Pi's published model moved into the trailer script.
**Migration**: None. A Pi session's commit still records its `PI_MODEL`; see the attribution-trailers capability.

### Requirement: Pi subagents do not attribute their own model
**Reason**: Reversed. The agent that executes the commit is the one recorded, so a Pi subagent records its own model.
**Migration**: Commits made by a Pi subagent carry the subagent's model instead of the caller's.

### Requirement: Pi is named without an email
**Reason**: Covered by the verified email mapping, which writes every unmapped tool by name alone.
**Migration**: None.

### Requirement: A delegated commit agent records itself in a Committed-By trailer
**Reason**: `Committed-By` existed to record the executing agent beside the root session. The executing agent is now recorded in `Co-Authored-By` and `AI-Assisted-By`.
**Migration**: New commits have no `Committed-By` line. Existing commits are not rewritten.

### Requirement: The Committed-By model is the agent's own
**Reason**: `Committed-By` is removed.
**Migration**: The agent's own model is written in `AI-Assisted-By`.

### Requirement: A root-session commit has no Committed-By
**Reason**: `Committed-By` is removed for every commit.
**Migration**: None.
