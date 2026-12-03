## REMOVED Requirements

### Requirement: Notices reach the user during a mixed deployment
**Reason**: Notify no longer deploys a shell hook, so the shell capability check and the generic notification fallback have nothing left to serve (Work Item D-010).
**Migration**: Install the current notify side (`/notify-setup`); the handoff hook then sends every notice to `telegram-notify.py`.

## ADDED Requirements

### Requirement: Handoff notices go to the Python notification hook
The handoff hook SHALL send each notice as a handoff event to the notification hook named by a non-empty `HANDOFF_NOTIFY`, otherwise to `~/.config/ai-notify/hooks/telegram-notify.py`, running it with Python. It SHALL NOT run a shell notification hook.

#### Scenario: Progress through the Python hook
- **WHEN** `telegram-notify.py` is installed and an `implement`/`done` record is routed
- **THEN** the user receives the implementation notice as a handoff event

#### Scenario: Attention through the Python hook
- **WHEN** `telegram-notify.py` is installed and a review passes with the finish trigger `ask`
- **THEN** the user receives the handoff attention notice telling them to run `handoff-finish <change-id>`

#### Scenario: Only a leftover shell hook
- **WHEN** `telegram-notify.py` is absent and an old `telegram-notify.sh` remains
- **THEN** the shell hook is not run, no notice is sent, and routing is unchanged

#### Scenario: Override wins
- **WHEN** `HANDOFF_NOTIFY` names a Python file and `telegram-notify.py` is also installed
- **THEN** only the file named by `HANDOFF_NOTIFY` is run
