# agent-handoff-hosts Specification

## Purpose

Define where the sessions of an agent handoff loop live — the session host — and how the loop opens, messages, checks, and closes those sessions on each supported host, so the same loop runs under Xirp or herdr.

## Requirements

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

### Requirement: A configured host that is unavailable stops the loop
When a role's host cannot be used — its command is missing, for herdr the selected session's server is not running, or for herdr-app herdr-core or the Herdr app window is not running — the loop SHALL NOT fall back to another host. `handoff-start`, `handoff-set`, and `handoff-finish` SHALL refuse and name what is missing.

#### Scenario: herdr server is not running
- **WHEN** the implement role uses `host: herdr` and the selected herdr session has no running server
- **THEN** `handoff-start` exits non-zero, says the herdr server is not running, and opens no session on any host

#### Scenario: Herdr app is not open
- **WHEN** the implement role uses `host: herdr-app` and the Herdr app window is not running
- **THEN** `handoff-start` exits non-zero, asks the user to open the Herdr app, and opens no session on any host

### Requirement: The herdr session is chosen predictably
A herdr role SHALL use the current herdr session when the command runs inside a herdr pane, otherwise the session named by `herdr_session` in `roles.yaml`, otherwise herdr's default session. The chosen session SHALL be recorded for the role in `loop.yaml` and used for every later herdr operation of that role.

#### Scenario: Started outside herdr with a named session
- **WHEN** `roles.yaml` sets `herdr_session: work` and `handoff-start` runs in a terminal outside herdr
- **THEN** the implementer opens in the herdr session `work` and `loop.yaml` records `work` for that role

#### Scenario: Started inside a herdr pane
- **WHEN** `handoff-start` runs inside a pane of the herdr session `dev`
- **THEN** the implementer opens in `dev`, whatever `herdr_session` says

### Requirement: herdr loops are grouped under the repository workspace
A herdr loop SHALL place its sessions in a herdr workspace for the loop's worktree, grouped under the workspace of the repository's main worktree. When the main worktree has no open workspace, it SHALL be opened automatically. A role whose worktree is the main worktree SHALL use the repository workspace. Workspaces SHALL be opened without taking focus.

#### Scenario: Repository is not open in herdr yet
- **WHEN** no herdr workspace exists for the main worktree and a herdr loop starts with a new worktree
- **THEN** a workspace for the main worktree is opened and the loop's worktree workspace is grouped under it

#### Scenario: Shared reviewer joins the loop workspace
- **WHEN** a herdr reviewer with `worktree: shared` opens
- **THEN** it appears in the same workspace as the implementer

### Requirement: Each herdr role gets its own tab
Each herdr role SHALL open in its own tab named with the role template's `name`, start the template's harness with its model and effort (and provider for Pi) set explicitly, and then receive the template's prompt as a separate submission.

#### Scenario: Implementer opens in herdr
- **WHEN** a herdr loop for `add-export` starts with a Claude Code implement template using `opus` at `high`
- **THEN** a tab named `claude - impl - add-export` runs Claude Code on `opus` at `high` and has received the implement prompt

### Requirement: herdr sessions are identified by pane and native session
For a herdr role, `loop.yaml` SHALL record the pane ID as the role's session and, once herdr reports it, the agent's native session identifier. Before sending a message, the loop SHALL confirm that the pane still runs the role's harness and, when the native identifier is recorded, the same native session; otherwise the delivery SHALL count as failed.

#### Scenario: Pane was reused by another program
- **WHEN** the reviewer's pane now runs a shell instead of the reviewer agent and a message is due
- **THEN** no text is sent to the pane and the delivery is treated as failed

### Requirement: A herdr role waiting on a dialog is retried, not answered
When a herdr agent is waiting on a trust prompt, an approval, or another dialog at start or when a message is due, the loop SHALL NOT answer the dialog. It SHALL keep the pane, treat the step as a failed delivery, and tell the user which workspace and tab need attention. A later retry SHALL send the pending prompt to the same pane without opening another.

#### Scenario: New worktree asks for trust
- **WHEN** the herdr reviewer stops at Claude Code's folder trust prompt
- **THEN** the user gets one attention notice naming the reviewer's workspace and tab, the record stays unprocessed, and no dialog option is selected

#### Scenario: Retry after the user answers
- **WHEN** the user has accepted the trust prompt and runs `handoff-route --foreground`
- **THEN** the review prompt is sent to the same pane and the record is marked processed

### Requirement: Closing a herdr loop closes what it opened
Cleanup of a herdr loop SHALL close the workspaces the loop created, and the tabs it created in the repository workspace, before removing the loop's worktrees. It MUST NOT close workspaces, tabs, or panes the loop did not create.

#### Scenario: Loop with a new worktree is cleaned up
- **WHEN** a finished herdr loop that used a new worktree is cleaned up with `--yes`
- **THEN** its worktree workspace and agents are gone, the repository workspace remains, and the worktree is removed afterwards

#### Scenario: Loop in the main worktree is cleaned up
- **WHEN** a herdr loop started with `--worktree here` is cleaned up
- **THEN** only the loop's tabs are closed and the repository workspace stays open

### Requirement: Xirp behavior is unchanged
A role on the `xirp` host SHALL open, receive messages, be checked, and be deleted through the Xirp project registered for the main worktree, whatever the name of its stage. A `loop.yaml` without `start`, including one written before hosts were recorded, SHALL NOT be routed as an `xirp` loop: it stops for the user as `agent-handoff-records` defines.

#### Scenario: Existing Xirp loop
- **WHEN** a loop whose stages `deployment` and `log` both record `host: xirp` is routed
- **THEN** its sessions are opened and messaged through Xirp

