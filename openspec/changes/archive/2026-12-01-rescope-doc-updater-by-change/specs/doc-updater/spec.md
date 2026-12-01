# Spec Delta

## ADDED Requirements

### Requirement: Require an explicit documentation scope
`doc-updater` SHALL take exactly one scope input: a change name, a branch name, or a commit range. It MUST NOT derive a scope from the working tree state, from a default commit count, or from the current branch when none was given.

#### Scenario: No scope is given
- **WHEN** `doc-updater` is invoked without a change name, a branch name, or a commit range
- **THEN** it asks for one when the host can ask, and otherwise stops
- **AND** it edits no file

#### Scenario: More than one scope is given
- **WHEN** the caller gives two different kinds of scope in one invocation
- **THEN** `doc-updater` stops and reports the conflict without editing any file

### Requirement: Resolve the scope with the bundled resolver
The skill SHALL ship a resolver that reads only the local Git repository, writes nothing, and reports a status, a reason, the source kind, the commits in scope, every path those commits touched with whether it exists at `HEAD`, and the touched paths with uncommitted modifications reported by Git status. `doc-updater` MUST use the resolver's result as the scope and MUST NOT widen it.

#### Scenario: Change name with scoped commits
- **WHEN** the scope is change name `add-export` and the history reachable from `HEAD` has commits whose Conventional Commit scope is exactly `add-export`
- **THEN** the resolver reports `resolved` with those commits and the union of the paths they touched
- **AND** commits whose scope is a different name, including a name that only starts with `add-export`, are not included

#### Scenario: Change name with no commits
- **WHEN** no commit reachable from `HEAD` carries the given change name as its scope
- **THEN** the resolver reports `none` with a reason
- **AND** `doc-updater` stops without editing any file

#### Scenario: Branch not yet merged into the base
- **WHEN** the scope is a branch whose tip is reachable from `HEAD` and is not contained in the base branch
- **THEN** the resolver reports the commits between that branch's merge base with the base branch and its tip

#### Scenario: More than one merge base
- **WHEN** a branch tip and the commit it is compared with have more than one merge base
- **THEN** the resolver reports `none` with a reason rather than choosing one

#### Scenario: No merge base
- **WHEN** a branch tip and the commit it is compared with have no common ancestor
- **THEN** the resolver reports `none` with a reason

#### Scenario: New commits after an earlier merge, on the branch
- **WHEN** the base branch already merged an earlier tip of the branch, the branch has commits added since, the new tip is reachable from `HEAD`, and the new tip and the base branch have exactly one merge base
- **THEN** the resolver reports only the commits added since that merge

#### Scenario: New commits after an earlier merge, with several merge bases
- **WHEN** the same holds except that the new tip and the base branch have more than one merge base
- **THEN** the resolver reports `none` with the reason for an ambiguous merge base

#### Scenario: Tip reachable from a checkout other than the branch
- **WHEN** `HEAD` is on a different branch whose history contains the given branch's tip, and that tip and the base branch have exactly one merge base
- **THEN** the resolver reports the same commits as it would on the branch itself

#### Scenario: New commits after an earlier merge, on the base
- **WHEN** the same branch is given while `HEAD` is on the base branch, so the new tip is not reachable from `HEAD`
- **THEN** the resolver reports `none`

#### Scenario: Base branch defaults to main
- **WHEN** the scope is a branch and no base was given
- **THEN** the resolver uses `main` as the base branch
- **AND** its output states the base commit it used

#### Scenario: Caller names the base branch
- **WHEN** the scope is a branch and the caller gives `release` as the base
- **THEN** the resolver computes the merge base against `release`

#### Scenario: Base branch does not exist
- **WHEN** the base branch, given or default, cannot be found
- **THEN** the resolver reports `none` with a reason

#### Scenario: Branch merged with a merge commit
- **WHEN** the branch tip is already contained in the base branch and exactly one merge commit on the first-parent history of the base branch has that tip as a merged-in parent
- **THEN** the resolver reports the commits between the tip and its merge base with that merge commit's first parent
- **AND** it lists that merge commit among the merge commits whose changes are left out

