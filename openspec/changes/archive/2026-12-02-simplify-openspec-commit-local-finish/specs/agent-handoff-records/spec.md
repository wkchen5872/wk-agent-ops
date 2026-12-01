# Spec Delta

## MODIFIED Requirements

### Requirement: Loop configuration identifies the crew
A loop configuration file `loop.yaml` in the change directory SHALL record the change ID, the round limit, the implementer session and worktree, the reviewer session and worktree once known, the finish worktree once known, the finish trigger setting, the host of each role with its host-specific session details, and the implement, review, and finish templates in effect for this loop. Each record stays in the worktree where its role works.

#### Scenario: Reviewer is filled in later
- **WHEN** a loop has just started and no review has happened yet
- **THEN** `loop.yaml` lists the implementer and leaves the reviewer session and worktree empty

#### Scenario: Templates are fixed per loop
- **WHEN** the repository's role templates are edited while a loop is running
- **THEN** that loop keeps using the templates recorded in its `loop.yaml`

#### Scenario: Implement template is recorded
- **WHEN** `handoff-start` opens a Pi implementer from `roles.yaml` or from an override
- **THEN** `loop.yaml` records the implement template's harness, provider, model, effort, and billing

#### Scenario: Host of each role is recorded
- **WHEN** a loop starts with the implementer on `host: xirp` and the reviewer on `host: herdr`
- **THEN** `loop.yaml` records `xirp` for the implementer and `herdr` with its herdr session for the reviewer

#### Scenario: New loop records no delivery setting
- **WHEN** `handoff-start` creates a loop
- **THEN** the `finish` section of `loop.yaml` holds the trigger and no `delivery` key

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
- **WHEN** the runtime is upgraded and a finish role is rendered
- **THEN** its prompt names no pull request entry, neither `github-pr` nor `repo-pr update`
