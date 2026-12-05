# Spec Delta

## MODIFIED Requirements

### Requirement: Retired entries are removed whether or not they were modified
On every install, install.sh SHALL remove each retired entry that exists in the target project, whatever its content, permissions or extra files, and SHALL report each removal with what replaces it. Paths with a symbolic link follow the symbolic-link cleanup requirement. This step SHALL remove no other path, and running it again SHALL remove and report nothing.

#### Scenario: Paths covered
- **WHEN** the step runs
- **THEN** it considers the skill directories `github-issue`, `github-pr` and `change-review` under `.claude/skills/` and `.agents/skills/`; `github-issue-agent` and `github-pr-agent` under `.claude/agents/` (`.md`) and `.codex/agents/` (`.toml`); `github-handoff.md` and `repo-handoff.md` under `.claude/rules/` and `.agents/rules/`; `docs/github-handoff.md`, `docs/diagrams/github-handoff.svg`, `docs/repo-handoff.md`, `docs/diagrams/repo-handoff.svg`, `docs/repo-handoff/README.md` and `docs/repo-handoff/diagrams/repo-handoff.svg`; `scripts/github/check-identity.sh`; `references/acceptance-cases.md` of the `openspec-commit` and `git-commit-writer` skills, `scripts/commit-scoped` of the `git-commit-writer` skill, and `scripts/handoff-write` and `scripts/kv.sh` of the `agent-handoff` skill, under both skill directories
- **AND** it deletes no other file or directory, except the emptied parent directories named below

#### Scenario: Fresh install
- **WHEN** install.sh runs on a project with no earlier installation
- **THEN** no retired entry exists afterwards and no removal is reported

#### Scenario: Unmodified earlier copies
- **WHEN** a project holds retired entries exactly as an earlier version shipped them
- **THEN** install.sh removes all of them, reports each removal, and installs `repo-issue`, `repo-pr`, `change-design-review`, `change-impl-review` and their agents

#### Scenario: Locally modified copies
- **WHEN** `.claude/skills/github-pr/SKILL.md` was edited, `.claude/skills/change-review/` holds a file that was never shipped, a retired agent definition has its executable bit changed, and `scripts/github/check-identity.sh` holds local changes
- **THEN** install.sh removes each of them exactly as it removes an unmodified copy and reports each removal

#### Scenario: Reports name the replacement
- **WHEN** install.sh removes a retired entry
- **THEN** the report names the path and what replaces it: `repo-issue` or `repo-pr` for a `github-*` skill or agent, `change-design-review` and `change-impl-review` for `change-review`, the retirement of the handoff guidance for a guide, rule or diagram, that the GitHub handoff no longer uses it for `check-identity.sh`, the source repository's test bank for an acceptance reference, native Git for `commit-scoped`, and the handoff runtime's `handoff-write` for the `agent-handoff` skill's `handoff-write` and `kv.sh`

#### Scenario: Emptied parent directories
- **WHEN** removing `scripts/github/check-identity.sh` leaves `scripts/github` empty, removing an acceptance reference leaves that skill's `references` directory empty, or removing the `agent-handoff` skill's `handoff-write` and `kv.sh` leaves its `scripts` directory empty
- **THEN** install.sh removes `scripts/github`, then `scripts` if it is empty too, the empty `references` directory, or the empty `agent-handoff/scripts` directory
- **AND** a parent directory that still holds other entries is left in place with those entries untouched

#### Scenario: Second run
- **WHEN** install.sh runs again on the same project
- **THEN** it removes nothing further and prints no removal report

#### Scenario: Earlier writer copies of the handoff skill
- **WHEN** a project holds `.agents/skills/agent-handoff/scripts/handoff-write` with local edits and `.claude/skills/agent-handoff/scripts/kv.sh` as shipped
- **THEN** install.sh removes both, reports each with the runtime's `handoff-write` as the replacement, and leaves `SKILL.md`, `roles.example.yaml`, `workflows.example.yaml` and an installed `handoff-author` in place