#### Scenario: Same tip merged into two branches
- **WHEN** the same branch tip was merged into `main` and into `release` by different merge commits, the tip is reachable from `HEAD`, and the caller gives `release` as the base
- **THEN** the resolver uses the merge commit on `release`, even when `HEAD` is on `main`

#### Scenario: Branch merged more than once into the base
- **WHEN** more than one merge commit on the first-parent history of the base branch has the tip as a merged-in parent
- **THEN** the resolver reports `none` with a reason rather than choosing one

#### Scenario: Branch merged without a merge commit
- **WHEN** the branch tip is already contained in the base branch and no such merge commit exists
- **THEN** the resolver reports `none` with a reason, as it does for a branch that has no commits of its own

#### Scenario: Branch that was deleted
- **WHEN** the scope is a branch name with neither a local branch nor a matching local ref under the default remote-tracking layout
- **THEN** the resolver reports `none` with a reason naming the missing branch
- **AND** it does not search merge commits or commit messages for where the branch used to be

#### Scenario: Branch known only as a remote-tracking branch
- **WHEN** the requested branch has no local branch of that name
- **THEN** the resolver SHALL consider only existing refs at the default destination `refs/remotes/<remote>/<name>` for remotes listed by `git remote`, using each full remote name
- **AND** if those refs identify exactly one commit, the resolver uses it as the branch tip without fetching

#### Scenario: Remote configuration outside the default lookup
- **WHEN** there is no local branch of the requested name and either a custom fetch refspec maps that name or prefix-related remote names produce overlapping ref paths
- **THEN** the resolver still uses the default ref paths and does not inspect fetch refspecs to disambiguate them
- **AND** the custom mapping may be missed or the overlapping ref may be attributed to the wrong remote

#### Scenario: Remote-tracking branches disagree
- **WHEN** there is no local branch of that name and the matching default remote-tracking refs point to different commits
- **THEN** the resolver reports `none` with a reason

#### Scenario: Merge commits inside the scope
- **WHEN** a branch or range scope contains merge commits as well as other commits
- **THEN** the resolver lists the merge commits separately and leaves their changes out of the touched paths
- **AND** `doc-updater` reports that those integration changes were not examined

#### Scenario: Scope containing only merge commits
- **WHEN** every commit in a branch or range scope is a merge commit
- **THEN** the resolver reports `none` rather than an empty resolved scope

#### Scenario: Paths with spaces or backslashes
- **WHEN** a commit in scope touched a path containing spaces or backslashes
- **THEN** the resolver reports that path exactly, and `doc-updater` identifies the same file from it

#### Scenario: Path that cannot be reported on one line
- **WHEN** a commit in scope touched a path containing a newline character
- **THEN** the resolver reports `none` with a reason and no partial list of paths

#### Scenario: Explicit commit range
- **WHEN** the scope is a range whose two ends exist and whose first end is an ancestor of the second
- **THEN** the resolver reports the commits in that range

#### Scenario: Empty commit range
- **WHEN** both ends of the range are the same commit
- **THEN** the resolver reports `none` rather than an empty resolved scope

#### Scenario: Invalid commit range
- **WHEN** either end of the range does not exist, or the first end is not an ancestor of the second
- **THEN** the resolver reports `none` with a reason

#### Scenario: Scope not contained in the current checkout
- **WHEN** a branch tip or the end of a range is not reachable from `HEAD`
- **THEN** the resolver reports `none`, because the documents in this checkout would describe code that is not in it

#### Scenario: Resolver leaves the repository unchanged
- **WHEN** the resolver runs with any input
- **THEN** the working tree, the index, the refs, and the Git configuration are the same afterward
- **AND** it makes no network request

### Requirement: Exclude uncommitted changes from the scope
Uncommitted changes — staged, unstaged, or untracked — SHALL NOT add commits or paths to the scope. Document content SHALL describe the state committed at `HEAD`.

For `dirty=` and the document target check, edits hidden by `assume-unchanged`
or `skip-worktree` SHALL be treated as user-directed omissions. The Git status
checks SHALL exclude changes inside submodule working trees
(`--ignore-submodules=dirty`) and ignored untracked files.

