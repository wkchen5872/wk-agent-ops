## MODIFIED Requirements

### Requirement: Issue and pull request entries install under platform-neutral names
install.sh SHALL install the Issue and PR skills and their dedicated agents under their repo-* names. It MUST NOT distribute a repo-handoff rule, integration guide or diagram.

#### Scenario: Fresh install
- **WHEN** a project installs the common profile
- **THEN** the current skills and agents are available and no handoff integration rule, guide or diagram is installed under any current or historical path

#### Scenario: Managed guide and diagram are refreshed
- **WHEN** a project refreshes an installation containing original shipped copies
- **THEN** the installer retires the guide and diagram and installs the current Issue and PR entries

### Requirement: Entries retired by the rename are removed only when unmodified
install.sh SHALL remove a github-* entry only when its path, content and executable permissions match shipped history. A retired skill directory SHALL match one shipped version as a whole, allowing only extra files once shipped at their same relative paths. Unrecognized copies SHALL be preserved and reported with the replacement name or, for retired handoff guidance, its retirement status.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue` and `github-pr` under `.claude/skills/` and `.agents/skills/`, the agent definitions `github-issue-agent` and `github-pr-agent` under `.claude/agents/` and `.codex/agents/`, `github-handoff.md` under `.claude/rules/` and `.agents/rules/`, and `docs/github-handoff.md` with `docs/diagrams/github-handoff.svg`
- **AND** it deletes no other file or directory

#### Scenario: Reinstall over unmodified earlier copies
- **WHEN** a project holds the `github-*` skills, agents, rule, guide, and diagram exactly as an earlier version shipped them
- **THEN** install.sh removes all of them, reports each removal, and installs the current Issue and PR skills and agents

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

## ADDED Requirements

### Requirement: Retired repo-handoff guidance is removed safely
On upgrade, the installer SHALL remove recognized shipped copies of the retired repo-handoff guidance at their original paths. It SHALL preserve and report modified, unknown or symlinked copies, including symlinked ancestors. Rule copies in different provider directories SHALL be assessed independently.

#### Scenario: Mixed installation
- **WHEN** an upgrade finds original guides at old and new paths, an original Claude rule, and a locally modified Antigravity rule
- **THEN** only the originals are removed, the customized rule is reported, and a second install neither recreates retired files nor overwrites the retained rule

#### Scenario: Project instructions reference the retired guide
- **WHEN** a project-owned root instruction file links to the retired guide
- **THEN** the installer leaves the instructions intact and reports the stale reference for the project owner
