## Why

The design review loop is the last loop that is not a workflow: it is started with its own option (`--design`), its round limit is fixed at 3, a loop stopped at that limit cannot be continued with `handoff-set --max-round`, and its author hears about a pass only through the user. Workflows already describe the same implement → review shape; two small additions let them describe the design loop too.

## What Changes

- Workflows: the `finish` stage becomes optional (then `review.next` must be `end`), and the implement stage accepts the reserved `role: starter`, meaning the session that runs `handoff-start` holds that stage. A workflow with `role: starter` starts a design loop.
- A third built-in workflow, `design-review-flow` (starter → `design_review`, round limit 3, `end: starter`, review `blocked: starter`), also added to `workflows.example.yaml`.
- **BREAKING**: `handoff-start <branch> --design` is removed; it is refused with a message naming `handoff-start <branch> --workflow design-review-flow`. `--review` and `--reviewer-session` keep working with it.
- A design loop's round limit comes from its workflow and can be changed with `handoff-set <branch> implement --max-round <n>`, which also continues a loop stopped at the limit.
- The author is recorded as the loop's starter: with `end: starter` it receives one message when the design review passes, and with review `blocked: starter` one when a review record makes the loop wait (blocked, round limit).
- Not in this change: stages with other names, more than one review stage, a finish stage in a starter workflow, changing a design loop's reviewer with `handoff-set`, and workflows without a branch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-handoff-workflows`: optional finish stage, `role: starter`, the built-in `design-review-flow`, removal of `--design`.
- `agent-handoff-design-loop`: started by a workflow; round limit from the workflow; the author is told when the loop stops.
- `agent-handoff-routing`: a design loop's starter is its author.
- `agent-crew-launcher`: the command in the design-loop scenarios; `handoff-set --max-round` on a design loop.
- `agent-handoff-records`: a design loop's `loop.yaml` records its workflow and stages.
- `agent-handoff-role-start`: `--design` leaves the list of options `--role` refuses.

## Impact

- `scripts/handoff/handoff_runtime/`: `workflows.py` (shapes, built-in), `commands/start.py` (option, dispatch), `commands/design.py` (loop written from the workflow, starter), `commands/role.py` (`--max-round` on a design loop), `commands/finish.py` (no finish stage), `route.py` and `commands/route.py` only where the limit notice and starter reports need it.
- `template/common/skills/agent-handoff/workflows.example.yaml`, `roles.example.yaml` comments; installed copies through `scripts/skills/install.sh`.
- `tests/handoff/`: design, start, workflows, set and role-start cases.
- `docs/agent-handoff/`, `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, `AGENTS.md`, and the diagrams that name `--design`.
- A project `workflows.yaml` replaces the built-in workflows, so an existing one must add `design-review-flow` (copy it from the example) before `--workflow design-review-flow` works there.
