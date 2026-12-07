## MODIFIED Requirements

### Requirement: --role cannot be combined with loop options
`--role` SHALL be refused together with `--workflow`, `--impl`, `--review`, `--worktree`, or `--reviewer-session`, and `--prompt` SHALL be refused without `--role`, each before anything opens and naming the two options.

#### Scenario: Role and workflow
- **WHEN** `handoff-start add-export --role reviewer --workflow coding-auto-flow` runs
- **THEN** it exits non-zero naming `--role` and `--workflow` and opens nothing

#### Scenario: Prompt without role
- **WHEN** `handoff-start add-export --prompt "be quick"` runs
- **THEN** it exits non-zero saying `--prompt` needs `--role` and starts no loop
