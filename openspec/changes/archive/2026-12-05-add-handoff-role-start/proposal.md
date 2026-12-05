## Why

A role in `roles.yaml` can only be used inside a loop: its `prompt` mixes what the role is with what one loop round asks (round number, report path, the handoff record to write). So a single role cannot be started on its own for a small task, and the standing rules a role should always follow have no place of their own.

## What Changes

- A role's text is split in two. **BREAKING**
  - `instructions` in `roles.yaml` (optional): the role's standing duties, sent whenever the role is opened. It carries no loop placeholders.
  - `prompt` on a workflow stage (optional): the task of that stage for one round. When a stage sets none, the built-in task for the stage is used: the text the bundled role templates had in `prompt` until now.
  - In a loop the role's first prompt is the stage's prompt followed by the role's instructions, so it still starts with the skill call. Everything after `handoff-start` (the loop's recorded templates, overrides, later rounds) works as before.
  - A role that still sets `prompt` is refused with a message saying where the text goes.
- `handoff-start [<branch>] --role <role> [--prompt <text>]` opens one role without a loop: the role's tool, model, and effort, with its instructions followed by `--prompt`. With a branch it works in that branch's worktree; without one, in the current directory. No loop, record, routing, or cleanup is involved. It uses the same launcher as `agent-start`.
- The built-in workflows and the example roles file name their roles `engineer`, `reviewer`, and `closer` instead of `implement`, `review`, and `finish`. **BREAKING** Stage names, record names, and `--impl`/`--review` are unchanged.
- The bundled `engineer` and `reviewer` instructions state the project's design rule: design for common paths; rare races and double failures go to Risks.

Out of scope (later changes): renaming `handoff-role`, workflows without a branch, the design loop as a workflow, custom stages, session names for `--role`.

## Capabilities

### New Capabilities

- `agent-handoff-role-start`: starting one role outside a loop with `handoff-start --role`.

### Modified Capabilities

- `agent-crew-launcher`: role templates define `instructions` instead of `prompt`; the built-in role names; the bundled implement task; what the docs tell users with an existing roles file.
- `agent-handoff-workflows`: stages accept `prompt`; the built-in workflows name the new roles.
- `agent-handoff-design-loop`: the design review task is built in; the `design_review` template has no prompt.

## Impact

- `scripts/handoff/handoff_runtime/`: `prompts.py` (built-in stage tasks, composition), `workflows.py` (stage `prompt`, built-in role names, writing the stage templates), `model.py` (`instructions`, refusing `prompt`), `commands/start.py` (`--role`, `--prompt`), `commands/design.py`, `commands/doctor.py`.
- `scripts/agent/agent_runtime/start.py` is called, not changed.
- `template/common/skills/agent-handoff/roles.example.yaml`, `workflows.example.yaml`, `docs/agent-handoff/`, `scripts/handoff/README.md`, root `README.md`, `AGENTS.md`.
- Every existing `.agent-handoff/roles.yaml` must be edited once: rename three sections (or keep the names and point a project `workflows.yaml` at them), delete each `prompt`, and move any custom prompt text to the stage's `prompt` in `workflows.yaml`.
