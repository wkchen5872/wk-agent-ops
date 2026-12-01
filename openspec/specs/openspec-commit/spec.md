# Spec: openspec-commit

## Purpose

Coordinate OpenSpec archival, documentation updates, and a Conventional Commit
while preserving change context, provider routing, and available model attribution.

## Requirements

### Requirement: Coordinate the completion workflow in order
`openspec-commit` SHALL run, in this order: select the change, check the working tree, invoke exactly one archive action, invoke `git-commit-writer` for the archive, invoke `doc-updater`, and invoke `git-commit-writer` again when documentation changed. A step that fails or stops SHALL prevent every later step.

#### Scenario: Successful ordered completion
- **WHEN** a selected OpenSpec change archives successfully
- **THEN** the workflow invokes `git-commit-writer` for the archive before `doc-updater`
- **AND** invokes `git-commit-writer` a second time only after `doc-updater` left documentation changes

#### Scenario: Archive failure
- **WHEN** `openspec-archive-change` fails or does not return an archive path
- **THEN** the workflow stops without invoking `git-commit-writer` or `doc-updater`

#### Scenario: Archive commit fails
- **WHEN** the archive commit cannot be created
- **THEN** the workflow stops without invoking `doc-updater`
- **AND** the report states that the archive exists in the working tree and is not committed

### Requirement: Preserve exact archive context
The workflow SHALL retain `change_id`, `archive_path`, spec sync status, and
archive warnings returned by the archive action. It MUST pass the exact
`archive_path` and `change_id` to downstream capabilities and MUST NOT select an
archive by newest modification time.

#### Scenario: Archive completes
- **WHEN** the archive action returns
  `openspec/changes/archive/YYYY-MM-DD-<change>/`
- **THEN** documentation and commit steps use that exact path
- **AND** no `ls -t` or equivalent newest-directory heuristic is used

### Requirement: Use provider-neutral OpenSpec actions
The workflow SHALL use `openspec-archive-change` as the portable archive
capability and treat provider-native OPSX commands/workflows as aliases to that
same action. It MUST invoke only one entry point.

#### Scenario: Claude Code execution
- **WHEN** the workflow runs in Claude Code
- **THEN** it may resolve the archive capability from `.claude/skills/` or the
  native `.claude/commands/opsx/archive.md` alias
- **AND** performs the archive action once

#### Scenario: Codex execution
- **WHEN** the workflow runs in Codex
- **THEN** it resolves `openspec-archive-change` from the available skill
  integration, including OpenSpec-generated `.codex/skills/`

#### Scenario: Antigravity execution
- **WHEN** the workflow runs in Antigravity
- **THEN** it may resolve the capability from `.agent/skills/` or the native
  `.agent/workflows/opsx-archive.md` alias
- **AND** performs the archive action once

### Requirement: Execute git commit step
`openspec-commit` SHALL resolve the executing `tool_name` and optional
root-session `assisting_model` immediately before delegating final staging and
commit execution of the archive commit, and SHALL reuse them for the
documentation commit. It MUST NOT request or require `assisting_model` before
archive.

#### Scenario: Codex or Antigravity environment
- **WHEN** `openspec-commit` reaches the commit step in Codex or Antigravity
- **THEN** Codex automatically records the available current root-session model without asking, including when only committing pre-existing work
- **AND** Codex invokes `git-commit-writer-agent` by exact name without a spawn model or effort override
- **AND** Antigravity invokes the portable `git-commit-writer` skill with the resolved root-session attribution

#### Scenario: Claude Code environment
- **WHEN** the current Claude Code root session performed the work, its supported runtime or session interface exposes the exact model identity, and the model has not changed
- **THEN** `openspec-commit` automatically uses that exact model as `assisting_model`
- **AND** it does not ask the user to provide or confirm the model name

#### Scenario: Same session creates another commit
- **WHEN** the root session performs more work after a commit and its exact model remains unchanged
- **THEN** the next `openspec-commit` invocation uses the same current root-session identity automatically
- **AND** it does not require per-commit reconfirmation

#### Scenario: Documentation or commit subagents use other models
- **WHEN** provider-native documentation or commit subagents run with models different from the root session
- **THEN** the root-session model remains the `assisting_model`
- **AND** the subagent models do not create attribution ambiguity