#### Scenario: Untracked source file
- **WHEN** the working tree has an untracked file that no commit in scope touched
- **THEN** the file is not in the scope and no document is changed because of it

#### Scenario: Touched path with uncommitted edits
- **WHEN** Git status reports a staged, unstaged, or untracked change for a path in scope
- **THEN** the resolver lists that path as having uncommitted modifications
- **AND** `doc-updater` describes that path as committed at `HEAD`, not as it is in the working tree

#### Scenario: Target document with uncommitted edits
- **WHEN** the read-only Git status check reports a staged, unstaged, or untracked change for an eligible document that `doc-updater` would create over, edit, or delete
- **THEN** `doc-updater` stops before its first edit and lists those documents
- **AND** it edits no file

### Requirement: Update a configurable documentation directory and the root entry documents
`doc-updater` SHALL update documents inside one documentation directory, `docs/` unless the caller names another, plus the repository root `README.md` and `AGENTS.md`. It MUST NOT edit other paths.

#### Scenario: Default targets
- **WHEN** no documentation directory is given
- **THEN** the candidates are the files under `docs/`, the root `README.md`, and the root `AGENTS.md`

#### Scenario: Caller names a directory
- **WHEN** the caller gives `documentation/` as the documentation directory
- **THEN** the candidates are the files under `documentation/`, the root `README.md`, and the root `AGENTS.md`
- **AND** files under `docs/` are not edited

#### Scenario: Documentation directory is missing
- **WHEN** the documentation directory does not exist
- **THEN** `doc-updater` reports that and limits the candidates to the root `README.md` and `AGENTS.md`

### Requirement: Write only inside the documentation targets
An existing file `doc-updater` edits or deletes MUST be a regular file really located inside the documentation directory, or the root `README.md` or `AGENTS.md`. A file it creates MUST have nothing at its path and a nearest existing parent directory really located there. Either way the repository's rules MUST NOT mark the path as managed. A failing target SHALL be skipped and reported; the others are still processed.

#### Scenario: Ordinary document
- **WHEN** an affected document is a regular file inside the documentation directory and no repository rule marks it as managed
- **THEN** `doc-updater` edits it

#### Scenario: New document in an ordinary directory
- **WHEN** nothing exists at the path of the document to create, its nearest existing parent directory really lies inside the documentation directory, and the repository's rules do not mark the path as managed
- **THEN** `doc-updater` creates it

#### Scenario: New document under a link leading outside
- **WHEN** the document to create would lie under a directory that is a symbolic link resolving outside the documentation directory
- **THEN** `doc-updater` does not create it
- **AND** the report lists the path as skipped

#### Scenario: New document at a managed path
- **WHEN** the repository's rules mark the path of a document to create as produced by an installer or generator, and its parent directory is an ordinary directory inside the documentation directory
- **THEN** `doc-updater` does not create it
- **AND** the report lists the path as needing to be produced at its source

#### Scenario: Path of a new document is already occupied
- **WHEN** a directory or a symbolic link, including one whose target does not exist, is already at the path of a document to create
- **THEN** `doc-updater` does not create it and reports the path as skipped

#### Scenario: Symbolic link leading outside
- **WHEN** an affected path inside the documentation directory is a symbolic link, or lies under one, that resolves outside the documentation directory
- **THEN** `doc-updater` does not write through it
- **AND** the report lists the path as skipped

#### Scenario: Managed document is out of date
- **WHEN** the repository's rules mark an affected document as installed or generated and not to be edited directly
- **THEN** `doc-updater` does not edit it
- **AND** the report lists it as needing an update at its source

### Requirement: Select documents by inspecting the documentation that exists
`doc-updater` SHALL decide which documents are affected by reading the documentation directory's current contents and comparing them with the paths in scope and the names those commits removed or renamed. It MUST NOT rely on a fixed mapping from source paths to document paths.

#### Scenario: Repository with its own layout
- **WHEN** a repository keeps API documents under `docs/api/` and schemas under `docs/schema/`, and the scope changes an endpoint and a table
- **THEN** `doc-updater` updates the documents in those directories that describe that endpoint and that table
- **AND** no path specific to another repository is assumed

