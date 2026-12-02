# Spec: git-commit-writer

## Purpose

A skill that generates and executes Conventional Commits messages, optionally using openspec change context to derive the scope and subject.

## Requirements

### Requirement: Infer commit type
The skill SHALL infer the correct Conventional Commits type from the nature of the staged changes.

#### Scenario: Type inference from proposal
- **WHEN** proposal.md is available
- **THEN** type is derived from the "What Changes" section (feat/fix/refactor/docs/chore/test)

#### Scenario: Type inference from diff only
- **WHEN** no proposal is available
- **THEN** type is inferred from file paths and diff content

### Requirement: Execute commit without confirmation
The skill SHALL stage the commit's scope immediately before reading the staged diff and committing, without a separate confirmation prompt: all changes when no `paths` are given, and only the changes under `paths` when they are. It MUST stop when that scope has no changes.

#### Scenario: Successful commit
- **WHEN** no `paths` are given and the worktree contains intended feature, archive, and documentation
  changes
- **THEN** the skill stages all changes
- **AND** derives the message from the staged diff
- **AND** executes the commit
- **AND** prints the short commit hash

#### Scenario: Empty staged diff
- **WHEN** staging the scope produces no staged changes
- **THEN** the skill reports that there is nothing to commit and stops

#### Scenario: Pre-commit hook failure
- **WHEN** the commit fails due to a pre-commit hook
- **THEN** the skill fixes the issue
- **AND** stages the same scope again before retrying
- **AND** never uses `--no-verify`

#### Scenario: Hook failure with a limited scope
- **WHEN** `paths=docs/` was given and a formatter run by the pre-commit hook changes a file under `docs/`
- **THEN** the retry stages `docs/` again and the commit still excludes changes outside `docs/`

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

### Requirement: A caller may limit the commit to given paths
The writer SHALL accept an optional `paths` input. When it is given, the writer SHALL stage and commit only the changes under those paths, new and deleted files included, leaving other changes as they were. Repository hooks and Git drivers run as usual and are not guarded against. After committing, the writer SHALL name any committed file outside the paths. When the paths hold no change or a path matches nothing, it SHALL stop without committing.

#### Scenario: Commit one directory from a mixed working tree
- **WHEN** the working tree has changes in `docs/guide.md`, a new file `docs/new.md`, and `scripts/run.sh`, and the caller passes `paths=docs/`
- **THEN** the commit contains `docs/guide.md` and `docs/new.md` only
- **AND** `scripts/run.sh` is still an uncommitted change

#### Scenario: Other changes were already staged
- **WHEN** `scripts/run.sh` is already staged and the caller passes `paths=docs/`
- **THEN** the commit contains only the changes under `docs/`
- **AND** `scripts/run.sh` remains staged and uncommitted

#### Scenario: A hook stages files outside the selected paths
- **WHEN** a successful pre-commit hook stages `scripts/run.sh` while the caller passes `paths=docs/`
- **THEN** the commit is made and the writer reports that it contains `scripts/run.sh`, outside the given paths
- **AND** the writer does not amend, reset, or undo the commit

#### Scenario: Hooks and drivers run normally
- **WHEN** the repository has hooks or `.gitattributes` drivers and the caller passes `paths=docs/`
- **THEN** they run as they would for a plain `git commit`, on any platform the skill supports
- **AND** the writer adds no sandbox or hook interception

#### Scenario: Given paths have no changes
- **WHEN** the caller passes `paths=docs/` and nothing under `docs/` has changed
- **THEN** the writer reports that there is nothing to commit and makes no commit

#### Scenario: A path matches nothing
- **WHEN** the caller passes a path that matches no file in the repository
- **THEN** the writer stops before committing and names that path

### Requirement: A requested scope is resolved to paths before staging
When the user's request names what to commit — a directory, a change, the files just edited, or the updated skills — the session running the skill SHALL resolve it to paths and commit only those. When the request names a scope that cannot be resolved to paths, the session SHALL ask the user, or stop and report when it cannot ask, and MUST NOT commit all changes instead. A request that names no scope commits all changes.

#### Scenario: User names a directory
- **WHEN** the user asks to commit the `docs/` directory
- **THEN** the commit is limited to `docs/`

#### Scenario: User names an unarchived change
- **WHEN** the user asks to commit the artifacts of the unarchived change `add-export`
- **THEN** the commit is limited to `openspec/changes/add-export/` and its scope is `add-export`