#### Scenario: Other provider environment
- **WHEN** `openspec-commit` reaches the commit step outside Claude Code and Codex
- **THEN** it invokes the portable `git-commit-writer` skill with the exact archive and resolved root-session attribution context
- **AND** it omits unknown model attribution and reports the omission without requesting user input

#### Scenario: Generic family label is available
- **WHEN** only a known family version such as `GPT-5`, `GPT-5.6`, or `GPT-6` is available
- **THEN** `openspec-commit` passes that name unchanged to the writer
- **AND** it does not invent a variant or request a more precise name

#### Scenario: Work came from another session
- **WHEN** the current session is only finishing work implemented in another session
- **THEN** `openspec-commit` records the available current root-session model as collaboration attribution
- **AND** it does not require identifying the original implementation model

#### Scenario: Model changed after implementation
- **WHEN** the root session switched models and the current model name is available
- **THEN** `openspec-commit` passes the currently known root-session model
- **AND** it does not reuse a stale model name or omit the known current model

#### Scenario: Required commit subagent is missing
- **WHEN** Claude Code or Codex cannot invoke `git-commit-writer-agent`
- **THEN** the workflow stops before commit execution
- **AND** reports the missing provider configuration without invoking `git-commit-writer`

#### Scenario: Commit succeeds
- **WHEN** `git-commit-writer` returns a commit hash for the archive
- **THEN** `openspec-commit` continues to the documentation update and reports the exact archive and that commit hash

#### Scenario: Both commits carry the same attribution
- **WHEN** the documentation update left changes, so the archive commit and the documentation commit are both created in one run
- **THEN** both are delegated with the same `tool_name` and `assisting_model`

#### Scenario: Documentation runs before attribution is known
- **WHEN** the root-session model is unavailable when the run starts
- **THEN** `openspec-commit` still archives, and each commit this run creates is delegated with any known model name, omitting and reporting unknown model attribution
- **AND** it still invokes `doc-updater-agent` or the portable `doc-updater` skill after the archive commit

#### Scenario: Primary and commit-writer models differ
- **WHEN** the root-session model is `gpt-5.6-sol` and the configured commit writer uses another model
- **THEN** `assisting_model=gpt-5.6-sol` is passed only as commit task metadata
- **AND** no subagent spawn model or reasoning effort is derived from that value

#### Scenario: Pi root session
- **WHEN** `openspec-commit` reaches the commit step in a Pi root session with `PI_MODEL=gpt-6.2-sol` and no user-supplied model
- **THEN** it invokes the portable `git-commit-writer` skill with `tool_name=Pi` and `assisting_model=gpt-6.2-sol`
- **AND** it does not ask the user for the model

#### Scenario: Pi model variable outside Pi
- **WHEN** `openspec-commit` runs in Codex and the environment contains `PI_MODEL`
- **THEN** it does not use that value as `assisting_model`

### Requirement: Route documentation updates by provider capability
`openspec-commit` SHALL invoke `doc-updater-agent` as a provider-native
subagent when running in Claude Code or Codex. For every other provider, it
SHALL invoke the portable `doc-updater` skill. A Claude Code or Codex execution
MUST stop and report a configuration error when its required subagent is
unavailable and MUST NOT silently fall back to the portable skill.

#### Scenario: Claude Code updates documentation
- **WHEN** `openspec-commit` reaches documentation handling in Claude Code
- **THEN** it invokes the `doc-updater-agent` subagent with the exact change and archive context
- **AND** it does not invoke the portable `doc-updater` skill

#### Scenario: Codex updates documentation
- **WHEN** `openspec-commit` reaches documentation handling in Codex
- **THEN** it invokes the `doc-updater-agent` custom agent with the exact change and archive context
- **AND** it does not invoke the portable `doc-updater` skill

#### Scenario: Another provider updates documentation
- **WHEN** `openspec-commit` reaches documentation handling outside Claude Code and Codex
- **THEN** it invokes the portable `doc-updater` skill available through the shared skills integration

#### Scenario: Required documentation subagent is missing
- **WHEN** Claude Code or Codex cannot invoke `doc-updater-agent`
- **THEN** the workflow stops before documentation editing and keeps the archive commit
- **AND** reports the missing provider configuration and that documentation was not updated, without invoking `doc-updater`

