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
- **WHEN** the installed runtime mentions neither `handoff-author` nor `github-pr`, or no runtime is installed, and no loop is in progress
- **THEN** the installer prints no such warning

#### Scenario: Upgrade in the documented order
- **WHEN** the runtime is upgraded and then the project skills, with no loop in progress
- **THEN** a newly rendered role prompt has no `handoff-author` and names the launch tool and model, and the dedicated GitHub agents accept `tool` and `model`

#### Scenario: Runtime still names the earlier PR entry
- **WHEN** the project installer runs while the installed runtime's finish prompt still names `github-pr`
- **THEN** it warns that the runtime predates the renamed entries, names the upgrade command, and exits successfully

#### Scenario: Finish prompt after the upgrade
- **WHEN** the runtime is upgraded and a finish role is rendered for PR delivery
- **THEN** its prompt names `repo-pr update` and does not name `github-pr`
