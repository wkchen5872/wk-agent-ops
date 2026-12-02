# Spec Delta

## ADDED Requirements

### Requirement: A caller may limit the commit to given paths
The writer SHALL accept an optional `paths` input. When it is given, the commit SHALL contain exactly the uncommitted changes under those paths, new and deleted files included, and every other change SHALL stay as it was in the working tree and the index. When the given paths hold no change, or a path matches nothing, the writer SHALL stop without committing and report it.

#### Scenario: Commit one directory from a mixed working tree
- **WHEN** the working tree has changes in `docs/guide.md`, a new file `docs/new.md`, and `scripts/run.sh`, and the caller passes `paths=docs/`
- **THEN** the commit contains `docs/guide.md` and `docs/new.md` only
- **AND** `scripts/run.sh` is still an uncommitted change

#### Scenario: Other changes were already staged
- **WHEN** `scripts/run.sh` is already staged and the caller passes `paths=docs/`
- **THEN** the commit contains only the changes under `docs/`
- **AND** `scripts/run.sh` remains staged and uncommitted

#### Scenario: A successful Git hook stages files outside the selected paths
- **WHEN** a scoped commit hook stages an out-of-scope change in Git's temporary commit index
- **THEN** the writer stops before creating a commit and names the out-of-scope paths
- **AND** the writer leaves HEAD and the original out-of-scope index and working tree untouched

#### Scenario: A hook attempts to overwrite an existing out-of-scope edit
- **WHEN** an active hook attempts to write an out-of-scope worktree file
- **THEN** the write is blocked and the existing file remains byte-for-byte unchanged, including when the hook does not stage the file
- **AND** the writer stops before running the hook when the required worktree protection cannot be enabled

#### Scenario: Git invokes hooks configured by command
- **WHEN** the repository registers hooks with `hook.<name>.event` and `hook.<name>.command`
- **THEN** the hooks receive the caller's Git configuration and Git propagates their ordinary results
- **AND** a successful configured `commit-msg` cannot stage changes outside the requested paths into the new commit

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

## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: Generate commit message from openspec change context
**Reason**: Standalone detection from active changes and staged paths, and its multiple-candidate branch, are removed. Callers name the change.
**Migration**: Pass `change_id` (with `archive_path` for an archived change). See "The commit scope comes from the change id or the feature branch".

### Requirement: Generate commit message without openspec context
**Reason**: It was defined in terms of the removed association evidence.
**Migration**: See "A commit with no change id and no feature branch has no scope".

### Requirement: Commit references identify confirmed directly addressed GitHub work
**Reason**: Judging which Issues and PRs are directly addressed needs the posts the caller read, not the writer. The writer now only formats what it is given.
**Migration**: Callers pass `refs` instead of `github_references` and `commit_repository`. The evidence rules stay with `openspec-commit` and the pull request skill. See "The caller supplies the commit references".
