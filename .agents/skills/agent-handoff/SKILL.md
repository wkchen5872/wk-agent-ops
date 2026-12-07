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
  --change <change-id> --role <implement|review|finish> --status <done|blocked> \
  --head <commit> [--verdict <pass|changes-required|blocked>] [--report <path>] [--note "<one sentence>"]
```

When your prompt names the writer by another path, use that path. Run it from inside the
worktree you worked in. It prints the path of the record it wrote; a non-zero exit means
nothing was written — read the message, fix the input, and run it again.

When `~/.config/wk-workflow/handoff/handoff-write` does not exist, the handoff runtime is not
installed: write no record and report that to the user. Do not write the file by hand.

## When each role writes

| Role | When | `status` |
| --- | --- | --- |
| `implement` | After the round's changes pass their tests and are committed locally | `done`; `blocked` when you cannot finish and need the user, including when finishing needs a decision that differs from the approved `design.md`: leave the design unchanged and name the decision in `--note`, because the review checks the code against the design and cannot tell an approved change from your own |
| `review` | After the verdict is decided and the report is saved in the directory the instruction names (`.agent-handoff/<change-id>/reviews/`); a loop review reads and posts to no PR | `done` when the round reached a verdict; `blocked` when it could not finish and needs the user. When the report cannot be saved, write no record |
| `finish` | After `openspec-commit` completes or stops | Use `done` when the six-step local workflow completes, including when step 6 is skipped as prescribed. If it stops, use `blocked` and name the step and reason in `--note`. |

## Fields

| Field | Meaning |
| --- | --- |
| `change` | The OpenSpec change ID, or in a task loop (`handoff-start --name`) the loop's name (kebab-case). |
| `round` | Set by the writer: the number of implementation rounds so far. |
| `role` | `implement`, `review`, or `finish`. |
| `status` | `done` or `blocked`. A `blocked` record stops automatic routing and no role continues. The user is notified; when the stage has `blocked: starter` (the built-in workflows do) and the loop has a starter, the session that ran `handoff-start` also gets one report with the note. |
| `head` | The commit handed over (`implement`), reviewed (`review`), or produced (`finish`). The writer stores the full SHA. |
| `verdict` | Review only: `pass`, `changes-required`, or `blocked`. Keep the technical verdict even when `status` is `blocked`. |
| `report` | Review only: path of the saved report, relative to the root of this worktree. |
| `note` | One sentence for a human, such as why the record is blocked. |
| `at` | Set by the writer: local time in ISO 8601 with offset. |
| `agent` | Set by the writer inside a Pi session only: `harness: pi`, `provider`, `model`, `effort`, `billing` (`subscription`, `api` or `unknown`) and `session`. |

## Rules

- Commit before an `implement` record: the worktree must be clean at `head`, or the hook
  will refuse the handoff and notify the user.
- Do not edit, rename, or delete existing records; each round adds a new file.
- Do not restate the review report in `note`; the next agent reads the report itself.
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
# Reviewer, after saving its report:
~/.config/wk-workflow/handoff/handoff-write --change add-export --role review \
  --status done --verdict changes-required --head HEAD \
  --report .agent-handoff/add-export/reviews/codex-add-export-r01.md --note "Time zone boundary not handled"
```

Resulting record `.agent-handoff/add-export/02-review.yaml`:

```yaml
change: add-export
round: 1
role: review
status: done
verdict: changes-required
head: 3f2a91c0d4…
report: .agent-handoff/add-export/reviews/codex-add-export-r01.md
note: Time zone boundary not handled
at: 2026-11-20T14:05:00+08:00
```