### Requirement: Project-owned provider entrypoints delegate exactly once
The project-owned Claude Code `/opsx:commit` command and Antigravity
`/opsx-commit` workflow SHALL delegate to `openspec-commit` exactly once. Each
entrypoint MUST NOT execute archive, documentation update, or commit as separate
actions outside the delegated skill. Each entrypoint SHALL accept an optional
OpenSpec change name and pass it unchanged to `openspec-commit`.

#### Scenario: Claude Code command receives a change name
- **WHEN** a user invokes `/opsx:commit <change-name>` in Claude Code
- **THEN** the command invokes `openspec-commit` through the Skill tool exactly once
- **AND** passes `<change-name>` unchanged
- **AND** does not execute any completion step separately

#### Scenario: Antigravity workflow receives a change name
- **WHEN** a user invokes `/opsx-commit <change-name>` in Antigravity
- **THEN** the workflow activates `openspec-commit` exactly once
- **AND** passes `<change-name>` unchanged
- **AND** does not use Claude Code-specific `Skill tool` or `/opsx:apply` terminology

#### Scenario: Antigravity cannot activate a nested skill
- **WHEN** the Antigravity host cannot activate `openspec-commit` as a nested skill
- **THEN** the workflow follows the project-owned skill instructions in the current context
- **AND** still performs the completion workflow exactly once

### Requirement: Confirmed local workflows are available outside Work Items
This repository SHALL document the four confirmed local development stages in tracked docs with independently viewable diagrams and mobile previews. The documents SHALL show human publication checkpoints in the first two stages, existing Review, and completion outcome branches. They MUST NOT depend on ignored Work Item contents or impose these personal workflow choices on every managed installation target.

#### Scenario: Fresh checkout has no Work Item
- **WHEN** a reader opens the tracked workflow documentation without the original Work Item or conversation
- **THEN** all four flows, prerequisites, report paths and publication or closure boundaries remain understandable and linked diagrams are available

#### Scenario: Capability status differs from process approval
- **WHEN** the confirmed process documentation describes existing abilities and the new completion integration
- **THEN** it distinguishes confirmed process choices from implementation status and retains manual publication decisions without proposing new first-stage or second-stage workflow skills

### Requirement: Completion forwards confirmed direct GitHub references to the commit writer
Before commit delegation, the coordinator SHALL retain confirmed directly addressed Issue and PR associations from the selected work and pass them, with repository identity and evidence, to the writer alongside existing archive and attribution context. Missing optional references MUST NOT block local completion or authorize additional GitHub actions. Background or conflicting associations SHALL be excluded and reported.

#### Scenario: Existing PR and Issue are known
- **WHEN** completion has confirmed directly addressed Issue and PR URLs for the selected Change
- **THEN** both are passed to the commit writer without losing archive_path, change_id or root-session attribution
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

### Requirement: Loop completion ends with a finish record
When the Change has an active handoff loop, the completion workflow SHALL record a `finish` handoff with `handoff-write` after its outcome is known, with `status: done` when every step completed and `status: blocked` naming the step that stopped otherwise. The record's `head` SHALL be the last commit this run created, or the current `HEAD` when it created none.

#### Scenario: Local completion succeeds
- **WHEN** archive, the archive commit, the documentation update and the documentation commit succeed for a loop Change
- **THEN** a `finish` record with `status: done` and the documentation commit as `head` is written

#### Scenario: Completion stops early
- **WHEN** the commit gate fails during completion of a loop Change
- **THEN** a `finish` record with `status: blocked` names the failed stage

#### Scenario: Documentation update stops
- **WHEN** the archive commit succeeded and the documentation update stopped for a loop Change
- **THEN** a `finish` record with `status: blocked` names the documentation update and has the archive commit as `head`

### Requirement: Select exactly one unarchived change
`openspec-commit` SHALL complete exactly one unarchived OpenSpec change per run. A named change SHALL be used only when it is unarchived. Without a name, the only unarchived change SHALL be selected; with several, the workflow SHALL list them and ask the user to choose. With no unarchived change, or a name that matches none, it MUST stop before archiving, committing or editing anything. An archived change whose archive is not yet committed MUST NOT be selected or resumed.

