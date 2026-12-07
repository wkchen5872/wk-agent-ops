## MODIFIED Requirements

### Requirement: A stage's prompt is the task for one round
A stage's `prompt` SHALL be the task the stage's role is given, with the placeholders `{change}`, `{head}`, `{round}`, `{report}`, `{handoff_write}`, and `{author}`. A stage that sets none SHALL use the built-in prompt for that stage: the OpenSpec one, or in a task loop the one `agent-handoff-task-loop` defines. The role's first message SHALL be the stage's prompt followed by the role's `instructions`, when it has any.

#### Scenario: Built-in prompt
- **WHEN** a loop for an OpenSpec change starts from a built-in workflow and the `engineer` role has instructions `Design for common paths.`
- **THEN** the implementer's first message starts with the `openspec-apply-change` call for the change and ends with `Design for common paths.`

#### Scenario: Stage sets its own prompt
- **WHEN** a project workflow's review stage sets `prompt: "/change-impl-review {change} round {round}"`
- **THEN** the reviewer opened for round 2 of `add-export` is given `/change-impl-review add-export round 2`, followed by its role's instructions

#### Scenario: Built-in prompts keep the loop working
- **WHEN** a loop for an OpenSpec change or a task loop runs from a built-in workflow with the example roles file
- **THEN** each role is told the round, the report to read, and to end by writing its handoff record with the runtime's writer
