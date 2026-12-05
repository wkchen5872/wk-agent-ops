## Why

`handoff-write` and its `kv.sh` reader are the last bash in the handoff loop. They live in the `agent-handoff` skill, while everything that reads their output is the Python runtime, so the record rules (role names, numbering across worktrees, the `key: value` format, the Pi credential check) exist twice and a test suite compares the two parsers key by key. The skill copy is installed per project and the runtime per machine, so the writer and its reader can also be at different versions.

A record has one reader, the runtime's Stop hook. A project with the skill but no runtime has nothing that reads a record, so shipping the writer with the skill protects no working case.

## What Changes

- `handoff-write` becomes a command of the handoff runtime, written in Python and installed by `scripts/handoff/install.sh` at `~/.config/wk-workflow/handoff/handoff-write`. Arguments, validation, messages, exit codes, and the record it writes are unchanged.
- `{handoff_write}` in stage prompts, and the routing and design-loop messages, name the runtime's writer by absolute path instead of `.agents/skills/agent-handoff/scripts/handoff-write`.
- Design start writes the author's round 1 record with the runtime's own writer, so it no longer needs the skill's script in the checkout.
- **BREAKING**: the `agent-handoff` skill ships no scripts. `scripts/handoff-write` and `scripts/kv.sh` are deleted from the template; the project installer removes installed copies under `.claude/skills/agent-handoff/scripts/` and `.agents/skills/agent-handoff/scripts/`, and reports the runtime command as the replacement.
- The project installer warns when the installed runtime has no `handoff-write`, the same way it already warns about an older runtime: loops must not be started until `scripts/handoff/install.sh` is rerun.
- The skill's `SKILL.md` and the documents that show the command give the new path, and say to stop and report when the runtime is not installed.
- `handoff-write` no longer needs `jq`.

Out of scope: any change to the record format or to routing; porting other skill scripts (`trailer`, `resolve-repo`, `select-change`, `archive-change`, `resolve-range`) to Python; `roles.example.yaml` and `workflows.example.yaml`, which stay in the skill.

Acceptance:

- Every case of `tests/handoff/test_write_cases.py` and the Pi record cases pass against the runtime command without changing what they assert.
- A loop run from the built-in workflows completes with no file under any `skills/agent-handoff/scripts/`.
- After the project installer runs on a repository holding the earlier copies, neither `handoff-write` nor `kv.sh` remains under either skill directory.
- The command runs inside the sandboxes of the supported tools: Claude Code, Codex, Pi, and Antigravity CLI. Codex `workspace-write` was confirmed to execute an installed runtime entry outside the worktree during planning; the others are confirmed during implementation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-handoff-records`: the writer is provided by the handoff runtime instead of by the skill; the project installer's upgrade warning also covers a runtime that has no writer.
- `agent-handoff-workflows`: `{handoff_write}` stands for the runtime's writer.
- `install-profile-cli`: the retired entries include the skill's earlier `handoff-write` and `kv.sh` copies.

## Impact

- `scripts/handoff/`: new entry `handoff-write` (a link to `handoff-shim`), `handoff_runtime/commands/write.py`, `cli.py`, `prompts.py` (what `{handoff_write}` becomes), `commands/design.py`, `commands/route.py` and `commands/finish.py` (messages that name the writer), `install.sh` (install the entry), `README.md`.
- `template/common/skills/agent-handoff/`: `scripts/` removed, `SKILL.md` updated; installed copies in `.claude/` and `.agents/` follow through `scripts/skills/install.sh`.
- `scripts/skills/install.sh`: two retired paths per skill directory, and the runtime warning.
- `tests/handoff/`: the writer cases run the runtime entry and read records with `kvfile`; `test_kv_cases.py` loses the bash-against-Python comparison; cases that copy the skill's script into a checkout or assert the old path are updated. `tests/installer/`: a retired-cleanup case.
- `docs/skills/agent-handoff.md`, `docs/agent-handoff/README.md`, root `README.md`, `AGENTS.md`.
- Upgrade order stays runtime first, then project skills. A loop in progress was told the old path and must be finished or restarted, as the installer already warns.
- `rename-handoff-role-to-set` also edits `scripts/handoff/install.sh`, `cli.py`, and the handoff documents; whichever lands second resolves small conflicts in the entry list.