#### Scenario: User refers to the edits just made
- **WHEN** the user asks to commit what was just fixed, and this session edited `src/a.sh` and `tests/test_a.sh` while other unrelated changes exist
- **THEN** the commit is limited to those two files

#### Scenario: Scope cannot be resolved
- **WHEN** the user asks to commit "the earlier fix" and the session cannot tell which files that means
- **THEN** it asks which files to commit and does not commit everything

#### Scenario: No scope is named
- **WHEN** the user asks to commit without naming what
- **THEN** all uncommitted changes are committed

### Requirement: The commit scope comes from the change id or the feature branch
`git-commit-writer` SHALL use a supplied `change_id` as the commit scope, and otherwise the `<name>` of a current branch that is exactly `feature/<name>`. `archive_path` SHALL be supplied only together with `change_id` and SHALL exist before staging. The writer MUST NOT derive a change from the list of active changes or from staged paths. It SHALL read the scope's proposal for intent when one exists.

#### Scenario: Archive path provided explicitly
- **WHEN** `archive_path` and `change_id` are passed by `openspec-commit`
- **THEN** the skill verifies that `<archive_path>` exists
- **AND** reads `<archive_path>/proposal.md`
- **AND** formats `<type>(<change_id>): <subject>`

#### Scenario: Explicit archive path is missing
- **WHEN** a supplied `archive_path` does not exist
- **THEN** the skill stops before staging or committing

#### Scenario: Archive path without a change id
- **WHEN** `archive_path` is supplied without `change_id`
- **THEN** the skill stops before staging and reports the invalid input

#### Scenario: Change id supplied alone
- **WHEN** the caller passes `change_id=add-export` and `paths=openspec/changes/add-export/` for an unarchived change
- **THEN** the skill formats `<type>(add-export): <subject>`

#### Scenario: Scope from a feature branch
- **WHEN** no `change_id` is supplied and the current branch is `feature/add-export`
- **THEN** the skill formats `<type>(add-export): <subject>`

#### Scenario: Active change on another branch
- **WHEN** no `change_id` is supplied, the current branch is `main`, and exactly one active change exists
- **THEN** the skill formats the message without a scope and does not read that change's proposal

### Requirement: A commit with no change id and no feature branch has no scope
When no `change_id` is supplied and the current branch is not `feature/<name>`, the skill SHALL generate a Conventional Commits message without scope, derived from the staged diff.

#### Scenario: Commit on the default branch
- **WHEN** no `change_id` is supplied and the current branch is `main`
- **THEN** the skill formats `<type>: <subject>` using the staged diff as context

#### Scenario: Staged paths belong to a change
- **WHEN** no `change_id` is supplied, the current branch is `main`, and the staged diff contains paths under `openspec/changes/add-export/`
- **THEN** the skill formats `<type>: <subject>` without a scope

### Requirement: The caller supplies the commit references
The writer SHALL write the Issues and PRs its caller passes as `refs` in a single `Refs: ...` line before the attribution trailers, and no `Refs:` line without them. Deciding what the work directly addresses is the caller's responsibility: the writer MUST NOT add, look up, or infer a reference. A value that is neither `#N` nor an Issue or PR URL SHALL be omitted and reported without blocking the commit.

#### Scenario: Only an Issue is passed
- **WHEN** the caller passes `refs=#19` and the commit repository is verified
- **THEN** the message includes `Refs: #19` and no guessed PR number

#### Scenario: Issue and PR are passed
- **WHEN** the caller passes Issue #19 and PR #20 of the verified commit repository
- **THEN** the message includes `Refs: #19, #20` once before the unchanged attribution trailers

#### Scenario: No references are passed
- **WHEN** the caller passes no `refs` and the proposal mentions Issues #13 and #17
- **THEN** the message has no `Refs:` line

#### Scenario: A passed value is not a reference
- **WHEN** the caller passes `refs=#19, the export ticket` and the commit repository is verified
- **THEN** the message includes `Refs: #19`
- **AND** the writer reports the omitted value and still commits

#### Scenario: The fetch repository differs from the verified push destination
- **WHEN** origin fetches from `upstream/project` and the verified push destination is `me/project`
- **THEN** an Issue URL for `upstream/project` retains its full URL, even if it shares a number with a shortened local reference

#### Scenario: The push destination is unverified
- **WHEN** the writer has no verified commit repository and receives a full Issue or PR URL and a bare `#N`
- **THEN** the writer preserves the full URL and reports the omission of `#N`
