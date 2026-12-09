## MODIFIED Requirements

### Requirement: An Antigravity role template is accepted
A role template SHALL accept `harness: agy` with `model` and `effort`, and `--set <stage>=<override>` SHALL accept `agy:<model>:<effort>` as the override. The role SHALL start with `agy --model <model> --effort <effort>`, and its prompt SHALL be stored and sent as written. For Herdr app the command SHALL end in `-i`; for herdr the host SHALL send the first prompt after launch. `provider`, `billing`, and `profile` SHALL be refused as for Claude Code.

#### Scenario: Antigravity reviewer from the roles file
- **WHEN** the role of the `review` stage sets `harness: agy`, `model: gemini-4-neon-high`, `effort: high`, and `host: herdr-app`
- **THEN** `handoff-doctor` reports that role as `ok` and its session opens with model `gemini-4-neon-high`, effort `high`, and the first task supplied to `-i`

#### Scenario: Antigravity override
- **WHEN** the role of the `review` stage is `codex` with name `codex - review - {change}`, and a loop starts with `--set review=agy:gemini-4-neon-high:high`
- **THEN** the template of the `review` stage in `loop.yaml` has `harness: agy`, that model and effort, and the name `agy - review - {change}`, and the stage's prompt is stored as written

#### Scenario: Pi-only field on an Antigravity template
- **WHEN** an Antigravity template sets `provider`
- **THEN** the template check fails naming that field, and no session opens

#### Scenario: Old override option
- **WHEN** a loop is started with `--review agy:gemini-4-neon-high:high`
- **THEN** `handoff-start` exits non-zero naming `--set <stage>=<override>`, and opens nothing
