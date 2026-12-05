## Context

`add-handoff-workflows` moved the loop's shape into `workflows.yaml` but kept every stop user-only: `route.decide()` returns `Step.STOP` with a `user:*` action and `commands/route.py` sends one notifier event. During that change's own loop the session that ran `handoff-start` acted as orchestrator and had to watch the loop directory in the background to learn about blocked records and completion.

Existing pieces this change reuses:

- `commands/design.py` `_host_session()` already finds the host and session of the running command (`HC_TERMINAL_ID`, `HERDR_PANE_ID` with `HERDR_ENV`, `CHIRP_SESSION_ID`), and `HOSTS[host].agent_of()` reports the agent in it. The design loop records its author this way.
- `HOSTS[host].message(loop_dir, role, session, text)` sends to an idle agent session and returns a `Delivery`; it already refuses a session that is busy, gone, or runs another program.
- `route_dir()` has one place where the user's notice is sent, after the routing log line.

Constraints from the user: the verified coding-review flow must not change for a user who starts it by hand; rare failures are listed as risks and stop for the user rather than gaining locks, marks, or retries.

## Goals / Non-Goals

**Goals:**

- The session that started a loop is told when the loop waits for the user or completes, if the stage says so.
- The user's notice is unchanged in every case.

**Non-Goals:**

- Opening or naming an orchestrator. The starter is whichever session ran `handoff-start`.
- Targets other than `starter` and `user`; routing a blocked record to another stage.
- Retrying or queueing starter messages.
- The design loop, `handoff-finish` run by someone else becoming a starter, loops started before this change.

## Decisions

### D1. The starter is recorded by handoff-start, only when an agent runs in the session

`handoff-start` (implementation loop) calls the existing session detection. When a host session is found and `agent_of` reports a supported harness, `loop.yaml` gets:

```
starter:
  session: t2f
starter_template:
  host: herdr-app
  harness: claude
```

(`herdr` also stores `herdr_session`, as the design loop does for its author.) Any other case writes nothing. The agent check is what keeps a message from being typed into a plain shell, the common case of a user running `handoff-start` in an ordinary terminal tab.

The two sections mirror a role's `<role>` and `<role>_template` so `HOSTS[host].message(loop_dir, "starter", session, text)` can read them the way it reads a role. Alternative considered: a separate send path for the starter; rejected because the host modules' idle and foreground checks are exactly what is needed.

### D2. `blocked` is a stage key and `end` a workflow key, each `starter` or `user`, default `user`

`workflows.py` adds `"blocked": ("starter", "user")` to each stage's accepted keys; `Stage` gains `blocked`; `handoff-start` writes `stage_<s>.blocked` when set; `Loop.from_kv` reads it. `end` is accepted beside `start` in `_workflow()` with the same two values, kept on `Workflow`, written to `loop.yaml` as the top-level `workflow_end`, and read into `Loop`. `blocked` covers only the loop waiting for the user; `end` covers only completion. One key for both would tie the two together on the review stage, and the two built-in workflows complete on different stages.

An unset key means `user`, so an existing project `workflows.yaml` and loops started earlier keep today's behavior. The built-in constant and `workflows.example.yaml` set `blocked: starter` on all three stages and `end: starter` (the test that compares them stays).

Alternative considered: no key, always message a recorded starter. Rejected: the user's planned file format has a per-stage `blocked`, and `user` is needed to switch it off.

### D3. One send point in route_dir, next to the user's notice

`route.decide()` is unchanged. In `route_dir()`, after the routing log line and at the point where `notify()` is called:

- Skip when the outcome is a handoff delivered to the next role (`TO_REVIEWER`, `TO_IMPLEMENTER`, `OPEN_FINISH` that succeeded).
- Completion (`route.complete()` is true for the record: `user:pass-end` or `finish`/`done`): the target is the workflow's `end`.
- Any other `STOP`, and a retry outcome's first notice (an undelivered or unconfirmed handoff): the target is `blocked` of the stage of the record's role.
- When the target is `starter` and `loop.yaml` has a starter, call the host's `message` once with: `[handoff] <change>: <detail>` , the `next` line, and the loop directory, followed by one sentence that this is a report from the loop the session started.
- Log `starter:messaged:<session>` or `starter:not-messaged:<session>:<reason>` as an extra routing log line.

The existing `.notified` and `.routed` files already limit the user's notice to once per record; the starter message sits behind the same checks, so it needs no bookkeeping of its own. The message call is wrapped so a failure never changes the outcome or the exit status.

Completion is included because the starter's next step usually depends on it. A passing review in `coding-review-flow` while a hand-opened finish session exists is not completion (`route.complete()` already says so) and sends nothing.

### D4. No retry, no session opened

A starter that is busy, closed, or showing another program gets no message; the log says why and the user's notice has already been sent. This is the stop-and-wait rule: the user sees the notice and decides.

### D5. Doctor and docs

`handoff-doctor` needs no new check beyond the workflows file validation it already runs (it now accepts `blocked`). Docs: `docs/agent-handoff/configure.md` (the key), `README.md` of that folder (what the starter receives), `scripts/handoff/README.md`, and the `blocked` scenario diagram's status line.

### D6. Tests (TDD)

- `tests/handoff/test_workflows.py`: `blocked` and `end` accepted values, refusal, default; built-in equals example.
- `tests/handoff/test_route.py` unchanged (`decide` is untouched).
- Section tests with the fake hosts: started from a fake agent session → blocked record messages the starter and notifies the user; plain shell → no starter; `blocked: user` → no message; completion follows `end` and not `blocked`, in both built-in workflows; starter busy → logged, user notified, record routed once; completion message; delivered handoff sends nothing; loop.yaml without the new keys.

## Risks / Trade-offs

- [Starter is busy when the loop stops, so it misses the message] → Logged; the user is notified as always. An orchestrator that must not miss it should wait idle. No queue.
- [A session that merely typed `handoff-start` receives loop reports it did not expect] → Intended (confirmed scenario 1). The message states it is a report; set `blocked: user` in a project `workflows.yaml` to turn it off.
- [The starter session is reused for other work, or equals a role's session given with `--reviewer-session`] → Rare; the message is still only a report. Not guarded.
- [A custom `workflows.yaml` copied before this change has no `blocked` and no `end`] → It keeps today's behavior; the user adds the keys to opt in.
- [`end: starter` with every `blocked: user`, or the reverse] → Allowed; the two keys are independent by design.
- [Fault during the message call] → Swallowed and logged; routing result unchanged.

## Migration Plan

Reinstall the runtime and the skill. No file needs editing. To roll back, reinstall the previous runtime; `starter` sections, `stage_<s>.blocked`, and `workflow_end` in running loops are then ignored.

## Open Questions

None.
