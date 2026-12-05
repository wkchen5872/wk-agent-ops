# Spec Delta

## MODIFIED Requirements

### Requirement: Loop configuration identifies the crew
`loop.yaml` in the change directory SHALL record the change ID, each role's host, session, and worktree once known, and the templates in effect for this loop. An implementation loop also records the workflow's name, each stage's `next`, `failure`, and `max_round`, and the templates of the roles its stages name. A design loop (`phase: design`) records `phase: design`, its round limit, marks sessions it did not open as adopted, records the author's host and tool, and holds no finish settings.

#### Scenario: Reviewer is filled in later
- **WHEN** an implementation loop has just started and no review has happened yet
- **THEN** `loop.yaml` lists the implementer and leaves the reviewer session and worktree empty

#### Scenario: Templates are fixed per loop
- **WHEN** the repository's role templates are edited while a loop is running
- **THEN** that loop keeps using the templates recorded in its `loop.yaml`

#### Scenario: Workflow is fixed per loop
- **WHEN** `workflows.yaml` is edited while a loop is running
- **THEN** that loop keeps using the stage settings recorded in its `loop.yaml`

#### Scenario: Implement template is recorded
- **WHEN** `handoff-start` opens a Pi implementer from `roles.yaml` or from an override
- **THEN** `loop.yaml` records the implement template's harness, provider, model, effort, and billing

#### Scenario: Host of each role is recorded
- **WHEN** a loop starts with the implementer on `host: xirp` and the reviewer on `host: herdr`
- **THEN** `loop.yaml` records `xirp` for the implementer and `herdr` with its herdr session for the reviewer

#### Scenario: New loop records no delivery setting
- **WHEN** `handoff-start` creates an implementation loop
- **THEN** `loop.yaml` holds the workflow name and stage settings, and no `delivery` key

#### Scenario: Stage worktree is recorded with the template
- **WHEN** a loop starts from a workflow whose review stage sets `worktree: new`
- **THEN** the review template recorded in `loop.yaml` has `worktree: new`

#### Scenario: Design loop configuration
- **WHEN** `handoff-start add-export --design` succeeds from a Herdr app terminal running Claude Code
- **THEN** `loop.yaml` records `phase: design`, the terminal as the adopted implementer with host `herdr-app` and harness `claude`, the design review template, the author's checkout as the reviewer worktree, and no finish section or finish template

## ADDED Requirements

### Requirement: A loop holds at most 99 records
The writer SHALL refuse a record whose two-digit sequence number would pass 99: it SHALL exit non-zero, write nothing, and name `handoff-cleanup <change-id> --abandon`, so no record is written that routing cannot read.

#### Scenario: Hundredth record
- **WHEN** the loop already holds `99-implement.yaml` and the reviewer records a handoff
- **THEN** the writer exits non-zero, no `100-review.yaml` exists, and the message names `handoff-cleanup <change-id> --abandon`
