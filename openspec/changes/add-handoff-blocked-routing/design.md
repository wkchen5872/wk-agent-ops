## Context

`add-handoff-workflows` moved the loop's shape into `workflows.yaml` but kept every stop user-only: `route.decide()` returns `Step.STOP` with a `user:*` action and `commands/route.py` sends one notifier event. During that change's own loop the session that ran `handoff-start` acted as orchestrator and had to watch the loop directory in the background to learn about blocked records and completion.

Existing pieces this change reuses:

- `commands/design.py` `_host_session()` already finds the host and session of the running command (`HC_TERMINAL_ID`, `HERDR_PANE_ID` with `HERDR_ENV`, `CHIRP_SESSION_ID`), and `HOSTS[host].agent_of()` reports the agent in it. The design loop records its author this way.
- `HOSTS[host].message(loop_dir, role, session, text)` sends to a working role. It is tied to roles: the two Herdr adapters resolve the role with `Role.of_key()` (implementer, reviewer, finish only) and keep an unconfirmed-delivery file for retries. The Herdr app adapter checks the foreground program and sent only at an idle or done status; this change also sends at working (user decision during implementation: an orchestrator waiting in the background reports working, so an idle-only rule failed the common case). The herdr adapter uses `agent prompt`, which (herdr 0.9.5 help) refuses a blocked agent before sending but does not refuse a working one. The Xirp adapter only runs `xirp session message` and checks its exit status; its help states no busy rule.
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

The starter is not a role: it is never opened, replaced, or cleaned up, and `Role` is unchanged. Each host module gains one function, `report(session, harness, text, herdr_session="") -> Delivery`, used only for the starter:

