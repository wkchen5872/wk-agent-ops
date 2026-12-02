---
name: repo-issue
description: >
  Create, update, or close a GitHub Issue that explains a piece of work,
  in the team's shared Issue format, which this skill holds. The source can be an
  explicitly named Work Item, an OpenSpec Change, both, the records tied to the
  current branch, or — when none exist — the current session's discussion.
  Create writes a Goal / Acceptance criteria / Next actions body that
  ends with the attribution trailer, after checking for an existing Issue; update (also "reply to the issue")
  adds one progress comment and never rewrites the body; close
  first posts and reads back a Closure summary, then closes only that Issue as
  completed or not planned. It also runs the Issue work queue: next lists, without
  writing, the Issues that can be taken (open, ready-for-agent as the only triage
  label, no assignee, no open blocker), in ascending number; claim takes one by
  assigning the acting account first and reading it back, withdrawing on a
  collision; release gives one back with a read-back summary comment before
  removing its own assignee; triage sets one of five fixed triage labels on
  the user's instruction; block records or removes a native blocked-by
  relationship between two Issues. Every write checks the full repository target
  and authorization first, then confirms at the level its kind requires: an
  ordinary update progress comment uses the returned URL (`returned-url`), while
  Issue creation, Closure, release comments, and all other writes are read back
  (`read-back`), with unknown results reconciled before any resend. Works through gh or a configured GitHub
  MCP. Use whenever the user asks to open, register, link, update, reply to,
  hand off, or close a GitHub issue for a Work Item, a change, or the current
  work — for example "建立 issue", "開 issue", "更新 issue", "回覆 issue",
  "關閉 issue", "把這個 change 登錄到 GitHub", "用這個 WI 開 issue", or just
  "git issue" — and for the queue, "有哪些票可以接", "下一張可以接的票",
  "接下一張", "認領 #3", "這張我來做", "放棄認領", "這張我不做了",
  "標成 ready-for-agent", "這張可以給 agent 做了", "分流 #12", "#8 被 #3 擋住",
  "#8 不用再等 #3".
license: MIT
compatibility: "Requires git, python3 (standard library, for scripts/queue-next), and either GitHub CLI (gh) or a GitHub MCP, already configured for the target host. Optional: openspec CLI."
metadata:
  author: wkchen
  version: "3.0"
---

# GitHub Issue

A thin entry for the Issue side of the GitHub handoff. The Issue explains the
work so someone who reads only GitHub understands the problem, scope, and
intended result; later iterations are kept as comments, and closing leaves a
Closure summary behind.

This skill holds the shared rules every operation needs: target resolution, tool
order, write checks, confirmation levels, the shared content / Next actions /
trailer frame, and attribution trailer rules. Operation-specific layouts and
steps live in two group references so callers load only the group they need:

- Read [references/issue-lifecycle.md](references/issue-lifecycle.md) when the operation is `create`, `update`, or `close`.
- Read [references/issue-queue.md](references/issue-queue.md) when the operation is `next`, `claim`, `release`, `triage`, or `block`.
- Read [references/examples.md](references/examples.md) when writing a kind of body or comment you have not written in this session.

## Dedicated agent

A session may delegate one operation to the `repo-issue-agent` (Claude Code
`.claude/agents/`, Codex `.codex/agents/`). The agent follows this skill
for the operation, full repository and Issue target, and supplied content or
report path. For posts, the agent generates the trailer for its own tool and
model. The caller keeps the
authorization and gets back `confirmed`, `unconfirmed`, or `failed` with the URL
or reason, the confirmation level, and for `claim` its claim status.

## What this skill may change

