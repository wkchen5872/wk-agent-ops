Each "tests first" task records its Red run (command, failing test names, exit code, reason, short output) in `.agent-handoff/add-handoff-task-loop/evidence/red-task-<n>.md` before the code is written.

## 1. Starting a task loop (tests/handoff: start section)

- [ ] 1.1 Tests first: `handoff-start --name <n> --prompt <t>` in a clean checkout on any branch writes `loop.yaml` with `phase: task`, `base`, the workflow, implement and review stages, no finish stage or template, and `task.md` with the text as given, and opens the implementer in that checkout with the task-loop prompt; no branch or worktree is created. Refusals, each creating nothing: `--name` without `--prompt`; a name that is not kebab-case; `--name` with a branch, `--worktree`, or `--role`; an unclean checkout; an existing loop of that name; a workflow whose review `next` is `finish`, whose implement role is `starter`, or whose review sets `worktree: new`. `--prompt` with neither `--role` nor `--name` names both. With `--reviewer-session` the reviewer is recorded as adopted. A task loop in one checkout refuses `handoff-start <same name>` for a valid change on `feature/<name>` whose worktree does not exist yet, and the design loop of that name, creating no worktree, loop file, or session; an implementer waiting at a dialog in a change's loop is still resumed.
- [ ] 1.2 `commands/start.py`: the `--name` option, the checks, and the start of a task loop reusing the `--worktree here` path; `workflows.py` or `prompts.py`: the task loop's built-in implement and review prompts.

## 2. Rounds (tests/handoff: route and set sections)

- [ ] 2.1 Tests first: an implement record of a task loop opens the reviewer in the same checkout with the task-loop review prompt; a stage `prompt` set by the workflow is used as written; `changes-required` sends the implementer a repair request that names the task file and no OpenSpec skill; the next review round's message to the open reviewer does the same; a passing review completes the loop and tells the starter with `end: starter`; `handoff-finish <name>` and `handoff-set <name> finish` refuse; `handoff-set <name> implement --max-round` works; `handoff-set <name> review --worktree new` is refused before the reviewer opened and with `--replace` after, leaving `loop.yaml`, sessions, and worktrees as they were; a reviewer override with `--replace` in the same checkout works; `--worktree new` in a loop for a change still works.
- [ ] 2.2 `commands/route.py` and `prompts.py`: the task-loop wording for the messages to an open role. `commands/role.py`: the `--worktree new` refusal for a task loop. `commands/finish.py`: nothing when the existing no-finish refusal already covers it; otherwise the refusal.

## 3. Cleanup (tests/handoff: cleanup section)

- [ ] 3.1 Tests first: cleanup of a passed task loop archives records, reports, and `task.md` to `archive/<name>/task-01/`, closes the loop's sessions, and keeps the checkout and branch, also in a worktree that is not the main one; a second loop of the same name archives to `task-02/`; a reviewer given with `--reviewer-session` is not closed; a loop that has not passed is refused without `--abandon`; an unclean checkout is refused; the plan without `--yes` lists no worktree to remove.
- [ ] 3.2 `commands/cleanup.py`: the task-loop branch of the finished check, the archive directory, and the kept checkout.
- [ ] 3.3 `python3 -I -B tests/handoff/test_all.py` and `bash tests/test_python_lint.sh`.

## 4. Documentation and installed copies

- [ ] 4.1 `docs/agent-handoff/README.md` (a section for the task loop: the command, where it works, that commits land on the current branch, that the checkout must not be switched to another branch while the loop runs because it is not detected, cleanup), `docs/agent-handoff/configure.md` (which workflows a task loop accepts, stage prompts), `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, `AGENTS.md`, and the help text of `handoff-start`, `handoff-cleanup`.
- [ ] 4.2 `docs/agent-handoff/diagrams/agent-handoff-start.svg` and `agent-handoff-planned-architecture.svg`: add the task loop; render each to PNG in a temporary directory and look at it (no PNG in the repository).
- [ ] 4.3 When the `agent-handoff` skill text under `template/` changes, run `bash scripts/skills/install.sh` and commit the installed copies with the template.

## 5. Verification

- [ ] 5.1 `openspec validate add-handoff-task-loop --strict` and `bash tests/run_all.sh`.