#### Scenario: Removed name still mentioned
- **WHEN** the scope removed or renamed an identifier, command, endpoint, field, or file, and a candidate document still mentions the old name as current
- **THEN** that document is treated as affected

#### Scenario: No documentation impact
- **WHEN** nothing in the scope changes what any candidate document states or should state
- **THEN** `doc-updater` reports that no update is needed, with the reason, and edits no file

### Requirement: Create, update, and delete documents to match the committed state
`doc-updater` SHALL add missing information, replace information the scope made out of date, and remove information that no longer applies. It SHALL create a document when the scope introduced something the documentation directory should describe and no document does, and SHALL delete a document whose whole subject the scope removed.

#### Scenario: Out-of-date statement
- **WHEN** an affected document states behavior that the scope replaced
- **THEN** the old statement is replaced by the current one rather than kept beside it

#### Scenario: Diagram no longer matches
- **WHEN** an affected diagram shows a flow or structure that the scope changed
- **THEN** the diagram is updated in the format the repository's documentation rules require

#### Scenario: New subject with no document
- **WHEN** the scope introduced a subject of a kind the documentation directory covers and no document describes it
- **THEN** `doc-updater` creates a document for it, placed and formatted like the existing documents of that kind

#### Scenario: Subject removed entirely
- **WHEN** the scope removed everything a document describes
- **THEN** `doc-updater` deletes that document

#### Scenario: Links to a moved or deleted document
- **WHEN** `doc-updater` creates, moves, renames, or deletes a document or diagram
- **THEN** it updates the links and index entries that point to it in the candidate documents it is allowed to write
- **AND** the report lists every remaining link to it, whether in a file outside the candidates or in a candidate that was skipped

#### Scenario: Deleted document still referenced by a managed document
- **WHEN** `doc-updater` deletes a document that a managed document still links to
- **THEN** the managed document is left unchanged
- **AND** the report lists that link as remaining

### Requirement: Follow the repository's own documentation rules
`doc-updater` SHALL find the documentation rules of the repository it runs in — the agent entry document, the documents it points to, and conventions stated inside the documentation directory — and follow them. When the repository states none, it SHALL follow the format of existing documents of the same kind. The skill and the provider agents MUST NOT name a specific rules file.

#### Scenario: Repository has a documentation convention
- **WHEN** the repository's agent entry document leads to a documentation convention file
- **THEN** `doc-updater` reads it before editing and applies its format, diagram, and link rules
- **AND** the report names that file

#### Scenario: Repository has no stated convention
- **WHEN** no documentation rule can be found
- **THEN** `doc-updater` follows the format of existing documents of the same kind
- **AND** the report says it followed existing document conventions

#### Scenario: Convention file is removed later
- **WHEN** a repository removes its documentation convention file
- **THEN** `doc-updater` still completes without any change to the skill or the agents

### Requirement: Leave every change uncommitted and report it
`doc-updater` SHALL NOT create a commit, stage files, or push. Its report SHALL state the scope source and commits, the rules it followed, every document created, updated, or deleted with the reason, and which checks it performed and which it did not.

#### Scenario: Successful update
- **WHEN** `doc-updater` finishes editing
- **THEN** every change is an uncommitted working tree change
- **AND** the commit history and the index are unchanged

#### Scenario: Diagram not visually inspected
- **WHEN** `doc-updater` changed a diagram but could not render it
- **THEN** the report lists the visual inspection as not performed

### Requirement: Provider agents follow the installed skill
The Claude Code and Codex `doc-updater-agent` definitions SHALL read the installed `doc-updater` skill and follow it, and MUST NOT carry their own copy of the procedure.

#### Scenario: Agent is invoked
- **WHEN** `doc-updater-agent` is invoked with a scope
- **THEN** it reads the installed skill and runs that skill's resolver
- **AND** its result has the same fields as the portable skill's report

#### Scenario: Installed skill is missing
- **WHEN** the agent cannot find the installed skill
- **THEN** it stops and reports the missing skill without editing any file

## MODIFIED Requirements

