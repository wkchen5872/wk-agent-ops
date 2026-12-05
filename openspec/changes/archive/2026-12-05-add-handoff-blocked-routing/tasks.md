## 1. Workflow key

- [x] 1.1 Tests first in `tests/handoff/test_workflows.py`: each stage accepts `blocked: starter|user` and a workflow accepts `end: starter|user`, other values are refused naming where and the value, default is unset; built-in constant still equals `workflows.example.yaml`
- [x] 1.2 Add `blocked` to `Stage` and its accepted keys, `end` to `Workflow` and `_workflow()`, and `blocked: starter` with `end: starter` to the built-in constant and `template/common/skills/agent-handoff/workflows.example.yaml`

## 2. Record the starter

- [x] 2.1 Section tests first: `handoff-start` from a fake agent session writes `starter` and `starter_template` to `loop.yaml`; from a plain shell or outside a host writes neither; `stage_<s>.blocked` and `workflow_end` are written when the workflow sets them
- [x] 2.2 Reuse the session detection from `commands/design.py` (move it to a shared place if needed) in `commands/start.py`; write the sections; read them in `Loop.from_kv`

## 3. Message the starter

- [x] 3.0 Host tests first, through each adapter's fake CLI: `report` delivers to an idle or working agent session (every host, after 3.1a), sends nothing to a closed, other-program, or blocked session, and returns the CLI's result on herdr and Xirp (the herdr fake refuses blocked and accepts working, as herdr 0.9.5 does); then add `report` to `hosts/xirp.py`, `hosts/herdr.py`, `hosts/herdr_app.py` (design D1), leaving `message` and `Role` unchanged
- [x] 3.1 Section tests first: blocked record, round limit, and undelivered handoff message the starter once when the stage has `blocked: starter`; completion (review pass to end, finish/done) messages it once when the workflow has `end: starter`, whatever the stages say; the user is notified in every case; a delivered handoff, `blocked: user`, and `end: user` send nothing; a closed, other-program, or blocked starter is logged as not messaged, a working starter on any host (after 3.1a) gets the one attempt logged with the host's result, and in each case the user is notified and the record is routed once with no second attempt; with `blocked` and `end` set to opposite values, a pass or finish/done stopped by a dirty worktree, a HEAD mismatch, or a Pi mismatch follows `blocked`; one record going retry→retry, retry→stop, or retry→delivered messages the starter at most once (`.starter`); the message carries round, commit, and the report path when present; a `loop.yaml` without the new keys behaves as before
- [x] 3.1a Tests first: the Herdr app adapter's `message()` and `report()` send to a working agent, refuse a blocked agent, and refuse another program in front; a working Herdr app starter gets one attempt and a blocked one is logged as not messaged; then send at working in `hosts/herdr_app.py` (user decision). herdr and Xirp checked: no idle rule
- [x] 3.1b Tests first (codex-handoff-blocked-routing-impl-r01/F-01): when `hc get` exits non-zero, the Herdr app `message()` and `report()` send nothing even with a readable live answer; then read `hc get` only on exit 0
- [x] 3.2 Send the message in `route_dir()` at the user's notice (design D3), with the routing log line; failures never change the outcome

## 4. Docs

- [x] 4.1 Update `docs/agent-handoff/configure.md`, `docs/agent-handoff/README.md`, `scripts/handoff/README.md`, and mark the blocked-routing diagram and the planned diagrams' status for this step
- [x] 4.2 Run `scripts/skills/install.sh` for this repo (do not run `scripts/handoff/install.sh` while a loop is running)

## 5. Verify

- [x] 5.1 `python3 -I -B tests/handoff/test_all.py` and `bash tests/run_all.sh` pass; `openspec validate add-handoff-blocked-routing --strict` passes
