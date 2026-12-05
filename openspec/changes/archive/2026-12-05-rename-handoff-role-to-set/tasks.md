## 1. Rename

- [x] 1.1 Rename the entry script and every printed or documented command name from `handoff-role` to `handoff-set` (usage, errors, notices, other modules' messages); update the existing tests to call the new name and confirm they pass unchanged otherwise
- [x] 1.2 `scripts/handoff/install.sh`: install `handoff-set`, delete an installed `handoff-role`; test first that an upgrade leaves no `handoff-role` behind

## 2. `--max-round`

- [x] 2.1 Tests first (`tests/handoff/`): the limit is written for `implement` and for `review` and nothing is opened or messaged; `0`, `41`, and `ten` are refused with `loop.yaml` unchanged; combining with an override, `--worktree`, or `--replace` is refused; `finish --max-round` is refused
- [x] 2.2 Tests first: a loop stopped at the implement limit is handed back to the implementer after the limit is raised; a loop stopped at the review limit is handed to the reviewer after that limit is raised; raising to a value that is still reached routes nothing and says so; a loop not stopped at the limit only gets the new value; with the reviewer in its own worktree, both `loop.yaml` copies get the value from either worktree and the stopped review is routed from the reviewer's directory, once; rerunning the command completes the hand-off from each stopping point before routing (some copies written, all copies written, `.routed` removed, both marks removed); after a failed send it routes nothing and `handoff-route --foreground` retries; a record already delivered or unconfirmed is not sent again
- [x] 2.3 Implement `--max-round` in the command, reusing the 1–40 check from `workflows.py` and the existing foreground routing
- [x] 2.4 Round-limit notices name the `handoff-set … --max-round` command instead of hand-editing `loop.yaml`

## 3. Implement stage

- [x] 3.1 Tests first: an open implementer is replaced with `--replace` and refused without it; with a `changes-required` review waiting the new implementer opens with the next round's repair task; with no record it opens with the round 1 prompt; replaced one round before the limit the next round opens, replaced with the review stopped at the limit nothing opens and the message names `--max-round`, and raising the limit afterwards opens the new implementer; with an `implement` record newest nothing opens until a review hands back; `--worktree new` is refused for `implement`; a failed check leaves the old session and `loop.yaml` untouched
- [x] 3.2 Remove the implement refusal in the command, and let the route open an implementer when no session is recorded

## 4. Docs and checks

- [x] 4.1 `docs/agent-handoff/` (README, configure, hosts, architecture), `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, root `README.md`, `AGENTS.md`: the new name, `--max-round`, replacing the implementer and its known gap, and the upgrade note
- [x] 4.2 Diagrams under `docs/agent-handoff/diagrams/` that name the command; render each changed SVG to PNG in a temporary directory and look at it (PNG stays out of the repo; do not open SVG files with the system)
- [x] 4.3 `python3 -I -B tests/handoff/test_all.py`, `tests/test_python_lint.sh`, `python3 -I -B tests/installer/test_all.py installed_sync`, then `bash tests/run_all.sh`
- [x] 4.4 `openspec validate rename-handoff-role-to-set --strict`
