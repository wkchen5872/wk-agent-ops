## 1. Workflow shapes (tests/handoff: workflows section, runtime unit tests)

- [x] 1.1 Tests first: a workflow without `finish` is accepted when `review.next` is `end` and refused when it is `finish`; `implement.role: starter` is accepted without a `starter` role in `roles.yaml`; a starter workflow is refused with a `finish` stage, `review.worktree: new`, `name`/`prompt`/`blocked` on implement, or `prompt`/`max_round` on review; `role: starter` on review is refused; `handoff-doctor` prints the same message. Record the Red run.
- [x] 1.2 `workflows.py`: optional finish, the starter rules, and the built-in `design-review-flow`; `workflows.example.yaml` in `template/common/skills/agent-handoff/` kept equal to the built-in text.
- [x] 1.3 `handoff-finish` and `handoff-set <branch> finish` refuse a loop whose workflow has no finish stage (test first).

## 2. Starting a design loop from a workflow (tests/handoff: design and start sections)

- [x] 2.1 Tests first: move the existing `--design` cases to `--workflow design-review-flow`; add `--design` refused with the new command named; a project workflow with `role: starter`, `max_round: 5`, and another review role starts a design loop from that role, also when `roles.yaml` has no `design_review`, and the start checks run for that role (a failing one refuses before anything is written); a project file without `design-review-flow` gives the unknown-workflow message; `--impl` and `--worktree` are refused with a starter workflow. Record the Red run.
- [x] 2.2 `commands/start.py`: remove `--design`, select the workflow first, and dispatch on the implement role. `commands/design.py`: write `workflow`, the stage keys, `workflow_end`, and the starter into `loop.yaml` with `phase: design`; no `max_rounds`; reviewer template from the review stage's role with the built-in design review prompt.
- [x] 2.3 `--role` no longer lists `--design` among the options it refuses (role-start cases).

## 3. Round limit and messages to the author (tests/handoff: design and set sections)

- [x] 3.1 Tests first: the limit of a design loop comes from the workflow, and the limit notice names `handoff-set`; `handoff-set <change> implement --max-round 5` on a design loop stopped at 3 writes the limit and sends the author the repair request once; a role change and `review --max-round` on a design loop are refused; a pass sends the author one message with `end: starter` and none without `end`; a review stopped at the limit sends the author one message with `blocked: starter` and none with `blocked: user`; routing the same record again sends no second message; a design loop without a recorded starter notifies only the user. Record the Red run.
- [x] 3.2 `commands/role.py`: let `--max-round` through for a design loop. Routing: starter reports for a design loop (a pass counts as completion for the report); remove `DESIGN_MAX_ROUNDS`.
- [x] 3.3 `python3 -I -B tests/handoff/test_all.py` and `bash tests/test_python_lint.sh`.

## 4. Documentation and installed copies

- [x] 4.1 `docs/agent-handoff/` (README, configure, hosts where they name `--design`), `scripts/handoff/README.md`, `docs/skills/agent-handoff.md`, `AGENTS.md`, comments in `roles.example.yaml` and `workflows.example.yaml`: the new command, the optional finish stage, `role: starter`, the copy step for project `workflows.yaml`.
- [x] 4.2 Diagrams under `docs/agent-handoff/diagrams/` that name `--design` or the fixed design limit: update the SVG, render it to PNG in a temporary directory, and look at it (no PNG in the repository).
- [x] 4.3 Run `bash scripts/skills/install.sh` and commit the installed copies with the template.

## 5. Verification

- [x] 5.1 `openspec validate move-design-review-to-workflow --strict` and `bash tests/run_all.sh`.

## 6. Default workflow (codex-move-design-review-to-workflow-r01/F-03, design D9)

- [x] 6.1 Tests first: a workflows file whose `default` names a starter workflow is refused when read, naming the workflow and `--workflow`; `handoff-doctor` prints the same message as a failure; starter-workflow fixtures get an implementation workflow as `default`. Record the Red run under `.agent-handoff/move-design-review-to-workflow/evidence/`.
- [x] 6.2 `workflows.parse` refuses the starter default.
- [x] 6.3 `python3 -I -B tests/handoff/test_all.py` and `openspec validate move-design-review-to-workflow --strict`.
