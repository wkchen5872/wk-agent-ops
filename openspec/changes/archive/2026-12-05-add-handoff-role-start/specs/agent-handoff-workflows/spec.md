## ADDED Requirements

### Requirement: A stage's prompt is the task for one round
A stage's `prompt` SHALL be the task the stage's role is given, with the placeholders `{change}`, `{head}`, `{round}`, `{report}`, `{handoff_write}`, and `{author}`. A stage that sets none SHALL use the built-in prompt for that stage. The role's first message SHALL be the stage's prompt followed by the role's `instructions`, when it has any.

#### Scenario: Built-in prompt
- **WHEN** a loop starts from a built-in workflow and the `engineer` role has instructions `Design for common paths.`
- **THEN** the implementer's first message starts with the `openspec-apply-change` call for the change and ends with `Design for common paths.`

#### Scenario: Stage sets its own prompt
- **WHEN** a project workflow's review stage sets `prompt: "/change-impl-review {change} round {round}"`
- **THEN** the reviewer opened for round 2 of `add-export` is given `/change-impl-review add-export round 2`, followed by its role's instructions

#### Scenario: Built-in prompts keep the loop working
- **WHEN** a loop runs from a built-in workflow with the example roles file
- **THEN** each role is told the round, the report to read, and to end by writing its handoff record with the bundled writer

## MODIFIED Requirements

### Requirement: Each stage accepts a fixed set of keys
The `implement` stage SHALL accept `role`, `name`, `next: review`, and a required `max_round`. The `review` stage SHALL accept `role`, `name`, `worktree`, `failure: implement`, `next` as `finish` or `end`, and an optional `max_round`. The `finish` stage SHALL accept `role`, `name`, `worktree`, and `next: end`. Every stage SHALL accept `blocked` and `prompt`. `max_round` SHALL be an integer from 1 to 40. Anything else SHALL be refused before any session opens, naming the stage and the key.

#### Scenario: Unknown key
- **WHEN** a stage sets `success: review`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `success`, and opens nothing

#### Scenario: Key not accepted on that stage
- **WHEN** the finish stage sets `max_round: 1`, or the implement stage sets `failure: review`
- **THEN** `handoff-start` exits non-zero naming the stage and the key and opens nothing

#### Scenario: Round limit is not an integer from 1 to 40
- **WHEN** `implement.max_round` is `ten` or `41`, or `review.max_round` is `0`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file that `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message

### Requirement: The built-in workflows keep the existing loop behavior
`coding-review-flow` SHALL hand `implement` to `review`, a failed review back to `implement`, and a passing review to `end`, with a `finish` stage that nothing leads to. `coding-auto-flow` SHALL be the same except that a passing review goes to `finish` and `finish` goes to `end`. Both SHALL use the roles `engineer`, `reviewer`, and `closer` for those stages, the shared worktree for review and finish, and an implement round limit of 3.

#### Scenario: Default round limit is unchanged
- **WHEN** a loop started from a built-in workflow reaches its third review and that review returns `changes-required`
- **THEN** the user is notified that the round limit was reached, and the second such review still hands back to the implementer

#### Scenario: Existing roles file works after removing the moved settings
- **WHEN** a `roles.yaml` with `implement`, `review`, and `finish` sections and no `prompt` is used with a project `workflows.yaml` whose stages name those three roles
- **THEN** `handoff-start add-export` opens the implementer as before

#### Scenario: Old role names without a project workflow
- **WHEN** `roles.yaml` defines `implement`, `review`, and `finish` but no `engineer`, and there is no `workflows.yaml`
- **THEN** `handoff-start` exits non-zero naming the missing role `engineer` and the stage that names it, and opens nothing
