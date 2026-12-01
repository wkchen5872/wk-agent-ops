# Spec Delta

## MODIFIED Requirements

### Requirement: An override that changes the tool also changes its skill call and session name
When an override from `handoff-start` or `handoff-role` sets a tool different from the template's, the role's prompt SHALL start with the new tool's skill call syntax — `/<skill>` for Claude Code, `$<skill>` for Codex, `/skill:<skill>` for Pi — when it started with a skill call, and a session name that starts with the old tool's name SHALL start with the new tool's name.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the review template is `codex` with prompt `$change-impl-review {change}…` and name `codex - review - {change}`, and `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds prompt `/skill:change-impl-review {change}…` and name `pi - review - {change}`

#### Scenario: Same tool keeps its prompt
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged
