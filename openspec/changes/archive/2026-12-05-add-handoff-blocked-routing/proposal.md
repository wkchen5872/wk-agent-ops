## Why

A handoff loop that stops (a blocked record, the round limit, an undelivered handoff) or completes tells only the user, through the notifier. A session that started the loop on the user's behalf, such as an orchestrator agent sequencing several changes, never learns the outcome, so it cannot report, wait, or move to its next item without polling the loop's files.

## What Changes

- `handoff-start` records the **starter** in `loop.yaml`: the session that ran the command, when its host reports a supported agent running in it. Run from a plain terminal, a loop has no starter.
- A workflow stage accepts `blocked: starter` or `blocked: user` (default `user`, today's behavior). It covers only the cases where the loop waits for the user.
- A workflow accepts `end: starter` or `end: user` beside `start` (default `user`). It covers loop completion.
- When a record of a stage with `blocked: starter` makes the loop wait for the user, or a loop whose workflow has `end: starter` completes, routing also sends one message to the starter session. The user's notice is sent as before, in every case.
- The built-in workflows and `workflows.example.yaml` set `blocked: starter` on all three stages and `end: starter`. A loop with no starter behaves exactly as today.
- The starter gets one attempt per record. A session that is closed, runs another program, or waits at a dialog (blocked) is sent nothing. A working starter gets the attempt on every host. The result is logged and never retried; nothing else changes for that record.
- Herdr app role messages (implementer, reviewer) are also sent while the agent reports working, not only idle or done; Claude Code and Codex queue such input to the turn's end. A blocked agent or another program in front still gets nothing. herdr and Xirp have no idle rule and are unchanged.

Out of scope (later changes): opening an orchestrator session, any target other than `starter` and `user` (a stage name, `end`), `--role`/`--prompt`, renaming roles or `handoff-role`, the design loop (its author already receives review results), starters for loops started before this change.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `agent-handoff-workflows`: stages accept `blocked`; a workflow accepts `end`; built-in workflows set it; `handoff-start` records the starter.
- `agent-handoff-routing`: routing messages the starter when a stage or the workflow says so; four existing requirements are reworded so "no role is messaged" no longer forbids the starter report.
- `agent-handoff-hosts`: a herdr-app role is messaged while its agent is working, as well as idle or done.

## Impact

- `scripts/handoff/handoff_runtime/`: `workflows.py` (key, built-ins), `model.py` (`Stage.blocked`, starter in `Loop`), `commands/start.py` (record starter, write `stage_<s>.blocked` and the workflow's `end`), `commands/route.py` (send the starter message), `hosts/*.py` (a `report` function for a session that is not a role; `hosts/herdr_app.py` `message` also sends at working).
- `template/common/skills/agent-handoff/workflows.example.yaml`, `docs/agent-handoff/`, `scripts/handoff/README.md`.
- A project `workflows.yaml` without `blocked` and `end` keeps today's behavior. No migration.
