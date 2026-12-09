---
name: change-design-review
description: >
  Review or re-review the planning artifacts of one OpenSpec Change before
  implementation. Use for requests to review a Change's design or plan.
license: MIT
compatibility: "Requires Git and the openspec CLI. A specified PR requires gh or a GitHub MCP."
metadata:
  author: wkchen
  version: "1.1"
---

# Change Design Review

Run one design review of the proposal, design, spec deltas, and tasks. Use
`change-impl-review` after implementation. Open the [flow diagram](references/design-review-flow.svg) when you need a visual overview.

Read a procedure only after reaching its trigger. For a first review at a
clean commit with chat delivery, use this file, the checklist in Step 3, and
the report example in Step 5. The links in the other branches are conditional.

## Step 1 — Select the Change and fix the version

Use a named Change as given. Without a name, use `openspec list --json` and
select the Change only when exactly one active Change exists. Otherwise ask
which Change to review, including when the request gives only an Issue or PR.
Use the request to identify sources and destinations. Never infer them from a
branch name, Issue, PR, or Work Item, or discover or create a destination.

1. **Handoff loop.** Use the commit and report destination from the instruction.
   Report that the PR was unused if the instruction names one. Skip all PR access.
2. **Specified PR.** Read [PR version](references/pr-version.md) when the request names a PR outside a loop.
   Resolve version conflicts there. On an `expected-head` mismatch, reply only
   to the caller and end the round before checking the design.
3. **Current worktree.** When no commit was requested, run
   `git status --porcelain=v1 --untracked-files=all`.
   If reviewing changed planning artifacts, read [snapshot](references/snapshot.md) and record it before checks.
   For a clean commit, proceed with its SHA.
4. **Commit.** Resolve the requested commit or `HEAD` to its full SHA and read
   the artifacts at that SHA. Use a safe isolated checkout if needed. Preserve
   the user's working files and Git state. If a matching source cannot be
   obtained, report the limit or block the affected conclusion.

Before checking, announce the Change and how it was selected, the design phase,
the reviewed version, any PR to be used, and the requested destinations. With
no destination, announce delivery in the current reply. Proceed when the target
is clear. Record the reviewing Skill source separately from the reviewed
version. Use its commit when known and file fingerprints for uncommitted source.

## Step 2 — Confirm the inputs

1. Use `openspec status --change <id> --json` to confirm the Change exists.
   Record the artifacts found. Check that `applyRequires` and its artifact
   dependencies are complete.
2. Run `openspec validate <id> --strict` at the fixed version and keep the output.
3. Record task progress as a count once, for example `0/7`.

If any input is missing or invalid, set `blocked`, name the gap or show the
validation error, and go to Step 5. In that case no method is run.

Do not run `openspec-verify-change` or compare implementation with requirements.
Unimplemented tasks are not defects.

## Step 3 — Apply the six methods

Read the [checklist](references/checklist.md) before applying any method. On a first review, apply all six
methods and form your own view before comparing other reviewers' unconfirmed
findings. If views differ, record where.
Read [re-review](references/re-review.md) before applying the methods on a re-review.

Report each method as run with a result, not applicable with a reason, or
not run with the cause. Run an optional quality Skill only when it fits.
Record its use separately. A missing optional Skill blocks nothing.

## Step 4 — Write findings and decide the verdict

Use the checklist's evidence, finding, and verdict criteria. A design `pass`
covers the reviewed planning version. State that implementation still needs the user's instruction.
Report human approval and executed tests only when independently established. An explicit user instruction covering this design revision, direct
or through a traceable handoff, authorizes Apply under `docs/openspec-workflow.md`.

## Step 5 — Deliver and end the round

Use the same review reply layout for every destination.
Read [report examples](references/examples.md) before writing your first full report of the session.

- **Review** records the Change, scope, reviewed version (`reviewed-head`),
  `review-id`, `phase: design`, and `result`. Include snapshot evidence when used.
- **Findings** use the checklist and the stable IDs below.
- **Verification** records the inputs, the task count, each method's result,
  the Skill source, and any limits.
- **Next actions** name who acts next and on what condition. On a pass, identify
  any remaining approval, merge, deployment, acceptance, or closure that applies.

End the report with the unchanged output of the installed
`repo-pr/scripts/trailer`. Pass the writing agent's tool and full model ID
known at write time, with the launcher model as a fallback. Omit `--model` if
unknown. Pass `--model ""` when disclosure is restricted to suppress Pi's
fallback. Report an omitted model line. Exclude Handoff and Author sections
and native Session IDs.

If you recorded a snapshot, follow its recheck instructions before finalizing.
Keep the report in memory until it is ready. Then open only the applicable
delivery procedures.

- When the current conversation is the only destination, return the complete
  report in the current reply. This path needs no delivery procedure.
- Read [PR publication](references/pr-publication.md) when the request names a PR outside a loop.
- Read [file and session delivery](references/delivery.md) for a requested report path, Work Item, or separate session.
  In a handoff loop, use the instruction's report path and write a handoff record only as instructed
  after saving the report: `--report` names it, `--note` gives one sentence, and the verdict is the
  `--status` (`pass` is `done`, `changes-required` is `failure`, `blocked` is `blocked`). If saving fails, return the report in the reply and
  end without a handoff record.

State each delivery result separately from the technical verdict. On failure
or unconfirmed delivery, state the cause and return the complete report in the
reply. Do not resend or substitute a destination.

End after one round. Preserve the reviewed artifacts, Git state, and Issue and
PR state. Use `repo-pr` only for an authorized reply. Leave repairs and further
rounds to a new request. Label simulations as such.

## Review identity

<!-- review-identity:start — keep identical in repo-pr, change-design-review and change-impl-review -->
**Review identity and finding states**

- The verdict (`result`) is `pass`, `changes-required`, or `blocked`. The phase
  is `design` or `implementation`; a review not marked 「設計審查」 is an
  implementation review. Neither is a GitHub event type.
- `review-id` is assigned before posting, as `<reviewer-session-alias>-rNN`, and
  is unique within the PR. It is not a native Session ID and is never derived
  from a report URL that does not exist yet; the URL is added after posting.
- A finding is `<origin-review-id>/F-NN`. Later rounds keep the original ID and
  never renumber it.
- Finding states: `Open` — not yet confirmed; `Accepted` — the problem is real
  and not yet fixed; `Rejected` — evidence shows it does not hold; `Resolved` —
  the reviewer has verified the fix or handling. An implementer's "fixed" is
  not Resolved.
- The review itself, its posting, and any notification are recorded
  separately. A `blocked` result is posted too when authorized; an unknown
  account, version, or tool, or a failed send, is stated as a limit.
<!-- review-identity:end -->
