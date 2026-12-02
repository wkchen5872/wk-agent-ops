---
name: change-impl-review
description: >
  Review a finished implementation of one OpenSpec Change in one bounded round:
  OpenSpec acceptance and code quality together. It fixes the reviewed commit,
  checks active or archived Change completeness, required test evidence and
  five probing methods in order, marks design gaps, and reports pass,
  changes-required or blocked — a pass lists the tasks still pending final
  manual acceptance. The Change, the pull request to read and where the report
  goes all come from the request; it never looks them up. In a handoff loop
  round it saves the report where the instruction says and writes the review
  record, never touching a pull request. Use when the user or a handoff loop
  asks to review, accept, verify or re-review an implementation
  — for example "實作審查 add-export", "驗收 add-export", "review PR #12",
  "複審新版本", "看一下修正好了沒".
license: MIT
compatibility: "Requires git, the openspec CLI and the openspec-verify-change skill. gh or a GitHub MCP only when the request specifies a pull request. Optional: quality review skills such as ponytail-review or code-review, a local session tool such as xirp."
metadata:
  author: wkchen
  version: "1.1"
---

# Change Impl Review

One invocation is one implementation-review round of one OpenSpec Change. This
skill checks completeness against the active or archived Change and evaluates
test and probing evidence. Use `repo-pr reply` for publication. The request
decides what is reviewed and where the report goes. Design review before
implementation is `change-design-review`.

Open [the implementation review flow](references/implementation-review-flow.svg) when you need the whole round at a glance.
Read [references/checklist.md](references/checklist.md) before deciding the result.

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

- **A handoff loop round** — the instruction says it is a loop round and names
  the round and the handed-over commit. Before checking, confirm that this
  worktree's `HEAD` equals that commit and that it has no uncommitted
  non-ignored changes; otherwise the result is `blocked`, with both commits or
  the dirty paths as evidence. The commit is the reviewed version: compute no
  fingerprint of its diff or tree. Never read `.agent-handoff/` files to decide
  whether this is a loop round; the instruction says so.
- **A specified pull request, outside a loop round** — read its base and head,
  the diff, the description, and the implementation, repair and review
  comments. The head read now is the reviewed head; an **expected-head** that
  differs stops the round with the mismatch reported to the caller only —
  never posted to the PR and never notified. Get a checkout at the reviewed
  head — the current one only if it matches and is clean; otherwise an isolated
  context such as a fresh clone in a temp directory. Never stash, reset, discard,
  or commit anyone's work to get there. If no safe matching checkout is
  possible, limit or block the conclusion. Local work that is not in the PR head
  never counts toward its result. When the PR carries planning for several
  Changes and neither the request nor the selection rules name one, ask; when
  one is selected, review it and its real dependencies only — another Change's
  unfinished tasks are not missing implementation, and the report names the
  Changes it left out of scope.
- **A commit, or the current worktree** — a clean checkout at a commit is
  identified by the commit; uncommitted content is a recorded snapshot.

When a request names an archived Change and a PR, use the same PR version and
delivery rules. Resolve the archive only after fixing the reviewed version.
Limit version setup to identifying the target and its evidence. Run required
checks, including per-revision checks, in Step 2 after completeness passes.

### Compare evidence on a re-review

After fixing the requested version B, identify reviewed version A from the
previous report. Compare actual contents between A and B and identify affected
behaviour, including agent instructions. For each prior result, check its
relevant inputs: implementation, tests, configuration, dependencies,
commands, and execution conditions. Use paths, rename detection, and diff
statistics to locate changes. Compare the contents that the check actually reads.
For an archive move, match the old and new artifacts and check whether the
path change affects the check.

Carry forward a prior result when the comparison shows it still applies.
Record A, B, the earlier result, and what the comparison showed for each
reused check. Re-check each existing finding and its affected behaviour on B.
Obtain fresh evidence on B for changed behaviour or when prior evidence is
missing or cannot be compared. Apply the first-round methods to that scope.
Bind the new verdict to B and list reused results
and newly obtained results in Verification.

## Step 2 — Run the checks in order

Run these three in order. Finish the completeness check before running any
required test or probe. If completeness does not pass, end the round and
report all required tests (including per-revision checks) and probes as not
run. If the required tests do not pass, end the round before probing.

