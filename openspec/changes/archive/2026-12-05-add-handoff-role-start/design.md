## Context

`roles.yaml` gives each role one `prompt`. The bundled prompts hold two things in one line: what the role is, and what one loop round asks (`{round}`, `{report}`, `{handoff_write}`, the record to write). `handoff-start` copies the role template, prompt included, into `loop.yaml`; every later step (`open_role`, `handoff-role`, `handoff-finish`, overrides and their skill-call switch) reads that recorded template.

`agent-start` already opens one agent with an explicit tool, model, effort, optional worktree, and first prompt, through the same hosts. It lives in `scripts/agent/agent_runtime/`, which the handoff installer already installs.

The user chose to split the text in two so the built-in roles can be started alone.

## Goals / Non-Goals

**Goals:**

- A role can be started alone: `handoff-start [<branch>] --role <role> [--prompt <text>]`.
- A role's standing duties live in `instructions`; a loop round's task lives with the workflow stage.
- Built-in role names are nouns: `engineer`, `reviewer`, `closer`.
- A loop from the example files sends each role the same task text as today.

**Non-Goals:**

- Renaming stages, record names (`NN-implement.yaml`), `--impl`/`--review`, or `handoff-role`.
- Accepting old and new spellings side by side.
- Session names, hooks, or records for a role started alone.
- Workflows without a branch; the design loop as a workflow.

## Decisions

### D1. Where the text lives

| Text | Where | When it is sent |
|---|---|---|
| Standing duties | `roles.yaml` → `<role>.instructions` (optional) | every time the role is opened |
| Task for one round | `workflows.yaml` → `<stage>.prompt` (optional) | when the stage opens its role in a loop |
| Task for one use | `--prompt` | only with `--role` |

A stage without `prompt` uses a built-in constant for that stage (`implement`, `review`, `finish`, and the design review), kept in `prompts.py`. The constants are the task sentences the example roles file has today. A project that wants different task text sets the stage's `prompt` in its `workflows.yaml`.

Alternative considered: keep the task text in `roles.yaml` under a second key. Rejected: the task belongs to the stage, and a role used in two workflows would need two texts.

### D2. Order

- In a loop: stage prompt, then instructions. The stage prompt starts with a skill call (`/openspec-apply-change …`), and a skill call only works at the start of the message.
- With `--role`: instructions, then `--prompt`, as the user decided earlier. Instructions do not start with a skill call.

The two parts are joined with one space, because a `loop.yaml` value is one line.

### D3. Compose once, at the point templates enter the loop

One function in `prompts.py` builds a stage's prompt: the stage's `prompt` or the built-in constant, switched to the role's tool with the existing `retool`, then the instructions. `handoff-start` (and any other place that copies a template from `roles.yaml` into a loop) calls it and writes the result as the recorded template's `prompt`, as today. Nothing after that point changes: overrides, later rounds, `handoff-finish`, and loops already running keep working on the recorded prompt.

Built-in constants are written in Claude Code syntax and switched to the role's tool, so the example roles file no longer carries one prompt per tool.

### D4. `--role` calls `agent-start`

`handoff-start --role` reads the role from `roles.yaml` and calls `agent_runtime.start.main` with `--agent`, `--model` (`<provider>/<model>` for Pi), `--effort`, `--host` (the role's host), `--prompt` (instructions + `--prompt`), and, when a branch is given, the branch with `--worktree`. Branch resolution, worktree reuse, host limits (Xirp needs a prompt and a registered project), and error messages are `agent-start`'s. No handoff state is read or written, so there is nothing to clean up.

Alternative considered: open through the handoff launcher to get the role's session name pattern. Rejected: that launcher needs a loop directory, and the name pattern uses `{change}`.

Before that call, two settings `agent-start` cannot carry are handled here: a role with `profile` is refused (not supported alone), and a Pi role goes through the existing `pi.verify` credential and billing check. Both run before any worktree or session exists.

The branch rule differs by mode. Loop mode keeps `feature/<change-id>` or a change id. With `--role` the argument is any branch `agent-start` resolves, and a missing branch is created, as `agent-start <branch> --worktree` does.

### D5. Role names

Built-in workflows and the example roles file use `engineer`, `reviewer`, `closer`. Stage names stay `implement`, `review`, `finish`, so records, routing, `--impl`/`--review`, and `handoff-role <branch> review` are untouched. `design_review` keeps its name: it is looked up by that name, not through a workflow.

### D6. Old files are refused, not converted

- A role that sets `prompt` is refused, naming `instructions` and the stage `prompt`. The existing `{delivery}` check keeps running first, so its message is unchanged.
- A `roles.yaml` that still has `implement`/`review`/`finish` and no project workflow is refused by the existing "stage names a role that is not defined" check, which names `engineer`.
- `design_review.prompt` is refused too. Its task is built in and cannot be replaced, because the design loop is not a workflow; standing text (scope, what to pay attention to) moves to `design_review.instructions`, which is sent after the built-in task.
- The docs give the three manual steps. No migration script: one file per repository, edited once.

### D7. Bundled instructions

The example `engineer` and `reviewer` get one short `instructions` line: design for common paths; rare races and double failures are recorded as risks, not handled with locks or marks. `closer` and `design_review` get none.

## Risks / Trade-offs

- Every existing `roles.yaml` stops working until edited → the refusal names the key and the fix, `handoff-doctor` shows the same line, and the docs list the steps.
- A project that had customised a role's prompt loses that text unless it is moved to the stage `prompt` → the refusal says so; the old line stays in the user's file until they delete it.
- Placeholders written in `instructions` are filled in a loop but sent as written with `--role` → the example uses none; documented, not checked.
- A custom `design_review.prompt` that changed the task itself (report location, record to write) can no longer be expressed → stated in the docs and the refusal; those parts must match the runtime anyway.
- A role started alone on a host that cannot take the prompt (dialog open, wrong foreground) fails the way `agent-start` fails → the user reruns; nothing is recorded.
- A prompt's leading word is switched to the role's tool only when, after the prefix, it is a plain skill name (lowercase letters, digits, hyphens; no `/` or `.`) → `/tmp/r.md …` stays as written, but a one-segment word such as `/tmp` is still read as a skill call; rare, not checked further.
- `--prompt` takes the next argument as the task text as written; a missing or blank value, or one that is exactly one of handoff-start's own options (`--design`, `--workflow`, `--impl`, `--review`, `--worktree`, `--reviewer-session`, `--role`, `--prompt`, `-h`, `--help`), is refused as missing before any Git or session action. Any other text, including a sentence that starts with an option name, is sent whole, and is passed to `agent-start` as one `--prompt=<text>` argument so a role with or without instructions sends the same text. No further option guessing.
- `--role closer` has no review-passed, `HEAD`, or clean-worktree checks → `handoff-finish` remains the checked way to finish a loop; documented.

## Migration Plan

1. Install the new runtime and skills (`scripts/handoff/install.sh`, `scripts/skills/install.sh`), with no loop running.
2. In each `.agent-handoff/roles.yaml`: rename `implement`/`review`/`finish` to `engineer`/`reviewer`/`closer` (or keep them and name them in a project `workflows.yaml`), delete every `prompt`, and optionally add `instructions`.
3. Custom prompt text goes to the stage's `prompt` in `.agent-handoff/workflows.yaml`. For `design_review` there is no stage: keep only standing text, as `instructions`.
4. Rollback: reinstall the previous runtime and restore the old file.

## Open Questions

None.
