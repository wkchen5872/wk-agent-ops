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

### Requirement: Completion forwards confirmed direct GitHub references to the commit writer
Before commit delegation, the coordinator SHALL retain confirmed directly addressed Issue and PR associations from the selected work and pass them, with repository identity and evidence, to the writer alongside the exact archive context. Missing optional references MUST NOT block local completion or authorize additional GitHub actions. Background or conflicting associations SHALL be excluded and reported.

#### Scenario: Existing PR and Issue are known
- **WHEN** completion has confirmed directly addressed Issue and PR URLs for the selected Change
- **THEN** both are passed to the commit writer alongside the exact `archive_path` and `change_id`
- **AND** the resulting nonempty commit retains those references under the writer's formatting rules

#### Scenario: Local-only completion lacks GitHub access
- **WHEN** local completion has no confirmed association and remote access is unavailable or outside authorization
- **THEN** archive, docs and commit may complete without a GitHub lookup or placeholder reference
- **AND** the report distinguishes unknown associations from a known absence

#### Scenario: Previously known associations remain usable offline
- **WHEN** the selected Change has confirmed direct target URLs and completion is local-only
- **THEN** the coordinator retains the verified associations without requiring fresh remote authentication solely for commit metadata
- **AND** those URLs do not authorize publication or state changes

#### Scenario: Recovery finds an existing completion commit
- **WHEN** the workflow is run again after its commits for the Change already exist
- **THEN** it does not amend or duplicate those commits to add a subsequently discovered reference

#### Scenario: Pull request names its Issue with Closes
- **WHEN** the session has already read the selected Change's pull request and its References contain `- Closes #19`
- **THEN** Issue 19 of the pull request's base repository is passed to the commit writer as directly addressed work, once
- **AND** completion performs no extra GitHub lookup, amend, or commit to obtain it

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

### Requirement: Root-session model attribution is resolved without asking
**Reason**: The coordinator no longer resolves or delegates model identity.
**Migration**: The executing writer uses its own known model without asking, as defined by the git-commit-writer capability.

### Requirement: Attribution uses the available precision and is never guessed
**Reason**: The coordinator no longer determines attribution.
**Migration**: The attribution-trailers capability defines what model the writing session records at write time.
