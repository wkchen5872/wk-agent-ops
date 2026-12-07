## REMOVED Requirements

### Requirement: A host that cannot close a session cannot replace a role
**Reason**: The `herdr-app` host, the only host this applied to, can now close one role's session.
**Migration**: None. `handoff-set --replace` now replaces the role on `herdr-app` as on the other hosts.

## ADDED Requirements

### Requirement: A herdr-app role is closed by closing its own tab
For `handoff-set --replace` on the `herdr-app` host, the old session SHALL be closed by closing the role's own tab in the Herdr app and removing its terminal from herdr-core. The command SHALL NOT close the role's space or another role's tab. When the close is refused, nothing SHALL be closed, `loop.yaml` SHALL stay unchanged, and the message SHALL say why. A tab the app no longer shows and a terminal herdr-core no longer knows SHALL count as closed.

#### Scenario: Reviewer replaced on herdr-app
- **WHEN** the loop's roles use the `herdr-app` host, the reviewer is open, and `handoff-set add-export review codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the reviewer's tab is closed, its terminal is removed from herdr-core, the implementer's tab stays open, and `loop.yaml` holds the new review template with no reviewer session

#### Scenario: Implementer replaced on herdr-app
- **WHEN** the same loop has a `changes-required` review waiting and `handoff-set add-export implement codex:gpt-6.2-sol:high --replace` passes its checks
- **THEN** the implementer's tab is closed and a new implementer opens in a new tab with the repair task

#### Scenario: Both roles of one space replaced in turn
- **WHEN** the implementer and the reviewer share one space the loop opened, a `changes-required` review is waiting, the reviewer is replaced (and not reopened), and then the implementer is replaced
- **THEN** the new implementer opens in a new space with the repair task; no space is closed by the command

#### Scenario: Tab holds a terminal the loop did not open
- **WHEN** the reviewer's tab also holds a terminal the loop did not open and the reviewer is replaced
- **THEN** the command exits non-zero naming that terminal; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Terminal runs another agent tool
- **WHEN** the reviewer's terminal now runs a different agent tool than the review role's
- **THEN** the command exits non-zero saying so; no tab is closed and `loop.yaml` is unchanged

#### Scenario: Herdr app is not open
- **WHEN** the Herdr app gives no layout and the reviewer is replaced
- **THEN** the command exits non-zero saying the Herdr app is not open; `loop.yaml` is unchanged

#### Scenario: Command repeated after the terminal was not removed
- **WHEN** the tab was closed but herdr-core did not remove the terminal, so the command stopped, and the same command runs again
- **THEN** the terminal is removed and the role is replaced

#### Scenario: Session the loop did not open
- **WHEN** the reviewer is a session reused with `--reviewer-session` and it is replaced
- **THEN** the command exits non-zero saying the loop did not open that session; nothing is closed
