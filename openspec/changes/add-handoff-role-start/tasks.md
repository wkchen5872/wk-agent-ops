## 1. Stage prompts and instructions

- [ ] 1.1 Tests first (`tests/handoff/`): a loop from the example files gives the implementer a first prompt that starts with the `openspec-apply-change` call and ends with the role's instructions; a role without instructions gets the stage prompt alone; a stage `prompt` in a project workflow replaces the built-in one; a Codex reviewer's built-in prompt starts with `$change-impl-review`
- [ ] 1.2 `prompts.py`: built-in prompts for `implement`, `review`, `finish`, and the design review (the task text from the current example roles file), and one function that composes stage prompt + instructions for a role's tool
- [ ] 1.3 `workflows.py`: stages accept `prompt`; `model.py`: templates read `instructions`; `handoff-start` and `--design` write the composed prompt into the recorded templates
- [ ] 1.4 Refuse a role that sets `prompt` (for `design_review` the message names only `instructions`; a `design_review` with `instructions` gets the built-in task followed by them) (after the existing `{delivery}` check), in `handoff-start` and `handoff-doctor`, with tests for both

## 2. Role names

- [ ] 2.1 Tests first: built-in workflows open roles from `engineer`, `reviewer`, `closer`; an old roles file without a project workflow is refused naming `engineer`; old names work when a project workflow names them
- [ ] 2.2 `workflows.py` built-ins, `workflows.example.yaml`, and `roles.example.yaml` (sections renamed, prompts removed, `instructions` for `engineer` and `reviewer`, one template per role instead of one per tool where the prompt was the only difference)
- [ ] 2.3 Update test fixtures that use the old names or `prompt`

## 3. `handoff-start --role`

- [ ] 3.1 Tests first, with the existing fake hosts and agents: role with a branch opens in that branch's worktree and creates no `.agent-handoff/<branch>/`; role without a branch opens in the current directory; first message is instructions then `--prompt`; unknown role lists the defined roles; nothing to send is refused; `--role` with `--workflow`, `--design`, `--impl`, `--review`, `--worktree`, or `--reviewer-session` is refused; `--prompt` without `--role` is refused
- [ ] 3.2 Tests first: `fix/typo --role` opens on `fix/typo` (created when missing) while the same argument without `--role` is refused; a bare name that `agent-start` resolves to `fix/<name>` opens there with `--role`; a Codex role with `profile` is refused; a Pi role opens on `<provider>/<model>` when billing matches and is refused when it does not or cannot be checked; each refusal leaves no worktree or session
- [ ] 3.3 `commands/start.py`: parse `--role` and `--prompt`, make the branch optional only with `--role`, and call `agent_runtime.start.main`

## 4. Docs and checks

- [ ] 4.1 `docs/agent-handoff/` (README, configure, architecture), `scripts/handoff/README.md`, root `README.md`, `AGENTS.md`: the split, `--role`, the new names, the three steps for an existing `roles.yaml`, what happens to a custom `design_review.prompt`, and that `--role` takes any branch but no `profile`
- [ ] 4.2 Update the diagrams under `docs/agent-handoff/diagrams/` that show role names or `prompt`; render each changed SVG to PNG in a temporary directory and look at it (PNG stays out of the repo; do not open SVG files with the system)
- [ ] 4.3 Run `scripts/skills/install.sh`; `python3 -I -B tests/handoff/test_all.py`, `python3 -I -B tests/agent/test_all.py`, `python3 -I -B tests/installer/test_all.py installed_sync`, `tests/test_python_lint.sh`, then `tests/run_all.sh`
- [ ] 4.4 `openspec validate add-handoff-role-start --strict`
