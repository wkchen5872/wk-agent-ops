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

### Requirement: A caller may supply the commit subject
The skill and the provider-native agents SHALL accept an optional `subject` input and use it verbatim as the subject line, still writing the body and trailers. Without it the subject is derived as before. An empty subject or one over 72 characters SHALL be reported and replaced by a derived subject, without blocking the commit.

#### Scenario: Implementer supplies a fix subject
- **WHEN** the caller supplies `subject=fix(add-export): address codex-add-export-r02`
- **THEN** the commit subject is exactly `fix(add-export): address codex-add-export-r02`
- **AND** the commit still has a body and the attribution trailers

#### Scenario: Supplied subject is too long
- **WHEN** the supplied subject has more than 72 characters
- **THEN** the writer reports it and uses a derived subject instead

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
