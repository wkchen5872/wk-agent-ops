## ADDED Requirements

### Requirement: An override that changes the tool also changes the session name
When an override from `handoff-start` or `handoff-set` sets a different tool, a session name that starts with the old tool's name SHALL start with the new tool's name. The role's prompt SHALL NOT be changed: a prompt and instructions are sent as written, so text that must work across tools names a skill in words rather than in one tool's call syntax.

#### Scenario: Codex review overridden with Pi at start
- **WHEN** the reviewer template is `codex` with name `codex - review - {change}` and `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high:subscription` runs
- **THEN** `loop.yaml` holds the name `pi - review - {change}` and the same review prompt as without the override

#### Scenario: Same tool keeps its name
- **WHEN** an override keeps the template's tool and changes only the model
- **THEN** the prompt and session name are unchanged

#### Scenario: Prompt written for one tool
- **WHEN** a stage's prompt starts with `$change-impl-review {change}` and the review role is overridden with Claude Code
- **THEN** the recorded prompt still starts with `$change-impl-review {change}`

### Requirement: The example engineer role commits through git-commit-writer
The example `engineer` role's `instructions` SHALL say to commit each round through the `git-commit-writer` skill instead of running `git commit` directly, passing the round's subject as the skill's `subject` input: `feat(<change>): <summary>` for the first round and `fix(<change>): address <review-id>` for a repair round, and not to push.

#### Scenario: Claude implementer finishes a repair round
- **WHEN** an implementer opened from the example `engineer` role and the example `coding-review-flow` finishes round 2 after review `codex-add-export-r01`
- **THEN** its commit is made through `git-commit-writer` with subject `fix(add-export): address codex-add-export-r01`
- **AND** the commit has `Co-Authored-By: Claude Code <noreply@anthropic.com>` and an `AI-Assisted-By` trailer, not a model name in `Co-Authored-By`

### Requirement: A finish retry sends the finish stage's message
When `handoff-finish` retries a blocked finish ("A blocked finish can be retried"), the finish session SHALL be given the finish stage's message, as `agent-handoff-workflows` composes it, with `{record}` the absolute path of that blocked record, whether the existing session is messaged or a new one is opened. The retry SHALL add no task text of its own and name no skill. Its conditions, and sending at most once per blocked record, are unchanged.

#### Scenario: Retry with the finish session still open
- **WHEN** the finish stage's prompt is `Finish {change}, see {record}`, the `closer` role has instructions `Use my-finish.`, the newest record is the blocked `05-finish.yaml`, and its session exists
- **THEN** that session is messaged `Finish add-export, see <absolute path of 05-finish.yaml>`, then `Use my-finish.`, then the record line with `--role finish`, and the message names no `openspec-commit`

#### Scenario: Retry after the finish session is gone
- **WHEN** the same retry runs and the finish session no longer exists
- **THEN** the new finish session's first message is that same text

#### Scenario: Retry run twice
- **WHEN** `handoff-finish` runs again for the same blocked record
- **THEN** nothing is sent again

## MODIFIED Requirements

### Requirement: A role template must not set prompt
A role template in `roles.yaml` that sets `prompt` SHALL be refused before any session opens, with a message that names the role and says to move standing duties to `instructions` and a round's task to the stage's `prompt` in `workflows.yaml`. This applies to every role, `design_review` included. The two spellings SHALL NOT both be accepted.

#### Scenario: Old roles file
- **WHEN** the `reviewer` template sets `prompt: "$change-impl-review {change}…"`
- **THEN** `handoff-start` exits non-zero naming `reviewer.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Design review template sets prompt
- **WHEN** the `design_review` template sets `prompt`
- **THEN** `handoff-start --workflow design-review-flow` exits non-zero naming `design_review.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks that roles file
- **THEN** it prints a `fail` line with the same message

## REMOVED Requirements

### Requirement: An override that changes the tool also changes its skill call and session name
**Reason**: Skills are named in a role's instructions, in words, so there is no leading skill call to rewrite; rewriting only some text was a source of surprises.
**Migration**: Write prompts and instructions so they name a skill in words (`use the change-impl-review skill`), or in the call syntax of the tool the role runs. See "An override that changes the tool also changes the session name".

### Requirement: The example implement template commits through git-commit-writer
**Reason**: There is no built-in implement prompt; the rule moved to the example role.
**Migration**: Copy the `engineer` instructions from `roles.example.yaml` into an existing `roles.yaml`. See "The example engineer role commits through git-commit-writer".