### Requirement: Accept optional archived change context
`doc-updater` SHALL accept optional `change_id` and `archive_path` inputs from a
coordinating workflow. A `change_id` given without another scope is the change
name scope. When `archive_path` is provided, it MUST validate and read the
archived proposal and delta specs before selecting documentation targets.

#### Scenario: Called by openspec-commit
- **WHEN** `doc-updater` receives a `change_id` and a valid `archive_path`
- **THEN** it resolves the scope from the commits of that change
- **AND** reads `<archive_path>/proposal.md`
- **AND** reads available `<archive_path>/specs/**/*.md`
- **AND** uses that context together with the resolved scope

#### Scenario: Archive context is invalid
- **WHEN** an explicit `archive_path` does not exist
- **THEN** `doc-updater` stops and reports the invalid path without editing docs

### Requirement: Prefer actual changes over stated intent
OpenSpec proposal and spec context SHALL guide document discovery, but
`doc-updater` MUST treat the commits in scope and the state committed at `HEAD`
as the evidence of what was implemented.

#### Scenario: Proposal and implementation differ
- **WHEN** the archived proposal names a component that has no corresponding
  implementation change
- **THEN** `doc-updater` does not document that component as implemented

### Requirement: Make only minimal targeted edits
The doc-updater agent SHALL change only the documents and sections the scope affects and MUST NOT rewrite or restructure unaffected sections or unaffected documents.

#### Scenario: Adding entry to AGENTS.md
- **WHEN** updating AGENTS.md for a new agent or skill
- **THEN** the agent SHALL insert only the new entry block after the existing entries, preserving all existing content

#### Scenario: Updating README.md
- **WHEN** updating README.md
- **THEN** the agent SHALL keep the file's language and structure and change only the affected rows, list items, or paragraphs

#### Scenario: Unaffected document
- **WHEN** a candidate document is not affected by the scope
- **THEN** it is left byte-for-byte unchanged, including its metadata

### Requirement: Dual-location file sync
The portable `doc-updater` skill SHALL retain its existing name, while the
Claude Code provider-native agent SHALL use the distinct
`doc-updater-agent` name. Their template and installed copies SHALL remain
synchronized through the common installer.

#### Scenario: Template source exists
- **WHEN** the change is implemented
- **THEN** both `template/common/.claude/agents/doc-updater-agent.md` and `.claude/agents/doc-updater-agent.md` contain identical content
- **AND** the obsolete `.claude/agents/doc-updater.md` installed file is absent

#### Scenario: Skill template source exists
- **WHEN** the change is implemented
- **THEN** both `template/common/skills/doc-updater/SKILL.md` and `.claude/skills/doc-updater/SKILL.md` contain identical content
- **AND** the skill remains available as `doc-updater`

#### Scenario: Resolver is installed with the skill
- **WHEN** the common profile is installed
- **THEN** the resolver in each installed copy of the skill is identical to the template's and is executable

## REMOVED Requirements

### Requirement: Detect mode based on git status
**Reason**: The working tree state no longer selects the behavior; the scope is an explicit input and uncommitted changes are excluded.
**Migration**: Give a change name, a branch name, or a commit range. Commit the work first if it should be covered.

### Requirement: Mode A — scan uncommitted changes and update docs
**Reason**: Uncommitted changes are no longer a documentation source.
**Migration**: Commit the changes, then run `doc-updater` with a scope that covers those commits.

### Requirement: Mode B — scan last N commits and update docs
**Reason**: A commit count does not identify a change; it is replaced by the three scope kinds.
**Migration**: To cover the last N commits, give the commit range `HEAD~N..HEAD`.

### Requirement: Analyze diff to determine documentation impact
**Reason**: Its scenarios map fixed source paths to fixed documents of this repository, which does not hold in other repositories.
**Migration**: Covered by "Select documents by inspecting the documentation that exists" and "Create, update, and delete documents to match the committed state".

### Requirement: Apply the shared authoring contract
**Reason**: The skill and agents no longer name a specific policy file, so that a repository can change or remove its convention without changing the skill.
**Migration**: Covered by "Follow the repository's own documentation rules". The shared authoring policy stays reachable through the tool-neutral protocol, as `documentation-authoring` requires.
