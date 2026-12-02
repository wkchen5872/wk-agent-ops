---
name: change-impl-review
description: >
  Review or re-review the finished implementation of one OpenSpec Change
  against its requirements and for defects.
license: MIT
compatibility: "Requires Git and the openspec CLI. Active Changes require openspec-verify-change."
metadata:
  author: wkchen
  version: "1.2"
---

# Change Impl Review

Run one implementation-review round. Use `change-design-review` for planning
before implementation. Open the [flow diagram](references/implementation-review-flow.svg) for a visual overview.
Read only the procedures reached in this round.
For a separate publication request, read [saved report publication](references/publish-saved-report.md) before any review steps.

## Step 1 — Select the Change and fix the version

| Input | Default |
| --- | --- |
| Change | The sole active Change or the Change on its own `feature/<change-id>` branch. Ask if neither rule resolves it. |
| Version | The current worktree. Record a snapshot when reviewing uncommitted content. |
| PR | None. Outside a loop, a specified PR supplies both the version and a report destination. |
| Report location | None. |
| Identifier of a separate receiving session | None. |
| Previous report for re-review | The previous round in this conversation. |

Use a named Change as given. When unnamed, use `openspec list --json` or the
Change's own branch to resolve it. Ask which Change to review if unresolved,
including when given only an Issue or PR. Never infer the Change from posts or
files on an Issue, PR, or Work Item. Use only the sources and destinations in
the request. Do not discover or create a PR, Issue, Work Item, or session for
the review or delivery.

During version selection, open only the matching version procedure.
Leave the checklist and delivery procedures unopened until the version is fixed.

1. When the instruction declares a loop round, read [handoff version](references/handoff-version.md).
   This path takes precedence even when the instruction names a PR.
2. Outside a loop, read [PR version](references/pr-version.md) when the request specifies a PR.
   Resolve version conflicts and check any expected head there before proceeding.
   On an expected-head mismatch, end the round with a reply to the caller only.
3. Read [snapshot](references/snapshot.md) when the request selects uncommitted content or defaults to a dirty worktree.
4. For a commit review, resolve the requested commit or `HEAD` to its full SHA.
   Use a clean checkout at that SHA. If the current checkout cannot be used,
   use a safe isolated checkout at that SHA or report the missing prerequisite
   as `blocked`. Preserve the user's working files and Git state.

Before checking, announce the Change and how selected, implementation phase,
reviewed version, any PR used, and the report destinations. Proceed when the
target is clear. Record the reviewing Skill source separately from the reviewed
product. Use its commit when known and file fingerprints for uncommitted sources.

When re-reviewing, read [re-review](references/re-review.md) after fixing the version.
On a first review, form your own view before reading other reviewers'
unconfirmed findings. If you compare views afterward, state any differences.

## Step 2 — Run the gates in order

Read the [checklist](references/checklist.md) for the checks, stop conditions,
and verdict. Resolve active or archived location at the reviewed version.
Before completeness passes, execute no required test or probe. This includes
per-revision commands such as `git diff --check`, even during version setup.

1. Check completeness. Record the Change source and the evidence.
2. If completeness passes, run the required tests, including checks required
   on every reviewed revision.
3. If the required tests pass, apply the five probing methods to the changed
   behaviour. Use the same order and fresh evidence where required on a re-review.

Report all gates and methods, including checks skipped because an earlier gate
stopped the round. Apply the checklist to deferred final acceptance and design
gaps. An Accepted finding that still needs work belongs in an OpenSpec task or
the project's formal risk record.

## Step 3 — Report and deliver

Use the same review reply layout in chat, in a saved report, and on a PR.
Read [report examples](references/examples.md) if you need a model for the applicable report.

- **Review** records the Change and scope, followed by `reviewed-head`,
  `review-id`, `phase: implementation`, and `result`. For a snapshot,
  record its baseline and fingerprints. Use the identity rules below.
- **Findings** use stable IDs. For each class of defect, list every affected
  location you found with evidence and a checklist of expected results. Give
  replacement text or code only when evaluated against every cited counterexample.
- **Verification** records what ran, the results and any limits. List each task
  pending final acceptance with its reason, or state that there are none.
- **Next actions** identify who acts next and on what condition. Name any
  remaining approval, merge, deployment, acceptance or closure relevant to a pass.

End the report with the unchanged output of the installed
`repo-pr/scripts/trailer`. Pass the writing agent's own tool and full model ID
known at write time, with the launcher model as a fallback. Omit `--model` if
unknown. Pass `--model ""` when disclosure is restricted to suppress Pi's
fallback. Report an omitted model line. Exclude Handoff and Author sections
and native Session IDs.

If you recorded a snapshot, follow its recheck instructions before finalizing.
Keep the draft in memory. When ready to deliver, open the requested delivery
procedure before writing any report content to disk, including temporary files.

- When the round is a loop, read [handoff delivery](references/handoff-delivery.md).
- Outside a loop, if the report is for this conversation only or no other
  destination is given, return the complete report in the current reply. Both
  “只在本 session 回覆” and “只在本對話回覆” select this path. Skip all delivery
  references, file writes, and session tools on this path.
- Outside a loop, read [PR publication](references/pr-publication.md) when the request specifies a PR.
- Outside a loop, read [file and session delivery](references/delivery.md) only when the request supplies a report path, a Work Item destination, or the identifier of a separate receiving session.

State the result at each requested destination separately from the technical
verdict. If delivery fails or cannot be confirmed, give the cause and return the
complete report in the reply. Keep to the requested destinations.

End after one round. Leave the reviewed product, Git history, and PR or Issue
state intact. Use `repo-pr` only for an authorized reply. A new head needs a new
invocation, and an unchanged dispute with no new evidence goes to the user as
`blocked`. Label simulations as such.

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
