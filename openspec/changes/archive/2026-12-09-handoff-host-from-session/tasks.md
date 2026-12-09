# Tasks

Run `python3 -I -B tests/handoff/test_all.py <section>` for each task, and the whole `tests/handoff/` suite at each task boundary. Cases assert the `host` in `loop.yaml` and the fake host CLI that was called.

This change edits the handoff loop's own runtime. Do not run `scripts/handoff/install.sh`, and do not reinstall the handoff runtime any other way, while a loop is implementing or reviewing this change: the installed runtime is the one running that loop, and the new one refuses the top-level `host` a local `roles.yaml` may still have. The tests run the runtime from the repository. Installing the new runtime is the user's step after the merge (design, Migration Plan).

## 1. Host from the session

- [x] 1.1 A role with no `host` takes the host of the session running `handoff-start`; with no session host the start stops and names `--host`. Remove the `xirp` default from `RoleTemplate`.
  - 測試要求: Red first. Cases: started under Xirp, Herdr app, and herdr environment variables with no `host` in any file; a plain terminal stops with nothing opened and no `loop.yaml`. Give existing cases that relied on the `xirp` default an explicit host.
- [x] 1.2 Refuse a top-level `host` in `roles.yaml` before anything opens, for `handoff-start` and `handoff-doctor`.
  - 測試要求: Red first. Case: a top-level `host` exits non-zero and opens nothing; doctor prints a `fail` line.

## 2. Explicit hosts

- [x] 2.1 `handoff-start --host` for a loop, a task loop, and a design review loop; the starter stays the session running the command.
  - 測試要求: Red first. Cases: the option over a role's `host`; an unknown value refused; the starter recorded on the session's host; a plain terminal with `--host xirp` starts.
- [x] 2.2 A workflow's `host` in `workflows.yaml`, over a role's `host` and under `--host`; refused on a stage and for an unknown value.
  - 測試要求: Red first. Cases: workflow over role; `--host` over workflow; `host` on a stage refused; unknown value refused; doctor gives the same `fail` line.
- [x] 2.3 `handoff-start --role` takes `--host`, then the role's `host`, then the session's host, and stops with none.
  - 測試要求: Red first. Cases: the three sources in order, and the stop in a plain terminal.

## 3. Later commands

- [x] 3.1 `handoff-set` gives a replaced role the host its stage already has in `loop.yaml`, and never the session's. `loop.yaml` records no host for the loop as a whole.
  - 測試要求: Red first. Cases: a replacement run under another host's environment variables, in a loop started with and without `--host`.
- [x] 3.2 `handoff-doctor` checks the hosts a start would use, accepts `--host`, refuses it with a change ID, and prints `fail host` when no host can be decided. The Antigravity check uses the decided host.
  - 測試要求: Red first. Cases: doctor under Herdr app variables; `--host xirp`; a plain terminal; a change ID with recorded hosts; an `agy` role started under Xirp.
- [x] 3.3 Rerunning `handoff-start` for a loop or task loop whose implementer waits at a dialog resumes it on the host and pane recorded in `loop.yaml`, before any host of this run is decided or checked: from a plain terminal, or from a session on another host (codex-handoff-host-from-session-r02/F-01).
  - 測試要求: Red first. Cases: a loop and a task loop started with `--host herdr` from a plain terminal, stopped at a dialog, rerun with the command they name: the prompt goes to the kept pane and no new pane opens; the loop rerun from a Xirp session whose Xirp has no project for the repository resumes the same way, with no Xirp session opened.
- [x] 3.4 A `design_review` section no stage of the loop uses does not stop an implementation loop when it has no host; `handoff-doctor` still reports it as `fail host` (codex-handoff-host-from-session-r02/F-02).
  - 測試要求: Red first. Case: the three stage roles set `host: xirp`, `design_review` sets none, started from a plain terminal.

## 4. Examples and documents

- [x] 4.1 Remove the top-level `host` from `template/common/skills/agent-handoff/roles.example.yaml`, describe the order there and in `workflows.example.yaml`, and run `scripts/skills/install.sh`.
  - 測試要求: `python3 -I -B tests/installer/test_all.py installed_sync` and the test that compares the built-in workflows with the example file pass.
- [x] 4.2 Update `docs/agent-handoff/README.md`, `configure.md`, `hosts.md`, and `scripts/handoff/README.md`: the order, `--host`, the workflow's `host`, the removed top-level `host`, and the plain-terminal stop. Remove the 規劃中 line from `docs/agent-handoff/diagrams/agent-handoff-host-decision.svg` and from the README note that links it.
  - 測試要求: Non-behavioral. Check every link and each command shown against `handoff-start --help` and `handoff-doctor --help`.

## 5. Finish

- [x] 5.1 Run `bash tests/run_all.sh` and the OpenSpec verify stage.
  - 測試要求: All pass, with the output recorded.
