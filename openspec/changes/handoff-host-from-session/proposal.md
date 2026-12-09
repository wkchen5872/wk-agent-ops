# Proposal

## Why

A role's session host comes only from `roles.yaml`, and falls back to `xirp` when the file names none. A loop started from a Xirp session while `roles.yaml` says `host: herdr-app` opens its reviewer and closer in the Herdr app. The loop still works, but the sessions appear in another application and the loop looks broken. The user wants the sessions to open where the command was run, without keeping a `host` line in step with the application in use.

## What Changes

- A role with no host from any setting opens on the host of the session that runs `handoff-start`.
- `handoff-start --host <xirp|herdr|herdr-app>` sets the host of every role of that run. It works for a loop, a task loop, a design review loop, and `--role`.
- A workflow in `workflows.yaml` may set `host`. It applies to every stage of that workflow and overrides a role's own `host`.
- A role's own `host` in `roles.yaml` stays, as the role's default.
- **BREAKING** `roles.yaml` no longer accepts a top-level `host`. A file that still has one is refused with a message that names the replacements.
- **BREAKING** With no host from any setting and no host session (a plain terminal), `handoff-start` stops and asks for `--host`. It no longer falls back to `xirp`.
- `handoff-set` keeps the host decision the loop started with and does not look at the session it runs in.
- `handoff-doctor` checks the hosts `handoff-start` would use, and accepts `--host`.
- The example `roles.yaml` and the handoff documents no longer set or recommend a `host` line.

The order, highest first: `--host`, the workflow's `host`, the role's `host`, the host of the session running the command. With none of them the command stops.

Acceptance:

- Started in a Xirp session with no `host` anywhere, every role's session opens in Xirp. Started in the Herdr app, every role's session opens in the Herdr app.
- `handoff-start <change> --host herdr-app` run in a Xirp session opens every role in the Herdr app.
- A workflow with `host: herdr` opens a role whose section says `host: xirp` in herdr.
- In a plain terminal with no `host` anywhere, `handoff-start` exits non-zero, names `--host`, and opens nothing.
- A `roles.yaml` with a top-level `host` is refused before anything opens.

No hook script changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-handoff-hosts`: how the host of each role is decided, the `--host` option, the removed top-level `host`, and the host a replaced role gets.
- `agent-handoff-workflows`: a workflow may set `host`.
- `agent-handoff-role-start`: `--role` accepts `--host` and uses the same order without a workflow.
- `agent-handoff-doctor`: the hosts doctor checks, and its `--host` option.
- `agent-handoff-antigravity`: the refusal of a Xirp host no longer refers to a default host.

## Impact

- `scripts/handoff/handoff_runtime/`: `model.py` (host of a template), `workflows.py` (workflow `host`, stage templates), `commands/start.py` (`--host`, the session's host, `--role`), `commands/role.py` (`handoff-set`), `commands/doctor.py` and `checks.py`.
- `template/common/skills/agent-handoff/roles.example.yaml` and `workflows.example.yaml`, then the installed copies through `scripts/skills/install.sh`.
- `docs/agent-handoff/README.md`, `configure.md`, `hosts.md`, and `scripts/handoff/README.md`.
- `tests/handoff/`.
- Existing users: a `roles.yaml` with a top-level `host` must drop that line. A loop already running is not affected, because its hosts are in `loop.yaml`.