#### Scenario: One unarchived change and no name
- **WHEN** the request names no change and exactly one unarchived change exists
- **THEN** that change is selected without asking

#### Scenario: Several unarchived changes and no name
- **WHEN** the request names no change and two unarchived changes exist
- **THEN** the workflow lists both and asks the user to choose
- **AND** nothing is archived or committed until the user answers

#### Scenario: Named change is not unarchived
- **WHEN** the request names a change that is already archived or does not exist
- **THEN** the workflow stops and reports that the change is not an unarchived change
- **AND** it does not select another change in its place

#### Scenario: No unarchived change
- **WHEN** no unarchived change exists
- **THEN** the workflow stops and reports that there is nothing to complete
- **AND** it runs no documentation update and creates no commit

#### Scenario: Archived but uncommitted leftover
- **WHEN** an earlier run archived a change and stopped before committing, and the workflow is run again
- **THEN** the leftover archive is not treated as a change to resume
- **AND** the workflow stops, naming the uncommitted paths or the absence of an unarchived change

### Requirement: Use the same worktree throughout local completion
The selector MUST check the same worktree used for archive, commit and documentation. If supplied project context cannot be resolved to that worktree, the workflow MUST stop before archive.

#### Scenario: Project context points to a different worktree
- **WHEN** the current worktree and the configured project directory resolve to distinct linked worktrees with the same active Change
- **THEN** the workflow stops before archive with a worktree-mismatch reason
- **AND** neither worktree's status can authorize work in the other

### Requirement: Require a clean working tree before archive
After selecting the change and before archiving, `openspec-commit` SHALL check the working tree for staged, unstaged and untracked content, without writing to the repository, its index included. When any exists, it MUST stop, list those paths, and leave the change unarchived. It MUST NOT stash, reset, delete, stage or commit that content to continue.

#### Scenario: Working tree is clean
- **WHEN** the read-only check confirms the selected change's working tree is clean
- **THEN** the workflow continues to the archive step

#### Scenario: Index statistics are stale
- **WHEN** an ordinary tracked file's modification time changed, its content did not, and Git can compare it without a configured filter
- **THEN** the check reports a clean working tree and the index file is byte-identical before and after the check

#### Scenario: Uncommitted implementation
- **WHEN** the working tree holds modified or untracked files
- **THEN** the workflow stops before archive and lists the paths
- **AND** the change is still unarchived and no commit is created

### Requirement: Verify cleanliness without running configured clean filters
The selector MUST NOT execute configured Git clean or filter-process commands, including in populated submodules. When a read-only check cannot establish cleanliness, completion MUST stop before archive and report that the worktree status could not be verified.

#### Scenario: Filtered file needs comparison
- **WHEN** a tracked file's changed modification time requires Git to compare it through a configured clean filter
- **THEN** the workflow stops before archive without running the filter or changing the worktree or Git metadata

#### Scenario: Same-size Git LFS change
- **WHEN** tracked Git LFS content changes without changing size and Git needs its filter to compare it
- **THEN** the workflow stops before archive and the LFS object set and index remain unchanged

#### Scenario: Configured filter has an empty name
- **WHEN** a file in the worktree or an initialized submodule needs a configured clean or process driver whose name is empty
- **THEN** the workflow stops without running that driver or changing the worktree or Git metadata

#### Scenario: Cached status confirms a filtered file is clean
- **WHEN** Git can establish that a filtered file is unchanged without invoking its filter and finds no other changes
- **THEN** the workflow continues to archive

### Requirement: Verify Git status using local objects only
The selector MUST prevent lazy fetching and Git transport throughout the check. If Git attributes recorded in the index or supplied through an explicit attributes tree are unavailable locally, the selector MUST stop before archive and report that status could not be verified.

#### Scenario: Attribute blob is missing in a partial clone
- **WHEN** an indexed or explicitly selected Git attributes blob is missing in a partial clone
- **THEN** the selector reports that status could not be verified, even if Git could otherwise appear to report a clean worktree
- **AND** Git starts no fetch or transport, and the object store, index, and worktree remain unchanged

### Requirement: Archive always synchronizes specs
`openspec-commit` SHALL archive the selected change with its delta specs synchronized into the main specs, without asking whether to synchronize. A synchronization that is blocked or fails SHALL stop the workflow before any commit.

