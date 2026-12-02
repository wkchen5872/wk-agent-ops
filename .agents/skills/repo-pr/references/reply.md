# repo-pr — Reply on a PR (`reply`)

Read this file when the operation is `reply`. Target resolution, tool order,
write checks, Steps 1–4, the shared post frame (including "Pause and transfer
summaries"), attribution trailers, and reporting live in [SKILL.md](../SKILL.md).
Commands or MCP calls live in the selected tool reference ([tool-gh.md](tool-gh.md)
or [tool-github-mcp.md](tool-github-mcp.md)).

Read these additional references only when the reply needs them:
- [closing-eligibility.md](closing-eligibility.md) — only for a ready-to-merge Closure
  (re-checking `- Closes #N`) or a post-merge Closure (three-layer reporting). Ordinary
  progress or Changes replies do not need it.
- [approval-records.md](approval-records.md) — only when recording an approval on the PR
  or looking one up.

## Operation: reply

1. Confirm the PR (Step 4) and that the tool can comment. Read the existing
   comments that matter so the reply does not repeat an earlier round.
2. Compose one comment in the shared frame ("Every post" in [SKILL.md](../SKILL.md)): the body, then
   Next actions, then the trailer. The reply does not restate the PR, its
   branch, or its Change, and a relayed report links its source instead of
   naming an author. The body heading is Review or
   Changes by default; the reply types are Review, Changes, progress, or Closure, with Report or Fix when that fits
   better; the frame stays the same. The layouts are below.
   - **Review** — `reviewed-head`, `review-id`, and `result`, a design review
     marked as such, then each finding under its stable ID: the problem and its
     impact in words a reader without the local records understands, the
     location or evidence, and how to tell it is fixed. A re-review lists the
     earlier IDs with their new status. Verification holds the checks actually
     run and the limits; Next actions says who acts next. No findings: `pass`
     for the checked scope and no filler tasks; a design `pass` adds that
     Apply still needs human approval. Required verification unavailable: `blocked`,
     with what is missing and what would unblock it.
   - **Changes** — per finding ID: what changed, the fixing commit, the checks
     actually run and their results, or an evidenced disagreement; whatever is
     still open stays open. Never report a test that was not run, and never mark
     a finding Resolved — that is the reviewer's call after re-checking.
   - **Progress** — what moved since the last reply. When the work pauses or
     changes hands it is the summary that "Pause and transfer summaries" in
     [SKILL.md](../SKILL.md) defines, naming the published head; it links earlier rounds instead of
     reposting every finding.
   - **Closure** (layout below) — when the reviewed head is ready to
     merge, or after a merge the user asks to summarize: Outcome, Delivered,
     Verification, Remaining work, and Next actions pointing at the authorized
     merge or follow-up. It says "ready to merge" until a merge has actually
     happened, records real merge evidence afterwards, and never closes or
     merges anything itself. A ready-to-merge Closure first reads the current
     description and checks every `- Closes #N` line again against "Closing
     eligibility" ([closing-eligibility.md](closing-eligibility.md)). When all still qualify, it says in plain words which Issues
     merging is expected to close — never a keyword form such as `Closes #19`,
     which the platform would act on. When any no longer qualifies, the
     ready-to-merge Closure is not posted: report it, because correcting the
     description is an `update` with its own authorization. A Closure after a
     merge reports in the three layers "Closing eligibility"
     ([closing-eligibility.md](closing-eligibility.md)) defines.
   - Other reports use a fitting heading (Report, Fix) with the same frame.
   - Longer supporting evidence goes in a published document that the reply
     links; never publish local private paths. A checkout that differs from the
     reviewed head is pointed out. Older one-line replies
     (`版本：…。Review-ID：…。結論：…`) stay readable and are not rewritten.
3. Post and verify: run `pr.comment`, then confirm at the level the reply's kind requires.

   | Reply | Confirmation |
   |---|---|
   | Review reply | Read back |
   | Closure | Read back |
   | Approval record | Read back |
   | Changes reply (fix report) | Returned result |
   | Progress reply | Returned result |

   - **Read back** — run `comment.read` on the comment it returned and confirm the
     repository, the parent PR, and the stored content. A returned URL that is
     right but stored content that differs is not confirmed. If the readback
     fails, report the comment as posted but unconfirmed and do not post again.
   - **Returned result** — the tool reported success and the returned URL names the target host, owner, repository, and pull request; report it without reading the comment again.
   - A reply that fits both — for example a fix report that also carries a
     Closure, a Review, or an approval record — is read back: the stricter level applies.
     A reply that cannot be classified as a Changes or progress reply is read
     back too.
   - The result is uncertain when the tool returns no URL, when the URL names another pull request
     or another repository, or when the call times out: re-read the PR's
     comments and compare before any retry, and never resend through another tool.

   Report the comment URL. Earlier comments are never edited or deleted. A reply
   is a conversation comment, not a platform APPROVE or REQUEST_CHANGES.

### Reply layouts

Review reply:

```markdown
## Review

- reviewed-head: <reviewed head SHA>
- review-id: <review-id>
- result: <pass｜changes-required｜blocked>

### <review-id>/F-01

<問題與影響，讓沒讀過本機紀錄的人看得懂>
位置／證據：<檔案、行為或實際結果>。完成條件：<怎樣算修好>。

## Verification

<實際執行的檢查與結果；未驗證的部分與具體限制>

## Next actions

下一步：<誰做什麼，以及完成或解除的條件>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

Fix reply:

```markdown
## Changes

### <review-id>/F-01

<改了什麼>。修正 commit：<SHA>。驗證：<實際執行的檢查與結果>。目前為已修正、待 Reviewer 複審。

### <review-id>/F-02

<尚未處理，或有證據的不同意與理由>

## Next actions

<下一步與負責方，通常是 Reviewer 對新 head 複審>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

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

Closure (ready to merge with `reply`, or ending the PR with `close`):

```markdown
## Closure

### Outcome
<預期或已發生的結果：準備以 completed／not planned 關閉、準備合併、被取代等>

### Result
<交付或取消的範圍；PR 可用 Delivered>

### Verification
<驗收或驗證的依據與證據連結；Issue 可用 Acceptance>

### Remaining work
<原範圍內未完成的事項與追蹤位置；沒有就寫明>

## Next actions

<結案後由誰接續什麼>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

The Outcome states an expected result — about to merge, about to close — and
never claims a close, merge, deployment, or acceptance that has not happened.
After a merge the user asks to summarize, record the actual merge evidence and
do not close. A superseded or abandoned PR links the replacing PR or states why
it was cancelled; the Issues it addresses are not treated as done.

### Approval events

Whether implementation may start is decided by `docs/openspec-workflow.md`, not
by this skill: an explicit user instruction to implement, in this session or
through a traceable handoff, needs no PR event. Read
[approval-records.md](approval-records.md) when you need to record an approval on the PR or look one up there;
it holds the event layout, how to find events, how to compare the approved
revision with the current design, and how to supersede one. Looking up a
published approval is a read — the PR's comments and reviews for approval
events and the user's own comments or reviews, plus a legacy body's
`source_ref`. A review `pass`, a body claim, or repository access is never an
approval; an API author shows only who posted.

Recording an approval needs an explicit user instruction and the user's request
to record it on the PR. Recording that an approval was superseded needs the
user's request after the design changed materially or the instruction was
withdrawn. Permission to implement does not include permission to post.

1. Read the PR's earlier approval events first, so `supersedes` points at the
   one being replaced (or `none`). Post the approval event from
   [approval-records.md](approval-records.md) as a reply, inside the shared frame and
   ending with the recorder's trailer: source kind and source description, scope, approved
   design revision (the design commit, or, for a design that exists only
   locally, an unpublished snapshot fingerprint with its base — never a made-up
   commit, and no commit or push to get one), recorder, and times — a date-only
   approval stays `YYYY-MM-DD`, an unknown time stays `null`. Write a human
   identifier only when it is known and may be published; otherwise
   omit the human identifier field — never infer it from the API login, and do
   not ask whether the posting account is the user. No recorder qualification is
   needed, and no PR body block.
2. Read it back; the actual author is recorded as the publisher, not as proof of
   who approved.
3. When the design later changes materially, post a `status: superseded` event
   pointing at the old one, and a new `status: approved` event after the new
   approval. Old events are never edited or deleted.
