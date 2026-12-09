---
name: agent-handoff
description: >
  Write the handoff record ("交件單") that ends an agent's round in an implement–review–finish
  loop, so the next step can be decided by a script instead of by reading the conversation.
  Use at the end of an implementation round, a review round, or a completion run when the
  Change or task has a loop (`.agent-handoff/<change-id>/loop.yaml`), or whenever the user asks to
  leave a handoff record. Records are written only through the handoff runtime's `handoff-write`.
license: MIT
compatibility: Requires git and the handoff runtime (scripts/handoff/install.sh), which provides handoff-write.
metadata:
  author: wkchen
  version: "1.0"
---

# Agent Handoff

A handoff record tells the next agent — or the hook that routes work — what this round
produced. Write exactly one record at the end of each round, after the work it describes
is committed and, for a review, after the report is saved. Never write the YAML by hand:
run the handoff runtime's writer, which checks every field and numbers the file.

```bash
~/.config/wk-workflow/handoff/handoff-write \
  --change <change-id> --role <implement|review|finish> --status <done|failure|blocked> \
  --head <commit> --note "<one sentence>" [--report <path>]
```

In a loop, every message a role is given ends with this command for its stage, with the change, the role and
(for a review) the reviewed commit already filled in: fill in the status, the note and a review's report, and run
it. When your prompt names the writer by another path, use that path. Run it from inside the
worktree you worked in. It prints the path of the record it wrote; a non-zero exit means
nothing was written — read the message, fix the input, and run it again. A writer that still
asks for `--verdict` is an older runtime: follow its `--help` and tell the user to upgrade it.

When `~/.config/wk-workflow/handoff/handoff-write` does not exist, the handoff runtime is not
installed: write no record and report that to the user. Do not write the file by hand.

## When each role writes

| Role | When | `status` |
| --- | --- | --- |
| `implement` | After the round's changes pass their tests and are committed locally | `done`; `blocked` when you cannot finish and need the user, including when finishing needs a decision that differs from the approved `design.md`: leave the design unchanged and name the decision in `--note`, because the review checks the code against the design and cannot tell an approved change from your own |
| `review` | After the verdict is decided and the report is saved in the directory the instruction names (`.agent-handoff/<change-id>/reviews/`); a loop review reads and posts to no PR | The verdict decides it: `pass` is `done`, `changes-required` is `failure`, `blocked` is `blocked`. Pass the saved report with `--report` (a `failure` record needs it). When the report cannot be saved, write no record |
| `finish` | After the finish work your instructions name (in the example roles, `openspec-commit`) completes or stops | Use `done` when the six-step local workflow completes, including when step 6 is skipped as prescribed. If it stops, use `blocked` and name the step and reason in `--note`. |

## Fields

| Field | Meaning |
| --- | --- |
| `change` | The OpenSpec change ID, or in a task loop (`handoff-start --name`) the loop's name (kebab-case). |
| `round` | Set by the writer: the number of implementation rounds so far. |
| `role` | `implement`, `review`, or `finish`. |
| `status` | `done`: the round is finished and the loop moves on. `failure`: the round is finished but did not pass; only a `review` record can be `failure`, and the implementer gets the report. `blocked`: the round cannot go on. A `blocked` record stops automatic routing and no role continues. The user is notified; when the stage has `blocked: starter` (the example workflows do) and the loop has a starter, the session that ran `handoff-start` also gets one report with the note. |
| `head` | The commit handed over (`implement`), reviewed (`review`), or produced (`finish`). The writer stores the full SHA. |
| `report` | Optional for any role, required for `failure`: a file inside this worktree. The writer stores its path relative to the worktree root and refuses a path that leaves the worktree. |
| `note` | Required: one sentence for a human on what the round did, or why it is blocked. |
| `at` | Set by the writer: local time in ISO 8601 with offset. |
| `agent` | Set by the writer inside a Pi session only: `harness: pi`, `provider`, `model`, `effort`, `billing` (`subscription`, `api` or `unknown`) and `session`. |

## Rules

- Commit before an `implement` record: the worktree must be clean at `head`, or the hook
  will refuse the handoff and notify the user.
- Do not edit, rename, or delete existing records; each round adds a new file.
- Write a `note` that says what this round did or why it stopped, not a placeholder; do not
  restate the review report in it, the next agent reads the report itself.
- Records written before `verdict` was removed are still read; do not rewrite them.
- The `.agent-handoff/` directory is ignored by Git; never force-add it.

## Pi roles

In a Pi session, `handoff-write` adds an `agent` section taken from the Pi runtime
(`PI_PROVIDER`, `PI_MODEL`, `PI_REASONING_LEVEL`, `PI_SESSION_ID`) and from
`pi auth check` (`oauth` is `subscription`, `api_key` is `api`, anything else `unknown`).
No argument sets it. The hook compares it with the role's template and stops the loop on any
difference, so the role session writes its own record — never a subagent, whose values may
differ — and does not switch model, provider or thinking level before writing it.

## Example

```bash
# Implementer, after committing the round:
~/.config/wk-workflow/handoff/handoff-write --change add-export --role implement \
  --status done --head HEAD --note "Add CSV export with tests"

# Reviewer, after saving a changes-required report:
~/.config/wk-workflow/handoff/handoff-write --change add-export --role review \
  --status failure --head HEAD \
  --report .agent-handoff/add-export/reviews/codex-add-export-r01.md --note "Time zone boundary not handled"
```

Resulting record `.agent-handoff/add-export/02-review.yaml`:

```yaml
change: add-export
round: 1
role: review
status: failure
head: 3f2a91c0d4…
report: .agent-handoff/add-export/reviews/codex-add-export-r01.md
note: Time zone boundary not handled
at: 2026-11-20T14:05:00+08:00
```
