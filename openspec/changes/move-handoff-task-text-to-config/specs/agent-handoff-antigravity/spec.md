## MODIFIED Requirements

### Requirement: An Antigravity role template is accepted
A role template SHALL accept `harness: agy` with `model` and `effort`, and `--impl` and `--review` SHALL accept `agy:<model>:<effort>`. The role SHALL start with `agy --model <model> --effort <effort>`, and its prompt SHALL be stored and sent as written. For Herdr app the command SHALL end in `-i`, so the CLI takes the host's first task as an interactive prompt; for herdr the host SHALL send the first prompt after launch. `provider`, `billing`, and `profile` SHALL be refused as for Claude Code.

#### Scenario: Antigravity reviewer from the roles file
- **WHEN** the review template sets `harness: agy`, `model: gemini-4-neon-high`, `effort: high`, and `host: herdr-app`
- **THEN** `handoff-doctor` reports the review role as `ok` and the reviewer opens with model `gemini-4-neon-high`, effort `high`, and the first task supplied to `-i`

#### Scenario: Antigravity override
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}`, the review stage's prompt starts with `$change-impl-review {change}`, and a loop starts with `--review agy:gemini-4-neon-high:high`
- **THEN** the review template in `loop.yaml` has `harness: agy`, that model and effort, and the name `agy - review - {change}`, and its prompt still starts with `$change-impl-review {change}`

#### Scenario: Pi-only field on an Antigravity template
- **WHEN** an Antigravity template sets `provider`
- **THEN** the template check fails naming that field, and no session opens
