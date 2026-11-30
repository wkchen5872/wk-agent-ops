# Spec: git-commit-writer

## Purpose

A skill that generates and executes Conventional Commits messages, optionally using openspec change context to derive the scope and subject.

## Requirements

### Requirement: Generate commit message from openspec change context
`git-commit-writer` SHALL validate and directly use explicit `archive_path` and
`change_id` inputs when they are supplied. Standalone auto-detection SHALL be
used only when explicit context is absent, and SHALL apply an OpenSpec scope
only when the candidate is positively associated with the current branch or
the final staged diff. The existence of exactly one active change alone MUST
NOT be treated as association evidence.

#### Scenario: Archive path provided explicitly
- **WHEN** `archive_path` and `change_id` are passed by `openspec-commit`
- **THEN** the skill verifies that `<archive_path>` exists
- **AND** reads `<archive_path>/proposal.md`
- **AND** formats `<type>(<change_id>): <subject>`

#### Scenario: Explicit archive path is missing
- **WHEN** a supplied `archive_path` does not exist
- **THEN** the skill stops before staging or committing

#### Scenario: Standalone active change associated by branch
- **WHEN** no explicit context is supplied
- **AND** the current branch is exactly `feature/<change-id>`
- **AND** `<change-id>` identifies an active OpenSpec change
- **THEN** the skill may use that active change as commit context

#### Scenario: Standalone active change associated by staged path
- **WHEN** no explicit context is supplied
- **AND** the final staged diff contains a path under `openspec/changes/<change-id>/`
- **AND** `<change-id>` identifies an active OpenSpec change
- **THEN** the skill may use that active change as commit context

#### Scenario: Standalone archive associated by staged path
- **WHEN** no explicit context is supplied
- **AND** the final staged diff contains a path under one exact archived change directory
- **THEN** the skill may use that archive and its change ID as commit context

#### Scenario: Sole active change is unrelated
- **WHEN** no explicit context is supplied
- **AND** exactly one active change exists
- **AND** neither the current branch nor any staged path associates the commit with that change
- **THEN** the skill MUST ignore the active change and use staged-diff-only context without an OpenSpec scope

#### Scenario: Multiple associated standalone candidates
- **WHEN** no explicit context is supplied and multiple positively associated candidates remain
- **THEN** the skill asks the user to select one when the host supports
  interactive questions
- **AND** otherwise stops and returns the candidates to its caller
- **AND** MUST NOT choose the first

### Requirement: Generate commit message without openspec context
When no explicit or positively associated OpenSpec context is available, the
skill SHALL generate a Conventional Commits message without scope, derived
from `git diff --cached`.

#### Scenario: No active change
- **WHEN** `openspec list --json` returns no active changes
- **THEN** the skill formats `<type>: <subject>` using git diff content as context

#### Scenario: Active changes have no association evidence
- **WHEN** one or more active changes exist but none match the current feature branch or staged OpenSpec paths
- **THEN** the skill formats `<type>: <subject>` from the staged diff
- **AND** MUST NOT read an unrelated proposal to infer the type, subject, or body

### Requirement: Infer commit type
The skill SHALL infer the correct Conventional Commits type from the nature of the staged changes.

#### Scenario: Type inference from proposal
- **WHEN** proposal.md is available
- **THEN** type is derived from the "What Changes" section (feat/fix/refactor/docs/chore/test)

#### Scenario: Type inference from diff only
- **WHEN** no proposal is available
- **THEN** type is inferred from file paths and diff content

### Requirement: Execute commit without confirmation
The skill SHALL execute `git add -A` immediately before reading the cached diff
and committing, without a separate confirmation prompt. It MUST stop when the
staged diff is empty.

#### Scenario: Successful commit
- **WHEN** the worktree contains intended feature, archive, and documentation
  changes
- **THEN** the skill runs `git add -A`
- **AND** derives the message from `git diff --cached`
- **AND** executes `git commit -m "<message>"`
- **AND** prints the short commit hash

#### Scenario: Empty staged diff
- **WHEN** `git add -A` produces no staged changes
- **THEN** the skill reports that there is nothing to commit and stops

#### Scenario: Pre-commit hook failure
- **WHEN** `git commit` fails due to a pre-commit hook
- **THEN** the skill fixes the issue
- **AND** reruns `git add -A` before retrying
- **AND** never uses `--no-verify`

