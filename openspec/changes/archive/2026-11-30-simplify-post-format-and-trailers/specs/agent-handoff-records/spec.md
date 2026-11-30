# Spec Delta

## ADDED Requirements

### Requirement: Role prompts give the role's launch tool and model
The handoff loop SHALL replace `{author}` in a role's prompt with text that states the tool and the template model the role was launched with, and that tells the role to end its GitHub posts and reports with the shared attribution trailer under the rules of the skill it writes with. The text MUST present the template model as launch information, not as the model to write regardless, and MUST NOT mention session identifiers, an Author block, or a script that generates one.

#### Scenario: Claude Code implementer prompt
- **WHEN** the loop renders the prompt of a `Claude Code` role whose template model is `opus`
- **THEN** the rendered text names `Claude Code` and `opus` as what the role was launched with and points to the skill's trailer rules
- **AND** it contains no `handoff-author`, `SESSION-ID`, or `## Author`

#### Scenario: Role changed model after launch
- **WHEN** a role launched with template model `opus` knows it now runs another model and writes a pull request reply
- **THEN** the reply's trailer names the model the role knows, as the shared rules require

#### Scenario: Repository has a trailer override
- **WHEN** a role writes a pull request reply in a repository whose override adds a line
- **THEN** the reply ends with the override's lines, not only the two default ones

#### Scenario: Existing roles file keeps working
- **WHEN** a repository's `.agent-handoff/roles.yaml`, written before this change, contains `{author}`
- **THEN** the placeholder is replaced with the new text without editing that file

### Requirement: Handoff records and the routing log keep their identity fields
This change MUST NOT alter the fields of handoff records or the routing log, including the session identifiers and models they record.

#### Scenario: Record written after the upgrade
- **WHEN** a role writes a handoff record after the upgrade
- **THEN** the record and the routing log entry have the same fields as before

### Requirement: The project installer flags an unsupported upgrade state
Both layers at the same version SHALL be the only supported state. When the project installer runs while the user's installed handoff runtime still tells roles to run `handoff-author`, or while a handoff loop is in progress in any worktree of the target repository, it SHALL print a warning that names the unsupported state and the command or step that resolves it, and SHALL still complete. It MUST NOT delete an installed `handoff-author` copy.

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
- **WHEN** the installed runtime no longer mentions `handoff-author`, or no runtime is installed, and no loop is in progress
- **THEN** the installer prints no such warning

#### Scenario: Upgrade in the documented order
- **WHEN** the runtime is upgraded and then the project skills, with no loop in progress
- **THEN** a newly rendered role prompt has no `handoff-author` and names the launch tool and model, and the dedicated GitHub agents accept `tool` and `model`

## REMOVED Requirements

### Requirement: Author blocks are generated, not retyped
**Reason**: The script existed so that a shell, not a model, copied session identifiers into an Author block; posts no longer carry session identifiers or an Author block.
**Migration**: `handoff-author` is no longer shipped and the agents' `author_file` input is deleted. Upgrade the handoff runtime, then the project skills; a role's prompt then states its launch tool and model and the role writes the shared trailer itself. Copies of `handoff-author` already installed in a repository are left in place. Handoff records under `.agent-handoff/` are unaffected.
