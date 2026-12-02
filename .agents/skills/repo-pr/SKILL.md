---
name: repo-pr
description: >
  Create, update, reply to, or close a GitHub pull request in the team's shared
  PR format, which this skill holds. Work Items, OpenSpec Changes, the published
  branch diff, and the current session are material: the PR explains the work so
  someone who missed the conversation understands it. create does what opening
  the PR needs — checks, a commit scoped to this work, a normal push — then opens
  a Draft PR (or returns the existing one); update edits the authorized parts of
  its description; reply adds a Review, Changes, progress, Closure, or other
  report as a new top-level comment; close posts and reads back a Closure
  summary, then closes only that PR without merging — linked Issues stay as they
  are. Only create publishes Git. Every write checks the full
  base and head repositories (including forks) and authorization first, then confirms
  at the level its kind requires: an ordinary Changes or progress reply uses the
  returned URL (`returned-url`), while create, description updates, close, Review,
  Closure, approval records, and mixed or unclassified replies are read back
  (`read-back`), with unknown results reconciled before any resend. Works through gh or a
  configured GitHub MCP. Use whenever the user asks to open, describe, refresh,
  review-reply, report fixes on, hand off, summarize, or close a PR — for
  example "建立 PR", "開 PR", "更新 PR 說明", "回覆 review", "回報修正",
  "交接摘要", "結案摘要", "關閉 PR", "把批准記到 PR".
license: MIT
compatibility: "Requires git and either GitHub CLI (gh) or a GitHub MCP, already configured for the target host. Optional: openspec CLI, git-commit-writer."
metadata:
  author: wkchen
  version: "3.0"
---

# GitHub PR

A thin entry for the PR side of the GitHub handoff. The description explains the
work and the version that is published; replies keep each round of review,
repair, handoff, or closure; close ends a PR that will not be merged.

This skill holds the shared rules every operation needs: target resolution, tool
order, write checks, confirmation levels, the shared content / Next actions /
trailer frame, and attribution trailer rules. Operation-specific layouts and
steps live in dedicated references so callers load only the operation they need:

- Read [references/create.md](references/create.md) when the operation is `create`.
- Read [references/update.md](references/update.md) when the operation is `update`.
- Read [references/reply.md](references/reply.md) when the operation is `reply`.
- Read [references/close.md](references/close.md) when the operation is `close`.
- Read [references/closing-eligibility.md](references/closing-eligibility.md) only when `create` or `update` evaluates `- Closes #N`, or when a ready-to-merge or post-merge Closure reports on linked Issues.
- Read [references/approval-records.md](references/approval-records.md) only when recording an approval on the PR or looking one up.
- Read [references/examples.md](references/examples.md) when writing a kind of description or reply you have not written in this session.

## Dedicated agent

A session may delegate one operation to the `repo-pr-agent` (Claude Code
`.claude/agents/`, Codex `.codex/agents/`). The agent follows this skill
for the operation, full repository and PR target, and supplied content or
report path. For posts, the agent generates the trailer for its own tool and
model. The caller keeps the
authorization and gets back `confirmed`, `unconfirmed`, or `failed` with the URL
or reason, and the confirmation level (`read-back` or `returned-url`).

## What each operation may change

| Operation | Reading guide | Needs | Side effect when authorized | Completion evidence |
|---|---|---|---|---|
| `create` | [references/create.md](references/create.md) | The work to open as a PR (local or already pushed); material to describe | Checks, a scoped commit and a normal push when needed, then one Draft PR — or returns the existing open one | `read-back` (remote head ref, then PR target, base, head, and SHA) |
| `update` | [references/update.md](references/update.md) | The PR, what to change | Rewrites the authorized parts of its description | `read-back` (PR body; unauthorized parts byte-identical) |
| `reply` | [references/reply.md](references/reply.md) | The PR, this round's review, fixes, progress, Closure, or report | Adds one top-level comment | `returned-url` for ordinary Changes or progress replies; `read-back` for Review, Closure, approval records, and mixed or unclassified replies (reconcile if missing, mismatched, or unknown) |
| `close` | [references/close.md](references/close.md) | The PR, and why it ends without a merge | Adds one Closure comment, then closes only that PR without merging | `read-back` (Closure comment first, then `CLOSED` state) |

