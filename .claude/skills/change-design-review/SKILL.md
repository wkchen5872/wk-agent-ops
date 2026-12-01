---
name: change-design-review
description: >
  Review the planning artifacts of one OpenSpec Change — proposal, design,
  spec deltas and tasks — before implementation, in one bounded round. It
  confirms the inputs, applies six methods that expose contradictions,
  inconsistent rules, unsafe failure paths, untestable tasks and wrong tool
  assumptions, and reports pass, changes-required or blocked for the reviewed
  version. The Change, the pull request to read and where the report goes all
  come from the request; it never looks them up. A design pass is a technical
  verdict, never human approval. Use when the user asks for a design review or
  a review of a Change's plan — for example "設計審查 add-export", "審查這個
  change 的 design", "複審新的規劃", "design review PR #12".
license: MIT
compatibility: "Requires git and the openspec CLI. gh or a GitHub MCP only when the request specifies a pull request. Optional: quality review skills such as ponytail-review."
metadata:
  author: wkchen
  version: "1.0"
---

# Change Design Review

One invocation is one design-review round of one OpenSpec Change, before it is
implemented. This skill reviews the planning artifacts and writes the report;
the request decides what is reviewed and where the report goes. Implementation
review is `change-impl-review`.

Open [the design review flow](references/design-review-flow.svg) when you need the whole round at a glance.
Read [references/checklist.md](references/checklist.md) for what each method looks for.

<!-- review-common:start — keep identical in change-design-review and change-impl-review -->
## Inputs, sources and destinations

Everything this review reads and every place its report goes come from the
request that started it. The review never looks for a pull request, a Work Item
or a session on its own, and never creates an Issue, pull request or Work Item
to make a review or a delivery possible.

| Input | When the request does not give it |
|---|---|
| Change | Taken only when exactly one active Change exists, or, for an implementation review, when the current branch is the Change's own branch; otherwise ask |
| Version (commit) | The current worktree; uncommitted content is recorded as a snapshot |
| Pull request | No pull request is read and nothing is posted to one |
| Report location (Work Item, directory or file path) | No file is written |
| Session to receive the result | No session is messaged |
| Previous report (re-review) | The previous round in this conversation |

**The Change.** A named Change is reviewed as named; no Issue, pull request or
Work Item is consulted to confirm it. Without a name, take the Change only when
exactly one active Change exists (`openspec list --json`), or — for an
implementation review only — when the current branch is the Change's own branch
(`feature/<change-id>`, as created with the Change), and say in the announcement
which rule chose it. In every other case stop and ask which Change to review
before any check, also when the request gives only an Issue or a pull request.
Never derive the Change from an Issue or pull request post, a title, or a Work
Item, and never read a pull request's References or files to pick one.

**A specified pull request** is both the version and a destination: the review
reads it, reviews its head, and posts its report to it through `repo-pr reply`,
reading the reply back. When the same request also asks to review another
commit, or uncommitted local content, the two do not match: say so and ask which
to review, and check nothing and post nothing until it is answered. An open pull
request the request did not specify is neither read nor posted to. An expected head the request gives for the specified pull request is a condition,
not another version to review: when the pull request's head differs, stop and
report the mismatch to the caller only; nothing is checked, posted or notified.

**Handoff loop rounds.** Every rule about reading, reviewing or posting to a pull request applies only outside a handoff loop round.
A loop round never reads or posts to a pull request, even when its instruction
names one, and its report says that the pull request was not used. Whether a
review is a loop round, the commit it reviews, where its report goes and
whether it writes a handoff record all come from its instruction.

**Other destinations.**

- Work Item or file path: write the report there and nowhere else, and never
  overwrite another reviewer's report. When the directory does not exist yet,
  create it and write only the report file in it — no README, context or
  decisions file; this is not creating a Work Item.
- Session: send the result using the identifier exactly as given, through a
  session tool that accepts that kind of identifier. Never convert it to another
  kind of identifier or pick a different session. Record "sent" separately from
  read or repair started.
- Several destinations: deliver to each and report each result separately.
- None: deliver the complete report in the reply only — no pull request lookup,
  file write or session message.

**After posting to a pull request** with no session to send the result to,
return a transferable message in the reply, so the user can pass it on:

```text
PR: <URL>
Report: <報告 URL>
Reviewed head: <SHA>
Findings: <Finding ID 清單｜none>
Next: <下一步與負責方>
Delivery: <已透過 <工具> 送達 <Session>｜未送達，需由使用者轉交>
```

