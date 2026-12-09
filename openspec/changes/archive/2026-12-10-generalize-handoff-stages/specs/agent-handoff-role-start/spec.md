## MODIFIED Requirements

### Requirement: --role cannot be combined with loop options
`--role` SHALL be refused together with `--workflow`, `--set`, `--session`, `--worktree`, or `--name`, each before anything opens and naming the two options. The removed options `--impl`, `--review`, and `--reviewer-session` SHALL be refused with `--role` as they are without it, naming their replacement. `--prompt` SHALL be refused when neither `--role` nor `--name` is given, naming both.

#### Scenario: Role and workflow
- **WHEN** `handoff-start add-export --role reviewer --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming `--role` and `--workflow` and opens nothing

#### Scenario: Prompt without role
- **WHEN** `handoff-start add-export --prompt "be quick"` runs
- **THEN** it exits non-zero saying `--prompt` needs `--role` or `--name` and starts no loop

#### Scenario: Role and name
- **WHEN** `handoff-start --role reviewer --name fix-readme --prompt "review"` runs
- **THEN** it exits non-zero naming `--role` and `--name` and opens nothing

#### Scenario: Role and a stage override
- **WHEN** `handoff-start --role reviewer --set review=codex:gpt-6.2-sol:high` or `handoff-start --role reviewer --session review=abc` runs
- **THEN** it exits non-zero naming `--role` and the other option, and opens nothing
