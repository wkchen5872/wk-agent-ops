## MODIFIED Requirements

### Requirement: Each stage accepts a fixed set of keys
The `implement` stage SHALL accept `role`, `name`, `next: review`, and a required `max_round`. The `review` stage SHALL accept `role`, `name`, `worktree`, `failure: implement`, `next` as `finish` or `end`, and an optional `max_round`. The `finish` stage SHALL accept `role`, `name`, `worktree`, and `next: end`. Every stage SHALL accept `blocked`. `max_round` SHALL be an integer from 1 to 40. Any other key or value SHALL be refused before any session opens, naming the stage and the key.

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

## ADDED Requirements

### Requirement: A stage's blocked names who is told besides the user
A stage's `blocked` SHALL be `starter` or `user`, and `user` when not set; any other value SHALL be refused like any other stage value. The value SHALL be stored in the loop's `loop.yaml` with the stage's other settings, so later edits of the workflows file do not change a started loop.

#### Scenario: Key omitted
- **WHEN** a project `workflows.yaml` sets no `blocked` on any stage and a record is blocked
- **THEN** only the user is notified, even when the loop has a starter

#### Scenario: Blocked target is not starter or user
- **WHEN** a stage sets `blocked: implement` or `blocked: end`
- **THEN** `handoff-start` exits non-zero naming the stage and the value and opens nothing

### Requirement: handoff-start records the starter
`handoff-start` for an implementation loop SHALL record in `loop.yaml` the host and session it runs in and the agent that session runs, when the session's host reports a supported agent tool in it. Otherwise the loop SHALL have no starter. The starter SHALL be identified by the session alone, never by a name or role, and `handoff-start` SHALL NOT open any session for it.

#### Scenario: Run by an agent
- **WHEN** an agent in Herdr app terminal `t2f` runs `handoff-start add-export`
- **THEN** `loop.yaml` records `t2f` on host `herdr-app` as the starter

#### Scenario: Typed into an agent session
- **WHEN** the user runs the same command through the agent's shell escape in terminal `t2f`
- **THEN** `loop.yaml` records the same starter

#### Scenario: Run from a plain shell
- **WHEN** the command runs in a terminal whose foreground program is a shell, or outside any host session
- **THEN** `loop.yaml` records no starter and the loop starts as before

### Requirement: A workflow's end names who is told when the loop completes
A workflow SHALL accept `end` beside `start`, as `starter` or `user`, and `user` when not set; any other value SHALL be refused before any session opens, naming the workflow and the value. The value SHALL be stored in the loop's `loop.yaml`. `end` SHALL apply only to loop completion and a stage's `blocked` only to the loop waiting for the user.

#### Scenario: End omitted
- **WHEN** a project workflow sets no `end` and its loop completes
- **THEN** only the user is notified, even when the loop has a starter and every stage has `blocked: starter`

#### Scenario: End is not starter or user
- **WHEN** a workflow sets `end: finish`
- **THEN** `handoff-start` exits non-zero naming the workflow and the value and opens nothing, and `handoff-doctor` prints a `fail` line with the same message

#### Scenario: Blocked and end set differently
- **WHEN** a workflow sets `end: starter` and its review stage sets `blocked: user`
- **THEN** a blocked review record notifies only the user, and the loop's completion also messages the starter

### Requirement: The built-in workflows tell the starter
The built-in workflows and the installed `workflows.example.yaml` SHALL set `blocked: starter` on the implement, review, and finish stages and `end: starter` on the workflow. A built-in workflow's loop that has no starter SHALL behave as it did before stages had `blocked`.

#### Scenario: Started from a plain terminal
- **WHEN** a built-in workflow's loop is started from a terminal that is not an agent session and a record is blocked
- **THEN** the user is notified as before and no session receives a message

#### Scenario: Started by an agent
- **WHEN** a built-in workflow's loop is started by an agent session and a record is blocked
- **THEN** the user is notified as before and that session receives one message
