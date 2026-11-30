# Spec Delta

## MODIFIED Requirements

### Requirement: Emit tool attribution and model metadata
The commit writer SHALL end each generated commit message with a `Co-Authored-By` trailer naming the executing tool, immediately followed by an `AI-Assisted-By` trailer when the primary assisting model is known, unless a valid repository trailer override replaces them. When unknown, the entire model trailer SHALL be omitted and the omission reported. It SHALL append an email only when the tool has an officially verified mapping: Codex maps to `noreply@openai.com`, and Claude Code maps to `noreply@anthropic.com`. An unmapped tool MUST retain its tool name without an email and MUST NOT receive a guessed provider address.

#### Scenario: Codex uses a verified mapping
- **WHEN** `tool_name` is `Codex` and `assisting_model` is `GPT-5.6 Sol`
- **THEN** the trailers are `Co-Authored-By: Codex <noreply@openai.com>` and
  `AI-Assisted-By: GPT-5.6 Sol`

#### Scenario: Claude Code uses a verified mapping
- **WHEN** `tool_name` is `Claude Code` and `assisting_model` is `Fable 5`
- **THEN** the trailers are
  `Co-Authored-By: Claude Code <noreply@anthropic.com>` and
  `AI-Assisted-By: Fable 5`

#### Scenario: Tool has no verified mapping
- **WHEN** `tool_name` is `Antigravity` and its email is not in the verified
  mapping allowlist
- **THEN** the trailers are `Co-Authored-By: Antigravity` and
  `AI-Assisted-By: <assisting model>`
- **AND** no email address is invented

#### Scenario: Repository override adds a line
- **WHEN** `docs/agent-trailers.md` holds the two attribution lines and a literal third line `Team: platform`, and a Claude Code root session commits
- **THEN** the message ends with `Co-Authored-By: Claude Code <noreply@anthropic.com>`, `AI-Assisted-By: <assisting model>`, and `Team: platform`, in the template's order

#### Scenario: Invalid override
- **WHEN** the override template has no `AI-Assisted-By` line
- **THEN** the commit uses the default trailers and the writer reports that the override was ignored and why

### Requirement: A delegated commit agent records itself in a Committed-By trailer
When a delegated commit agent executes the commit, the message SHALL keep the root-session attribution trailer unchanged and SHALL add `Committed-By: <agent name> (<model>)` right after its last line. Delegated commit agents are the provider-native `git-commit-writer-agent` (Claude Code or Codex) and the portable skill in a Pi subagent, named `git-commit-writer`. A `Refs:` line SHALL stay before all attribution trailers.

#### Scenario: Codex commit agent executes the commit
- **WHEN** a Codex root session using `gpt-6.1-terra` delegates the commit to `git-commit-writer-agent`, whose definition uses `gpt-5.6-luna`
- **THEN** the trailers are, in order, `Co-Authored-By: Codex <noreply@openai.com>`, `AI-Assisted-By: gpt-6.1-terra`, and `Committed-By: git-commit-writer-agent (gpt-5.6-luna)`

#### Scenario: Pi subagent executes the commit
- **WHEN** the skill runs in a Pi subagent with `PI_MODEL=gpt-6-luna` and the caller supplied `assisting_model=claude-opus-5-5`
- **THEN** the trailers are `Co-Authored-By: Pi`, `AI-Assisted-By: claude-opus-5-5`, and `Committed-By: git-commit-writer (gpt-6-luna)`

#### Scenario: Root model is unknown but the agent's is known
- **WHEN** the caller supplies no `assisting_model` and the Codex agent runs on `gpt-5.6-luna`
- **THEN** the commit has `Co-Authored-By: Codex <noreply@openai.com>` and `Committed-By: git-commit-writer-agent (gpt-5.6-luna)` with no `AI-Assisted-By`
- **AND** the omitted root model is reported

#### Scenario: Delegated commit with a repository override
- **WHEN** the commit agent commits Issue #19's work in a repository whose override adds `Team: platform`
- **THEN** the trailers are, in order, `Refs: #19`, the two attribution lines, `Team: platform`, and one `Committed-By` line

### Requirement: A root-session commit has no Committed-By
A commit executed by the root session itself, including the portable skill in Claude Code, Codex, Antigravity, or a Pi root session, MUST NOT add `Committed-By`; its trailers stay the attribution trailer alone, which by default is `Co-Authored-By` and the optional `AI-Assisted-By`.

#### Scenario: Root session commits through the portable skill
- **WHEN** a Claude Code root session runs the `git-commit-writer` skill itself without delegating
- **THEN** the commit has only `Co-Authored-By` and `AI-Assisted-By`, with no `Committed-By`

#### Scenario: Root session commits with a repository override
- **WHEN** a root session commits in a repository whose override adds `Team: platform`
- **THEN** the commit ends with the two attribution lines and `Team: platform`, with no `Committed-By`
