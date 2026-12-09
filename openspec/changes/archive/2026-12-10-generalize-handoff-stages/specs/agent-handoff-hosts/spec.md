## MODIFIED Requirements

### Requirement: Xirp behavior is unchanged
A role on the `xirp` host SHALL open, receive messages, be checked, and be deleted through the Xirp project registered for the main worktree, whatever the name of its stage. A `loop.yaml` without `start`, including one written before hosts were recorded, SHALL NOT be routed as an `xirp` loop: it stops for the user as `agent-handoff-records` defines.

#### Scenario: Existing Xirp loop
- **WHEN** a loop whose stages `deployment` and `log` both record `host: xirp` is routed
- **THEN** its sessions are opened and messaged through Xirp

#### Scenario: Loop file from before stages were generalized
- **WHEN** a `loop.yaml` that has no host fields and no `start` is routed
- **THEN** no session is opened or messaged on any host, and the user is told to run `handoff-cleanup <change-id> --abandon`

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