1. **Completeness check.** Resolve the named Change in the fixed reviewed
   version. Record which source you used.
   - **Active:** Invoke `openspec-verify-change` through the host's skill
     mechanism and record its original grading. Use its result to map tasks,
     requirements, and scenarios to implementation and acceptance evidence.
     If the skill or its inputs are unavailable, report the missing prerequisite.
   - **Archived:** Locate the unique archive for the exact Change in that
     version, normally `openspec/changes/archive/YYYY-MM-DD-<change-id>/`.
     Read its proposal, delta specs, tasks, and design when part of the Change.
     Compare tasks, requirements, and scenarios directly with implementation
     and acceptance evidence at the same version. Cite the archive path and
     supporting evidence in the report. A checked task is a claim to verify.
   - A demonstrated missing implementation ends the round as
     `changes-required`. If the Change or necessary evidence cannot be
     identified or read, mark the affected scope `blocked` and name the missing
     prerequisite. Apply Step 3 to tasks deferred to final acceptance.
2. **Required tests.** Start only after completeness passes. Run checks the
   project requires per revision on the reviewed version, including commands
   such as `git diff --check` when required. This applies even when their
   inputs match the previous version. For the other required checks, run them
   on a first review and apply [the evidence comparison rules](#compare-evidence-on-a-re-review)
   on a re-review.
   Record the commands, versions, and results. A failing test makes the round
   `changes-required`. When required evidence cannot be obtained, report the
   missing prerequisite and mark the affected scope `blocked`.
3. **Five probing methods.** Apply them to changed behaviour in a first round
   and to scope requiring fresh evidence in a re-review. Report each as
   run with its result, not applicable with the reason, or not run with the
   cause — never passed when not run. Methods 2 and 3 apply in full only to
   behaviour shipped outside this repository, or whose failure could lose or
   alter the user's files, Git history, remotes, permissions or data — judged
   by that effect, not by file type. Elsewhere method 2 stops at inputs
   ordinary use produces, method 3 is not applicable, and a case needing an
   unusual condition that can be undone by hand is a non-blocking suggestion,
   not a finding.
   1. **Running the affected command or tool** — run what the change adds or
      alters and compare the output with the spec. When an agent instruction
      changes affected behaviour, start a real agent session with B's installed
      rule. Trigger the affected scenario and check the observed actions and
      output against the requirement. Record the rule version, input, actions,
      and output. Reading instructions and running ordinary tests can support
      that evidence. Use the session's actual behaviour to decide the result.
   2. **Counterexamples and boundary inputs** — both sides of every boundary,
      the same second, empty, duplicate, oversized and malformed inputs.
   3. **Fault injection** — make a dependency fail before, during and after
      its work; check that the operation stops or recovers.
   4. **Reverting the product** — in a temporary copy, restore the previous
      product files, keep the new tests, and confirm they fail.
   5. **Tracing the callers** — check that every caller and reader of a
      changed interface handles it.

## Step 3 — Final acceptance tasks and design gaps

**Tasks deferred to final acceptance.** A task does not prevent a `pass` when it
meets all three conditions: it needs a person or a real environment; neither
`tasks.md` nor `design.md` states that a later task depends on it; and it is open
for that reason, not because of missing implementation. When every other task
is done, the code is correct and the required tests pass, the verdict is
`pass`, and the report lists each task pending final acceptance, with the reason
it counts as one, for the user to carry out — or states that nothing is pending.
The report never says when completion starts: a handoff loop follows its own
finish trigger. The same pending task in a later round is listed again and does
not decide that round's verdict. When a later task is stated to depend on an
open manual task, the dependent work cannot be accepted before it, and the
verdict is not `pass`. The verifier's grading of an open task is recorded as
given; the verdict follows this rule.

**Design gaps.** A finding whose cause lies in the approved design itself — the
implementation follows a rule exactly as the design states it — is marked as a
design gap and names the design text. A defect where the implementation
departs from a correct design is not a design gap. Whether a design gap is a
detail or a change of direction is the user's decision; the review never sends
the Change back to design review itself.

An Accepted required finding that is not yet handled is linked to the
corresponding OpenSpec task or the project's formal risk record; a report never
replaces the formal to-do or marks the work done.

## Step 4 — A handoff loop round

When the instruction launches this review as a handoff loop round:

- Review the handed-over commit (Step 1). Never query for, read or post to a
  pull request — not even one the instruction names or the branch has open —
  and say in the report that no pull request was used.
- Save the report in the directory the instruction names, as a new file per
  round (for example `<reviewer>-<change-id>-rNN.md`), creating the directory
  when it does not exist.
- Then record the result with the `agent-handoff` skill: `handoff-write --role
  review`, the verdict, the reviewed `head`, and the saved report's path as
  `--report`. A `pass` with tasks pending final acceptance is recorded as
  `verdict: pass`; the saved report lists them.
- When the report cannot be saved, write no review record: say in the reply that
  the write failed and why, and return the complete report there. Never save it
  anywhere else.
- Message no one — not the implementer, not a session named elsewhere: the
  handoff hook routes the record.
- When the instruction gives the previous round's report path, read it and keep
  its finding IDs, re-checking each finding on this version. When the
  instruction says the previous report is unavailable, review the round as a
  first round and say so in the report.

## Step 5 — Deliver

Deliver the report to the destinations the request specified, as the shared
rules say; a loop round delivers as Step 4 says.

**A specified pull request, outside a loop round.** Invoking this review with a
pull request authorizes posting the report for any verdict — `pass`,
`changes-required` or `blocked` — through `repo-pr reply`, using `gh` or a
configured GitHub MCP after its own target and operation checks. Before
posting, read the PR head again: if it moved, keep the report bound to the
reviewed head and mark it **stale** — a note, not a fourth verdict — saying the
new head needs its own round. After posting, **回讀** the stored comment:
parent PR, repository, reviewed head, Review-ID and full content, and note its
URL. Only a match is a confirmed publication. A denial, a timeout, or a failed
or mismatched readback is recorded as publication 「可能已發布／尚未確認」 or
failed — separately from the technical verdict — and reconciled by listing the
PR's comments before any retry; it is never resent blindly, never sent through
another tool after a denial, and never written to an unspecified location as a
substitute. A posted pass never notifies anyone to fix anything.

**Delegated PR reply.** The reply may be delegated to the `repo-pr-agent`
within this round. Pass the full repository and PR target, the report, the
Review-ID, and the reviewed version. The reply ends with the posting agent's
own trailer. The reply counts as a
published review only when the agent reports both `confirmed` and `read-back`.

Use a platform APPROVE or REQUEST_CHANGES only on a separate explicit request
when the account may; an Agent verdict is not a platform approval, and a posted
`pass` says so.

## Later publication of a local report

**Later publication of a local report.** Creating a PR never publishes a
saved report. When the user later asks to post one, read the report and the
confirmed PR, then compare: recompute the snapshot's fingerprints at the PR
head for the same paths (`git show <head>:<path>`), and look for anything the
PR adds beyond them. A matching name or branch proves nothing.

- **Same content** — post through `repo-pr reply` and read it back, keeping
  the original review-id and findings, with `reviewed-head` set to the PR head
  and the original baseline and snapshot digest stated as what was actually
  reviewed. The trailer is the posting session's (`repo-pr`'s shared frame); when a
  session other than the original reviewer posts, it names the saved report as its
  source — a link when it was published, otherwise a local-only record — instead of
  naming an original author.
- **Different content** — name the difference. A verdict for the current head
  needs a new round, with the original finding IDs carried forward;
  a local result never inherits to a different head. Only an explicit request to post
  the historical report posts it, labeled with its original scope and
  snapshot — its `reviewed-head` names the local baseline and says it is not
  the PR head — and never as the current head's verdict.
- **Snapshot unavailable or not comparable** — report the limit; the old report
  does not attest the current head.

## End the round

Report what was reviewed (Change, version, and the Skill source when it is
uncommitted), the verdict, findings by ID, the checks run and not run, the tasks
pending final acceptance, the publication state (confirmed URL, unconfirmed,
failed, or not posted) and the delivery results. Then stop. A re-review is a
new invocation after a new revision or new evidence; a new head never inherits
an old pass, and a repeated dispute with nothing new is `blocked` for human
decision.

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
