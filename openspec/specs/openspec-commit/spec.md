# Spec: openspec-commit

## Purpose

Coordinate OpenSpec archival, documentation updates, and a Conventional Commit
while preserving change context, provider routing, and available model attribution.

## Requirements

### Requirement: Coordinate the completion workflow in order
`openspec-commit` SHALL invoke exactly one archive action, followed by
`doc-updater`, followed by `git-commit-writer`. It MUST stop before downstream
steps when archive fails. Optional authorized PR delivery SHALL follow successful local completion and SHALL NOT change this core order or provider routing.

#### Scenario: Successful ordered completion
- **WHEN** a selected OpenSpec change archives successfully
- **THEN** the workflow invokes `doc-updater` after archive
- **AND** invokes `git-commit-writer` only after documentation handling completes

#### Scenario: Archive failure
- **WHEN** `openspec-archive-change` fails or does not return an archive path
- **THEN** the workflow stops without invoking `doc-updater` or `git-commit-writer`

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

### Requirement: Resume an interrupted completion workflow
`openspec-commit` SHALL detect an uncommitted archived change and resume from
documentation update when archive has already completed. It SHALL also recover an explicitly identified completed commit and remote delivery progress from verified Git and PR evidence, including a committed archive. Only missing authorized steps SHALL run; ambiguous or uncertain states MUST NOT be guessed or blindly repeated.

#### Scenario: Retry after documentation failure
- **WHEN** no matching active change exists
- **AND** Git status contains exactly one uncommitted archive candidate
- **THEN** the workflow reuses that archive and skips the archive action

#### Scenario: Multiple resume candidates
- **WHEN** Git status contains multiple uncommitted archive candidates
- **THEN** the workflow asks the user to select one and MUST NOT guess

#### Scenario: Retry after committed archive and failed push
- **WHEN** the selected Change has a verified archive and completion commit but its authorized push failed
- **THEN** the workflow reuses that commit and exact archive context, performing only the missing authorized delivery
- **AND** it does not re-archive, repeat docs unnecessarily or create a duplicate completion commit

#### Scenario: Retry after Closure but failed close
- **WHEN** the PR Closure was confirmed but its close failed
- **THEN** the workflow delegates recovery using the existing summary and actual PR state
- **AND** it does not post a duplicate Closure or reopen ended work

#### Scenario: Uncertain or conflicting recovery evidence
- **WHEN** local history, remote head or PR comments do not identify one consistent completion state
- **THEN** the workflow reports the known partial results and uncertainty or asks for the missing selection
- **AND** it does not select the newest archive, fabricate success or resend writes blindly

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

### Requirement: Stage the complete implementation before documentation analysis
After archive succeeds, `openspec-commit` SHALL run `git add -A` before invoking
`doc-updater`, so `git diff HEAD` includes tracked, newly created, synced, and
archived content.

#### Scenario: Feature contains an untracked source file
- **WHEN** archive completes and the feature includes a new untracked file
- **THEN** the coordinator stages the worktree before documentation analysis
- **AND** `doc-updater` can inspect the new file through `git diff HEAD`

### Requirement: Execute git commit step
After archiving the change and updating docs, `openspec-commit` SHALL resolve
the executing `tool_name` and optional root-session `assisting_model` immediately
before delegating final staging and commit execution. It MUST NOT request or
require `assisting_model` before archive or documentation handling.

The coordinator SHALL preserve a user-supplied model name for this work verbatim.
Otherwise, when the current root session exposes a model
name, it MUST use that name automatically and MUST NOT ask for greater precision
or reconfirmation. It SHALL continue using the known current root-session
identity for later commits in the same session while the root model remains
unchanged. Provider-native documentation and commit subagents MUST NOT replace
or make the root-session attribution ambiguous.

Known family versions such as `GPT-5`, `GPT-5.6`, or `GPT-6` SHALL be accepted without
inventing a variant, version, or context size. Attribution records current
collaboration, not original code authorship. Existing changes from another
session MUST NOT cause omission of a known current model. After a root model
switch, use the currently known model rather than stale attribution.
Only if no current root-session model name is known, omit the
model from delegation and report the omitted trailer without blocking commit.
Tool names are not model names. Environment inference, documentation lookup,
session-log parsing, Git history, or commit-only agent identity MUST NOT be used
to guess a model name unavailable in the current context.
In a Pi root session (`PI_CODING_AGENT=true` with no `PI_SUBAGENT_PARENT_SESSION`)
the tool name SHALL be `Pi`, and the value of `PI_MODEL` read at the commit step
SHALL count as the model name available in the current context, recorded as the
model ID without the provider; this exception MUST NOT apply in any other tool
or in a Pi subagent.