### Requirement: Resolve tool and assisting-model identity without guessing
The `git-commit-writer` skill and provider-specific agent SHALL accept
`tool_name` and an optional root-session `assisting_model` immediately before
commit execution. `assisting_model` SHALL identify the model of the root agent
session collaborating on the current task at the available precision and SHALL be used only as
Git trailer metadata; it MUST NOT select or override the writer's runtime model
or reasoning effort.

An orchestrated call SHALL supply the tool and any known model name as task input.
Preserve a user-supplied model name for the work verbatim; otherwise a standalone
invocation in the current root session MUST use the available
runtime model name automatically and MUST NOT ask the user to repeat it or
provide greater precision. The same rule applies to later commits while the
root model remains unchanged. Provider-native documentation and commit
subagents MUST NOT replace or make root-session attribution ambiguous.

The writer SHALL accept known family versions such as `GPT-5`, `GPT-5.6`, or `GPT-6`
without inventing a variant, version, or context size. Tool names MUST NOT be
used as model names. This records current collaboration, not original code
authorship. Pre-existing work or a commit-only root session MUST NOT cause
omission of a known current model. After a root model switch, use the currently
known model rather than stale attribution. Only an unknown current model
SHALL cause omission of the model trailer and a reported omission,
not a user question or commit blocker. The writer MUST NOT infer identity from
documentation, email domains, environment variables, session logs, Git history,
or a commit-only agent's identity. The only exception is the Pi runtime model
state of a Pi root session, as defined by "Pi root sessions read the current
model from Pi's runtime state".

#### Scenario: Orchestrated commit supplies attribution
- **WHEN** `openspec-commit` invokes `git-commit-writer` with an exact tool name and root-session model
- **THEN** the commit writer uses those exact values only for attribution

#### Scenario: Standalone commit in unchanged root session
- **WHEN** the root session performed the work, exposes its exact model identity, and has not switched models
- **THEN** standalone `git-commit-writer` automatically uses that exact identity
- **AND** it does not ask the user to provide or confirm the model name

#### Scenario: Repeated standalone commit in the same session
- **WHEN** the same root session performs more work and invokes `git-commit-writer` again without changing models
- **THEN** the writer uses the unchanged current root-session identity
- **AND** it does not require per-commit reconfirmation

#### Scenario: Claude commit-only agent receives the implementation model
- **WHEN** a Claude commit-only agent receives a root-session model different from its configured model
- **THEN** `assisting_model` remains the root-session model
- **AND** the subagent model neither replaces attribution nor creates ambiguity
- **AND** `assisting_model` does not override the commit-only agent's runtime configuration

#### Scenario: Orchestrated commit supplies a family label
- **WHEN** the available model name is `GPT-5`, `GPT-5.6`, or `GPT-6` without a known variant
- **THEN** the commit writer records the supplied name unchanged
- **AND** it neither guesses a variant nor asks for greater precision

#### Scenario: Work came from another session
- **WHEN** standalone `git-commit-writer` handles pre-existing changes and the current root model is known only as `GPT-5`
- **THEN** it records `AI-Assisted-By: GPT-5` without asking who originally implemented the changes
- **AND** it does not omit the known model or infer a more precise variant

#### Scenario: Root model changed during the work
- **WHEN** the root model changes and the current collaboration model is known
- **THEN** the writer records the currently known root model
- **AND** it does not carry forward a stale model name from before the switch

#### Scenario: Standalone identity is uncertain
- **WHEN** a standalone invocation knows its executing tool but no current root-session model name
- **THEN** it commits with tool attribution only and reports the omitted model
- **AND** it does not use a tool name, empty value, or placeholder as the model

#### Scenario: User supplies a precise model name
- **WHEN** the user supplies `gpt-6-astra` for the current collaboration
- **THEN** the writer preserves `gpt-6-astra` verbatim without reconfirmation

#### Scenario: Codex custom agent has a configured model
- **WHEN** `git-commit-writer-agent` receives `assisting_model=gpt-5.6-sol` as task input
- **THEN** it retains its provider-native configured runtime model and reasoning effort
- **AND** records `gpt-5.6-sol` only in the `AI-Assisted-By` trailer

#### Scenario: Claude Code environment happens to contain a Pi model variable
- **WHEN** the writer runs in Claude Code and the environment contains `PI_MODEL`
- **THEN** it does not use that value as the model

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

### Requirement: Commit references identify confirmed directly addressed GitHub work
The writer skill and provider-native commit agents SHALL include confirmed GitHub Issues and PRs directly addressed by the staged work in a single `Refs: ...` line before attribution trailers. They MUST exclude background references and dependencies unless independently confirmed as directly addressed. Unknown or conflicting associations SHALL be omitted with a reported reason, without blocking an otherwise authorized commit.

