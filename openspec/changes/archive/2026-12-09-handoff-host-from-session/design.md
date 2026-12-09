# Design

## Context

`RoleTemplate.from_kv` (`handoff_runtime/model.py`) decides a role's host: the role section's `host`, else the top-level `host` of `roles.yaml`, else `xirp`. `handoff-start` writes that host into `loop.yaml` as `<stage>_template.host`, and every later step reads it from there.

`hosts.current()` already reports the host and session a command runs in, from `HC_TERMINAL_ID`, `HERDR_ENV` with `HERDR_PANE_ID`, and `CHIRP_SESSION_ID`, in that order. Today only the starter record and the design loop's author use it.

`workflows.stage_roles` writes a scratch file with one section per stage: the role's template with the stage's `name`, `worktree`, and `prompt` over it. A workflow setting already overrides a role setting there.

## Goals / Non-Goals

**Goals:**

- A loop opens its sessions on the host the user started it from, with no `host` line in any file.
- One explicit way to choose another host for one run, and one for a workflow.
- One place decides the host, at start. Later steps keep reading `loop.yaml`.

**Non-Goals:**

- A `host` on a single workflow stage. Roles on different hosts in one loop use each role's own `host`.
- Changing `agent-start`'s own choice of host.
- Moving a running loop to another host.

## Decisions

### D1. The order

Highest first:

1. `handoff-start --host`
2. the workflow's `host`
3. the role's `host` in `roles.yaml`
4. the host of the session running `handoff-start` (`hosts.current()`)
5. none of them: stop, name `--host`, open nothing

The workflow is above the role by the user's rule: a role's settings are the role's defaults for working alone, and a workflow is the team's process, so the workflow wins where both set the same thing. This is the order `stage_roles` already uses for `name`, `worktree`, and `prompt`.

Alternative considered: keep `xirp` as the last fallback. Rejected: a silent fallback is what made the sessions appear in the wrong application.

### D2. The top-level `host` of `roles.yaml` is removed

Layers 1, 2, and 4 cover "one host for every role". Keeping the top-level line would be a fifth layer with the same purpose. A file that still has it is refused, with a message naming `--host`, the workflow's `host`, and the role's `host`. It is not ignored, because an ignored line would move the user's sessions without a word.

### D3. The host is decided once, in the stage templates

`stage_roles` gets the forced host (layer 1, else layer 2) and the session's host (layer 4) and writes the decided `host` into each stage's section of the scratch file. `RoleTemplate.from_kv` then reads only the section's `host` and has no default. The rest of `handoff-start` is unchanged: it copies the section's host to `loop.yaml` as it does now.

`--role` has no workflow. It uses layers 1, 3, 4, and 5 and passes the result to `agent-start --host`.

### D4. A replaced role keeps the stage's host

`handoff-set` takes an override of tool, model, and effort. It names no `roles.yaml` role and carries no host, so a replaced role keeps the host its stage already has in `loop.yaml`. That host is the one decided at start, whichever layer gave it. `handoff-set` never calls `hosts.current()`, because it may run in a session on another host. `loop.yaml` records no host for the loop as a whole: each stage's recorded host is enough.

A loop started before this change has a recorded host for every stage, so nothing changes for it.

Alternative considered: let `handoff-set` name a `roles.yaml` role, so the new role's own `host` could apply. Rejected: it is a new feature of `handoff-set`, outside this change.

### D5. Doctor uses the same decision

`handoff-doctor` without a change ID decides the hosts as `handoff-start` would for the default workflow, with `--host` as layer 1. With a change ID it reads `loop.yaml` as it does now. When no host can be decided it prints one `fail host` line with the message `handoff-start` gives.

### D6. The starter is unchanged

The starter is still the session running `handoff-start`, whatever host the roles get. `--host` and a workflow's `host` do not move it.

## TDD strategy and test boundaries

Black-box cases in `tests/handoff/`, run through the command entry points with the fake host CLIs in `tests/handoff/fakes/`. The session's host is set through the environment variables `hosts.current()` reads. Each case asserts the `host` recorded in `loop.yaml` and which fake host CLI was called, not message wording.

- Order: one case per layer winning over the one below it, and the stop when no layer gives a host.
- Top-level `host` refused, nothing opened.
- `--role` with and without `--host`.
- `handoff-set` on a loop with and without a forced host, run under another host's environment variables.
- Doctor: same hosts as start, `--host`, and the `fail host` line when none can be decided.

Existing cases that rely on the `xirp` default get an explicit host in their environment or roles file.

## Risks / Trade-offs

- A `roles.yaml` with a top-level `host` stops working until the line is removed → the refusal names the three replacements, and the documents show the change.
- Scripts that run `handoff-start` from a plain terminal and relied on `xirp` now stop → the message names `--host xirp`.
- A user starts a loop from one application meaning to use another → `--host` is one option away, and the start output already names each role's host.

## Migration Plan

1. Remove the top-level `host` line from `.agent-handoff/roles.yaml`. Add `host` to a role, or to a workflow, only where a fixed host is wanted.
2. Install the runtime (`scripts/handoff/install.sh`) and the skill (`scripts/skills/install.sh`) together.

Running loops need nothing. Rollback is reinstalling the previous runtime and putting the `host` line back.

## Open Questions

None.
