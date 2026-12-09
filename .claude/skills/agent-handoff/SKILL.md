---
name: agent-handoff
description: >
  Write the handoff record ("交件單") that ends an agent's round in a handoff loop (a workflow of
  stages such as implement → review, or any stages a project defines), so the next step can be decided
  by a script instead of by reading the conversation. Use at the end of a stage's round when the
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
  --change <change-id> --role <stage> --status <done|failure|blocked> \
  --head <commit> --note "<one sentence>" [--report <path>]
```

`--role` is the name of your stage in the loop's workflow (`implement`, `review`, `deployment`, `log`, …). In a loop,
every message a role is given ends with this command for its stage, with the change, the stage and (for a gate
stage) the commit handed over already filled in: fill in the status, the note and a gate's report, and run it. When your prompt names the writer by another path, use that path. Run it from inside the
worktree you worked in. It prints the path of the record it wrote; a non-zero exit means
nothing was written — read the message, fix the input, and run it again. A writer that still
asks for `--verdict` is an older runtime: follow its `--help` and tell the user to upgrade it.

When `~/.config/wk-workflow/handoff/handoff-write` does not exist, the handoff runtime is not
installed: write no record and report that to the user. Do not write the file by hand.

## When each stage writes

What a stage records follows from its keys in the workflow, not from its name. The record line in your message
shows which kind of stage you are in.

| Stage | When | `status` |
| --- | --- | --- |
| A gate: the stage sets `failure` (the `review` stage of the example workflows) | After the verdict is decided and the report is saved in the directory the instruction names (for example `.agent-handoff/<change-id>/reviews/`); a loop review reads and posts to no PR. A gate does not commit: `--head` is the commit handed to it | Passed: `done`. Needs changes: `failure`, and the work goes back to the stage `failure` names. Cannot go on: `blocked`. Pass the saved report with `--report` (a `failure` record needs it). When the report cannot be saved, write no record |
| Any other stage (`implement`, `finish` and most custom stages) | After the round's work passes its checks and is committed locally | `done`; `blocked` when you cannot finish and need the user, including when finishing needs a decision that differs from the approved `design.md`: leave the design unchanged and name the decision in `--note`, because the review checks the code against the design and cannot tell an approved change from your own. Such a stage cannot record `failure` |

For a finish stage held by the example `closer` role: use `done` when the six-step local workflow of
`openspec-commit` completes, including when step 6 is skipped as prescribed; if it stops, use `blocked` and name the
step and reason in `--note`.

## Fields

| Field | Meaning |
| --- | --- |
| `change` | The OpenSpec change ID, or in a task loop (`handoff-start --name`) the loop's name (kebab-case). |
| `round` | Set by the writer: how many records your stage has written in the loop, this one included. |
| `role` | The stage that wrote the record, as the loop's workflow names it; the file is `NN-<stage>.yaml`. |
| `status` | `done`: the round is finished and the work goes to the stage's `next` (or the loop completes when that is `end`). `failure`: the round is finished but did not pass; only a stage that sets `failure` can record it, and the work goes back to that stage with the report. `blocked`: the round cannot go on. A `blocked` record stops automatic routing and no role continues. The user is notified; when the stage has `blocked: starter` (the example workflows do) and the loop has a starter, the session that ran `handoff-start` also gets one report with the note. |
| `head` | For a gate, the commit handed to it; for any other stage, the commit it finished at. The writer stores the full SHA. |
| `report` | Optional for any role, required for `failure`: a file inside this worktree. The writer stores its path relative to the worktree root and refuses a path that leaves the worktree. |
| `note` | Required: one sentence for a human on what the round did, or why it is blocked. |
| `at` | Set by the writer: local time in ISO 8601 with offset. |
| `agent` | Set by the writer inside a Pi session only: `harness: pi`, `provider`, `model`, `effort`, `billing` (`subscription`, `api` or `unknown`) and `session`. |

## Rules

- Commit before a `done` record of a stage that is not a gate: the worktree must be clean at `head`, or the hook
  will refuse the handoff and notify the user. A gate does not commit.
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
