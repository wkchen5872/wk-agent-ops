# Spec Delta

## MODIFIED Requirements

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
- **WHEN** a role writes a pull request reply in a repository that still contains `docs/agent-trailers.md` with an extra template line
- **THEN** the reply ends with the bundled trailer script's output for the agent posting it
- **AND** the old file is ignored and its extra line is absent

#### Scenario: Existing roles file keeps working
- **WHEN** a repository's `.agent-handoff/roles.yaml`, written before this change, contains `{author}`
- **THEN** the placeholder is replaced with the new text without editing that file
