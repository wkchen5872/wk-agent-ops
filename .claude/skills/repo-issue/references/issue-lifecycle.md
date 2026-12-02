# repo-issue — Lifecycle operations (`create`, `update`, `close`)

Read this file when the operation is `create`, `update`, or `close`. Target
resolution, tool order, write checks, the shared post frame (including
"Pause and transfer summaries"), attribution trailers, and reporting live in
[SKILL.md](../SKILL.md). Commands or MCP calls live in the selected tool
reference (`tool-gh.md` or `tool-github-mcp.md`).

### Step 1 — Gather the material

Work Items, Changes, and the session are **material** for the Issue, not text to
post. Gather two kinds and combine them.

**Records.** Decide which local records apply, in this order:

1. **Explicit selection.** The user names a Work Item, a Change, or both. Read
   them. A named source that cannot be found or read is reported:
   stop and ask the user to confirm, and make no remote call until they do —
   never fall back to branch or session content. Add the other kind of record
   only when the selected one links to it; do not borrow unrelated branch data.
2. **Current branch.** With nothing named, look for records the branch can be
   shown to belong to. A branch name such as `feature/<change-id>` only suggests
   a Change; confirm `openspec/changes/<id>/` (or `openspec list --json`). Find
   Work Items by reading `work-items/WI-*/README.md` directly and following their
   links — Work Items are usually Git-ignored, so ignore-aware search tools miss
   them. Do not ask for a branch field to be added. A Change or Work Item whose
   name or links plausibly match the branch is a **candidate** even when the
   match cannot be proven; candidates are resolved by asking, not skipped.
3. **Session-only.** Only when there is no candidate at all, there are no
   records; the conversation is the whole source. If it does not identify a
   concrete subject, ask what to register.

**Conversation.** Always merge the relevant current-session discussion, whether
or not records were named. A decision the user confirmed in this session after
the record was written replaces the recorded one: if the Work Item says "retry
5 times" and the user has just confirmed 3, the Issue says 3. Ask only when you
cannot tell which statement is current, or when sources materially conflict and
nothing settles it. Suggestions nobody confirmed stay open questions.

Several plausible candidates: list them and ask before any remote call. Never
pick the newest or the first. Associations that are not confirmed are left out;
do not create local records to fill them. A Work Item is local-only:
mark it so, and never let the Issue depend on it to be understood. An update or
close that names an Issue follows that Issue's confirmed association rather than
the current branch.

## Operation: create

### Step 4 — Look for an existing association

Use an explicit Issue URL when one is known. Otherwise search the confirmed
repository with each **non-null** identifier, then **read each candidate's body
and comments** — a later comment may carry an association the body lacks:

Run `issue.search` with each identifier, then `issue.read` for each candidate.

A search hit or a similar title proves nothing; the identifiers in the stored
text do. A Change is associated with an Issue only when its body or a comment
states it in one of two forms:

- a References line `- OpenSpec change: <change-id>`; or
- an earlier post's Handoff field `openspec-change: <change-id>` (including
  legacy managed markers, whose `repository:` key counts too).

Any other mention — prose, or a comment such as "waiting for add-export" — is
background, not an association. A comment that adds the References line does
associate the Issue, without a body rewrite. No association does not mean the same work.
When the two forms name different Changes for the same Issue, report both and ask
before writing. A Work Item ID is only a **source hint**: when the
Change and the scope match, a different Work Item ID is not a conflict — the same
work can be picked up from another environment's local record; and the same
Work Item ID on unrelated work proves nothing and authorizes no write.

- **One confirmed Issue** — return its URL. Do not create another, do not
  rewrite it, do not change its labels or dependencies (even when it has no
  triage label), and do not add a comment unless asked.
- **Conflicting identifiers** (the confirmed Change or scope differs)
  or **several candidates** — list them and stop. Never pick the first.