- all hosts: `agent_of(session)` must equal the recorded harness, else nothing is sent (session gone, or another program in front);
- `herdr-app`: the reported status must be `idle`, `done` or `working` (Claude Code and Codex take input while working and queue it to the turn's end); `blocked` (a dialog) and no status send nothing; then `hc send`; `started: true` is delivered;
- `herdr`: `agent prompt`; exit 0 is delivered. A blocked agent is refused by herdr; a working agent is not refused, so the attempt is made;
- `xirp`: `xirp session message`; exit 0 is delivered. Xirp reports no status this code can check, so a working session gets the attempt and Xirp decides what happens to it.

`report` keeps no unconfirmed-delivery file and never calls `delivery.guard` or `delivery.keep`: anything but a confirmed delivery is logged as not delivered. The Herdr app role `message` follows the same status rule (working sends, blocked does not); its other behavior is unchanged. herdr and Xirp were checked: their `message` has no idle check (herdr gates on the agent and its native session, and herdr refuses a blocked agent; Xirp runs `session message`), so nothing changes there. The three hosts thus treat the starter alike: a working agent gets one attempt, a blocked agent or another program gets nothing. Alternative considered: making the starter a fourth `Role`; rejected because every place that opens, replaces, or closes roles would have to exclude it.

### D2. `blocked` is a stage key and `end` a workflow key, each `starter` or `user`, default `user`

`workflows.py` adds `"blocked": ("starter", "user")` to each stage's accepted keys; `Stage` gains `blocked`; `handoff-start` writes `stage_<s>.blocked` when set; `Loop.from_kv` reads it. `end` is accepted beside `start` in `_workflow()` with the same two values, kept on `Workflow`, written to `loop.yaml` as the top-level `workflow_end`, and read into `Loop`. `blocked` covers only the loop waiting for the user; `end` covers only completion. One key for both would tie the two together on the review stage, and the two built-in workflows complete on different stages.

An unset key means `user`, so an existing project `workflows.yaml` and loops started earlier keep today's behavior. The built-in constant and `workflows.example.yaml` set `blocked: starter` on all three stages and `end: starter` (the test that compares them stays).

Alternative considered: no key, always message a recorded starter. Rejected: the user's planned file format has a per-stage `blocked`, and `user` is needed to switch it off.

### D3. One send point in route_dir, next to the user's notice

`route.decide()` is unchanged. In `route_dir()`, after the routing log line and at the point where `notify()` is called:

- Skip when the outcome is a handoff delivered to the next role (`TO_REVIEWER`, `TO_IMPLEMENTER`, `OPEN_FINISH` that succeeded).
- Completion is read from the routing decision, not from the record: the decision is `Step.FINISH_DONE`, or `Step.STOP` with action `user:pass-end`. Its target is the workflow's `end`. A passing review or finish record that a pre-check stopped (HEAD differs, uncommitted changes, Pi mismatch) is a stop, not completion.
- Every other `STOP`, and a retry outcome (an undelivered or unconfirmed handoff): the target is `blocked` of the stage of the record's role.
- When the target is `starter`, `loop.yaml` has a starter, and the record's name is not in the loop's `.starter` file: append the name to `.starter`, then call the host's `report` once with `[handoff] <change>` , round, commit, the report's absolute path when the record has one, the notice's detail and next lines, the loop directory, and one sentence that this is a report from the loop the session started.
- Log `starter:messaged:<session>` or `starter:not-messaged:<session>:<reason>` as an extra routing log line.

`.starter` is written before the send, so a record is attempted once whatever happens next: a later run that reaches the notice point again for the same record (retry then stop, retry then retry) sends nothing. The user's notice keeps its own existing rules (`.notified`, `.routed`), which this change does not touch. The call is wrapped so a failure never changes the outcome or the exit status.

Completion is included because the starter's next step usually depends on it. In `coding-review-flow`, a passing review reports completion, and a later hand-run `handoff-finish` that ends with `finish`/`done` reports it again for its own record.

### D4. No retry, no session opened

One attempt per record, result logged, never retried. A starter that is closed, shows another program, or waits at a dialog (blocked) is sent nothing. A working starter gets the one attempt on every host, and whatever the host does with it stands. The user's notice has already been sent in every case, so the user sees it and decides.

### D5. Doctor and docs

`handoff-doctor` needs no new check beyond the workflows file validation it already runs (it now accepts `blocked`). Docs: `docs/agent-handoff/configure.md` (the key), `README.md` of that folder (what the starter receives), `scripts/handoff/README.md`, and the `blocked` scenario diagram's status line.

### D6. Tests (TDD)

- `tests/handoff/test_workflows.py`: `blocked` and `end` accepted values, refusal, default; built-in equals example.
- `tests/handoff/test_route.py` unchanged (`decide` is untouched).
- Host unit tests for each adapter's `report` through its fake CLI: idle and working agents receive; closed, another program in front, and blocked do not; herdr and Xirp return the CLI's result. The herdr fake follows the 0.9.5 contract (blocked refused, working accepted). The Herdr app role `message` gets the same working and blocked tests.
- Section tests with the fake hosts: started from a fake agent session → blocked record messages the starter and notifies the user; plain shell → no starter; `blocked: user` → no message; completion follows `end` and not `blocked`, in both built-in workflows; with `blocked` and `end` set to opposite values, a passing review or finish/done stopped by a dirty worktree, a HEAD mismatch, or a Pi mismatch follows `blocked`; the same record going retry then retry, retry then stop, and retry then delivered messages the starter at most once; starter working → one attempt, user notified, record routed once; starter blocked → logged as not messaged; completion message; delivered handoff sends nothing; loop.yaml without the new keys.

## Risks / Trade-offs

- [A working agent gets the attempt on every host] → Accepted: Claude Code and Codex queue input to the turn's end. What a host does with it otherwise (deliver, drop) is not verified here.
- [`hc send` to a working agent may not answer `started: true`] → Not verified against the real app. A role message is then kept as unconfirmed (existing rule) and a starter report is logged as not messaged; the user is notified as always.
- [The agent's status changes between the check and the send] → Rare; whatever the host does stands. No lock.
- [A session that merely typed `handoff-start` receives loop reports it did not expect] → Intended (confirmed scenario 1). The message states it is a report; set `blocked: user` in a project `workflows.yaml` to turn it off.
- [The starter session is reused for other work, or equals a role's session given with `--reviewer-session`] → Rare; the message is still only a report. Not guarded.
- [A custom `workflows.yaml` copied before this change has no `blocked` and no `end`] → It keeps today's behavior; the user adds the keys to opt in.
- [`end: starter` with every `blocked: user`, or the reverse] → Allowed; the two keys are independent by design.
- [Fault during the message call] → Swallowed and logged; routing result unchanged.

## Migration Plan

Reinstall the runtime and the skill. No file needs editing. To roll back, reinstall the previous runtime; `starter` sections, `stage_<s>.blocked`, and `workflow_end` in running loops are then ignored.

## Open Questions

None.