#### Scenario: Only an Issue is confirmed
- **WHEN** staged work directly addresses Issue #19 in the commit repository and no PR exists
- **THEN** the message includes `Refs: #19` and no guessed PR number

#### Scenario: Issue and PR are confirmed
- **WHEN** staged work directly addresses confirmed Issue #19 and PR #20 in the commit repository
- **THEN** the message includes `Refs: #19, #20` once before the unchanged attribution trailers

#### Scenario: Multiple direct Issues share one commit
- **WHEN** the staged work directly addresses two confirmed Issues
- **THEN** both are retained without silently choosing only the first

#### Scenario: Nearby links are background only
- **WHEN** a Change references completed Issues #13 and #17 as context but directly addresses only #19
- **THEN** the commit lists only #19 unless the staged work independently establishes another direct association

#### Scenario: Association is absent or unresolved
- **WHEN** no association is confirmed or conflicting records cannot identify a direct target
- **THEN** the writer proceeds with the authorized commit without inventing a reference
- **AND** reports unavailable or conflicting associations separately

#### Scenario: Evidence is a Closes line in a pull request description
- **WHEN** the session has read a pull request description whose References contain `- Closes #19`, and the commit is made in that pull request's base repository
- **THEN** the message includes `Refs: #19` and contains no `Closes`

#### Scenario: Closes line names an Issue of another repository than the commit's
- **WHEN** the pull request's base repository is `upstream/project`, its description has `- Closes #19`, and the commit is made in the fork `me/project`
- **THEN** the message refers to that Issue by its full URL in `upstream/project`, not as `#19`

#### Scenario: Closing words in prose are background
- **WHEN** a comment the session read says "this closes #19" and no References line names Issue 19
- **THEN** the commit does not list #19 on that evidence

### Requirement: Reference normalization preserves repository identity without closure effects
References SHALL use `#N` only for the verified commit repository on its host and full HTTPS Issue or PR URLs for other repositories or hosts. The writer SHALL deduplicate by host, owner, repository and number, sort canonical references deterministically, and use no automatic closing keywords. Adding metadata MUST NOT change commit scope, attribution, staging safety or existing hooks.

#### Scenario: Same number belongs to different repositories
- **WHEN** directly addressed work includes local Issue #19 and https://github.com/other/project/issues/19
- **THEN** both appear with their repository identity preserved

#### Scenario: Repeated URL and number identify one target
- **WHEN** both a short number and a URL confirm the same repository target
- **THEN** that reference appears once, with local targets ordered numerically and external URLs lexically after local targets

#### Scenario: References do not request state changes
- **WHEN** an authorized commit includes confirmed targets
- **THEN** the message uses Refs rather than Closes or Fixes to encode those references
- **AND** reference creation performs no Issue or PR state mutation

#### Scenario: Existing message and Git controls remain
- **WHEN** references are inserted into a scoped Conventional Commit
- **THEN** the existing subject, supported tool and model attribution, archive validation and Git safety checks remain effective

### Requirement: Reference metadata never manufactures or rewrites commits
The writer SHALL apply reference requirements only when making an already authorized nonempty commit. It MUST NOT amend or rewrite historical commits, create empty commits, or alter Git history solely because an Issue or PR is created, updated, replied to or closed later.

#### Scenario: GitHub-only operation
- **WHEN** the user requests a reply or closure with no code or document changes
- **THEN** no commit is made just to record the operation's target number

#### Scenario: PR number becomes known after commit
- **WHEN** a PR is created after a commit that correctly referenced its known Issue
- **THEN** the existing commit remains unchanged and the PR association can appear in a future independently needed commit

### Requirement: Pi root sessions read the current model from Pi's runtime state
When the writer runs in a Pi root session, identified by `PI_CODING_AGENT=true` with no `PI_SUBAGENT_PARENT_SESSION`, and no user-supplied or caller-supplied model is given, it SHALL use the value of `PI_MODEL` read at commit time as the current root-session model, recorded verbatim as the model ID without the provider. An empty `PI_MODEL` SHALL count as an unknown model.

#### Scenario: Standalone commit in a Pi root session
- **WHEN** a Pi root session with `PI_MODEL=claude-opus-5-5` invokes `git-commit-writer` without `assisting_model`
- **THEN** the trailers are `Co-Authored-By: Pi` and `AI-Assisted-By: claude-opus-5-5`
- **AND** the writer does not ask the user for the model

