## Context

A design loop (`handoff-start <change> --design`, `commands/design.py`) is an implement → review loop with three differences from an implementation loop: the implement role is the session running the command (adopted, never opened or closed), there is no finish role, and it runs in the author's checkout without creating a worktree. `loop.yaml` marks it with `phase: design` and a fixed `max_rounds: 3`, without `workflow` or stage keys. The mark is read by routing (message texts, the pass notice), cleanup (archive to `design-NN`, keep the checkout), `handoff-set` and `handoff-finish` (refuse), and doctor.

Workflows (`workflows.py`) accept exactly the stages `implement`, `review`, `finish`. Routing reads stage settings from `loop.yaml` (`stage_<name>.*`) when `workflow` is set. The user decided: only the two additions the design loop needs (optional finish, the starter as the first stage); no free stage names or extra stages.

## Goals / Non-Goals

**Goals:**

- One way to start any loop: `--workflow`. The design loop's round limit, `blocked`, and `end` are workflow settings.
- Routing, cleanup, and messages of a design loop behave as today, except for the round limit's source and the two new messages to the author.

**Non-Goals:**

- Free stage names, more than three stages, or a second review stage.
- A finish stage or a separate review worktree in a starter workflow.
- Changing a design loop's reviewer with `handoff-set`.
- Workflows without a branch (a later change).
- Removing `phase: design` from `loop.yaml` or generalizing the design texts.

## Decisions

### D1: `role: starter` on the implement stage is what makes a design loop

The workflow shape decides the kind of loop; there is no separate `kind` key. `handoff-start` selects the workflow first, then: implement role `starter` → the design start path; otherwise the implementation start path. `starter` is checked before the roles lookup, so it never needs a `roles.yaml` section, and a section with that name is not consulted for the implement stage.

A starter workflow is restricted to what the design loop does today: no `finish` stage, no `review.worktree: new`, no `prompt` or `max_round` on the review stage (D4), and no `name`, `prompt`, or `blocked` on the implement stage (nobody opens the author, and a report to the author about its own record says nothing new).

Alternative: a workflow-level `kind: design`. Rejected: two keys could then disagree, and the reserved role already says who holds the stage.

### D2: The finish stage is optional for every workflow

Without `finish`, `review.next` must be `end`. `loop.yaml` then has no `stage_finish` keys and no finish template; `handoff-finish` and `handoff-set <branch> finish` refuse with "the workflow has no finish stage". This is a rule of its own rather than part of D1 because the user asked for it as such, and it costs one check in each of the two commands.

### D3: `phase: design` stays as the internal mark

The design start path keeps writing `phase: design`, and additionally writes `workflow`, `stage_implement.*`, `stage_review.*`, and `workflow_end` the way the implementation start does. Everything that reads `phase` keeps working unchanged. `max_rounds` is no longer written; routing reads `stage_implement.max_round` because `workflow` is set, and its limit notice already names `handoff-set` for loops with a workflow.

Alternative: derive the phase from the recorded stages. Rejected: more readers to change for no visible gain.

### D4: The review stage's built-in prompt in a starter workflow is the design review task

`compose` already has a `design_review` built-in prompt. The review stage of a starter workflow always uses it: the stage accepts no `prompt`, so the existing rule that the design review task is built in and cannot be replaced stays true, and the later-round messages (design texts chosen by `phase`) always match the first one. The stage accepts no `max_round` either, so an author's `implement`/`done` record is always sent for review, as today (codex-workflow-r01/F-02, F-04). The reviewer's template comes from the review stage's role (`design_review` in the built-in workflow); `--review` overrides it and `--reviewer-session` reuses a session, as today. The rule that the design reviewer shares the author's checkout is kept. The environment checks at start run for that selected role with the override applied, not for a fixed `design_review` (codex-workflow-r01/F-03).

### D5: `--design` is refused with the new command, not kept as an alias

As `--finish` was: `handoff-start` exits non-zero saying `--design` was removed and naming `--workflow design-review-flow`. With a starter workflow, `--impl` and `--worktree` are refused as they were with `--design`.

### D6: The author is the loop's starter

Design start records the author under `starter` and `starter_template` as the implementation start records the session that ran it. The existing starter reports then apply without new rules: `end: starter` sends one message on completion, and a stage's `blocked: starter` sends one when that stage's record makes the loop wait. For this, a passing design review counts as the loop's completion for the starter report; the user's pass notice and its text stay as they are. The built-in `design-review-flow` sets `end: starter` and `blocked: starter` on review. Two existing rules are changed to allow this: the pass requirement (no session is opened and the reviewer is not messaged, but the author may be) and the routing rule that a design loop has no starter (codex-workflow-r01/F-01). A design loop started before this change records no starter and behaves as before.

### D7: `handoff-set --max-round` works on a design loop

`handoff-set` keeps refusing role changes on a design loop but lets `implement --max-round` through to the existing code (`review --max-round` is refused: the stage has no limit), including the resume of a loop stopped at the limit (the stopped review is routed again and the author gets the repair request).

### D8: A project `workflows.yaml` must define `design-review-flow` itself

A project file replaces the built-in workflows entirely; this is not changed. Where a project file lacks it, `--workflow design-review-flow` fails as any unknown workflow does, listing the defined ones. The example file carries the workflow to copy.

### D9: `default` cannot name a starter workflow

A workflows file whose `default` names a workflow with `implement.role: starter` is refused when it is read, naming the workflow and saying a design loop is started with `--workflow`. `handoff-doctor` reads the file the same way, so it reports the same message. This keeps D6's pass notice true: `handoff-start <change-id> --worktree here` without `--workflow` always selects an implementation workflow. The user chose this over a Risk entry or a notice naming the workflow (codex-move-design-review-to-workflow-r01/F-03).

## Risks / Trade-offs

- A design loop started before the upgrade has no `workflow` in `loop.yaml` → it keeps the old reading (`max_rounds`, no `handoff-set --max-round`); nothing migrates it. Finish or abandon such loops, or leave them: they still route.
- A user with a project `workflows.yaml` runs the new command and gets "unknown workflow" → the message lists the defined workflows; the documentation and the example say what to copy.
- The author is working when the pass message arrives → hosts already queue a message to a working agent; a session at a dialog does not get it, and the user's notice is unaffected.
- A starter workflow is always a design review: its review task cannot be changed. Another task with the starter as author needs a later change.

## Migration Plan

1. Install the runtime and the project skill together (`scripts/handoff/install.sh`, `scripts/skills/install.sh`).
2. Projects with their own `.agent-handoff/workflows.yaml`: copy `design-review-flow` from `workflows.example.yaml`.
3. Replace `--design` with `--workflow design-review-flow` in scripts and habits.
