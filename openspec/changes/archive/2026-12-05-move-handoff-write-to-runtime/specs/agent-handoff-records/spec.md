# Spec Delta

## ADDED Requirements

### Requirement: The writer is a command of the handoff runtime
The handoff runtime SHALL provide `handoff-write`, installed by the runtime installer at `~/.config/wk-workflow/handoff/handoff-write`, and it SHALL be the only writer of handoff records. Its arguments, validation, messages, exit codes, and the record it writes SHALL be those of the writer the skill shipped before. The `agent-handoff` skill SHALL ship no script; it SHALL document the command's path, when each role writes a record, and what each field means.

#### Scenario: Runtime installer provides the writer
- **WHEN** the runtime installer has run
- **THEN** `~/.config/wk-workflow/handoff/handoff-write` exists and is executable

#### Scenario: Record matches the earlier writer
- **WHEN** an implementer runs the runtime's `handoff-write --change add-export --role implement --status done --head HEAD --note "round one"` in a worktree with no records
- **THEN** `.agent-handoff/add-export/01-implement.yaml` holds `change`, `round: 1`, `role`, `status`, the full `head`, `note`, and `at`, in that order, and the command prints the record's path

#### Scenario: Rejection keeps the earlier message
- **WHEN** the runtime's `handoff-write` is called with `--role review --verdict approve`
- **THEN** it exits 1, prints `handoff-write: review verdict must be pass, changes-required or blocked` on stderr, and writes nothing

#### Scenario: Skill ships no script
- **WHEN** the project installer has run on a repository with no earlier installation
- **THEN** neither `.claude/skills/agent-handoff/scripts/` nor `.agents/skills/agent-handoff/scripts/` exists

#### Scenario: Writer does not need jq
- **WHEN** a Pi session writes a record on a machine where `jq` is not installed
- **THEN** the record is written with its `agent` section, and `billing` reflects the credential check

#### Scenario: Skill used where the runtime is absent
- **WHEN** an agent follows the skill on a machine where `~/.config/wk-workflow/handoff/handoff-write` does not exist
- **THEN** the skill tells it to write no record and to report that the handoff runtime is not installed

#### Scenario: Design start needs no script in the checkout
- **WHEN** design start runs in a checkout that holds no `handoff-write` under any skill directory
- **THEN** `01-implement.yaml` is written at `HEAD` and the round is routed

### Requirement: The project installer flags a runtime without a writer
When the project installer runs while the handoff runtime is installed and has no `handoff-write` command, it SHALL print a warning that the runtime's prompts name a writer this project no longer ships and that names the runtime installer command, and SHALL still complete. With no runtime installed, or with a runtime that has the command, it SHALL print no such warning.

#### Scenario: Runtime has no writer
- **WHEN** the project installer runs while `~/.config/wk-workflow/handoff/handoff-route` is installed and `~/.config/wk-workflow/handoff/handoff-write` is not
- **THEN** it warns that loops must not be started until the runtime is upgraded, names `bash scripts/handoff/install.sh`, and exits successfully

#### Scenario: Runtime has the writer
- **WHEN** the project installer runs while both entries are installed
- **THEN** it prints no such warning

#### Scenario: No runtime installed
- **WHEN** the project installer runs on a machine with no handoff runtime
- **THEN** it prints no such warning

## REMOVED Requirements

### Requirement: The writer is available in every installed repository
**Reason**: The writer moved into the handoff runtime, which is the only reader of the records, so one implementation serves both sides and both are at the same version.
**Migration**: Rerun `bash scripts/handoff/install.sh`, then `bash scripts/skills/install.sh` in each project. Call `~/.config/wk-workflow/handoff/handoff-write`; prompts that use `{handoff_write}` need no edit.

## MODIFIED Requirements

### Requirement: The project installer flags an unsupported upgrade state
Both layers at the same version SHALL be the only supported state. When the project installer runs while the user's installed handoff runtime still tells roles to run `handoff-author` or still names the `github-pr` entry in its prompts, or while a handoff loop is in progress in any worktree of the target repository, it SHALL print a warning that names the unsupported state and the command or step that resolves it, and SHALL still complete. It MUST NOT delete an installed `handoff-author` copy.

#### Scenario: Project skills upgraded before the runtime
- **WHEN** the project installer runs while the installed runtime predates this change
- **THEN** it warns that loops must not be started until the handoff runtime is upgraded, names the upgrade command, and exits successfully

#### Scenario: Loop in progress during the upgrade
- **WHEN** the project installer runs in a repository that has a loop in progress
- **THEN** it warns that the loop's roles were started under the earlier rules and that the loop should be finished or cleaned up and restarted

#### Scenario: Loop lives in another worktree
- **WHEN** the project installer runs in the main worktree while the only loop in progress has its loop configuration in a linked worktree of the same repository
- **THEN** it prints the loop warning and names that worktree

#### Scenario: First install with an old runtime
- **WHEN** the project installer runs for the first time in a repository while the installed runtime predates this change
- **THEN** it prints the same runtime warning, since that runtime's prompts refer to a script the repository does not have

#### Scenario: Supported state
- **WHEN** the installed runtime mentions neither `handoff-author` nor `github-pr` and has the `handoff-write` command, or no runtime is installed, and no loop is in progress
- **THEN** the installer prints no such warning

#### Scenario: Upgrade in the documented order
- **WHEN** the runtime is upgraded and then the project skills, with no loop in progress
- **THEN** a newly rendered role prompt has no `handoff-author` and names the launch tool and model, and the dedicated GitHub agents accept `tool` and `model`

#### Scenario: Runtime still names the earlier PR entry
- **WHEN** the project installer runs while the installed runtime's finish prompt still names `github-pr`
- **THEN** it warns that the runtime predates the renamed entries, names the upgrade command, and exits successfully

#### Scenario: Finish prompt after the upgrade
- **WHEN** the runtime is upgraded and a finish role is rendered
- **THEN** its prompt names no pull request entry, neither `github-pr` nor `repo-pr update`