- **None** — continue to Step 5. Mention any near-miss whose identifiers differed.
- **Session-only** — `null` equal to `null` is not a match and a similar title is
  not either. Reuse an Issue URL already known from this session; otherwise read
  recent related Issues, ask about a plausible but uncertain match, and create
  when there is none.

### Step 5 — Compose the body

Next actions and the trailer are the frame; the work description
between them is the point. Rewrite the material into one task someone could pick up with none of the
sources: what the problem is and whom it affects, what is in and out of scope,
the work to do, how to tell it is done, and what is still undecided — as far as
the material supports each. This is a content standard, not a list of required
headings. The body uses this layout:

```markdown
## Goal

<問題、理解它所需的背景、影響對象，以及預期結果與範圍>

## Acceptance criteria

- <從使用者或維運者看得到的完成條件>

## References

- OpenSpec change: <已確認的 Change ID>
- <有用的連結，或標明 local-only／尚未發布的 repo-relative 路徑>

## Dependencies

- <依賴的 Issue／PR URL>：<解除條件>

## Next actions

<下一步與負責方>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

Goal and Next actions are always there; the trailer comes last when an
Agent posts and is left out of a human-direct post. Acceptance criteria hold
the completion conditions the material supports, under a more fitting heading if
there is one. References, Open questions, and Dependencies stay only when they
carry content. The title says what the work is for; no Change ID prefix is
required. A confirmed Change is the References line `- OpenSpec change: <id>`;
an Issue opened before any Change exists simply has no such line, and says
nothing about it. An Issue opened to hand over a current state also covers what
"Pause and transfer summaries" in [SKILL.md](../SKILL.md) asks for. Do not keep the record's layout (Sessions,
coordinators, decision IDs, per-agent next actions), do not shorten an internal
list and paste it, and do not post bare IDs in place of an explanation. When the
source has a task plan (a Change's `tasks.md`), the Issue's Tasks are outcomes a
reviewer can check from what users or operators will see — not the plan's groups,
numbering, or implementation steps such as endpoints, jobs, storage, or a
test-by-test list. The plan stays in the Change; link it. Never
invent a decision, number, owner, or date the material does not contain.
Implementation, verification, deployment, and acceptance status are written
separately. A dependency states its release condition (which Issue or PR must be
approved, merged, deployed, or accepted), not just another work's name. Work
that waits for real data states the data window needed, the evidence, the owner,
and the next step; a date arriving, a review pass, or a merged PR is not
acceptance and does not close the Issue.
Unpublished sources are repo-relative paths marked local-only — never invent a
commit link, and do not commit or push to obtain one. The trailer follows
"Every post" in [SKILL.md](../SKILL.md).

### Triage label and native blockers

**The triage label.** The new Issue gets the triage label the user named
(for example "an agent can pick this up right away" is `ready-for-agent`), or
`needs-triage` when the user named none. When the user asked for no label, add
none and create none in the repository. The labels and their fixed descriptions
are in [issue-queue.md](issue-queue.md) ("Operation: triage").

**Native blockers.** A dependency in the material that is a confirmed Issue,
released when that Issue closes, is written in `## Dependencies` and is also
recorded as a native blocked-by relationship. Every other wait — a pull request
to merge, a deployment, an acceptance, an Issue on another host — stays only in
`## Dependencies`. For blocker identity and complete-list verification rules,
see [issue-queue.md](issue-queue.md) ("Operation: block").

In Step 3 the tool needs only the capabilities this create will use:

- Issue creation — always.
- Reading a repository label and creating a missing one — whenever this create adds a triage label, whether at creation or after the
  blockers: `label.ensure` runs before the Issue is created in both cases.
- Creating the Issue with its label — only when the label is added at creation (no native blockers).
- Adding one blocked-by relationship and reading the complete blocker list —
  only when there are native blockers.
- Adding one label to an Issue — only when the label follows the blockers.

