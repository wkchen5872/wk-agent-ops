## Context

`handoff-start <branch>` needs an active OpenSpec change on `feature/<change-id>`. The runtime depends on that in four places only: the start checks (`commands/start.py`), the design loop's checks, `handoff-finish` (which archives the change), and `handoff-cleanup` (which removes worktrees and keeps the branch). Records, routing, the round limit, `handoff-set`, and the starter reports use the change id only as the loop's name.

Two loop kinds exist: an implementation loop and a design loop, told apart by `phase` in `loop.yaml`. `--worktree here` already runs an implementation loop in the current checkout, and a workflow may have no finish stage (`move-design-review-to-workflow` D2).

The user decided the scope: Git repository only, one commit per round, the per-round head and clean checks kept, the loop named by a required `--name`, and the task given by `--prompt`.

## Goals / Non-Goals

**Goals:**

- Start an implement–review loop for a task that has no OpenSpec change and no branch of its own.
- Reuse the existing routing, records, round limit, and reports unchanged.

**Non-Goals:**

- A loop outside a Git repository, or one whose rounds do not commit.
- A finish stage for a task loop.
- Stages with other names, or more than two stages.
- Moving the task loop to its own worktree or branch.

## Decisions

### D1 — `--name` starts a task loop

`handoff-start --name <loop-name> --prompt <text> [--workflow <name>] [--impl <override>] [--review <override>] [--reviewer-session <id>]`.

`--name` is what makes it a task loop. The name is kebab-case, as a change id is. `--prompt` is required. A `<branch>` argument, `--worktree`, and `--role` are refused with `--name`.

Alternative considered: `handoff-start` with no branch and a prompt, the name generated. Refused: every later command needs the name, and a generated one has to be looked up.

### D2 — It runs in the current checkout

The loop works in the Git worktree the command runs in, on whatever is checked out there. Nothing is created: no branch, no worktree. The checkout must be clean, and no loop of that name may exist in any worktree of the repository. No OpenSpec change is looked for.

This is `--worktree here` without the branch and change checks; the implementer is a new session opened in that checkout, as in an implementation loop.

### D3 — `loop.yaml` marks the loop and its starting commit

`loop.yaml` records `change: <loop-name>`, `phase: task`, and `base: <HEAD when the loop started>`, with the workflow, the implement and review stages, the starter, and the templates as an implementation loop records them. It records no finish stage, finish section, or finish template, also when the workflow defines one.

The task text is written to `.agent-handoff/<loop-name>/task.md` as given. A file keeps any text intact (quotes, several lines) and both roles read the same one.

`phase` stays the internal mark it already is: `implement` (default), `design`, `task`.

### D4 — The workflow must end at the review

A task loop takes the selected workflow (`--workflow`, else the default). It is refused when the review stage's `next` is `finish`, when the implement role is `starter`, or when the review stage sets `worktree: new`; the message names the reason. The built-in `coding-review-flow` qualifies; `coding-auto-flow` and `design-review-flow` do not.

`finish` would run `openspec-commit`, which needs a change. A separate review worktree is checked out from a commit and does not hold the ignored loop directory with the task.

Because no finish stage is recorded, the existing rules for a workflow without one apply: `handoff-finish` and `handoff-set <name> finish` refuse, and a passing review completes the loop.

### D5 — Built-in prompts for a task loop

A stage that sets no `prompt` gets the task loop's built-in prompt for it, instead of the one calling an OpenSpec skill:

- implement: this is round `{round}` of the loop `{change}`, which belongs to no OpenSpec change; read the task in `.agent-handoff/{change}/task.md` and the review report `{report}` when there is one; commit with `git-commit-writer`, do not push or switch branches; write the record with `{handoff_write}`.
- review: review round `{round}` of the loop `{change}` against the task in `task.md`; the work is the commits after `base` in `.agent-handoff/{change}/loop.yaml` up to `{head}`; save the report under `.agent-handoff/{change}/reviews/`; write the record with `{handoff_write}` and the verdict.

A stage that sets `prompt` is given that prompt as written, with the usual placeholders (`{change}` is the loop name). The messages routing sends to a role that is already open (the next review round, the repair request) get a task-loop wording that names the task file instead of an OpenSpec skill.

No new placeholder is added.

### D6 — Rounds are checked as they are today

Routing is unchanged: a record is handed over only when the checkout is clean and its `HEAD` is the recorded head. So each round ends in a commit. The round limit, `handoff-set <name> implement|review` with an override, `--replace`, or `--max-round`, and the starter reports work as in an implementation loop.

One setting is refused: `handoff-set <name> review --worktree new`, with or without `--replace`, for the reason D4 gives. It is refused before the loop file, a session, or a worktree is touched (codex-task-loop-r01/F-01).

The checks compare commits, not branches. The loop records no branch and does not notice a switch to another branch (codex-task-loop-r01/F-03).

### D7 — Cleanup keeps the checkout

`handoff-cleanup <loop-name>` acts when the loop is complete (a passing review) or with `--abandon`, and the checkout is clean. With `--yes` it archives the records, the reports, and `task.md` to a new `<main worktree>/.agent-handoff/archive/<loop-name>/task-NN/`, closes the sessions the loop opened, and removes a `.pi/settings.json` the loop wrote. It removes no worktree and no branch, also when the checkout is not the main worktree.

A new numbered directory per loop, as for design loops, lets a name be used again without merging archives.

### D8 — A task loop's name starts no other loop

While a task loop of a name exists in any worktree, `handoff-start <that name>` for an OpenSpec change is refused, for an implementation loop and for a design loop alike, before a worktree, loop file, or session is made; the message names the task loop and `handoff-cleanup`. The existing check there stops only for a design loop, and the later checks look at the new worktree only (codex-task-loop-r01/F-02). A change of that name with no loop is not looked at, and resuming an implementer that waits at a dialog is unchanged: that loop is not a task loop.

### D9 — `--prompt` belongs to `--role` or `--name`

`--prompt` without `--role` and without `--name` stays refused; the message names both.

## Risks / Trade-offs

- A loop name equal to a change id that has no loop yet → the task loop starts; the change's loop is refused until the task loop is cleaned up (D8).
- The checkout is switched to another branch during the loop → not detected. A handoff stops only when `HEAD` differs from the recorded head or the checkout is unclean; a branch at the same commit, or a record written after the switch, passes, and later commits land on the other branch. The documentation says not to switch the checkout a task loop uses.
- The task loop works on the user's current branch, so its commits land there → stated in the documentation; use `--role` or a change loop when that is not wanted.
- The task text is only in the ignored loop directory → it is archived by cleanup; a custom stage prompt must point to it itself.
- A workflow written for OpenSpec changes that sets its own stage prompts gives those prompts to a task loop → the user selects a workflow meant for tasks with `--workflow`.
- Two `handoff-start --name` runs of the same name at the same moment can both pass the existence check and each open a session → rare; check the sessions by hand, clean up with `handoff-cleanup <name> --abandon --yes`, and start again (codex-handoff-task-loop-impl-r01).
- Xirp does not delete a session during cleanup → cleanup stops with the loop kept; the rerun archives the records again under the next `task-NN`.
- The built-in review prompt calls no review skill, so the report has no fixed format → acceptable for a first version; a project sets a stage `prompt` to use its own.

## Migration Plan

Nothing to migrate: existing loops and files are not read differently. Rollback is reverting the change; a running task loop is ended with `handoff-cleanup <name> --abandon --yes` first.
