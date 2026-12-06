## Why

On the `herdr-app` host, `handoff-set --replace` is refused for every stage, because the host has no way to close one role's session. A loop whose roles run in the Herdr app can therefore never change an open role; the user must drop the loop and start another.

## What Changes

- The `herdr-app` host closes one role's session for `handoff-set --replace`: it closes the role's own tab in the app and removes the role's terminal from herdr-core. `handoff-set` then continues as on the other hosts (write the new settings, hand the waiting record to the new role).
- The refusal "the herdr-app host cannot replace a role yet" is removed.
- Nothing changes for `xirp`, `herdr`, `handoff-set --max-round`, or `handoff-cleanup`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-crew-launcher`: the requirement "A host that cannot close a session cannot replace a role" is removed; a requirement on how a `herdr-app` role is closed for a replacement is added.

## Impact

- `scripts/handoff/handoff_runtime/hosts/herdr_app.py`: `close_role`.
- `tests/handoff/test_set_cases.py`: `HappReplaceCases` (the refusal case is replaced).
- `docs/agent-handoff/hosts.md`, `docs/agent-handoff/README.md`: the "cannot replace yet" notes.
