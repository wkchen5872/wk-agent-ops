# Spec Delta

## ADDED Requirements

### Requirement: The earlier change-review skill is removed only when unmodified
install.sh SHALL remove an installed `change-review` skill directory under `.claude/skills/` and `.agents/skills/` only when the whole directory matches one shipped version, judged as for entries retired by the earlier rename: every file, subdirectory and permission accounted for. A directory that cannot be shown to match SHALL be left in place and reported with the two skills that replace it.

#### Scenario: Unmodified earlier skill
- **WHEN** a project holds `change-review` exactly as an earlier version shipped it
- **THEN** install.sh removes it from both skill locations, reports each removal, and installs `change-design-review` and `change-impl-review`

#### Scenario: Earlier skill with a local edit
- **WHEN** `.claude/skills/change-review/SKILL.md` was edited locally
- **THEN** install.sh leaves the whole directory in place and reports that `change-design-review` and `change-impl-review` replace it
- **AND** the report states that the earlier skill can still be triggered until it is deleted

#### Scenario: Unmodified earlier skill that still holds its acceptance reference
- **WHEN** a project holds a `change-review` directory exactly as an earlier version shipped it, including its `references/acceptance-cases.md`
- **THEN** install.sh removes the whole directory, the reference being accounted for as a file shipped at that path

#### Scenario: Earlier skill with an added local file and its acceptance reference
- **WHEN** a `change-review` directory equals a shipped version, holds its unmodified acceptance reference, and also holds a file that was never shipped
- **THEN** install.sh leaves the whole directory in place, the acceptance reference included, and reports it

#### Scenario: Earlier skill with a modified acceptance reference
- **WHEN** only the acceptance reference inside a `change-review` directory was modified
- **THEN** install.sh leaves the whole directory in place and reports it

#### Scenario: Symbolic link in the path
- **WHEN** the earlier skill directory, or a directory above it inside the project, is a symbolic link
- **THEN** install.sh removes nothing through it and reports the link

#### Scenario: Second run
- **WHEN** install.sh runs again after the earlier skill was removed or reported
- **THEN** no further file is removed and the report for a copy left in place is repeated unchanged

### Requirement: Role prompts that name the earlier review skill are reported
When the project's `.agent-handoff/roles.yaml` names `change-review` as a skill call in any shipped syntax (`$`, `/` or `/skill:`), install.sh SHALL report that the review role must call `change-impl-review` and SHALL NOT edit the file. A name that only contains the earlier name as part of a new one SHALL NOT be reported.

#### Scenario: Role prompt still calls the earlier skill
- **WHEN** `roles.yaml` holds a review prompt beginning `$change-review {change}`
- **THEN** install.sh prints a warning naming `change-impl-review` and leaves `roles.yaml` unchanged

#### Scenario: Pi role prompt still calls the earlier skill
- **WHEN** `roles.yaml` holds a review prompt beginning `/skill:change-review {change}`
- **THEN** install.sh prints the same warning and leaves `roles.yaml` unchanged

#### Scenario: Earlier name only in a comment
- **WHEN** `roles.yaml` holds the example review prompt and a comment line that mentions `/skill:change-review`
- **THEN** install.sh prints no such warning

#### Scenario: Role prompt already uses the new name
- **WHEN** `roles.yaml` holds the example review prompt beginning `$change-impl-review {change}` and no call to the earlier name
- **THEN** install.sh prints no such warning


#### Scenario: No role file
- **WHEN** the project has no `.agent-handoff/roles.yaml`
- **THEN** install.sh prints no such warning and creates the example file with the new names

### Requirement: Review prompts that lack what a loop round needs are reported
When a review prompt in `.agent-handoff/roles.yaml` calls `change-impl-review` but lacks the report directory `.agent-handoff/{change}/reviews/`, `{report}` or `{handoff_write}`, install.sh SHALL report the missing parts and point to the example review prompt to copy, and SHALL NOT edit the file.

#### Scenario: Earlier prompt renamed only
- **WHEN** `roles.yaml` holds the earlier shipped Codex or Pi review prompt with only `change-review` replaced by `change-impl-review`
- **THEN** install.sh reports that the prompt lacks the report directory and `{report}`, points to the example prompt, and leaves `roles.yaml` unchanged

#### Scenario: Example prompt copied
- **WHEN** `roles.yaml` holds the review prompt copied from the example
- **THEN** install.sh prints no such warning

#### Scenario: Another role mentions the new name
- **WHEN** the review prompt is copied from the example and the implement prompt mentions `$change-impl-review` in its text
- **THEN** install.sh prints no warning about missing parts, because only the review role's prompt is checked

## MODIFIED Requirements

### Requirement: Retired skill acceptance references are removed only when unmodified
install.sh SHALL remove an installed `references/acceptance-cases.md` of the openspec-commit and git-commit-writer skills under `.claude/skills/` and `.agents/skills/` only when the file is byte-identical to a version this installer shipped. A modified or unknown copy, and a symbolic link, SHALL be left in place and reported. No other file or directory SHALL be deleted by this step, and running it again SHALL change nothing.

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** neither of the two skills has an acceptance-cases file in either skills directory, and no earlier `github-*` or `change-review` skill directory exists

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
- **WHEN** an earlier `github-pr`, `github-issue` or `change-review` directory holds its acceptance reference
- **THEN** this step does not consider that file; it is handled only together with its whole directory by the retirement step for that directory

#### Scenario: Earlier renamed skill with a modified sibling
- **WHEN** an earlier `github-pr` directory holds its unmodified acceptance reference and another file in that directory was modified locally
- **THEN** the acceptance reference stays in place and the whole directory is kept and reported