A request to create a PR is the authorization for everything opening it needs:
the project's checks, a commit of this PR's changes, a normal push, the Draft PR,
and readback. Do those without asking again because the work is uncommitted or
the branch is not on the remote yet. `update`, `reply`, and `close` never stage,
commit, or push. No operation merges, force-pushes, changes the base, deletes a
branch, or switches Draft/Ready. The old `publish` operation is removed. If
someone asks for it, say so: pushing new commits to an existing PR is a separate
Git request, and `update` describes the new head afterwards. Make no Git write
for it, and do not quietly treat it as `update`.

GitHub reads and writes go through one available, already configured tool: `gh`
or a GitHub MCP. This file names each remote step as an action — `tool.check`,
`pr.find`, `pr.read`, `compare.read`, `issue.read`, `issue.closer`, `pr.create`, `pr.edit-body`, `pr.comment`,
`comment.read`, `pr.close` — and every action takes the full host, owners,
repositories, and refs explicitly, so no tool falls back to another repository
or its own default. Once the tool is selected (Step 3), read only that tool's reference for the commands or calls:
- read [references/tool-gh.md](references/tool-gh.md) when `gh` is the selected tool;
- read [references/tool-github-mcp.md](references/tool-github-mcp.md) when a GitHub MCP is the selected tool.
- read [references/tool-gitlab.md](references/tool-gitlab.md) when the platform is GitLab: it is not supported yet.

Do not add a wrapper or adapter. Local
`git` reads the remotes and branches and makes the commit and push that `create`
needs. If no available tool can do the operation, stop and report what is
missing instead of installing a tool or logging in; a missing Git push path
stops only the push. Each machine and each tool prepares its own login; one
login never vouches for another machine or tool. No identity policy, check
script, or pinned blob is needed; a leftover identity-check script from an
older install is not used, and deleting it is the user's call.

Pick the operation from the user's explicit intent; when it could mean more than
one, ask. Once an operation is clearly authorized, do not ask again at each step.

<!-- target-and-tool:start — keep identical in repo-issue and repo-pr -->
## Target and tool

**Target.** Decide the repository in this order:

1. A repository the user named in this task, or a full Issue or pull request URL: that URL's host,
   owner, and repository are the target.
2. A repository named by explicit text in a trusted project rule (for example `AGENTS.md` on the
   default branch).
3. Otherwise run `scripts/resolve-repo` (in this skill's own directory) from the checkout. It reads
   only local git configuration, writes nothing, starts no program other than git, and prints
   `key=value` lines: `status`, `reason`, `host`, `host_confirmed`, `owner`, `repo`, `platform`,
   `remote`, `source`, `cli`, one `candidate=` line per remote, and `push=` / `pushread=` lines
   for each push destination.

When a named repository differs from the checkout's, follow the named one and say in the report
that they differ. A request that names a repository only partly and matches no candidate is a
question, not a guess.

Stop and ask before any remote call, commit, or push — listing every `candidate=` line and the
`reason` — when the resolver reports:

- `status=ambiguous` — several repositories with no usable default, defaults that conflict or
  match more than one candidate, or a remote that cannot be parsed;
- `status=none` — not a repository, no remote, nothing parsable, or a named remote that is missing
  or cannot be parsed;
- `host_confirmed=no` for the target — an SSH alias, `Match`, an `Include` the resolver does not
  follow, or a replaced SSH command that cannot be read statically. A global-scope `Include` (before
  any `Host` line) whose paths can be settled is followed. To stop the question,
  name the repository in the project rules.
  Only when the sole cause is an `Include` after a `Host` line whose paths can be read statically,
  and it really should apply to every host, may the user
  move the `Include` to the top of the file — which makes it global: content meant for one `Host`
  block then applies to every host. Moving it does not help with a path the resolver cannot read
  (quotes, `#`, variables, and the like) or with any other cause.

Only for `reason=several-repositories`, mention that recording a default repository —
`gh repo set-default`, or `git config remote.<name>.gh-resolved base` — removes the question next
time. For any other reason (conflicting defaults, a default matching more than one candidate, an
unparsable remote) list the candidates and ask; adding a default does not settle those.
A default does not confirm a host either: for `host_confirmed=no`, suggest naming the repository instead.

Pass the target to every action as the full host, owner, and repository. A tool's own default repository never replaces it, and
matching the host alone is not enough.

**Platform.** Before any remote call:

- `github` — continue.
- `gitlab` — stop and report that GitLab is not supported yet (`references/tool-gitlab.md`). Make
  no remote call, do not try a GitHub tool, and compose no GitLab command.
- `unknown` — continue as GitHub only when an explicit instruction names the platform, or the
  selected GitHub tool confirms in its own context that it serves that host (for example `gh` is
  configured for it); otherwise ask which platform the host runs.

**Tool order.** Choose before the first write:

1. The tool the user named in this task, or a trusted project rule names. If it is unavailable or
   lacks the operation, stop and report; do not switch to another tool on your own.
2. Otherwise the platform's CLI — `gh` for GitHub (`cli=gh` only means it is on PATH, not that it
   is signed in).
