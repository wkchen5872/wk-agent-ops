## Why

A handoff loop can only run for an OpenSpec change on `feature/<change-id>`. Work that has no change and no branch of its own, such as writing a document and having it reviewed, can only use `handoff-start --role`, which opens one agent and leaves no records, so nothing hands the result to a reviewer or sends the findings back.

## What Changes

- `handoff-start --name <loop-name> --prompt <text>` starts a **task loop**: an implement–review loop in the current checkout, on whatever branch it is on, with no OpenSpec change, no new branch, and no new worktree.
- The loop name takes the place of the change id: records are in `.agent-handoff/<loop-name>/`, and `handoff-set`, `handoff-doctor`, and `handoff-cleanup` take the name.
- The task text is saved in the loop directory and the built-in prompts of a task loop point the implementer and the reviewer to it; they call no OpenSpec skill.
- The per-round checks stay as they are: every round ends in a commit, and a handoff needs a clean checkout at the recorded head.
- A task loop ends at a passing review. It has no finish stage: a workflow whose review leads to `finish` is refused, and `handoff-finish` refuses a task loop.
- `handoff-cleanup` archives a task loop's records and closes its sessions; it keeps the checkout and the branch.
- `--prompt` is accepted with `--name` as well as with `--role`.

Not in this change: a task loop outside a Git repository, a task loop that does not commit, and stages with other names.

## Capabilities

### New Capabilities

- `agent-handoff-task-loop`: starting, running, and cleaning up a loop that has no OpenSpec change and no branch of its own.

### Modified Capabilities

- `agent-handoff-role-start`: `--prompt` is refused only when neither `--role` nor `--name` is given.
- `agent-crew-launcher`: cleanup's finished condition and its removal rules name the task loop.
- `agent-handoff-workflows`: a task loop has its own built-in stage prompts.
- `agent-handoff-records`: `loop.yaml` of a task loop records `phase: task` and the starting commit.

## Impact

- `scripts/handoff/handoff_runtime/`: `commands/start.py`, `commands/cleanup.py`, `commands/finish.py`, `commands/route.py`, `prompts.py`, `workflows.py`.
- `tests/handoff/` (start, cleanup, route, set sections).
- `docs/agent-handoff/`, `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, `AGENTS.md`, the start diagram, and the `agent-handoff` skill text under `template/`.
- No change to record format, hooks, hosts, or `roles.yaml`.
