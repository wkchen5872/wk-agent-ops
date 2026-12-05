## 1. Workflow key

- [ ] 1.1 Tests first in `tests/handoff/test_workflows.py`: each stage accepts `blocked: starter|user`, refuses other values naming stage and value, default is unset; built-in constant still equals `workflows.example.yaml`
- [ ] 1.2 Add `blocked` to `Stage`, to the accepted keys in `workflows.py`, and `blocked: starter` to the built-in constant and `template/common/skills/agent-handoff/workflows.example.yaml`

## 2. Record the starter

- [ ] 2.1 Section tests first: `handoff-start` from a fake agent session writes `starter` and `starter_template` to `loop.yaml`; from a plain shell or outside a host writes neither; `stage_<s>.blocked` is written when the workflow sets it
- [ ] 2.2 Reuse the session detection from `commands/design.py` (move it to a shared place if needed) in `commands/start.py`; write the sections; read them in `Loop.from_kv`

## 3. Message the starter

- [ ] 3.1 Section tests first: blocked record, round limit, undelivered handoff, and loop completion each message the starter once and still notify the user; a delivered handoff and `blocked: user` send nothing; a busy or closed starter is logged, the user is notified, the record is routed once; a `loop.yaml` without the new keys behaves as before
- [ ] 3.2 Send the message in `route_dir()` at the user's notice (design D3), with the routing log line; failures never change the outcome

## 4. Docs

- [ ] 4.1 Update `docs/agent-handoff/configure.md`, `docs/agent-handoff/README.md`, `scripts/handoff/README.md`, and mark the blocked-routing diagram and the planned diagrams' status for this step
- [ ] 4.2 Run `scripts/skills/install.sh` for this repo (do not run `scripts/handoff/install.sh` while a loop is running)

## 5. Verify

- [ ] 5.1 `python3 -I -B tests/handoff/test_all.py` and `bash tests/run_all.sh` pass; `openspec validate add-handoff-blocked-routing --strict` passes
