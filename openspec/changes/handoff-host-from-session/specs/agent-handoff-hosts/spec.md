## MODIFIED Requirements

### Requirement: Each role runs on a configured host
Each role's host SHALL be `xirp`, `herdr` (the herdr terminal UI), or `herdr-app` (the Herdr desktop app), decided when `handoff-start` runs from the first of: the `--host` option, the workflow's `host`, the role's `host` in `roles.yaml`, the host of the session running the command. Any other value SHALL be refused before any session opens. Each role's host SHALL be recorded in `loop.yaml` at start, and every later step SHALL take it from there, never from environment variables.

#### Scenario: No host is configured
- **WHEN** no file sets a `host` and `handoff-start add-export` runs in a Xirp session
- **THEN** every role in `loop.yaml` records `host: xirp`

#### Scenario: Desktop app host
- **WHEN** no file sets a `host` and `handoff-start add-export` runs in a Herdr app terminal
- **THEN** every role in `loop.yaml` records `host: herdr-app`, and no Xirp command is used to open a session

#### Scenario: One role overrides the host
- **WHEN** the review role sets `host: herdr` and `handoff-start add-export` runs in a Xirp session
- **THEN** the implementer opens through Xirp and the reviewer later opens through herdr

#### Scenario: A workflow host overrides a role host
- **WHEN** the loop's workflow sets `host: herdr-app` and the review role sets `host: xirp`
- **THEN** every role in `loop.yaml`, the reviewer included, records `host: herdr-app`

#### Scenario: Unknown host
- **WHEN** a role sets `host: tmux`
- **THEN** `handoff-start` exits non-zero, names the role and the accepted hosts, and opens nothing

#### Scenario: Later steps ignore the environment
- **WHEN** a loop recorded `host: xirp` for its reviewer and the implementer's stop is routed from a Herdr app terminal
- **THEN** the reviewer opens through Xirp

## ADDED Requirements

### Requirement: handoff-start accepts a host for one run
`handoff-start --host <xirp|herdr|herdr-app>` SHALL set the host of every role of that run, over the workflow's `host`, each role's `host`, and the session's host. It SHALL be accepted for a loop, a task loop, a design review loop, and `--role`. Another value SHALL be refused before anything opens, naming the accepted hosts. The option SHALL NOT change which session is the starter.

#### Scenario: Host option over every setting
- **WHEN** the workflow sets `host: herdr`, the review role sets `host: xirp`, and `handoff-start add-export --host herdr-app` runs in a Xirp session
- **THEN** every role in `loop.yaml` records `host: herdr-app`

#### Scenario: Starter stays where the command ran
- **WHEN** `handoff-start add-export --host herdr-app` runs in a Xirp session that runs a supported agent
- **THEN** `loop.yaml` records that Xirp session as the starter

#### Scenario: Unknown host option
- **WHEN** `handoff-start add-export --host tmux` runs
- **THEN** it exits non-zero, names the accepted hosts, and opens nothing

### Requirement: A role with no host stops the start
When none of the `--host` option, the workflow's `host`, the role's `host`, and the session running the command gives a host for a role, `handoff-start` SHALL exit non-zero, name the role and the `--host` option, and open nothing. It SHALL NOT fall back to any host.

#### Scenario: Plain terminal with no host
- **WHEN** no file sets a `host` and `handoff-start add-export` runs in a terminal outside any host session
- **THEN** it exits non-zero, names `--host`, opens no session, and writes no `loop.yaml`

#### Scenario: Plain terminal with the option
- **WHEN** no file sets a `host` and `handoff-start add-export --host xirp` runs in a terminal outside any host session
- **THEN** every role in `loop.yaml` records `host: xirp`

### Requirement: roles.yaml has no top-level host
`roles.yaml` SHALL NOT accept a top-level `host`. A file that has one SHALL be refused before any session opens, with a message naming the `--host` option, the workflow's `host`, and the role's `host`.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: herdr-app` and `handoff-start add-export` runs
- **THEN** it exits non-zero, names the top-level `host`, and opens nothing

### Requirement: A replaced role keeps the loop's host decision
When `handoff-start` took the host from `--host` or the workflow, `loop.yaml` SHALL record that host for the loop. `handoff-set` SHALL give a replaced role the first of: the host recorded for the loop, the new role's own `host`, the host the stage already has in `loop.yaml`. It SHALL NOT take a host from the session it runs in.

#### Scenario: Replacement in a loop with no forced host
- **WHEN** a loop started in a Xirp session with no `host` in any file, and `handoff-set` replaces its reviewer from a Herdr app terminal with a role that sets no `host`
- **THEN** the new reviewer records `host: xirp`

#### Scenario: Replacement with a role that sets a host
- **WHEN** the same loop's reviewer is replaced with a role that sets `host: herdr`
- **THEN** the new reviewer records `host: herdr`

#### Scenario: Replacement in a loop started with the host option
- **WHEN** a loop started with `--host herdr-app` and its reviewer is replaced with a role that sets `host: xirp`
- **THEN** the new reviewer records `host: herdr-app`