#### Scenario: Model switched in Pi before commit
- **WHEN** the Pi root session switched from `claude-opus-5-5` to `gpt-6.2-sol` with `/model` before the commit
- **THEN** the trailer is `AI-Assisted-By: gpt-6.2-sol`

#### Scenario: User-supplied name wins
- **WHEN** the user supplied `Claude Opus 5.5` for the current collaboration and `PI_MODEL` is `claude-opus-5-5`
- **THEN** the trailer is `AI-Assisted-By: Claude Opus 5.5`

#### Scenario: Pi model variable is empty
- **WHEN** a Pi root session has an empty `PI_MODEL` and no supplied model
- **THEN** the writer omits `AI-Assisted-By` and reports the omission

### Requirement: Pi subagents do not attribute their own model
When the writer runs in a Pi subagent, identified by `PI_SUBAGENT_PARENT_SESSION`, it MUST NOT use its own `PI_MODEL` as the root-session model. It SHALL use the caller-supplied `assisting_model`, and otherwise SHALL omit `AI-Assisted-By` and report the omission.

#### Scenario: Subagent without a supplied model
- **WHEN** a Pi subagent with `PI_MODEL=gpt-6-luna` runs the writer and the caller supplied no `assisting_model`
- **THEN** the commit has `Co-Authored-By: Pi` and no `AI-Assisted-By`
- **AND** the omission is reported

#### Scenario: Subagent with a supplied model
- **WHEN** a Pi subagent runs the writer with `assisting_model=claude-opus-5-5`
- **THEN** the trailer is `AI-Assisted-By: claude-opus-5-5`, not the subagent's own model

### Requirement: Pi is named without an email
In Pi the writer SHALL use `Pi` as `tool_name` and SHALL write `Co-Authored-By: Pi` without an email address.

#### Scenario: Pi trailer has no email
- **WHEN** a commit is made from a Pi session
- **THEN** the co-author trailer is exactly `Co-Authored-By: Pi`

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

### Requirement: The Committed-By model is the agent's own
The model in `Committed-By` SHALL be the delegated agent's own: the full ID from its runtime context, else its provider-native definition, and `PI_MODEL` in a Pi subagent. It MUST NOT come from `assisting_model` or a definition alias. When unknown, the trailer SHALL be `Committed-By: <agent name>` and the omission reported without blocking. The ban on inferring identity from a commit-only agent applies only to the root-session model.

#### Scenario: Claude commit agent uses its full model ID
- **WHEN** the Claude `git-commit-writer-agent` runs on `claude-haiku-4-5` and receives `assisting_model=Claude Opus 5.5`
- **THEN** `AI-Assisted-By` is `Claude Opus 5.5` and `Committed-By` is `git-commit-writer-agent (claude-haiku-4-5)`, not the alias `haiku`

#### Scenario: Agent's own model is unknown
- **WHEN** a delegated commit agent cannot determine its own model
- **THEN** the trailer is `Committed-By: git-commit-writer-agent` and the omission is reported
- **AND** the commit is not blocked and `assisting_model` is not copied into the trailer

### Requirement: A root-session commit has no Committed-By
A commit executed by the root session itself, including the portable skill in Claude Code, Codex, Antigravity, or a Pi root session, MUST NOT add `Committed-By`; its trailers stay the attribution trailer alone, which by default is `Co-Authored-By` and the optional `AI-Assisted-By`.

#### Scenario: Root session commits through the portable skill
- **WHEN** a Claude Code root session runs the `git-commit-writer` skill itself without delegating
- **THEN** the commit has only `Co-Authored-By` and `AI-Assisted-By`, with no `Committed-By`

#### Scenario: Root session commits with a repository override
- **WHEN** a root session commits in a repository whose override adds `Team: platform`
- **THEN** the commit ends with the two attribution lines and `Team: platform`, with no `Committed-By`

### Requirement: A caller may supply the commit subject
The skill and the provider-native agents SHALL accept an optional `subject` input and use it verbatim as the subject line, still writing the body and trailers. Without it the subject is derived as before. An empty subject or one over 72 characters SHALL be reported and replaced by a derived subject, without blocking the commit.

#### Scenario: Implementer supplies a fix subject
- **WHEN** the caller supplies `subject=fix(add-export): address codex-add-export-r02`
- **THEN** the commit subject is exactly `fix(add-export): address codex-add-export-r02`
- **AND** the commit still has a body and the attribution trailers

#### Scenario: Supplied subject is too long
- **WHEN** the supplied subject has more than 72 characters
- **THEN** the writer reports it and uses a derived subject instead
