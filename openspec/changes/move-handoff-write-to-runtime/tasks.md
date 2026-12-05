## 1. The writer as a runtime command

- [ ] 1.1 Add the entry link `scripts/handoff/handoff-write` (to `handoff-shim`) without registering `write`; point `WRITE` in `tests/handoff/handoffcases.py` at it, and make `test_write_cases.py` read records with `kvfile.load` instead of `kv.sh`. 測試要求：run `python3 -I -B tests/handoff/test_all.py write pi` and record the Red: the cases run and fail on their own assertions because the command exits 1 with `unknown command "write"` (no `FileNotFoundError`, no assertion changed)
- [ ] 1.2 Add `handoff_runtime/commands/write.py`, the `write` entry in `cli.COMMANDS`, and the `write` branch of the shim's `old_python` (design D1, D2). Messages are the bash writer's, word for word. 測試要求：`python3 -I -B tests/handoff/test_all.py write pi` passes with the assertions of 1.1 unchanged, and a Pi record case passes with no `jq` on `PATH`
- [ ] 1.3 `scripts/handoff/install.sh` installs `handoff-write` in `~/.config/wk-workflow/handoff/` and names it in its output. 測試要求：a new case in `test_hookinstall_cases.py` fails first, then passes: after the installer runs, the entry exists there, is executable, and prints its usage with `--help`

## 2. Prompts and messages name the runtime's writer

- [ ] 2.1 Change the expected writer path in `test_prompts.py`, `test_start_cases.py`, `test_route_cases.py` and `test_route_cmd.py` to the path of the runtime entry, shell-quoted, and add a case that a stage prompt with `{handoff_write}` renders no path under `.agents/skills/` or `.claude/skills/`. 測試要求：run those sections and record the Red (the old relative path is still rendered)
- [ ] 2.2 Replace `prompts.HANDOFF_WRITE_REL` with a function returning the entry beside the running `handoff_runtime` (design D3); use it in `render`, `commands/route.py` and `commands/finish.py`. 測試要求：the sections of 2.1 pass
- [ ] 2.3 `commands/design.py` calls the writer in-process (design D4); `design_project` in `handoffcases.py` stops copying the skill's `scripts`; in `test_design_cases.py`, add a case that design start writes `01-implement.yaml` in a checkout with no skill script; rewrite the pair of broken-checkout-writer cases to fail the writer with a stray `99-review.yaml` in the change directory instead of a broken project script (first: design start fails with the writer's reason, removes the `loop.yaml` it wrote, keeps the stray file, opens no reviewer; second: after deleting the stray file it writes only `01-implement.yaml` with `round: 1`). 測試要求：the no-skill-script case fails before the change (no script to run), the pair passes before and after it, and `python3 -I -B tests/handoff/test_all.py design` passes

## 3. The skill ships no script

- [ ] 3.1 Delete `template/common/skills/agent-handoff/scripts/`; delete the `kv_get` cases of `test_kv_cases.py` (and the file, and any fixture nothing else reads, if nothing remains); make `test_install_cases.py` read the example files with `kvfile.load`; turn the "installed skill has an executable `handoff-write`" assertions in `test_install_cases.py` and `test_skill_cases.py` into "has none". 測試要求：the turned assertions fail before the deletion and `python3 -I -B tests/handoff/test_all.py` passes after it
- [ ] 3.2 `scripts/skills/install.sh` retires `scripts/handoff-write` and `scripts/kv.sh` of `agent-handoff` under both skill directories, reports the runtime's `handoff-write` as the replacement, and removes the emptied `scripts` directory (design D5). 測試要求：a new case in `tests/installer/test_retired_cleanup.py` fails first, then passes: modified and unmodified copies are removed and reported, an installed `handoff-author` and its directory are kept, and a second run reports nothing
- [ ] 3.3 `scripts/skills/install.sh` warns when `handoff-route` is installed and `handoff-write` is not (design D6). 測試要求：new cases in the installer's handoff warning tests fail first, then pass: the warning names `scripts/handoff/install.sh` in that state, and is absent with both entries installed and with no runtime installed. Also replay once by hand and record the result: upgrade the runtime, roll it back as `design.md` describes (including deleting the `handoff-write` entry), then run the project installer; expected: the warning appears
- [ ] 3.4 Update `template/common/skills/agent-handoff/SKILL.md` (the command's path, both examples, the stop-and-report rule when the runtime is not installed, `compatibility`), then run `bash scripts/skills/install.sh` so `.claude/` and `.agents/` follow. 測試要求：`python3 -I -B tests/installer/test_all.py installed_sync` passes, and the command written in `SKILL.md` runs as written with `--help`

## 4. Documents

- [ ] 4.1 `docs/skills/agent-handoff.md`, `docs/agent-handoff/README.md` (the design start step and the system requirements: `jq` is no longer needed by the writer; keep it if `install.sh` still needs it), `scripts/handoff/README.md` (entries, `commands/write.py`, upgrade order), root `README.md`, and the `agent-handoff` paragraph of `AGENTS.md`. 測試要求：no document names `.agents/skills/agent-handoff/scripts/handoff-write` or `kv.sh` as current (`grep -rn` over `docs/`, `README.md`, `AGENTS.md`, `scripts/handoff/README.md` returns only upgrade notes), and every relative link in the edited files resolves
- [ ] 4.2 Diagrams under `docs/agent-handoff/diagrams/` that show the writer inside the skill: correct them, render each changed SVG to PNG in a temporary directory and look at it (PNG stays out of the repository). 測試要求：each changed SVG is viewed as PNG and shows the writer in the runtime; when no diagram shows the writer's location, record that and change none

## 5. Acceptance in the tools' own sessions

Not automated: these need a real session of each tool. Expected result for every step: the command exits 0, prints the path of a new record under `.agent-handoff/probe-change/` of the worktree, and the tool reports no sandbox denial. Record the actual result of each step here before closing the task.

- [ ] 5.1 After `bash scripts/handoff/install.sh`, in a scratch worktree of this repository, ask a Codex session (default `workspace-write`) to run `~/.config/wk-workflow/handoff/handoff-write --change probe-change --role implement --status done --head HEAD`. 測試要求：the expected result above; actual result recorded
- [ ] 5.2 The same step in a Claude Code session, a Pi session (the record also has an `agent` section), and an Antigravity CLI session; a tool not installed on this machine is recorded as not checked. 測試要求：the expected result above for each tool checked; actual results recorded
- [ ] 5.3 Run one loop with the built-in `coding-review-flow` on a throwaway change, to a review `pass`. 測試要求：every round's record was written by the runtime's writer, routing delivered each round, and no file exists under any `skills/agent-handoff/scripts/`

## 6. Final checks

- [ ] 6.1 `python3 -I -B tests/handoff/test_all.py`, `python3 -I -B tests/installer/test_all.py`, `bash tests/test_python_lint.sh`, then `bash tests/run_all.sh`. 測試要求：all pass; output summarized in the Work Item or PR
- [ ] 6.2 `openspec validate move-handoff-write-to-runtime --strict`. 測試要求：it reports the change as valid
