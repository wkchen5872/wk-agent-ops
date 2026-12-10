---
type: Reference
title: wk-agent-ops Coding Conventions
description: Conventions for Bash, Python, installers, hooks, workflows, and skill design and testing.
tags: [conventions, bash, hooks, installers, skills]
generated: { by: Codex/GPT-6, at: "2026-12-07T14:25:23+08:00" }
---

# 📝 wk-agent-ops Coding Conventions

These conventions apply to this repository's Bash and Python code, installers, hooks, workflows, and skills.

---

## 1. Bash Script Standards

Every script must start with:
```bash
#!/usr/bin/env bash
set -euo pipefail
```

**Why `set -euo pipefail`:**
- `-e`: exit on any error
- `-u`: error on unbound variable (use `${VAR:-default}` or `${ARR[@]+"${ARR[@]}"}` for empty arrays)
- `-o pipefail`: catch failures in piped commands

**Root detection:**
```bash
PROJECT_ROOT="$(git rev-parse --show-toplevel)"
SOURCE_REPO="$(cd "$(dirname "$0")/../.." && pwd)"  # for install.sh-style scripts
```

---

## 2. Naming Conventions

| Type | Convention | Example |
|------|-----------|---------|
| Script files | `kebab-case.sh` | `opsx-branch.sh` |
| Local variables | `snake_case` | `target_dir` |
| Constants / env | `UPPER_SNAKE_CASE` | `PROJECT_ROOT`, `NOTIFY_LEVEL` |
| Directories (template) | `kebab-case` | `pre-commit-quality-gate` |
| OpenSpec change IDs | `kebab-case` | `tdd-enforcement-gate` |

---

## 3. Hook Script Patterns

*For the definitive technical specifications, see:*
- [Provider Hook Integrations](/docs/hooks/index.md)
- [Claude Code](/docs/hooks/claude-hooks.md)
- [Codex](/docs/hooks/codex-hooks.md)
- [Antigravity](/docs/hooks/antigravity-hooks.md)
- [GitHub Copilot CLI](/docs/hooks/copilot-hooks.md)

### Background hooks (notification, logging) — Silent Fail
```bash
# MUST exit 0 even on failure — never block the AI CLI main flow
some_command || true
exit 0
```

### Gate hooks (pre-commit) — Intentional Fail
```bash
# MUST exit 1 to block commit on failure
if [[ $tests_failed -eq 1 ]]; then
    echo "❌ Tests failed." >&2
    exit 1
fi
```

### Tool detection (multi-tool compatibility)
```bash
# Prefer a normalized payload cwd; use Provider env vars only as fallbacks.
PROJECT_DIR="${PAYLOAD_CWD:-${CLAUDE_PROJECT_DIR:-${PWD}}}"
```

---

## 4. Install Script Patterns

**Idempotency** — running install.sh twice must produce the same result:
```bash
# Always safe: rsync overwrites with identical content
rsync -a --itemize-changes "$SRC/" "$DST/"

# Seed (no-overwrite): only on first install (AGENTS.md, project-fill docs)
if [[ ! -f "$TARGET/AGENTS.md" ]]; then
    cp "$COMMON/AGENTS.md" "$TARGET/AGENTS.md"
fi

# Seed docs via rsync flag; managed docs (shared standards) are overwritten separately
rsync -a --ignore-existing "$COMMON/docs/" "$TARGET/docs/"
```

**Exit status of the project installer** — `1` means the installation failed. `2` means everything was installed
but the handoff configuration needs attention (`handoff-doctor --config` printed a `fail config` line, or could not
run). Both at once is `1`. The installer relays the runtime's check; it does not compare the user's files itself.

**Empty array guard** (required when using `set -u`):
```bash
# ❌ Fails with set -u when array is empty
for item in "${MY_ARRAY[@]}"; do ...

# ✓ Safe with set -u
for item in "${MY_ARRAY[@]+"${MY_ARRAY[@]}"}"; do ...
```

---

## 5. Prohibited Patterns

- ❌ **No hardcoded absolute paths** — use `PROJECT_ROOT`, `SOURCE_REPO`, or relative paths
- ❌ **No direct edits to `.claude/`, `.agents/`** — these are install targets; edit `template/` instead
- ❌ **No modifying third-party skills** — put overrides in `template/common/.claude/rules/`
- ❌ **No `echo` to stdout in background hooks** — use log files or stderr only
- ❌ **No `curl` or network calls in pre-commit hooks** — hooks must be fast and offline

---

## 6. Output / UX Conventions

Use consistent emoji prefixes for terminal output:

| Prefix | Meaning |
|--------|---------|
| `✓` | Success |
| `❌` | Failure / blocked |
| `⚠️` | Warning (non-blocking) |
| `ℹ️` | Informational / skipped |
| `🔧` | Installing / configuring |
| `🧪` | Running tests |

Error messages go to **stderr** (`>&2`); status/progress goes to **stdout**.

---

## 7. Skill Design and Tests

Use these rules when creating or updating skills maintained here, including project skills in
`template/common/skills/` and user-level skills in `template/user/`.

1. **Describe when to use the skill.** In `description`, name the request it handles and the
   result it produces. When two skills serve similar requests, give the distinction that lets
   the agent choose, such as reviewing a plan before implementation or checking the finished work.
2. **Keep the common path easy to follow.** Put the inputs, usual steps, necessary stop conditions,
   and expected output in `SKILL.md`. Link a longer procedure where the agent decides whether it
   applies, and state when to read it. For example, chat-only review can skip PR publication
   instructions. Keep short exceptions beside their step. A simple skill can fit in one file.