#### Scenario: Change has delta specs
- **WHEN** the selected change has delta specs and the archive capability offers to skip synchronization
- **THEN** the workflow chooses synchronization without asking the user

#### Scenario: Synchronization fails
- **WHEN** spec synchronization is blocked or fails
- **THEN** the workflow stops and reports the reason
- **AND** it creates no commit and runs no documentation update

### Requirement: Documentation is updated from the branch's commits and committed separately
After the archive commit exists, `openspec-commit` SHALL request the documentation update for the commits of the current branch, together with the exact `archive_path`, so the scope does not depend on commit subjects. When the update leaves changes in the working tree, the workflow SHALL commit them as a second commit without asking. When the update reports no documentation impact, the workflow SHALL finish without a second commit.

#### Scenario: Documentation changes are produced
- **WHEN** the archive commit exists and the documentation update edits `README.md`
- **THEN** a second commit is created from the working tree and the report names both commits

#### Scenario: Implementation commits do not carry the change name
- **WHEN** the branch's implementation commits have subjects without the change name
- **THEN** the documentation update still covers those commits, because the scope is the branch

#### Scenario: No documentation impact
- **WHEN** the documentation update examined the branch's commits, skipped no affected document, and reports that nothing needs to change
- **THEN** the workflow finishes with the archive commit only
- **AND** the report states which scope was examined and that no documentation change was needed

#### Scenario: Branch has a tag of the same name
- **WHEN** the current branch is `feature/example` and a tag named `feature/example` also exists
- **THEN** the documentation update is requested for the branch `feature/example`, not for a qualified or tag name

### Requirement: A stopped documentation update keeps the archive commit
When the documentation update stops without completing — it cannot resolve a scope for the current branch, its required provider entry point is unavailable, or it reports an error — `openspec-commit` SHALL keep the archive commit, SHALL NOT create a documentation commit, and SHALL report that documentation was not updated together with the archive commit and what the user can run to update it.

#### Scenario: Run on the base branch
- **WHEN** the workflow runs on the base branch, so the current branch has no commits of its own to examine
- **THEN** the archive commit is kept and no second commit is created
- **AND** the report says documentation was not updated, names the archive commit, and names the documentation update with a commit range as the user's next step

#### Scenario: A stop is not reported as no impact
- **WHEN** the documentation update stopped before examining any commit
- **THEN** the report says documentation was not updated and does not say that no documentation change was needed

### Requirement: The report keeps the documentation update's limits
The report SHALL repeat the limits the documentation update reported: merge commits excluded from the examined scope, and affected documents it skipped. When every affected document was skipped, the report SHALL say that documentation needs an update that was not made, and MUST NOT say that no documentation change was needed.

#### Scenario: Scope contains a merge commit
- **WHEN** the documentation update reports a merge commit whose changes it did not examine
- **THEN** the completion report names that merge commit as not examined

#### Scenario: Every affected document was skipped
- **WHEN** the documentation update found affected documents and skipped all of them as managed files
- **THEN** no documentation commit is created and the report lists the skipped documents as not updated

### Requirement: The working tree has a single writer during completion
`openspec-commit` SHALL assume that nothing else writes to its working tree while it runs, and SHALL NOT add checks of its own for content that appears after the working-tree check. Both commits are created by the commit writer from the whole working tree; the report SHALL list the full repository-relative path of every file in each commit so that unrelated content is visible.

#### Scenario: Report lists what each commit contains
- **WHEN** the archive commit and the documentation commit are created
- **THEN** the report lists the paths in each commit

#### Scenario: Two files share a name
- **WHEN** the documentation commit contains `docs/a/guide.md` and `docs/b/very/long/path/guide.md`
- **THEN** the report shows both full paths, neither abbreviated

### Requirement: Completion stays local
`openspec-commit` SHALL NOT push, and SHALL NOT read, create, update, reply to, or close a pull request or an Issue. A request that also asks for publication SHALL be completed locally and SHALL be told which separate capability performs the publication.

#### Scenario: Request also asks to update the pull request
- **WHEN** the user asks to complete the change and update its pull request
- **THEN** the workflow completes the local steps and performs no push and no pull request call
- **AND** the report names the pull request capability as a separate step for the user

