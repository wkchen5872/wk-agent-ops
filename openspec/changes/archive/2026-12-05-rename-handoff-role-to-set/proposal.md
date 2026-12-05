## Why

`handoff-role` changes the settings of a running loop, but its name reads like "start a role", which is now `handoff-start --role`. The round limit of a running loop can only be changed by editing `loop.yaml` by hand, and a loop stopped at the limit resumes only by asking the implementer to write another record.

## What Changes

- `handoff-role` is renamed `handoff-set`. Arguments and behavior for changing the review or finish role are unchanged. **BREAKING**: the old name is removed, with no alias; the installer deletes the installed `handoff-role`.
- The `implement` stage is no longer exempt: its role can be replaced like the review and finish roles (`handoff-set <branch> implement <override> --replace`). No protection is added for an implementer swapped mid-round.
- New: `handoff-set <branch> <implement|review> --max-round <n>` changes a stage's round limit in the running loop. When the loop is stopped at that limit and the new limit allows another round, the stopped review is routed again, so the loop continues without further steps.
- The round-limit notice names the `handoff-set` command to run instead of telling the user to edit `loop.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-crew-launcher`: the command name in every requirement about changing a running loop's roles; new requirements for `--max-round`, resuming a loop stopped at the limit, and removal of the old name.
- `agent-handoff-doctor`, `agent-handoff-hosts`, `agent-handoff-antigravity`: the command name only.

## Impact

- `scripts/handoff/`: entry script `handoff-role` → `handoff-set`, `install.sh` (install the new name, delete the old), `handoff_runtime/commands/role.py` (name, `--max-round`), `route.py` (notice text), other modules that print the command name, zsh completion if it lists the command.
- `tests/handoff/`: the name in existing cases; new cases for `--max-round`.
- `docs/agent-handoff/`, `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, root `README.md`, `AGENTS.md`, and the diagrams that name the command.
- Anyone with `handoff-role` in a script or shell history must use the new name after reinstalling the runtime.