**A failed delivery** — a write that is denied, times out or cannot be read
back, or a session identifier that no available tool resolves to exactly one
session — is reported with its concrete cause, and the complete report stays in
the reply. Never deliver to a destination the request did not specify as a
substitute, never retry through another channel, and keep the technical verdict
separate from the delivery result. Do not resend: a write that is denied, times
out or does not read back as written is reported as failed or unconfirmed, as
`repo-pr reply` records it.

**Announce before checking.** In two or three lines: the Change and how it was
determined (named, the only active Change, or the branch name), the phase, the
version to review, the pull request it will read if one was specified outside a
loop round, and the destinations for the report — or that the report will be
delivered in the reply only. This is a status line, not an approval gate: when
the target is clear, carry on without waiting.

**Uncommitted content** is reviewed as a recorded snapshot:

- the comparison baseline (`HEAD`, or the base the work starts from);
- the included paths — staged, unstaged and untracked — from
  `git status --porcelain=v1 --untracked-files=all`, limited to this Change's
  work, and the excluded paths named explicitly;
- a fingerprint of every included file and its algorithm, for example SHA-256
  per file plus one digest over the sorted list of `path NUL sha256 LF` lines,
  taken from the working-tree content the checks actually read.

Before the report is finished, take the fingerprints again: content that moved
during the round is named, the snapshot actually checked is stated, and the
moved content is not reported as passed. A clean checkout at a commit is
identified by the commit alone, with no file fingerprint. Record the source of
this skill, and of the `repo-pr` skill it posts through, apart from the
reviewed content: the commit it comes from when known, and a fingerprint of
each file when it is uncommitted. The reviewing skill's source is never the
reviewed content, and a newer source never vouches for an older reviewed
version.

**Findings are written to be fixed in one round.**

1. A finding that is an instance of a class of problem lists every affected
   location the reviewer found for that class, not only the one demonstrated.
2. Its completion criteria are a list the author can check item by item before
   resubmitting, each item naming a location or case and the result expected
   there.
3. Its guidance states the result to reach. It supplies no replacement rule
   text or code unless the report shows that text evaluated against each counterexample the finding raised.

**Verdicts.** `pass` — sufficient evidence for this scope and version and no
blocking finding. `changes-required` — a demonstrated defect, security or data
risk, or unmet requirement. `blocked` — a required check, input or piece of
evidence cannot be obtained, or the same dispute returns with no new evidence.
Style preferences and out-of-scope ideas are non-blocking suggestions.

**Independence.** On a first round, form your own view before reading other
reviewers' unconfirmed reports or findings; compare with them afterwards and
say where the views differ.

**Re-review.** Start from the previous report — the one the request names,
otherwise the previous round in this conversation — and the author's
per-finding replies. Re-check every finding on the new version together with
the behaviour it affects; only that evidence makes it Resolved. Content added
or rewritten since the previous round is reviewed with this phase's
first-round methods, and a defect in it is reported in this round. An input
shown by comparison to be unchanged may reuse its earlier result, with the
comparison stated as the reason. A previous pass never covers changed scope.

**Optional quality skills** — for example `ponytail-review` or `code-review` —
are not a fixed step: run one when it fits the target, record it separately,
and report one not run as not executed. A missing one blocks nothing.

**The report** follows the review reply layout of `repo-pr` ("Reply layouts"),
the same layout whether it is posted, saved or only returned: Review with the
reviewed version, phase, Review-ID and verdict; each finding under its stable
ID; Verification with the checks actually run, their results and what was not
run; Next actions saying who acts next and on what condition — on a `pass`,
also naming any human approval, merge, deployment, acceptance or closure still
to be done, which the verdict does not cover; and the
reviewer's trailer, following `repo-pr`'s "Attribution trailer" for the tool
and model writing now. There is no Handoff, Author or session identifier.
Read [references/examples.md](references/examples.md) before writing a full report
when you have not written one in this session.

**One round.** One invocation is one review round. The review does not change
the reviewed product, stage, commit, push, merge, archive, or close an Issue or
pull request; of `repo-pr` it uses only reply, never create, update or close.
No polling, no automatic re-review, no repair. A replayed or simulated round is
never reported as a real review, post or message.
<!-- review-common:end -->

## Step 1 — Fix the version

- **A specified pull request** — read its base and head, the diff, the
  description, and the design, implementation, repair and review comments; the
  repair replies say what changed since the previous round. The head read now is
  the reviewed version; an **expected-head** that differs stops the round with
  the mismatch reported to the caller only — never posted to the PR and never
  notified. Review the planning artifacts as they are at that head, from a clean
  checkout or an isolated copy such as a detached worktree; never stash, reset,
  discard or commit anyone's work to get there. When no safe matching checkout is
  possible, limit or block the conclusion. When the PR carries planning for
  several Changes, review the selected one. A Change it is stated to depend on
  is read only for the evidence the selected Change needs, such as the
  requirement it relies on; a Change it does not depend on is not reviewed, and
  the report names it as out of scope.