In Claude Code and Codex the coordinator SHALL invoke the provider-native
`git-commit-writer-agent` by its exact agent name without supplying a spawn
model or reasoning-effort override; in every other provider it SHALL invoke the
portable `git-commit-writer` skill. It SHALL pass the exact `archive_path`,
`change_id`, `tool_name`, and any known `assisting_model` as task input.
`assisting_model` is Git attribution metadata only and MUST NOT configure a
subagent runtime. If Claude Code or Codex cannot invoke the required subagent,
the workflow MUST stop without falling back to the portable skill.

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
- **WHEN** `git-commit-writer` returns a commit hash
- **THEN** `openspec-commit` reports the exact archive, documentation result, and commit hash

#### Scenario: Documentation runs before attribution is known
- **WHEN** the root-session model is unavailable before documentation handling
- **THEN** `openspec-commit` still completes archive and invokes `doc-updater-agent` or the portable `doc-updater` skill
- **AND** it delegates commit with any known model name, omitting and reporting unknown model attribution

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
- **THEN** the workflow stops before documentation editing or commit execution
- **AND** reports the missing provider configuration without invoking `doc-updater`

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

### Requirement: Completion resolves local and remote delivery authority separately
The workflow SHALL distinguish local completion, successful PR handoff and explicitly requested abandoned-PR closure. A local commit request SHALL NOT authorize push, PR creation, merge or close. An absent PR MUST NOT prevent local completion. Unknown PR discovery or missing authority SHALL be reported separately from completed local work. The workflow MUST NOT close linked Issues or delete branches.

#### Scenario: Local completion without a PR
- **WHEN** the request is local-only or no corresponding PR exists
- **THEN** archive, documentation and commit can complete with their actual results reported
- **AND** the workflow does not create a PR, push or mutate GitHub state

#### Scenario: PR exists without remote authorization
- **WHEN** a corresponding PR is known but publishing or closing it was not authorized
- **THEN** the workflow reports the local completion and pending remote action without performing that action

#### Scenario: Remote target is unknown
- **WHEN** remote delivery was requested but the repository, PR or required authority cannot be confirmed
- **THEN** the workflow reports remote delivery as pending or blocked while preserving confirmed local results
- **AND** unknown discovery is not treated as permission for another target

### Requirement: Successful PR handoff uses the verified final published version
Authorized successful PR delivery SHALL confirm the intended head repository and ref, publish through normal Git push when needed, and read back the actual head before describing it. A ready-to-merge Closure SHALL require sufficient review evidence for the final published content. New content MUST NOT inherit an earlier pass. A missing or failed final review SHALL stop the ready-to-merge claim without undoing local completion.

#### Scenario: Final reviewed head is published
- **WHEN** authorized publication is confirmed and valid review evidence covers the actual PR head
- **THEN** the workflow updates the authorized PR description and posts a version-bound Closure through repo-pr reply with readback
- **AND** it leaves merge, deployment and independent Issue acceptance unperformed

#### Scenario: Archive or documentation changes the head
- **WHEN** completion creates content not covered by the prior review
- **THEN** the workflow obtains one authorized review round or reports that the final revision needs review before claiming ready to merge
- **AND** it does not auto-repair, poll or copy the old pass to the new head

#### Scenario: Push fails or head moves
- **WHEN** push is rejected or the observed PR head differs from the intended reviewed version
- **THEN** the workflow reports the confirmed commit and the publication or version limit
- **AND** it does not force push, describe unpushed content as published or attest readiness for a different head

#### Scenario: Original PR is already merged
- **WHEN** completion creates new commits after the original PR was merged
- **THEN** the workflow reports the PR's actual state and that the new commits need a separately authorized follow-up PR, or reports them as pending handoff
- **AND** pushing to the old branch is not reported as a completed review or merge, and the merged PR is not reopened

### Requirement: Abandoned PR closure delegates the existing close capability
For explicitly authorized cancellation or replacement, the workflow SHALL delegate repo-pr close for the confirmed selected PR and evidenced reason. That capability SHALL own Closure publication, readback and state mutation without a duplicate preliminary summary. Successful handoff MUST NOT use close. Closing SHALL NOT require or fabricate a successful implementation review, nor implicitly publish abandoned local work or close Issues.

