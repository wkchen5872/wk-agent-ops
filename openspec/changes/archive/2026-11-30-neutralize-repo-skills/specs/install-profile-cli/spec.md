## ADDED Requirements

### Requirement: Issue and pull request entries install under platform-neutral names
install.sh SHALL install the Issue and pull request skills as `repo-issue` and `repo-pr`, their dedicated agents as `repo-issue-agent` and `repo-pr-agent`, the handoff rule as `repo-handoff.md`, and the managed handoff guide and diagram as `docs/repo-handoff.md` and `docs/diagrams/repo-handoff.svg`. It MUST NOT install any of them under an earlier `github-*` name.

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** only the `repo-*` names exist and nothing is reported as removed or left

#### Scenario: Managed guide and diagram are refreshed
- **WHEN** install.sh runs again after the template's handoff guide changed
- **THEN** `docs/repo-handoff.md` and its diagram are overwritten with the new version

### Requirement: Entries retired by the rename are removed only when unmodified
install.sh SHALL remove an installed copy under an earlier `github-*` name only when it matches a shipped version of that same path in content and executable permission. A skill directory SHALL be judged as a whole against one shipped version: every file, subdirectory, and file permission must be accounted for by that version or by a file once shipped at the same relative path. Anything that cannot be shown to match SHALL be left in place and reported with the new name.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue` and `github-pr` under `.claude/skills/` and `.agents/skills/`, the agent definitions `github-issue-agent` and `github-pr-agent` under `.claude/agents/` and `.codex/agents/`, `github-handoff.md` under `.claude/rules/` and `.agents/rules/`, and `docs/github-handoff.md` with `docs/diagrams/github-handoff.svg`
- **AND** it deletes no other file or directory

#### Scenario: Reinstall over unmodified earlier copies
- **WHEN** a project holds the `github-*` skills, agents, rule, guide, and diagram exactly as an earlier version shipped them
- **THEN** install.sh removes all of them, reports each removal, and installs the `repo-*` names

#### Scenario: Earlier skill with one modified file
- **WHEN** `.claude/skills/github-pr/SKILL.md` was edited locally and the directory's other files are unmodified
- **THEN** install.sh leaves the whole `github-pr` directory in place and reports that it differs from every shipped version and that `repo-pr` replaces it
- **AND** the report states that the earlier skill can still be triggered until it is deleted

#### Scenario: Earlier skill with an added file
- **WHEN** an earlier skill directory holds a file at a path the installer never shipped
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Added file copies a shipped file's content
- **WHEN** an earlier skill directory holds an extra file whose content equals a file shipped at a different path, or in the other skill
- **THEN** install.sh leaves the whole directory in place, because the content was never shipped at that path

#### Scenario: Files from different shipped versions
- **WHEN** an earlier skill directory's `SKILL.md` equals one shipped version and its examples reference equals another, and no shipped version had that pair
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Leftover file from an earlier version
- **WHEN** an earlier skill directory equals the last shipped version and also holds a file that an earlier version shipped at that path and a later version dropped
- **THEN** install.sh removes the directory

#### Scenario: Entry that is not a regular file
- **WHEN** an earlier skill directory contains a symbolic link, or any entry that is not a regular file or directory
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Only the executable bit differs
- **WHEN** an earlier skill file or agent definition has the shipped content but its executable permission was changed
- **THEN** install.sh leaves the file, or the whole skill directory holding it, in place and reports it

#### Scenario: Subdirectory that was never shipped
- **WHEN** an earlier skill directory equals a shipped version and also holds an empty subdirectory that no shipped version had
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Earlier copy from any shipped version
- **WHEN** an earlier agent definition matches a version shipped at that path before the current one
- **THEN** install.sh removes it

#### Scenario: Agent file with another file's content
- **WHEN** `github-pr-agent.md` holds content that was only ever shipped as `github-issue-agent.md`
- **THEN** install.sh leaves it in place and reports it

#### Scenario: Symbolic link in the path
- **WHEN** an earlier skill directory, or a directory above it inside the project, is a symbolic link
- **THEN** install.sh removes nothing through it and reports the link

#### Scenario: Second run
- **WHEN** install.sh runs again after the earlier copies were removed or reported
- **THEN** no further file is removed and the reports for copies left in place are repeated unchanged

#### Scenario: Earlier acceptance reference inside an earlier skill
- **WHEN** an earlier skill directory equals a shipped version and also holds the acceptance reference exactly as an earlier version shipped it at that path
- **THEN** the directory is removed as a whole, the reference being accounted for as a file once shipped there

#### Scenario: Acceptance reference with a changed permission
- **WHEN** an earlier skill directory's acceptance reference has the shipped content but its executable permission was changed
- **THEN** install.sh leaves the whole directory in place, the reference included, and reports it

#### Scenario: Acceptance reference beside a modified file
- **WHEN** an earlier skill directory's acceptance reference is unmodified and another file in the directory was modified locally
- **THEN** install.sh leaves the whole directory in place, the reference included, and reports it

### Requirement: Project-owned role prompts that name earlier entries are reported
When the target repository's `.agent-handoff/roles.yaml` names `github-pr` or `github-issue`, install.sh SHALL print a warning that names the file and the replacement names, MUST NOT modify the file, and SHALL still complete.

#### Scenario: Role prompts name the earlier PR entry
- **WHEN** install.sh runs in a repository whose `roles.yaml` contains `github-pr update`
- **THEN** it warns that the file names an earlier entry and that `repo-pr` replaces it, and leaves the file unchanged

#### Scenario: Role prompts already use the new names
- **WHEN** `roles.yaml` names only `repo-pr` and `repo-issue`, or does not exist
- **THEN** install.sh prints no such warning

## MODIFIED Requirements

### Requirement: Retired skill acceptance references are removed only when unmodified
install.sh SHALL remove an installed `references/acceptance-cases.md` of the openspec-commit, git-commit-writer, and change-review skills under `.claude/skills/` and `.agents/skills/` only when the file is byte-identical to a version this installer shipped. A modified or unknown copy, and a symbolic link, SHALL be left in place and reported. No other file or directory SHALL be deleted by this step, and running it again SHALL change nothing.

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** none of the three skills has an acceptance-cases file in either skills directory, and no earlier `github-*` skill directory exists

#### Scenario: Reinstall over an unmodified shipped copy
- **WHEN** a project holds a copy identical to any version the installer shipped, current or earlier
- **THEN** install.sh removes that copy and reports the removal

#### Scenario: Reinstall over a modified copy
- **WHEN** a project's copy differs from every shipped version
- **THEN** install.sh leaves it in place and reports that the cases now live in the source repository's test bank
- **AND** the user decides whether to delete it

#### Scenario: The copy is a symbolic link
- **WHEN** the path is a symbolic link
- **THEN** install.sh leaves it in place and reports it

#### Scenario: Unrelated content is beside the retired file
- **WHEN** the same references directory holds other files, or another skill not in the list has a file with the same name
- **THEN** those files are untouched
- **AND** a references directory is removed only when the retired file was its last entry

#### Scenario: Installer runs twice
- **WHEN** install.sh runs a second time on the same project
- **THEN** it removes nothing further and reports the same kept files

#### Scenario: Acceptance reference inside an earlier renamed skill
- **WHEN** an earlier `github-pr` or `github-issue` directory holds its acceptance reference
- **THEN** this step does not consider that file; it is handled only together with its whole directory by the rename retirement step

#### Scenario: Earlier renamed skill with a modified sibling
- **WHEN** an earlier `github-pr` directory holds its unmodified acceptance reference and another file in that directory was modified locally
- **THEN** the acceptance reference stays in place and the whole directory is kept and reported
