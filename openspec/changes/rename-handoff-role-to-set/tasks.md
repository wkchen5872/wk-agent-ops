## 1. Rename

- [ ] 1.1 Rename the entry script and every printed or documented command name from `handoff-role` to `handoff-set` (usage, errors, notices, other modules' messages); update the existing tests to call the new name and confirm they pass unchanged otherwise
- [ ] 1.2 `scripts/handoff/install.sh`: install `handoff-set`, delete an installed `handoff-role`; test first that an upgrade leaves no `handoff-role` behind

## 2. `--max-round`

- [ ] 2.1 Tests first (`tests/handoff/`): the limit is written for `implement` and for `review` and nothing is opened or messaged; `0`, `41`, and `ten` are refused with `loop.yaml` unchanged; combining with an override, `--worktree`, or `--replace` is refused; `finish --max-round` is refused; `implement` without `--max-round` is refused as today
- [ ] 2.2 Tests first: a loop stopped at the implement limit is handed back to the implementer after the limit is raised; a loop stopped at the review limit is handed to the reviewer after that limit is raised; raising to a value that is still reached routes nothing and says so; a loop not stopped at the limit only gets the new value
- [ ] 2.3 Implement `--max-round` in the command, reusing the 1–40 check from `workflows.py` and the existing foreground routing
- [ ] 2.4 Round-limit notices name the `handoff-set … --max-round` command instead of hand-editing `loop.yaml`

## 3. Docs and checks

- [ ] 3.1 `docs/agent-handoff/` (README, configure, hosts, architecture), `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, root `README.md`, `AGENTS.md`: the new name, `--max-round`, and the upgrade note
- [ ] 3.2 Diagrams under `docs/agent-handoff/diagrams/` that name the command; render each changed SVG to PNG in a temporary directory and look at it (PNG stays out of the repo; do not open SVG files with the system)
- [ ] 3.3 `python3 -I -B tests/handoff/test_all.py`, `tests/test_python_lint.sh`, `python3 -I -B tests/installer/test_all.py installed_sync`, then `bash tests/run_all.sh`
- [ ] 3.4 `openspec validate rename-handoff-role-to-set --strict`