A create the user asked to have no label needs no label capability, and one
without native blockers needs no dependency capability. A capability that is
needed and missing is found by `tool.check` and handled before any write, by
the tool order: with no named tool the next tool is checked; a named tool that
lacks it stops the operation.

### Step 6 — Create, then verify

#### Without native blockers

Unless the user asked for no label, run `label.ensure` for the triage label first
(it creates a missing one with its fixed description and reads it back); a
refused creation stops here and no Issue is created. Run `issue.create` with the
triage label. Read the Issue back with `issue.read` on the number or URL
the tool returned, confirm it is in the
intended repository, the stored body is what you composed, and the triage label
is on it, then report the URL.

#### With native blockers

So that a new Issue known to be blocked never shows up as takeable before its
blockers are recorded, the order is fixed:

1. Before any write: `tool.check` for every capability above, each blocker
   fixed by its full identity and read with `issue.read`, and — unless the user
   asked for no label — `label.ensure` for the triage label.
2. Run `issue.create` **without** a triage label, then `issue.read`. An Issue
   with no triage label is not in the takeable list and is not taken by an
   unnamed claim.
3. For each blocker: run `issue.block`, then `issue.read`, and go on to the next
   only after the complete blocker list shows this relationship (matched by
   host, owner, repository, and number). A relationship that is not confirmed
   stops here: no further relationship is written and no label is added.
4. After every relationship is confirmed, run `issue.label` to add the triage
   label, then `issue.read`.

When the user asked for no label, skip `label.ensure` and step 4; the
relationships are still recorded and confirmed as in step 3.

Report each part separately as `confirmed`, `unconfirmed`, or `failed`: the
Issue URL, each relationship, and the triage label, and name the operations
that would finish the rest (`block`, `triage`). A label sent in step 4 whose
read-back times out is `unconfirmed`; a rerun reads the Issue before writing
anything.

**Finishing a partial create.** Create completes the missing steps only for an
Issue it created itself in this session and whose URL it holds from that
result: it reads the Issue, writes only the missing relationships and then the
label, and never creates a second Issue. An Issue found by the duplicate check —
even an unfinished one — is returned unchanged.

#### Either way

A denial is reported as a denial; nothing was created. If the readback
itself fails, report the returned number as created but unconfirmed and do not
create again.

If the create call times out or its result is unknown, go back to Step 4 and
look again before any retry, with either tool — a blind resend, or the same
request through the other tool, is how duplicates appear. Search can lag just
after a write, so on this second look also list recent Issues and compare the
body directly against what you prepared (and the author and time when the tool
shows them) — `issue.search` listing recent Issues.

If it is still inconclusive, report that instead of retrying. A session-only
Issue has no stable key, so this check cannot promise exactly-once.

## Operation: update

### Step 4 — Find the Issue and read what is already there

Use the Issue the user names. Otherwise find it as in create Step 4 with the
selected sources; one confirmed Issue is the target, several or none means ask —
an update never turns into a create. Run `issue.read` on it.

Read the body and the comments relevant to this work so the new comment does
not repeat the original goal or an update already posted. The body format does
not matter: handwritten text, legacy managed markers, and broken markers are all
left as they are, and none of them blocks the update.

### Step 5 — Compose one comment

Use the update comment layout:

```markdown
## Changes

<這一輪改變了什麼、為什麼重要>

## References

- OpenSpec change: <這一輪新確認、屬於同一件工作的 Change ID>

## Next actions

<下一步與負責方>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

The comment does not restate the Issue's existing associations. Add a References
line only for a newly confirmed association of the same work — this is how an
association that began unknown is recorded, without touching the body. Changes
says what is new in this iteration and why it matters — decisions, progress,
test results, blockers, whichever apply — not the original goal again.

When the work pauses, changes hands, or many rounds need consolidating, the
same comment becomes a summary: follow "Pause and transfer summaries" in
[SKILL.md](../SKILL.md). Everyday progress stays a short Changes comment.

A request to reply to an Issue is this same append-only comment.

### Step 6 — Comment, then verify

Run `issue.comment`. A progress comment is confirmed from the returned result
(`returned-url`): the tool reported success and the returned URL names the target host, owner, repository, and Issue.
Report that URL — not an Issue creation — without reading the comment again.

The result is uncertain when the tool returns no URL, when the URL names another Issue
or another repository, or when the call times out or ends with no recognisable
result. Then run `issue.read` and compare the Issue's comments against what you
prepared (author and time when shown) before anything else; if that still does
not settle it, report the uncertainty instead of commenting again or switching
tools.

## Operation: close

Close ends one selected Issue: post the Closure first, confirm it, then change
the state. It never closes, merges, or comments on a linked PR, a dependency, a
parent, or another Issue — those stay as they are.

### Step 4 — Read the Issue and fix the reason

Run `issue.read`. Read the latest body, comments, linked PRs, state, close reason, and close time,
and fix the reason from evidence:

- **completed** — the original scope's required acceptance has evidence (test
  or review results, real-data checks, the user's confirmed acceptance). A
  merged PR, a review `pass`, or a date arriving is not acceptance by itself.
  Required acceptance still pending: do not close; report what is missing, and
  offer an `update` that says what is being waited for.
- **not planned** — the user cancelled the work or it was replaced. The Closure
  says why and where any remaining or replacement work lives.
- No evidence for either, or the request is unclear: ask.
- Already **CLOSED** — report the actual state and reason; do not reopen or
  close again. Post a missing Closure only when this request authorizes it. To
  say what closed it, run `issue.closer`: name a pull request only when the
  closing event behind the current closed state names it. When no such event can
  be read — only pull requests linked to close the Issue, say — report the state
  and reason without naming a source; an earlier close that was later reopened is
  never the source. An Issue a merged pull request closed needs no Issue Closure.
  Then take the state, close reason, and close time from the read `issue.closer` decided on
  (an earlier close reason is kept only when `closedAt` is the same). When it returns the Issue
  open, report that the state changed, stop, and write nothing: this run does not close it on the
  earlier reading; run `close` again to judge the Issue afresh.

### Step 5 — Post the Closure and read it back

Compose it with this layout:

```markdown
## Closure

### Outcome
<預期的結果：準備以 completed／not planned 關閉、被取代等>

### Result
<交付或取消的範圍>

### Acceptance
<驗收的依據與證據連結>

### Remaining work
<原範圍內未完成的事項與追蹤位置；沒有就寫明>

## Next actions

<結案後由誰接續什麼>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

The Outcome says what is about to happen ("準備以 completed 關閉"), never that a
close, deployment, or acceptance not yet performed already happened. A
completed Issue needs acceptance evidence for its original scope; a
cancellation states the reason and where any replacement work lives.

Post it with `issue.comment`, then read it back with `comment.read`. Confirm the repository, parent Issue, and content. If the comment timed out or
cannot be read back, list the Issue's comments and compare before anything
else; do not close on an unconfirmed summary, and do not post it twice.

### Step 6 — Close, then verify state and reason

Re-read the Issue first. If new comments or work arrived after the summary was
prepared, reconcile them — post a follow-up Closure that covers the difference,
or stop and ask — before closing.

Run `issue.close` with exactly one reason — completed, or not planned — then
`issue.read`. The readback must show `CLOSED` with the intended `stateReason`. A closed Issue with the wrong reason is a
reason mismatch, reported as such — not success — and is not reopened; a comment
cannot fix the stored reason.

### Partial results and reruns

Report the Closure URL and the state change separately. Summary confirmed but
close denied or failed: keep the URL, report the Issue as still OPEN, and leave
the summary's "about to close" wording as it is. Close timed out: read the state
before any retry, and never resend through another tool while it is uncertain.
A rerun reads the comments and state first, reuses a confirmed Closure that
still covers the work, and does only what is missing.
