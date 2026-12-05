## Context

`handoff-role <branch> <review|finish> [<override>] [--worktree new] [--replace]` changes the review or finish role of a running loop (`commands/role.py`). A loop's round limits are stored per stage in `loop.yaml` (`stage_implement.max_round`, `stage_review.max_round`). When a review reaches the limit, `route.decide` returns a stop, the record is marked processed in `.routed`, and the notice tells the user to raise the value by hand and have the implementer write a new record.

## Goals / Non-Goals

**Goals:**

- One command for changing a running loop: `handoff-set`.
- Raising the round limit, and continuing a loop stopped at it, is one command.

**Non-Goals:**

- Changing any other loop setting (`blocked`, `end`, `next`).
- Guarding against the problems of swapping an implementer mid-round. The user accepts that gap and will study it when it happens.
- Changing `workflows.yaml`.
- Keeping `handoff-role` as an alias.

## Decisions

### D1. Rename only; the module keeps its job

The entry script, usage text, messages, docs, and specs change to `handoff-set`. The role-change code path is untouched. The Python module may keep its file name; that is the implementer's choice.

### D2. `--max-round` is a separate mode of the same command

`handoff-set <branch> <stage> --max-round <n>`: the stage is the existing positional argument; `implement` and `review` have a round limit. It cannot be combined with an override, `--worktree`, or `--replace`: two small commands are easier to reason about than one command with two effects and a partial-failure case. The value is checked with the same 1–40 rule `workflows.py` uses.

Alternative considered: `handoff-set <branch> max_round=<n>`. Rejected: the limit belongs to a stage, and the command already takes the stage.

### D3. Resuming a loop stopped at the limit

The new limit is written to every copy of `loop.yaml` with the helper the role change already uses (a reviewer or finish role in its own worktree has a copy). The newest record of the whole loop is found the way the role change finds a waiting record, across those worktrees.

The command then looks at that newest record only. It is resumed when both hold:

- its last line in `routing.log` is `user:round-limit`;
- `route.decide` with the limit now in `loop.yaml` no longer gives `user:round-limit`.

Resuming removes the record from `.routed` and `.notified` in that directory, if present, and runs the normal foreground routing there once. Neither condition depends on the old limit or on the marks, so the same command can be run again after a failure at any point before routing starts:

| Stopped after | Running the same command again |
|---|---|
| some `loop.yaml` copies written | writes the rest, then resumes |
| all copies written | resumes |
| one or both marks removed | removes what is left, then resumes |

Once routing has written its result to `routing.log`, the record's last log line is no longer `user:round-limit`, and the existing route outcomes apply: delivered or unconfirmed is never sent again; a failed send leaves the record unprocessed and `handoff-route --foreground` retries it, as the notice says.

If a copy of `loop.yaml` cannot be written, the command reports which one and exits non-zero without routing; the fix is to rerun it.

### D4. Every stage is treated the same

The command no longer refuses the `implement` stage. The user's direction: a workflow should need as little stage-specific handling as possible, so the role of any stage can be changed with the same rules: not open → the template is rewritten; open → `--replace` closes the session and rewrites the template; a waiting record goes to the new role.

What that means for `implement`:

- Its session is always open, so in practice it is always `--replace`.
- The route can already open a reviewer or finish role that has no session. It gains the same for the implementer: no session recorded → open one from the template in the implementer's worktree, with the repair task (after a `changes-required` review) or the stage's prompt (round 1).
- No check of the old session's state: uncommitted work stays in the worktree for the new implementer, and a session that was still working is closed.
- Replacing a role does not raise a limit. A `changes-required` review that was stopped at the round limit stays stopped: the settings change, nothing opens, and the command points to `--max-round`, whose resume (D3) then opens the new implementer.
- The one remaining stage-specific rule is `--worktree new`, refused for `implement`: the loop's directory lives in that worktree. `--max-round` is refused for `finish`, as in `workflows.yaml`.
- Host exception, kept from before this change: a host that cannot close a session cannot replace a role. The `herdr-app` host has no way to close a role's session yet, so `--replace` on it is refused for every stage, after the checks and before anything changes; the message says the host does not support replacing yet, and the old session and `loop.yaml` stay as they were. Adding that support is not part of this change.

### D5. No alias

`scripts/handoff/install.sh` installs `handoff-set` and deletes `handoff-role` from the directories it installs into. A single user and a single machine: an alias would only keep the confusing name alive.

## Risks / Trade-offs

- The resume rule trusts `routing.log`. If a resume delivers the next round but that log line cannot be written (the log ignores write errors), or the command is interrupted between delivery and the log line, and the user then runs the same `handoff-set --max-round` again, the record is routed a second time and the implementer gets the same round's message twice → accepted by the user after design review round 3 (`codex-set-design-r03`): a rare double failure whose cost is one duplicate message; no mark or lock is added.

- Replacing an implementer that is mid-round closes it without checking: half-done, uncommitted changes are left for the new implementer, which is only told the round's task → accepted by the user; to be studied when it happens. The safe moment is when the loop waits for the implementer.

- A loop on the `herdr-app` host cannot replace any role, the implementer included → kept as the existing limitation (decided after implementation review round 1, `codex-handoff-set-impl-r01/F-04`); the user changes the role by hand or starts a new loop.
- Scripts or habits that call `handoff-role` fail with "command not found" after reinstalling → documented in the upgrade notes; no alias by decision.
- `--max-round` run while an agent of the loop is stopping at the same moment could race with the hook's routing → not handled; the user reruns `handoff-route --foreground` if a step is missed.
- Lowering the limit below the current round does not stop a round that is already running → the next review at or past the limit stops as usual.

## Migration Plan

1. Reinstall the runtime (`scripts/handoff/install.sh`) and the skills (`scripts/skills/install.sh`), with no loop running.
2. Use `handoff-set` wherever `handoff-role` was used.
3. Rollback: reinstall the previous runtime.

## Open Questions

None.