| Operation | Reading group | Needs | Side effect when authorized | Completion evidence |
|---|---|---|---|---|
| `create` | [references/issue-lifecycle.md](references/issue-lifecycle.md) | A source (Work Item, Change, branch records, or the session); the target from "Target and tool" | Creates one Issue with its triage label and native blockers, or returns the existing one unchanged | `read-back` (Issue, triage label, and each native blocker) |
| `update` | [references/issue-lifecycle.md](references/issue-lifecycle.md) | The Issue (URL, number, or a uniquely associated source), what changed | Adds one progress comment to that Issue | `returned-url` (URL naming target host, owner, repo, and parent Issue; reconcile if missing, mismatched, or unknown) |
| `close` | [references/issue-lifecycle.md](references/issue-lifecycle.md) | The Issue, and the reason: completed with acceptance evidence, or cancelled | Adds one Closure comment, then closes only that Issue as completed or not planned | `read-back` (Closure comment first, then `CLOSED` state and `stateReason`) |
| `next` | [references/issue-queue.md](references/issue-queue.md) | The target repository | None — read-only: lists the takeable Issues and writes nothing | None (read-only) |
| `claim` | [references/issue-queue.md](references/issue-queue.md) | The Issue, or none for the first takeable one | Assigns the acting account to that Issue; after a collision removes it again | `read-back` (complete assignees; on collision, withdrawal read-back) |
| `release` | [references/issue-queue.md](references/issue-queue.md) | The Issue the acting account holds, and the reason | Adds one summary comment, then removes the acting account from the assignees | `read-back` (release comment with author and time first, then assignee removal) |
| `triage` | [references/issue-queue.md](references/issue-queue.md) | The Issue and the triage state the user names | Leaves exactly that triage label on the Issue; may create the missing label in the repository | `read-back` (created label if any, then each add/remove) |
| `block` | [references/issue-queue.md](references/issue-queue.md) | The blocked Issue, its blocker, and whether to add or remove | Adds or removes that one native blocked-by relationship | `read-back` (complete blocker list by full identity) |

A request to reply to an Issue is an `update`: one new comment, nothing else.
An Issue named by full URL is the target by that URL, and the report says when that
repository differs from the checkout's; a bare number is read against the resolved repository.
Only `close` changes state, and only the selected Issue's. Assignees change only
through `claim` and `release`, and only the acting account: `claim` adds it
(and removes it again after a collision), `release` removes it; no operation
assigns or removes anyone else. Labels change only through `triage`, one triage label added or removed at a
time, and through `create`, which gives the new Issue its triage label; no other label is touched, and an agent never promotes an Issue on its own
judgement. Native dependencies change only through `block` and `create` (for the Issue it
creates), one relationship at a time. The skill never edits an
Issue body or title, never edits or deletes comments,
never reopens anything, never touches a PR or another Issue, and never stages,
commits, pushes, or creates a Work Item, Change, branch, or PR. Those need their
own request.

GitHub reads and writes go through one available, already configured tool: `gh`
or a GitHub MCP. This file names each remote step as an action — `tool.check`,
`issue.search`, `issue.read`, `issue.queue`, `viewer.read`, `issue.create`, `issue.comment`, `comment.read`,
`issue.assign`, `issue.unassign`, `issue.assign-history`, `label.ensure`, `issue.label`, `issue.block`, `issue.unblock`, `issue.close`, `issue.closer` — and every action takes the full host, owner, and repository
explicitly, so no tool falls back to another repository or its own default. Once
the tool is selected (Step 3), read only that tool's reference for the commands or calls:
- read [references/tool-gh.md](references/tool-gh.md) when `gh` is the selected tool;
- read [references/tool-github-mcp.md](references/tool-github-mcp.md) when a GitHub MCP is the selected tool.
- read [references/tool-gitlab.md](references/tool-gitlab.md) when the platform is GitLab: it is not supported yet.

Do not add a wrapper or adapter around either one. Local `git` reads the remote and branch.
If neither GitHub tool can do the operation, stop and report what is missing
instead of installing a tool or logging in. Each machine and each tool prepares
its own login; one login never vouches for another machine or tool. No identity
policy, check script, or pinned blob is needed; a leftover identity-check
script from an older install is not used, and deleting it is the user's call.

If the request does not say which operation is meant and the intent cannot tell
them apart, ask before doing anything.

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