### Requirement: Completion reports each local stage separately
The workflow SHALL report change selection, the working-tree check, archive and spec synchronization, the archive commit, the documentation update, and the documentation commit as distinct outcomes with their evidence. A stage that stopped SHALL be named, earlier successful outcomes SHALL be preserved, and later stages SHALL be reported as not performed together with the steps left for the user.

#### Scenario: Stop after the archive commit
- **WHEN** the archive commit succeeded and the documentation update stopped
- **THEN** the report keeps the archive path and commit hash, names the documentation update as the stopped stage, and lists the documentation commit as not performed

#### Scenario: Stop after archive and before its commit
- **WHEN** the archive succeeded and the archive commit failed
- **THEN** the report states that the archive is in the working tree uncommitted and names the commit and the documentation update as the user's remaining steps
- **AND** it does not claim that a later run will resume them

### Requirement: Root-session model attribution is resolved without asking
The coordinator SHALL preserve a user-supplied model name for this work verbatim. Otherwise, when the current root session exposes a model name, it MUST use that name automatically and MUST NOT ask for greater precision or reconfirmation. It SHALL keep using the known root-session identity for later commits in the same session while the root model is unchanged. Provider-native documentation and commit subagents MUST NOT replace or make the root-session attribution ambiguous.

#### Scenario: User supplies the model name
- **WHEN** the user states the model name for this work before the commit step
- **THEN** that name is passed to the writer verbatim and no other source replaces it

### Requirement: Attribution uses the available precision and is never guessed
Known family versions such as `GPT-5`, `GPT-5.6`, or `GPT-6` SHALL be accepted without inventing a variant, version, or context size. Attribution records current collaboration, not original code authorship, so existing changes from another session MUST NOT cause omission of a known current model, and after a root model switch the currently known model SHALL be used.

#### Scenario: Only a family version is known
- **WHEN** the current root session exposes only `GPT-6`
- **THEN** `GPT-6` is recorded as the model and no variant is added

### Requirement: An unknown model is omitted, not inferred
Only when no current root-session model name is known SHALL the coordinator omit the model from delegation, reporting the omitted trailer without blocking the commit. Tool names are not model names. Environment inference, documentation lookup, session-log parsing, Git history, or commit-only agent identity MUST NOT be used to guess a model name unavailable in the current context.

#### Scenario: No model name is available
- **WHEN** the current root session exposes no model name and the user supplied none
- **THEN** every commit this run creates has no model trailer and the report states the omission
- **AND** no session log, Git history or environment variable is read to find one

### Requirement: A Pi root session reads its model from the runtime
In a Pi root session (`PI_CODING_AGENT=true` with no `PI_SUBAGENT_PARENT_SESSION`) the tool name SHALL be `Pi`, and the value of `PI_MODEL` read at the commit step SHALL count as the model name available in the current context, recorded as the model ID without the provider. This exception MUST NOT apply in any other tool or in a Pi subagent.

#### Scenario: Pi subagent
- **WHEN** `openspec-commit` runs in a Pi session that has `PI_SUBAGENT_PARENT_SESSION` set
- **THEN** `PI_MODEL` is not used as the root-session model

### Requirement: Commit delegation is routed by provider
In Claude Code and Codex the coordinator SHALL invoke the provider-native `git-commit-writer-agent` by its exact name without a spawn model or reasoning-effort override; in every other provider it SHALL invoke the portable `git-commit-writer` skill. If Claude Code or Codex cannot invoke the required subagent, the workflow MUST stop without falling back to the portable skill.

#### Scenario: Claude Code delegates both commits
- **WHEN** `openspec-commit` creates the archive commit and, after documentation changed, the documentation commit in Claude Code
- **THEN** each is delegated to `git-commit-writer-agent` by exact name with the same archive context
- **AND** neither delegation sets a spawn model or reasoning effort

### Requirement: Commit delegation carries the archive and attribution context
The coordinator SHALL pass the exact `archive_path`, `change_id`, `tool_name`, and any known `assisting_model` to the commit writer as task input. `assisting_model` is Git attribution metadata only and MUST NOT configure a subagent runtime.

#### Scenario: Documentation commit keeps the archive context
- **WHEN** the documentation commit is delegated after the archive commit
- **THEN** it receives the same `archive_path` and `change_id` as the archive commit