#### Scenario: Cancelled or superseded PR
- **WHEN** local completion has succeeded and the user explicitly requests closing its cancelled or superseded PR
- **THEN** repo-pr close posts and verifies Closure before closing and reading the selected PR state
- **AND** linked Issues, dependencies and branches remain untouched and no unrequested push occurs

#### Scenario: Closure authorization is missing
- **WHEN** closing was not authorized or the reason is unsupported
- **THEN** the workflow retains the local result and reports what prevents closure without closing or merging

#### Scenario: PR is already merged or closed
- **WHEN** the selected PR has already ended
- **THEN** the workflow reports its actual state and only performs explicitly requested missing summary work allowed by repo-pr
- **AND** it does not reopen, close again or turn that state into acceptance evidence

### Requirement: Completion reports stage outcomes independently
The workflow SHALL report local archive and sync status, documentation, commit, remote publication, PR description or final review, Closure and close as distinct applicable outcomes with their evidence. A failure at one stage SHALL preserve earlier successful outcomes and leave later dependent actions unperformed. Unknown results SHALL stay uncertain until reconciled; generated URLs or implied atomic rollback are forbidden.

#### Scenario: Commit succeeds but remote update fails
- **WHEN** the completion commit and push are confirmed but the PR description update fails
- **THEN** the report retains the commit and published head and states that the update is incomplete
- **AND** it does not claim completed PR handoff or repeat a confirmed commit on retry

#### Scenario: Summary readback fails
- **WHEN** Closure may have been posted but cannot be confirmed
- **THEN** the workflow preserves the uncertainty and reconciles PR comments before any retry or dependent close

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
- **WHEN** the completion workflow resumes after its commit already exists
- **THEN** it reuses that commit without amending or duplicating it to add a subsequently discovered reference

#### Scenario: Pull request names its Issue with Closes
- **WHEN** completion has read the selected Change's pull request and its References contain `- Closes #19`
- **THEN** Issue 19 of the pull request's base repository is passed to the commit writer as directly addressed work, once
- **AND** completion performs no extra GitHub lookup, amend, or commit to obtain it

### Requirement: Loop completion ends with a finish record
When the Change has an active handoff loop, the completion workflow SHALL record a `finish` handoff with `handoff-write` after its final stage outcome is known, with `status: done` when the requested delivery completed and `status: blocked` with the stopping stage otherwise. The record's `head` SHALL be the resulting local commit, or the current `HEAD` when no commit was made.

#### Scenario: Local completion succeeds
- **WHEN** archive, documentation, and commit succeed for a loop with `finish.delivery: local`
- **THEN** a `finish` record with `status: done` and the new commit as `head` is written

#### Scenario: Completion stops early
- **WHEN** the commit gate fails during completion of a loop Change
- **THEN** a `finish` record with `status: blocked` names the failed stage

### Requirement: Loop delivery follows the configured delivery setting
For a Change with an active loop, the completion workflow SHALL treat `finish.delivery: pr` in `loop.yaml` as the request for PR delivery and `local` as local completion only. Remote steps SHALL keep their existing authorization, readback, and final-version review requirements.

#### Scenario: Default delivery stays local
- **WHEN** a loop Change completes with `finish.delivery: local`
- **THEN** no push, PR update, or Closure is attempted

### Requirement: Loop PR delivery requires a passing final-version review of the delivered head
For a loop Change with `finish.delivery: pr`, the Closure SHALL be posted only after the final-version review of the delivered head returns `pass`. The loop review that passed the earlier implement head MUST NOT substitute for it. A final-version result other than `pass` SHALL stop before the Closure and produce a `finish` record with `status: blocked` naming the final-version review.

#### Scenario: Final version passes
- **WHEN** X passed its loop review, completion pushes Y, and the final-version review of Y passes
- **THEN** the Closure is posted and read back, and the finish record is `status: done` with `head: Y`

#### Scenario: Final version needs changes
- **WHEN** the final-version review of Y returns `changes-required` or `blocked`
- **THEN** no Closure is posted and the finish record is `status: blocked` naming the final-version review

### Requirement: PR delivery writes may be delegated to the PR agent
During authorized PR delivery, the completion workflow SHALL be allowed to delegate `repo-pr update` and the Closure reply to the dedicated PR agent, passing the target, the delivered head, and the caller's own tool and model; readback and final-head rules SHALL apply unchanged.

#### Scenario: Delegated Closure keeps the caller as Author
- **WHEN** the finish session delegates the Closure reply
- **THEN** the Closure's trailer names the finish session's tool and model, not the PR agent's