1. Fix the full target (Step 2).
2. Fix the operation and the user's authorization (Step 2).
3. Choose one configured tool and confirm it can do this operation (Step 3).
4. Stop on a known blocker (Step 3).
5. Confirm the result at the level its kind of write requires before calling the
   step done (each operation's verify step):
   - **Read back** — read the result again by the URL or number the tool returned
     and check its target and its content or state.
   - **Returned result** — the tool reported success and the returned URL names
     the intended host, owner, repository, and parent; nothing is read again.
   Only a write clearly classified as an Issue progress comment, a PR Changes reply, or a PR progress reply
   uses the returned result. Everything else is read back, including a comment
   that cannot be classified and one that fits both levels. A `release` comment
   is read back too: the assignee removal that follows rests on it.
6. On a timeout or an unknown result, look up the actual state first; do not
   resend, and do not resend through another tool, until it is settled.

### Step 2 — Fix the target, the operation, and the authorization

1. Fix the full target — host, owner, and repository — and the platform as
   "Target and tool" says. A full Issue URL or a repository the user named
   fixes the target: every call uses it even when it differs from the checkout, and the
   report says they differ. Matching the host alone is not enough; a tool default that points elsewhere never replaces it and is not a reason to stop — every
   call names the target explicitly. Stop and ask only when the request itself
   leaves the target open: a partial name that matches no candidate, or a
   resolver result "Target and tool" says to ask about.
2. Confirm the operation and that the user authorized it. Choosing a tool never
   widens that authorization. Authorization comes from the user's instruction,
   never from an account: being able to write the repository does not mean the
   user asked for this write.

### Step 3 — Choose the tool and check what it can do

Choose the tool in the order "Target and tool" gives and run `tool.check`: confirm, in that tool's own context, that
it reaches the target and has the operation you need — Issue create for
`create`, comment create for `update`, comment create plus close with a state
reason for `close` (body edit is never needed), and for a queue operation the
reads and writes its own section lists. Read whatever
permission information it offers, and use it only for what it actually covers:
being able to read a public repository, or holding a repository role, does not
prove this token or App can create Issues or comments. One tool's login is never
evidence that another tool can act.

- **Known blocker** — not signed in, wrong target, missing capability, or an
  explicit permission denial: stop and report it. A missing capability or an
  unavailable tool is not final when nothing named the tool and the next tool in
  the order has it: report the gap, then re-run this step for that tool within
  the same authorization. A denial is never resent through another tool.
- **Incomplete permission information, no known blocker** — go ahead with the
  authorized operation and judge it by the actual response. Never create a test
  Issue or comment just to find out whether you may.
- **Account restriction** — none by default: any configured, authorized account
  will do, and API and Git identities may differ. Only when the user in this
  task, or a trusted project rule (for example explicit text in `AGENTS.md` on
  the default branch), names an account for this operation, check the account
  the tool actually uses in that operation's own context. If it differs or
  cannot be shown, stop and report the restriction and the missing evidence.
  Never switch accounts or write a credential parser to pass. A rule that only a
  candidate PR changes does not loosen an existing restriction; following it
  needs the user's separate authorization.

Leave logins, tokens, and configuration alone: do not parse credential helpers,
tokens, or SSH keys, never ask Git's credential helpers for secrets, and report authentication
problems for the user to fix. When you record a tool, account, or failure, keep
to non-secret metadata — the account the tool reports and where it came from, or
`unavailable` — and never borrow another tool's login as evidence. Nothing from
credential configuration goes into output, reports, or Issues.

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

Read only the group that matches the requested operation:

- Read [references/issue-lifecycle.md](references/issue-lifecycle.md) for `create`, `update`, or `close` (includes Step 1 material gathering and layouts for Goal, Changes, and Closure).
- Read [references/issue-queue.md](references/issue-queue.md) for `next`, `claim`, `release`, `triage`, or `block` (includes queue state, one-item-at-a-time writes, and recovery rules).

## Reporting

Say what now exists remotely (Issue, comment, or Closure URL, and the read-back
state and reason after close), what was read but not changed, and what is still
open — for example a source that is still local-only, an omitted
`AI-Assisted-By` and why. When one step succeeded and a later one failed,
report both. A simulated or replayed run is
never reported as a real write.

## References

- Read [references/examples.md](references/examples.md) when writing a kind of body or comment you have not
  written in this session, or for a human author, an unknown model, a
  relayed report, or a legacy Issue: it follows one piece of work from create
  through progress, a handover summary, and closure.