3. **Give each instruction a reason.** Add a rule when a user requirement, known tool limitation,
   or observed failure changes what the agent should do. Put a gotcha at the decision it affects
   and say what to do when it occurs.
4. **Choose the form that fits the work.** Use a template for a fixed output format. Reuse a
   script for repeatable, error-prone operations. Describe the evidence the agent needs for
   judgment calls. When one step depends on another, state which result allows it to proceed.
5. **Verify the scenario that changed.** For a trigger change, check which skill a representative
   request selects. For conditional loading, check which files the agent reads on the common path.
   For delivery, inspect the actual destination and output. Use the verification methods below.

When reviewing an edit, ask which request needs the new instruction, what extra material a
routine run will read, and which observable result shows the change works.

### Verification

A skill holds three kinds of content. Each is verified its own way:

| Content | Verified by |
|---------|-------------|
| Scripts shipped with the skill (`scripts/`) | Ordinary tests that run the script and check its output |
| Structure — frontmatter, links to existing reference files, blocks that must stay byte-identical across skills, installation | Static checks in `tests/test_*.sh` |
| Instructions the agent follows | Run a real agent in a disposable drill worktree and check the result. See the [acceptance runbook](../tests/acceptance/README.md). |

Rules for a new skill and for any change to an existing one:

- ❌ **No new wording assertions** — a test must not check that a skill, reference, diagram, or doc
  contains (or lacks) a phrase. Such a check proves the sentence is there, not that an agent follows it.
- **One exception:** the text is a command that will be executed, and the same test file runs that
  command for real (as `tests/repo/test_repo_pr_publication.py` does).
- Write acceptance cases for common situations affected by a skill change. Run only the affected skills' cases and check the resulting commits, files, Issues, or PRs. Record results in the Work Item or PR.
- Existing wording assertions are not cleaned up in advance. When a skill change breaks one,
  **delete the broken assertion; do not rewrite it** to match the new wording.

Background and the measurements behind this rule: Issue #25.

---

## 8. Python

These rules apply to `scripts/agent/agent_runtime/`, `scripts/handoff/handoff_runtime/`, `scripts/notify/notify_runtime/`, and their tests.

### Compatibility and dependencies

- **Support Python 3.9 and later**, including Python 3.9.6. Start files that use type annotations with
  `from __future__ import annotations`. Avoid `match` (3.10), `tomllib` (3.11), and `X | Y` types evaluated at runtime.
- **Use the standard library for runtime code.** Runtime packages require no third-party Python packages or `pip install` step.

### Runtime boundaries

- **Handoff.** The CLI dispatches to `commands/`, which use `route`, `worktree`, `checks`, `prompts`, `hosts/`,
  and `harness`/`pi`. `model` uses `kvfile`. Keep `proc`, `git`, and host imports out of `model`, `kvfile`,
  `route`, and `prompts`. Hosts and harnesses do not import `commands`. Commands and runtime modules use
  `proc`, `git`, and `notify` for process execution, Git, and notifications.
- **Handoff loop files.** In [`worktree.py`](../scripts/handoff/handoff_runtime/worktree.py), use `change_dir()`
  to build the loop directory, `loop_yaml()` to locate `loop.yaml`, and `load_loop()` to read it.
- **Agent.** `handoff_runtime` can import `proc`, `git`, and `agents` from `agent_runtime`. Keep imports of
  `handoff_runtime` out of `agent_runtime`. Within `agent_runtime`, `start` uses `hosts/`, `settings`, and `branch`.
  The lower-level modules are `agents` and `git`, with `git` using `proc`. `agents`, `branch`, and `hosts.detect` run no CLI.
- **Notify.** The CLI calls the menu, host, deployment, and Telegram modules, which use config, JSON file handling, or `proc`.

### CLI execution and errors

- **Invoke external CLIs through `proc.run`.** Test these calls with a fake executable on `PATH`.
- **Use the package's error type.** Notify handles `NotifyError` at the `setup.py` CLI boundary. Handoff's `cli.main`
  prints `HandoffError` as `handoff-<cmd>: <message>` on stderr and exits with status 1. Preserve the exact text of
  messages ported from Bash. `agent-start` prints `AgentError` as `agent-start: <message>` on stderr and exits with status 1.

### Removing a configuration setting

- A setting the loop still works without: when it stops being used, add a row to `model.UNUSED_SETTINGS` with the
  release that added it. The runtime ignores it and `handoff-doctor` prints a `warn config` line. In the next release,
  remove the row and refuse the setting.
- A setting whose value must move elsewhere (for example `max_rounds` to a stage's `max_round`): refuse it right
  away, naming the new place. Ignoring it would change the loop's behaviour without telling the user.

### Running checks

- **Run Python checks with `python3 -I -B`.** `-I` isolates imports from the working directory, user site-packages, and
  `PYTHON*` variables. `-B` prevents writes to `__pycache__`. The caller adds the runtime directory to `sys.path` as needed.
  The user-facing `scripts/notify/telegram/setup.py` also works with `python3 .../setup.py` directly. It checks the Python
  version before importing its package and disables bytecode writes.
- **Keep feature tests in `tests/<feature>/`.** Use `test_all.py` as the suite entry point. From the repository root, run
  `python3 -I -B tests/notify/test_all.py` or `python3 -I -B tests/handoff/test_all.py`. For Handoff, append `unit` to run
  runtime unit tests or a section name such as `route` to run that section.
- **Lint with Ruff.** `tests/run_all.sh` calls `tests/test_python_lint.sh`, which runs `ruff check` with the rules in
  `pyproject.toml` (`F`, `E9`, target Python 3.9). Install the development tool with `uv tool install ruff`.
