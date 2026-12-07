## MODIFIED Requirements

### Requirement: --role cannot be combined with loop options
`--role` SHALL be refused together with `--workflow`, `--impl`, `--review`, `--worktree`, `--reviewer-session`, or `--name`, each before anything opens and naming the two options. `--prompt` SHALL be refused when neither `--role` nor `--name` is given, naming both.

#### Scenario: Role and workflow
- **WHEN** `handoff-start add-export --role reviewer --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming `--role` and `--workflow` and opens nothing

#### Scenario: Prompt without role
- **WHEN** `handoff-start add-export --prompt "be quick"` runs
- **THEN** it exits non-zero saying `--prompt` needs `--role` or `--name` and starts no loop

#### Scenario: Role and name
- **WHEN** `handoff-start --role reviewer --name fix-readme --prompt "review"` runs
- **THEN** it exits non-zero naming `--role` and `--name` and opens nothing
