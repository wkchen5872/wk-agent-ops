## Context

See `proposal.md` for the motivation. The facts that shape the approach:

- `template/common/skills/agent-handoff/scripts/handoff-write` (111 lines of bash) sources `kv.sh` (26 lines, an awk reader used by nothing else). The runtime reads the same files with `handoff_runtime/kvfile.py`, and `tests/handoff/test_kv_cases.py` compares the two readers over 7 fixtures.
- The runtime already holds what the writer needs: `worktree.loop_dirs` and `worktree.ROLE_WORKTREES` (the change directories of a loop), `worktree._RECORD` (the record file name), `pi.auth_fields` and `pi.billing_of` (the credential check answer), and `cli.main`, which prints a `HandoffError` as `handoff-<cmd>: <message>` and exits 1. That is the format of the bash writer's `die`.
- Every runtime entry in `scripts/handoff/` is a link to `handoff-shim`, which dispatches by the invoked name. `install.sh` copies user commands to `~/.local/bin` and agent-facing entries (`handoff-route`, `handoff-pi-trust`) to `~/.config/wk-workflow/handoff/`.
- `prompts.HANDOFF_WRITE_REL` is the one place the writer's path is defined. `prompts.render` substitutes it for `{handoff_write}`; `commands/route.py`, `commands/finish.py` and `commands/design.py` import it for their messages, and `design.py` also executes `<worktree>/<HANDOFF_WRITE_REL>`.
- `scripts/skills/install.sh` copies skills with `rsync` and no `--delete`, so a file removed from the template stays in target projects unless it is on a retired list (`RETIRED_SCOPED_PATHS` is the precedent for a single script).
- Codex `workspace-write` executes an installed runtime entry outside the worktree and lets it import from `~/.config/wk-workflow/handoff/` (checked with `codex sandbox` on CLI 0.174.0 during planning). Writing `.agent-handoff/` inside the worktree is what the bash writer does today.

## Goals / Non-Goals

**Goals:**

- One implementation of the record rules, in the runtime.
- No change that a role or a custom `workflows.yaml` has to react to: same arguments, same messages, same record bytes, same `{handoff_write}` placeholder.

**Non-Goals:**

- Changing the record format, numbering, or routing.
- Making the writer usable without the runtime.
- Porting other skill scripts.
- A forwarding script at the old path.

## Decisions

### D1. The writer is a runtime command, `handoff_runtime/commands/write.py`

`cli.COMMANDS` gains `"write"`, and `scripts/handoff/handoff-write` is a link to `handoff-shim` like the other entries. The module exposes one function that takes the worktree to act in and the fields, validates, writes, and returns the record's path; `main(args)` parses arguments, calls it with the current directory, and prints the path. Refusals raise `HandoffError` with the bash messages word for word, so `cli.main` reproduces `handoff-write: <message>` and exit 1.

It reuses `worktree.loop_dirs`, `worktree._RECORD` (made public), `pi.auth_fields` and `pi.billing_of`. Record lines are written directly as `key: value`, as bash did with `printf`, not through `kvfile`'s writer, so the bytes do not change. The temporary file and no-overwrite move stay: write to a temporary file in the change directory, link it to the target name, and fail when the target already exists.

Alternative considered: port the script in place as a standalone Python file in the skill. It removes bash but keeps two copies of the reader and the record rules, because a skill file cannot import the runtime.

### D2. The entry is installed beside `handoff-route`, not on `PATH`

`install.sh` installs `handoff-write` to `~/.config/wk-workflow/handoff/`. Roles are agents that are handed a full path; a user does not type this command, and an agent session's `PATH` may not include `~/.local/bin`.

`handoff-shim`'s `old_python` treats `write` like the commands that must fail: it prints `handoff-write: Python 3.9 or later is required …` and returns 1.

### D3. `{handoff_write}` becomes the absolute path of the running runtime's entry

`prompts.py` replaces the `HANDOFF_WRITE_REL` constant with a function that returns `<directory holding handoff_runtime>/handoff-write`, computed from the package's own location. Installed, that is `~/.config/wk-workflow/handoff/handoff-write`; run from the repository (tests, development), it is `scripts/handoff/handoff-write`. `render` substitutes it shell-quoted. `route.py` and `finish.py` use the same function, so the design-loop message no longer joins a worktree root to a relative path.

Alternative considered: render the bare name `handoff-write` and install it on `PATH`. Rejected for the `PATH` reason in D2.

### D4. Design start calls the writer in-process

`commands/design.py` calls the D1 function with the author's checkout instead of running a script found in that checkout. A `HandoffError` from it takes the existing rollback path (remove what this run wrote). The failure message keeps its form, with the writer's reason before it: the reason is printed, then `handoff-write failed; nothing was started` is raised. Design start no longer depends on the project's installed skills.

### D5. The skill's copies are retired, not kept and not forwarded

`template/common/skills/agent-handoff/scripts/` is deleted. `scripts/skills/install.sh` adds the four installed paths (`handoff-write` and `kv.sh` under both skill directories) to a retired list handled like `RETIRED_SCOPED_PATHS`: removed whatever their content, reported with the replacement, and the emptied `scripts` directory removed. An installed `handoff-author` in the same directory is not on the list and keeps the directory in place.

Alternatives considered:

- Keep installed copies, as was done for `handoff-author`. Nothing would break during an upgrade, but every project would keep a second writer that nothing maintains.
- Leave a bash forwarder at the old path for a transition. It would let a loop in progress finish, which a restart also does; it adds a file to delete later.

### D6. One more runtime warning in the project installer

The warning chain in `scripts/skills/install.sh` gains a branch: `~/.config/wk-workflow/handoff/handoff-route` exists and `handoff-write` beside it does not. The message says the runtime's prompts name a writer this project no longer ships and gives `bash <source>/scripts/handoff/install.sh`. No runtime installed stays a silent, supported state.

### D7. Tests: the existing black-box cases are the port's acceptance

- `tests/handoff/handoffcases.py`: `WRITE` points to `scripts/handoff/handoff-write`. `run_write` and every case that uses it are otherwise untouched. `design_project` stops copying the skill's `scripts` into the checkout.
- Red for the port: the entry link `scripts/handoff/handoff-write` is added first, with `write` not yet registered. The writer cases then start the command and fail on their own assertions, because it exits 1 with `handoff: unknown command "write"` and writes nothing. Repointing `WRITE` at a path that does not exist is not a Red: `subprocess.run` raises `FileNotFoundError` before any assertion. Green keeps the same assertions.
- `test_write_cases.py` and `test_install_cases.py` read records and the example files with `kvfile.load` instead of sourcing `kv.sh`.
- `test_kv_cases.py`: the cases that run `kv_get` are deleted with `kv.sh`, and so is the file if nothing else remains; `test_kvfile.py` already covers the Python reader. The fixtures under `tests/handoff/kv-fixtures/` stay only if `test_kvfile.py` reads them.
- Prompt and message cases (`test_prompts.py`, `test_start_cases.py`, `test_route_cases.py`, `test_route_cmd.py`) assert the path the runtime renders, so their expected string becomes the repository entry's path. `test_design_cases.py`'s "broken writer in the checkout" case has no subject any more, because design start no longer runs a project file. It is deleted and replaced by a case that design start succeeds in a checkout with no skill script. The existing contract still holds (a design start that fails before the round 1 record exists removes the `loop.yaml` it wrote, opens no reviewer, and can be run again). The pair of cases is kept with a failure the writer itself still makes: a stray `99-review.yaml` in the change directory, with no `loop.yaml`, passes design start's checks and makes the writer refuse (the loop already holds 99 records). First case: design start fails with the writer's reason, removes the `loop.yaml` it wrote, keeps the stray file, and opens no reviewer. Second case: with the stray file deleted, design start writes `01-implement.yaml` with `round: 1`.
- `test_skill_cases.py` and `test_install_cases.py`: the assertion that the installed skill has an executable `handoff-write` becomes that it has none; `test_hookinstall_cases.py` asserts the runtime installer puts `handoff-write` in the runtime directory.
- `tests/installer/test_retired_cleanup.py`: a case for the four paths, modified and unmodified, and for a kept `handoff-author`.
- Unit boundary: `write.py` gets no separate unit suite. Its behavior is argument-in, file-out, and the black-box cases cover it through the entry, including the Pi cases with the fake `pi` on `PATH`.
- Not automated: running the command from inside each tool's own sandbox. Acceptance steps are in `tasks.md` group 5, with expected results written before implementation.

## Risks / Trade-offs

- [A loop in progress was told the old path, and the project installer removes that file] → The installer already warns about loops in progress; finish or restart the loop. Upgrade order is runtime first, then projects.
- [Project skills upgraded while the runtime is old] → D6's warning. Until the runtime is reinstalled, a new loop's roles are told a path that no longer exists and their writer call fails visibly.
- [A tool's sandbox or permission prompt treats the new absolute path differently] → Codex is confirmed. Claude Code, Pi and Antigravity are checked by the acceptance steps; a permission prompt on the first call is the same class of stop as today's folder-trust prompt and is answered once.
- [Prompts now contain the user's home path] → Routing messages already contain absolute worktree paths; records and reports are unaffected.
- [`rename-handoff-role-to-set` edits the same entry list in `install.sh` and `cli.py`] → Small textual conflicts for whichever lands second.
- [The writer cannot be used on a machine without the runtime] → Accepted: nothing reads a record there. The skill says to stop and report.
- [Two roles write at the same moment and take the same next number] → Records with different role names, or in different worktrees, can both be written with one number. Unchanged from the bash writer; a loop runs one role at a time. No lock is added.
- [In design start, the write fails and then the rollback fails too] → Part of the loop's files can remain. `handoff-cleanup <change-id> --abandon` removes them while `loop.yaml` is among them; when only other files remain, that command finds no loop and the files under `.agent-handoff/<change-id>/` are deleted by hand. No marker is added.

## Migration Plan

1. `bash scripts/handoff/install.sh` on the machine (installs `handoff-write` and the new prompts).
2. `bash scripts/skills/install.sh` in each project (removes the earlier copies, installs the new `SKILL.md`).
3. Loops in progress: finish them before step 2, or end them with `handoff-cleanup <change-id> --abandon` and start again.

Rollback: reinstall both layers from the previous commit, then delete `~/.config/wk-workflow/handoff/handoff-write`. The earlier runtime installer does not know that entry and leaves it in place; left there, it would answer `unknown command` and would hide D6's warning the next time the project skills are upgraded first. The bash writer returns with the skill.
