# Spec Delta

## ADDED Requirements

### Requirement: The commit step delegates without identity
`openspec-commit` SHALL delegate final staging and commit execution of the archive commit, and of the documentation commit, to the commit writer for the current provider. It MUST NOT resolve, request, or pass a tool name or a model name for attribution; the commit writer attributes each commit to itself.

#### Scenario: Codex or Antigravity environment
- **WHEN** `openspec-commit` reaches the commit step in Codex or Antigravity
- **THEN** Codex invokes `git-commit-writer-agent` by exact name without a spawn model or effort override
- **AND** Antigravity invokes the portable `git-commit-writer` skill

#### Scenario: Claude Code environment
- **WHEN** `openspec-commit` reaches the commit step in Claude Code
- **THEN** it invokes the provider-native `git-commit-writer-agent`
- **AND** it does not ask the user to provide or confirm a model name

#### Scenario: Other provider environment
- **WHEN** `openspec-commit` reaches the commit step outside Claude Code and Codex
- **THEN** it invokes the portable `git-commit-writer` skill with the exact archive context

#### Scenario: Commit agent runs on another model
- **WHEN** the root session runs `gpt-6.1-terra` and the configured commit agent runs `gpt-5.6-luna`
- **THEN** the commits this run creates carry `AI-Assisted-By: gpt-5.6-luna`
- **AND** `openspec-commit` passes no model and derives no subagent spawn model or reasoning effort from its own

#### Scenario: Required commit subagent is missing
- **WHEN** Claude Code or Codex cannot invoke `git-commit-writer-agent`
- **THEN** the workflow stops before commit execution
- **AND** reports the missing provider configuration without invoking `git-commit-writer`

#### Scenario: Commit succeeds
- **WHEN** `git-commit-writer` returns a commit hash for the archive
- **THEN** `openspec-commit` continues to the documentation update and reports the exact archive and that commit hash

#### Scenario: Writer reports an omitted model line
- **WHEN** the commit writer reports that it omitted the model line because its model is unknown
- **THEN** `openspec-commit` relays that report and continues

## MODIFIED Requirements

### Requirement: Commit delegation carries the archive and attribution context
The coordinator SHALL pass the exact `archive_path` and `change_id` to the commit writer as task input, and SHALL pass no tool name or model name.

#### Scenario: Documentation commit keeps the archive context
- **WHEN** the documentation commit is delegated after the archive commit
- **THEN** it receives the same `archive_path` and `change_id` as the archive commit

#### Scenario: No identity is delegated
- **WHEN** the archive commit is delegated
- **THEN** the task input contains neither `tool_name` nor `assisting_model`

## REMOVED Requirements

### Requirement: Execute git commit step
**Reason**: Most of it specified how to resolve and carry the root-session tool and model, which `openspec-commit` no longer does.
**Migration**: See "The commit step delegates without identity"; provider routing and the missing-subagent stop are unchanged.

### Requirement: An unknown model is omitted, not inferred
**Reason**: `openspec-commit` no longer resolves a model. Omitting an unknown model is the commit writer's rule, defined by the attribution-trailers capability.
**Migration**: None.

### Requirement: A Pi root session reads its model from the runtime
**Reason**: `openspec-commit` no longer resolves a tool or model; the trailer script reads a Pi session's own model.
**Migration**: None.
