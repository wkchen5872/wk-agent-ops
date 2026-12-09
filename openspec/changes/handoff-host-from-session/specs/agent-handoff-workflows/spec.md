## ADDED Requirements

### Requirement: A workflow may set the host of its stages
A workflow SHALL accept a `host` of `xirp`, `herdr`, or `herdr-app` beside `start` and `end`. It SHALL apply to every stage of the workflow and override the `host` of the role each stage names. A stage SHALL NOT accept `host`. Another value SHALL be refused before any session opens, naming the workflow and the value. The built-in workflows and the example workflows file SHALL set no `host`.

#### Scenario: Workflow host
- **WHEN** the workflow `coding-review-flow` sets `host: herdr` and a loop starts from it in a Xirp session
- **THEN** every role in `loop.yaml` records `host: herdr`

#### Scenario: Host on a stage
- **WHEN** the review stage sets `host: herdr`
- **THEN** `handoff-start` exits non-zero, names the stage and the key `host`, and opens nothing

#### Scenario: Unknown workflow host
- **WHEN** a workflow sets `host: tmux`
- **THEN** `handoff-start` exits non-zero, names the workflow and `tmux`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks a workflows file whose `host` `handoff-start` would refuse
- **THEN** it prints a `fail` line with the same message