#### Scenario: Loop file from before stages were generalized
- **WHEN** a `loop.yaml` that has no host fields and no `start` is routed
- **THEN** no session is opened or messaged on any host, and the user is told to run `handoff-cleanup <change-id> --abandon`

### Requirement: herdr-app loops open in a space of the Herdr app
A herdr-app role SHALL open through the Herdr app so that it is shown there, never as a terminal the app does not show. The first herdr-app role in a worktree SHALL open a new space for that worktree, named after the change, and later roles in the same worktree SHALL open as tabs in that space. Each tab SHALL be named with the role template's `name`, and nothing SHALL take focus.

#### Scenario: Implementer opens in the app
- **WHEN** a herdr-app loop for `add-export` starts
- **THEN** the Herdr app shows a space `add-export` with a tab `claude - impl - add-export`, and the user's current space stays in front

#### Scenario: Shared reviewer joins the space
- **WHEN** a herdr-app reviewer with `worktree: shared` opens
- **THEN** it appears as a new tab in the `add-export` space

### Requirement: A herdr-app role starts with its template and first prompt
A herdr-app role SHALL start the template's harness with its model and effort (and provider for Pi) set explicitly, in the user's login shell environment, and SHALL hand its first prompt to the app to deliver once the agent is ready. The loop SHALL then confirm that the agent started working; when that is not observed in time, the prompt SHALL be kept as unconfirmed in a file named after the role's stage, the user notified once, and the prompt never resent.

#### Scenario: Pi role finds its command
- **WHEN** a herdr-app role uses `harness: pi` and `pi` is installed only through the user's shell profile
- **THEN** the role starts Pi with the template's provider, model, and thinking level

#### Scenario: First prompt delivered
- **WHEN** the role of the start stage opens and the agent starts working on the handed prompt
- **THEN** `loop.yaml` records the terminal, space, and tab under that stage's session, and the start is reported as delivered

#### Scenario: First prompt not observed
- **WHEN** the agent of the stage `deployment` shows no started turn within the wait
- **THEN** the prompt is kept in `deployment-unconfirmed.txt`, one attention notice is sent, and the prompt is not sent again

### Requirement: herdr-app messages go only to the role's own agent when it can take input
Before messaging a herdr-app role, the loop SHALL confirm, from an `hc get` that succeeded, that its terminal is live, still runs the role's harness, and reports idle, done, or working. Delivery SHALL count only when the agent starts a turn. A blocked agent SHALL NOT be answered: the user SHALL get one attention notice naming the space and tab, and the record SHALL stay unprocessed for a later retry.

#### Scenario: Message to the implementer
- **WHEN** a `changes-required` review is processed and the implementer's terminal is idle
- **THEN** the message is delivered to that terminal and the record is marked processed

#### Scenario: Message to a working agent
- **WHEN** a round is due and the reviewer's terminal reports working
- **THEN** the message is sent to that terminal

#### Scenario: Agent waits on a permission prompt
- **WHEN** the reviewer reports blocked with kind permission and a message is due
- **THEN** no text is sent, one attention notice names the reviewer's space and tab, and the record stays unprocessed

#### Scenario: Terminal no longer runs the agent
- **WHEN** the reviewer's terminal has finished or runs another program
- **THEN** no text is sent and the delivery is treated as failed

#### Scenario: Terminal query fails
- **WHEN** `hc get` exits non-zero, even with a readable answer
- **THEN** no text is sent and the delivery is treated as failed

### Requirement: Closing a herdr-app loop closes what it opened
Cleanup of a herdr-app loop SHALL close the spaces the loop opened, and the tabs it added to other spaces, ending their terminals and removing them from the app, before removing the loop's worktrees. It MUST NOT close spaces, tabs, or terminals the loop did not open. When closing fails, the worktrees SHALL NOT be removed.

#### Scenario: Finished herdr-app loop is cleaned up
- **WHEN** a finished herdr-app loop is cleaned up with `--yes`
- **THEN** its space and terminals are gone from the app, the worktree is removed afterwards, and the branch is kept

#### Scenario: App closed during cleanup
- **WHEN** the Herdr app is not running when cleanup runs
- **THEN** cleanup exits non-zero, asks the user to open the app, and removes no worktree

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
The runtime SHALL ignore a top-level `host` in `roles.yaml`: `handoff-start`, for a loop and for a single role with `--role`, opens roles on the host the other rules choose, as if the line were absent. `handoff-doctor` SHALL report it as a setting that is no longer used, naming the `--host` option, the workflow's `host`, and the role's `host`.

#### Scenario: Top-level host
- **WHEN** `roles.yaml` has a top-level `host: herdr-app` and `handoff-start add-export` runs in a Xirp session with no other host setting
- **THEN** the roles open on Xirp and the command does not refuse the file

#### Scenario: Top-level host and a single role
- **WHEN** the same file is used and `handoff-start --role reviewer --prompt "check"` runs in a Xirp session
- **THEN** the reviewer opens on Xirp and the command does not refuse the file

### Requirement: A replaced role keeps its stage's host
`handoff-set` SHALL give a replaced role the host its stage already has in `loop.yaml`. It SHALL NOT take a host from the session it runs in or from `roles.yaml`.

#### Scenario: Replacement from another host's session
- **WHEN** a loop started in a Xirp session with no `host` in any file, and `handoff-set` replaces its reviewer from a Herdr app terminal
- **THEN** the new reviewer records `host: xirp`

#### Scenario: Replacement in a loop started with the host option
- **WHEN** a loop started with `--host herdr-app` in a Xirp session and its reviewer is replaced from that Xirp session
- **THEN** the new reviewer records `host: herdr-app`