- **A commit** — the request names it, or the clean current checkout is at it.
  The commit identifies the reviewed version.
- **Uncommitted artifacts** — the usual case before planning is committed:
  record the snapshot as described above, with the PR head never involved.

## Step 2 — Confirm the inputs

Before any method, confirm that the Change can be reviewed:

1. `openspec status --change <id> --json` finds the Change, and every artifact
   its schema requires for implementation (`applyRequires`, and the artifacts it
   depends on) is present. Record the artifacts found.
2. `openspec validate <id> --strict` passes. Keep its output as evidence.
3. Record task progress as a count once, for example `0/7`.

When any of these is missing or fails, the verdict is `blocked`: name the
missing artifact or quote the validation output, and no method is run.

Do not run `openspec-verify-change`: its comparison of an implementation against
the requirements belongs to implementation review. A design review does not
compare code with the requirements, and unimplemented tasks are not defects —
they raise no finding.

## Step 3 — Apply the six methods

A first round applies each method to the whole Change; a re-review applies them
to the content added or rewritten since the previous round, as the shared rules
say. Report every method as run with its result, not applicable with the
reason, or not run with the cause. A method that was not run is never reported as passed.

1. **Merged-specification comparison** — in a temporary copy (a detached
   worktree or a copy of `openspec/`), apply the spec deltas to the current
   specifications, for example with `openspec archive <id> --yes` in that copy,
   and read each touched requirement next to the unmodified requirements around
   it. Report contradictions between new and existing text — a delta that
   permits what an unmodified requirement still forbids. The repository's specifications are never modified.
2. **Caller and reader consistency** — for each rule the Change adds or
   changes, list every caller and reader of it: the operations that apply it,
   the scripts and skills that read its output, the docs and tests that restate
   it. Report the ones the design leaves applying a different rule, such as a
   rule stated for create but not for update.
3. **Failure-path walkthrough** — for each operation that writes, walk a
   concurrent write, a partial success, a failed readback and a rerun after each.
   Report any path that loses data, writes twice, or undoes a later legitimate
   state. Not applicable when the Change introduces no write operation.
4. **Adjacent counterexamples** — whenever a defect is shown with one input,
   also evaluate the neighbouring cases: the opposite side of the same
   boundary, the value just outside a window, the same event in the same
   second, the empty and the duplicate case. Report each neighbour that fails in
   the same finding.
5. **Task Red validity** — for each task that lists an expected Red, check
   that the assertion would fail on the current code for the intended reason. An
   assertion that already passes, or would fail only on setup, is not a valid
   Red.
6. **External tool facts** — for each behaviour the design assumes of an
   external tool, CLI or API, check the actual behaviour for the version in use
   (its help output, documentation, or a harmless read-only call) and report a
   mismatch with its source.

Read the [checklist](references/checklist.md) for what each method usually finds. The report states each method's result even when it found nothing.

## Step 4 — Decide the design verdict

The verdict is `pass`, `changes-required` or `blocked` for the reviewed version
of the planning artifacts. A `pass` is a technical verdict only: it is not human design approval, not
permission to implement, and not evidence that any test was executed. The
report says so: implementation still needs the user's instruction.

- **Acceptance gaps.** A required acceptance condition without a defined
  observation window, data source or pass criterion is a concrete acceptance
  gap: name the affected requirement and ask for a specification correction;
  never invent a runtime result.
- **Whether implementation is authorized** is decided by
  `docs/openspec-workflow.md`, not by this review: an explicit user instruction
  covering the Change and its design revision — given directly or through a
  traceable handoff, with or without a published event — authorizes Apply.
- **A published approval record** is read and compared as `repo-pr`'s
  `references/approval-records.md` describes. A date-only `approved_at` is an
  accepted precision and is never given an invented time or replaced with
  `recorded_at`; an unknown human identifier is simply omitted. Repository
  access or a self-declared recorder never authorizes Apply, and no recorder
  qualification is checked. None of this stops the review itself.

Read [references/examples.md](references/examples.md) for a complete design
report: a finding that lists every affected location and checkable completion
criteria.

## Step 5 — Deliver and end the round

Deliver the report to the destinations the request specified, as the shared
rules say, and report each delivery result separately from the verdict. Before
posting to a specified pull request, read its head again: if it moved, keep the
report bound to the reviewed head and mark it **stale** — a note, not a fourth
verdict.

End by stating what was reviewed (Change, version, skill source when it is
uncommitted), the verdict, the findings by ID, each method's result, and the
delivery results. A re-review is a new invocation after the artifacts change.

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