3. Then a GitHub MCP already configured for the target host.

| Situation | When | What to do |
|---|---|---|
| Tool unavailable: not installed, not signed in to the target host | Before the write | Report it and try the next tool in the order |
| The tool lacks an operation this request needs | Before the write | Report the gap and try the next tool in the order |
| The platform explicitly denies the operation (its permission information says no, or the write is refused) | Before or after the write | Stop that operation and report the denial; never try it through another tool |
| Write result unknown (timeout, no recognisable result) | After the write | Look up the actual state first; do not resend, through this or any other tool, until it is settled |
| Permission information incomplete, no known denial | Before the write | Go ahead as authorized and judge by the actual response |

Moving to the next tool never widens the authorization. Preference or a slower response is not
unavailability. When no tool remains, report what is missing and stop.
<!-- target-and-tool:end -->

## Shared steps

**Write checks.** Every write goes through the same six checks. They establish
that this is the operation the user wants, aimed at the right place, and that
the result really exists — not whose account it is.

1. Fix the full targets: base and head (Step 2).
2. Fix the operation and the user's authorization (Step 2).
3. Choose one configured tool and confirm it can do this operation (Step 3).
4. Stop on a known blocker (Step 3).
5. Confirm the result at the level its kind of write requires before calling the
   step done (each operation's verify step):
   - **Read back** — read the result again by the URL, number, or ref the tool returned
     and check its target and its content or state.
   - **Returned result** — the tool reported success and the returned URL names
     the intended host, owner, repository, and parent; nothing is read again.
   Only a write clearly classified as an Issue progress comment, a PR Changes reply, or a PR progress reply
   uses the returned result. Everything else is read back, including a comment
   that cannot be classified and one that fits both levels.
6. On a timeout or an unknown result, look up the actual state first; do not
   resend, and do not resend through another tool, until it is settled.

Every Git push first confirms all of the remote's push destinations and where
each is read from ([references/create.md](references/create.md), Step 2a), goes through the remote name, never forces,
and reads the remote head back from the verified destination.

### Step 1 — Gather the material

Work Items, Changes, the branch diff, and the session are **material** for the
PR, not text to post.

**Records.** Decide which local records apply, in this order:

1. **Explicit selection.** The user names a Work Item, a Change, or both. Read
   them. A named source that cannot be found or read is reported:
   stop and ask the user to confirm, and make no remote call until they do —
   never fall back to branch or session content.
2. **Current branch.** With nothing named, look for records the branch can be
   shown to belong to. A branch name such as `feature/<change-id>` only suggests
   a Change; confirm `openspec/changes/<id>/`. Find Work Items by reading
   `work-items/WI-*/README.md` directly and following their links — they are
   usually Git-ignored, so ignore-aware search misses them. Plausible but
   unproven matches are candidates: list them and ask before any remote call.
3. **None.** No Work Item or Change is needed. The branch diff and the session
   are the material, and nothing is created to fill the gap.

**Conversation.** Always merge the relevant current-session discussion, whether
or not records were named. A decision the user confirmed in this session after
the record was written replaces the recorded one (the record says "retry 5
times", the user has just confirmed 3: the PR says 3). Ask only when you cannot
tell which statement is current. Suggestions nobody confirmed stay open
questions.

**What is published.** Read the actual published difference for the selected
base and head (Step 4) before describing implementation. Records and the session
explain purpose; they never prove that local, unpushed work, or its tests, are in
the PR. Say such work is not yet published.

### Step 2 — Fix the targets, the operation, and the authorization

1. Fix the base — host, owner, repository, branch — and the head — owner,
   repository, branch. The resolved target is the base repository: the one
   "Target and tool" settles. The head repository is where the head branch is published —
   the push destination create Step 2a confirms, or a fork the user names as the
   head — and may differ from the base. Below, `<owner>/<repo>` is the base repository (where the
   PR lives) and `<head-owner>/<head-repo>` holds the head branch. They differ
   for a fork; take both from the input and the remotes, and never assume them
   equal. A same-named branch in another fork is a different target.
2. Compare full targets. Matching the host alone is not enough. A full PR URL
   or a repository the user named fixes the base: every call uses it even when it differs from the checkout, and the report
   says so; a tool default that points elsewhere never replaces it and is not a reason to stop — every call names the target explicitly. Stop and ask
   only when the request itself leaves the base or head open (a partial name that
   matches no candidate, or a resolver result "Target and tool" says to ask
   about), or when the actual base and head identities, a fork's included, do not
   match what was selected.
3. Confirm the operation and that the user authorized it. Choosing a tool never
   widens that authorization. Authorization comes from the user's instruction,
   never from an account: being able to write the repository does not mean the
   user asked for this write.

### Step 3 — Choose the tool and check what it can do

Choose the tool in the order "Target and tool" gives and run `tool.check`: confirm, in that tool's own context, that
it reaches the base repository and has the operation you need (list, view,
create, edit, comment, and comment plus close for `close`). When a description
names Issues, or a Closure reports on them, it must also read the base
repository's default branch, the PR's merge state and closing links, each
Issue's text and state (`issue.read`), and an Issue's closing event
(`issue.closer`), plus the automatic-closing setting where the tool can. Read whatever
permission information it offers, and use it only for what it actually covers.
One tool's login is never evidence that another tool can act.

- **Known blocker** — not signed in, wrong target, missing capability, or an
  explicit permission denial: stop that operation and report it. A missing
  capability or an unavailable tool is not final when nothing named the tool and
  the next tool in the order has it: report the gap, then re-run this step for
  that tool within the same authorization. A denial is
  never resent through another tool.
- **Closing event only** — A tool that lacks only `issue.closer` is not a known blocker:
  go ahead with it, run every other read and the authorized write, report the
  gap, and give the source as unknown, as "Expected, not done"
  ([references/closing-eligibility.md](references/closing-eligibility.md)) says; no closing
  event query is sent and the tool is not switched for it.
- **Incomplete permission information, no known blocker** — go ahead with the
  authorized operation and judge it by the actual response. Never create a test
  PR or comment just to find out whether you may.
- **Account restriction** — none by default: any configured, authorized account
  will do, and the API, commit, and push identities may differ. Only when the
  user in this task, or a trusted project rule (for example explicit text in
  `AGENTS.md` on the default branch), names an account for an operation, check
  the account actually used in that operation's own context. If it differs or
  cannot be shown, stop and report the restriction and the missing evidence.
  Never switch accounts or write a credential parser to pass; a strict push
  account that Git cannot safely show is left to the user. A rule that only the
  PR head under review changes does not loosen an existing restriction;
  following it needs the user's separate authorization.

Leave accounts, tokens, keys, credential helpers, remotes, and Git configuration
alone: do not parse credential helpers, tokens, SSH keys, or SSH greetings,
never ask Git's credential helpers for secrets, and never treat the `gh` login as
the push identity. Git's author and committer are commit metadata and need not
match a GitHub login. Report authentication problems for the user to fix. When
you record a tool, account, or failure, keep to non-secret metadata — the
account the tool reports and where it came from, or `unavailable` — and never
borrow another tool's login as evidence. Nothing from credential configuration
goes into output, reports, or PRs.

### Step 4 — Find the PR and the published version

Run `pr.find` for the head branch, then `pr.read` for each candidate.

An explicit PR URL wins. `pr.find` filters by branch name only, so a same-named
branch in another fork shows up too: confirm a candidate by
`headRepositoryOwner.login`, `headRepository.name`, `baseRefName`, and
`isCrossRepository` (true exactly when head and base repositories differ). A
branch name, SHA, or title alone proves nothing. A post's text is only supporting evidence:
a References line `- OpenSpec change:` or an earlier post's Handoff `openspec-change`
or `issue` can support the work association, never replace the base and head checks.

- One confirmed **open** PR — the target for update, reply, and close; `create`
  returns its URL and stops, without rewriting it.
- Several candidates — list them and stop. Never pick the first.
- Only **closed or merged** PRs — report their state; do not reopen one or treat
  it as a PR to keep publishing to. A new PR for new work is the user's call.

For `create` (and whenever you describe implementation), read the published
comparison with `compare.read`, which names the head owner as `<head-owner>:<head-branch>`.

For `create`, a head branch missing on the remote is not a blocker — Step 5
publishes it. Nothing to publish and nothing ahead of the base means there is no
PR to open: report it. Never create an empty commit, a branch, or a placeholder
file to manufacture a difference. For the other operations, a dirty or ahead
local checkout does not block the write, but it is not evidence of what is
published.

<!-- shared-frame:start — keep identical in repo-issue and repo-pr -->
### Every post — content, Next actions, trailer

Every new Issue body, Issue comment, PR description, and PR reply contains, in
order:

1. **The body for its purpose** — Goal, Changes, Review, progress, Closure,
   and so on, with References and Dependencies when they carry content.
2. **Next actions** — what can happen next.
3. **Trailer** last — when an Agent composes or posts it, the attribution
   trailer from "Attribution trailer" below.

Write only what you have read and checked. Never create a Work Item, Change,
branch, Issue, or PR to fill a field, and leave out empty sections. Placeholders
in the layouts below are in angle brackets; drop a section that does not apply
and an optional value that is unknown.

**Associations**

```markdown
## References

- OpenSpec change: <已確認的 Change ID>
- Refs #<這則貼文直接處理的 Issue 或 PR 編號；跨 repo 時寫 Refs <完整 URL>>

## Dependencies

- <依賴的 Issue／PR URL>：<解除條件>
```

- Direct associations have exactly two forms, written only when confirmed: a
  Change as `- OpenSpec change: <change-id>`, and work the post directly
  addresses as `- Refs #N` (`- Refs <full URL>` in another repository). Both go
  under References, next to any other useful links.
- Work the post waits on goes under Dependencies, with the condition that
  releases it (which Issue or PR must be approved, merged, deployed, or accepted).
  When an Issue waits for another Issue to close, `repo-issue` also records that
  wait as the platform's native blocked-by relationship; the Dependencies line
  still states the release condition.
- Any other mention of a Change, Issue, or PR — in prose or in a comment — is
  background: it is not an association or a dependency, and no workflow reads it
  as one.
- No association at all: write nothing — no sentence saying there is none and no
  `null` placeholder. A post names no branch (the PR page shows its head), no
  Work Item (a local record others cannot read), and no PR URL in a reply (GitHub
  shows the cross-references).
- A closing keyword appears in one place only: a pull request description may
  name an Issue of its base repository as the References line `- Closes #N`
  when that Issue qualifies, as `repo-pr` decides. Issue bodies and comments,
  pull request replies, and commits use `Refs`; commit trailers use `Refs: #N`,
  formatted by the step that makes the commit. Nothing anywhere uses `Fixes` or
  `Resolves`.
- **Earlier posts** may carry a `## Handoff` block. Its `openspec-change`,
  `issue`, and `pull-request` lines still count as confirmed associations; its
  `branch`, `work-item`, and `depends-on` lines are not relied on by any
  workflow. When an earlier block and a later References line name different
  Changes or Issues for the same post, report both and ask before writing.
  Existing posts are left as written and never converted.

**Next actions**

```markdown
## Next actions

<下一步：誰（已知時）做什麼，完成或解除的條件>
```

- Say what can happen next, with the owner and the done or release condition
  when the material gives them.
- Nothing left: say so (for example 「原範圍內無後續動作」). Waiting on someone:
  say what for.
- No owner or next step in the material: say what needs confirming. Never invent
  an owner, a deadline, or a date.

**Pause and transfer summaries**

There is no separate Checkpoint post type. When the work pauses, changes hands,
or many rounds need consolidating, the ordinary progress comment (Issue update
or PR reply) carries the summary. It states the current state, the confirmed decisions or results,
the open questions, the published version or the work not yet published
(unpushed work cannot be read from the remote), the evidence
(links to published comments, verification documents, or specs), and Next actions:
what the receiver checks first and who does what next. Link the formal tasks instead of copying them,
do not repost every round's findings, and do not dump local logs. Routine progress stays short; a
full summary is never forced.

- Whoever reads a summary checks the events after it and the current version: a newer fix,
  decision, or review replaces what it said, and "the latest summary" does not
  prove it is still current.
- When overlapping summaries disagree about the same state, show the difference
  and agree on one person to consolidate; never settle it by timestamp, and do
  not claim that reading before writing gives you a lock.
- An earlier Checkpoint post is read as a summary, the same way.

**Trailer**

```markdown
Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

- The post ends with the attribution trailer of the session writing now, as
  "Attribution trailer" below defines it.
  It is the last block of the post, after Next actions and a blank line, with
  no heading.
- Content a human writes and posts directly, with no Agent involved, has no trailer
  and no Agent fields; the body and Next actions stay.
  Content an Agent composes or posts — even at a human's request — carries the
  posting Agent's trailer. When an Agent only checked the format of text a human
  wrote and posted, it is still a human-direct post.
- A post records no session identifier, posting agent, or mode or human-account
  line, and its attribution carries no role, machine alias, time, or revision —
  the tool and model show where help came from, and GitHub shows the posting
  account. Never infer the
  delegating person from the API account.
- **Relayed report.** Posting a review or implementation report another session
  wrote carries the posting session's trailer and links the verified source of the report
  when one is published (or names it as a local-only record); it adds no
  original-author line. The body must let a reader understand the result
  without unreadable local paths. A summary combining several sources does not
  claim one author did it all; it links each source under References.
- Never write absolute local paths, hostnames, credentials, or invented provider
  emails.
- Earlier posts with an Author block — including `SESSION-ID`, `XIRP-SESSION-ID`,
  `Posted-By`, original-author, `方式`, or `人類` lines — are left as written;
  none of those fields is copied into new output.
<!-- shared-frame:end -->

<!-- attribution-trailers:start — keep identical in git-commit-writer, repo-issue, and repo-pr -->
### Attribution trailer

Run `scripts/trailer` in this Skill's directory with `--tool` for your own tool and
`--model` for your own model at write time. Use the full runtime ID for a model
configured by alias. A launcher-stated model is a fallback when newer runtime
information is unavailable. If your model is unknown or cannot be disclosed,
omit `--model` (pass an empty value to suppress Pi's runtime fallback when
disclosure is restricted). Report an omitted model line and continue.
Append stdout unchanged as the final block without a heading. Keep only this
write's attribution and exclude private metadata. Human-direct posts carry no trailer.

<!-- attribution-trailers:end -->

## Operation guides

Read only the guide for the requested operation, plus any conditional reference it names:

- Read [references/create.md](references/create.md) for `create` (includes Step 2a push destination check, Step 5 scoped commit and push, Step 6 description layout, Step 7 create and verify, and partial-result recovery).
- Read [references/update.md](references/update.md) for `update` (includes description classification, legacy-body protection, closing-line updates, and readback).
- Read [references/reply.md](references/reply.md) for `reply` (includes reply types, confirmation levels, Review/Changes/Closure layouts, review identity, and approval events).
- Read [references/close.md](references/close.md) for `close` (includes Closure readback, re-check before close, Issue/branch preservation, and partial-result recovery).
- Read [references/closing-eligibility.md](references/closing-eligibility.md) only when `create` or `update` evaluates `- Closes #N`, or when a ready-to-merge or post-merge Closure reports on linked Issues.

## Reporting

Keep apart: what was read, what was written and confirmed (by readback or
returned URL, as its kind requires), what was written but unconfirmed, and what
failed. Report the PR or comment URL, the published head the description refers
to, the tool used, the trailer values (and why the model was omitted), and
anything not yet published. After a partial failure, say exactly which targets
completed so a rerun does not repeat them. A simulated or replayed run is never
reported as a real write.

## References

- Read [references/examples.md](references/examples.md) when writing a kind of description or reply you have
  not written in this session, or for a relayed report, a human author, an
  unknown model, or a legacy body: it follows one piece of work from create
  through review, repair, handoff, and closure.
- Read [references/approval-records.md](references/approval-records.md) when recording an approval on the PR or looking one up:
  it holds the event layout, discovery, version comparison, and supersession.
