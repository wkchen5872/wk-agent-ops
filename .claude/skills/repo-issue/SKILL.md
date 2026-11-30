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
  relationship between two Issues. Every write checks
  the full repository target and authorization first and is read back. Works through gh or a configured GitHub
  MCP. Use whenever the user asks to open, register, link, update, reply to,
  hand off, or close a GitHub issue for a Work Item, a change, or the current
  work — for example "建立 issue", "開 issue", "更新 issue", "回覆 issue",
  "關閉 issue", "把這個 change 登錄到 GitHub", "用這個 WI 開 issue", or just
  "git issue" — and for the queue, "有哪些票可以接", "下一張可以接的票",
  "接下一張", "認領 #3", "這張我來做", "放棄認領", "這張我不做了",
  "標成 ready-for-agent", "這張可以給 agent 做了", "分流 #12", "#8 被 #3 擋住",
  "#8 不用再等 #3".
license: MIT
compatibility: "Requires git and either GitHub CLI (gh) or a GitHub MCP, already configured for the target host. Optional: openspec CLI."
metadata:
  author: wkchen
  version: "3.0"
---

# GitHub Issue

A thin entry for the Issue side of the GitHub handoff. The Issue explains the
work so someone who reads only GitHub understands the problem, scope, and
intended result; later iterations are kept as comments, and closing leaves a
Closure summary behind.

This skill holds everything these operations need: the write checks, the
shared content / Next actions / trailer frame, the attribution trailer rules,
and the layouts for the Issue body, update comments, and Closures. Take layouts from here rather than
from memory; [references/examples.md](references/examples.md) shows them filled
in.

## Dedicated agent

A session may delegate one operation to the `repo-issue-agent` (Claude Code
`.claude/agents/`, Codex `.codex/agents/`). The agent follows this skill
unchanged and posts with the caller's identity: the caller passes the
operation, the full repository and Issue target, the content or report path, and
its own `tool` and `model`. The trailer uses the caller's `tool` and `model`,
never the agent's own, and the agent adds no line of its own. With a missing `tool`
the agent posts nothing and reports it; with a missing `model` it omits the
`AI-Assisted-By` line, reports that, and still posts. The queue operations that
post nothing — `next`, `claim`, `triage`, `block` — need neither; `release` posts
its summary and needs both. The caller keeps the
authorization and gets back `confirmed`, `unconfirmed`, or `failed` with the URL
or reason, the confirmation level, and for `claim` its claim status.

## What this skill may change

| Operation | Needs | Side effect when authorized |
|---|---|---|
| `create` | A source (Work Item, Change, branch records, or the session); the target from "Target and tool" | Creates one Issue with its triage label and native blockers, or returns the existing one unchanged |
| `update` | The Issue (URL, number, or a uniquely associated source), what changed | Adds one progress comment to that Issue |
| `close` | The Issue, and the reason: completed with acceptance evidence, or cancelled | Adds one Closure comment, then closes only that Issue as completed or not planned |
| `next` | The target repository | None — read-only: lists the takeable Issues and writes nothing |
| `claim` | The Issue, or none for the first takeable one | Assigns the acting account to that Issue; after a collision removes it again |
| `release` | The Issue the acting account holds, and the reason | Adds one summary comment, then removes the acting account from the assignees |
| `triage` | The Issue and the triage state the user names | Leaves exactly that triage label on the Issue; may create the missing label in the repository |
| `block` | The blocked Issue, its blocker, and whether to add or remove | Adds or removes that one native blocked-by relationship |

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
  "Attribution trailer" below defines it: the default two lines, or a valid
  repository override's lines (read `docs/agent-trailers.md` before composing).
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

Content an agent composes or posts — a commit message, an Issue body or comment,
a PR description or reply — ends with the attribution trailer. By default it is
two lines:

```text
Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

- **Tool** — the tool writing now. Add an email only from this verified
  mapping; every other tool, including Pi, is written by name alone, and an
  address is never guessed:

  | Tool | First line |
  |---|---|
  | `Codex` | `Co-Authored-By: Codex <noreply@openai.com>` |
  | `Claude Code` | `Co-Authored-By: Claude Code <noreply@anthropic.com>` |
  | any other (`Pi`, `Antigravity`, …) | `Co-Authored-By: <tool>` |

- **Model** — the model the current root session knows when it writes, at the
  precision it is known. A model the launcher stated when starting the session
  counts as known only while the session has no later information about its
  model; after a switch, write the current one. Unknown: omit the whole `AI-Assisted-By` line,
  report the omission, and still complete the write.
  Never write a tool name, a placeholder, or a model taken from source records,
  history, or another agent.
- Each write describes the session writing now and never accumulates earlier
  rounds' attribution. The trailer carries no session identifier, posting-agent
  line, role, machine alias, time, absolute local path, hostname, or credential.
- Content a human writes and posts with no agent involved carries no trailer.
  Content an agent composes or posts — even at a human's request — carries that
  agent's trailer.

**Repository override.** A repository may replace the default with
`docs/agent-trailers.md`, a repository-owned, version-controlled Markdown file
with exactly one fenced code block; that block is the template. Read the file as
it is in the working tree the write is made from, uncommitted edits included.
It applies only when the write targets that checkout's own repository — for a
PR, when the base or the head is that repository. A write to another
repository, or one made with no working tree of the target, uses the default;
an override is never fetched over the network. The installer never creates or
changes this file. No file: use the default and report nothing.

The template is valid only when all of these hold:

- exactly one `Co-Authored-By` line, whose value is `{tool} {email}` or `{tool}`;
- exactly one `AI-Assisted-By` line, whose value is `{model}`;
- every other line is literal `Key: value` text with no placeholder — `{tool}`,
  `{email}`, and `{model}` are the only placeholders, filled as in the default;
- no line uses a reserved key: `Committed-By`, `Refs`, `Closes`, `Fixes`, `Resolves`, `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`;
- no literal value contains an absolute local path, a hostname, a credential, or a session identifier,
  or pairs a closing keyword (any form of close, fix, or resolve) with an Issue
  or PR reference — `Note: Fixes #19` is invalid, `Team: platform fixes squad`
  is not.

Keys are compared without regard to letter case, as Git does: `refs: #33` is the
reserved `Refs`, and `Co-Authored-By` with `co-authored-by` is a duplicate. So an
override can only reorder the lines, keep or drop the email, and add literal
lines; it never hard-codes the tool or model or brings back a removed field.

An invalid or unreadable override falls back to the default and reports the reason; the
writer still completes the write, and only the trailer changes — the target,
content, references, and every other decision stay as they would be with no
override file.
<!-- attribution-trailers:end -->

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
"Pause and transfer summaries" asks for. Do not keep the record's layout (Sessions,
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
"Every post" above.

### Triage label and native blockers

**The triage label.** The new Issue gets the triage label the user named
(for example "an agent can pick this up right away" is `ready-for-agent`), or
`needs-triage` when the user named none. When the user asked for no label, add
none and create none in the repository. The labels and their fixed descriptions
are in "Operation: triage".

**Native blockers.** A dependency in the material that is a confirmed Issue,
released when that Issue closes, is written in `## Dependencies` and is also
recorded as a native blocked-by relationship. Every other wait — a pull request
to merge, a deployment, an acceptance, an Issue on another host — stays only in
`## Dependencies`.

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

#### Either way A denial is reported as a denial; nothing was created. If the readback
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
same comment becomes a summary: follow "Pause and transfer summaries" above.
Everyday progress stays a short Changes comment.

A request to reply to an Issue is this same append-only comment.

### Step 6 — Comment, then verify

Run `issue.comment`. A progress comment is confirmed from the returned result:
the tool reported success and the returned URL names the target host, owner, repository, and Issue.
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

## Queue state

The work queue answers three questions, each with one mechanism that no other
mechanism repeats:

| Question | Mechanism | Value |
|---|---|---|
| Where triage left the Issue | Its triage label: at most one of the five | `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix` |
| Whether someone is on it | Its assignees | Any assignee means it is claimed |
| Whether another Issue blocks it | The platform's native blocked-by relationship | Any open blocker means it is blocked |

There is no in-progress or blocked label: a label says only where triage left the
Issue. The body's `## Dependencies` section still states every dependency and its
release condition for people, but the queue never reads it.

**Queue writes change one item at a time.** An assignee, label, or dependency
write adds or removes exactly the named account, label, or relationship. It
never sends a whole replacement set built from an earlier read: someone assigned
or labelled between that read and the write would be dropped, and a later
read-back could not show it. A tool that can only replace the whole set is
missing the operation; that is decided before any write, and the next tool in
the order is checked. No operation assigns or removes an account other than the
acting one.

## Operation: next

`next` lists the Issues that can be taken. It is read-only: it needs the target
(Step 2) and a tool that can read the queue (Step 3), but no write
authorization, and it writes nothing — no label, assignee, comment, or
dependency. A target the resolver leaves open is asked about before any remote
call, as for every operation.

In Step 3 the tool must be able to read every open Issue to the last page, and
for each Issue its labels, all of its assignees, and its blockers with their
state, in a way that shows whether each set was read completely. A tool that
cannot is missing the operation.

### Step 4 — Read the open Issues

Run `issue.queue`: every open Issue of the target with its labels, assignees,
and blockers. When an Issue's labels, assignees, or blockers were not all
returned, read the rest with `issue.read` for that Issue.

### Step 5 — Keep the takeable ones

An Issue can be taken only when all four hold:

1. It is open.
2. Of the five triage labels it carries exactly one, and that one is `ready-for-agent`.
3. It has no assignee.
4. It has no open blocker in the platform's native dependencies.

Only these four machine-readable facts decide. The body and comments are not
read for this: a `## Dependencies` section, a "waiting for" comment, or a
mention of another Issue neither adds an Issue nor removes one.

Order the takeable Issues by Issue number, ascending. Every Issue left out gets
the first of these reasons that applies:

- **not ready for an agent** — no triage label, or its one triage label is another;
- **inconsistent triage labels** — two or more of the five;
- **claimed** — it has an assignee (name the holders);
- **blocked** — it has an open blocker (name the blockers);
- **unknown state** — its labels or assignees were not read completely;
- **unknown dependency state** — its blockers were not read completely.

**Completeness.** A judgement about a whole set rests only on a read that shows
the set is whole:

- **The Issue list** is complete only when the tool shows the last page was
  read. Otherwise report the known takeable Issues as an incomplete list and say
  that its first entry may not be the lowest number. An incomplete list with no
  takeable Issue is reported as incomplete — never as "nothing can be taken".
- **An Issue's blockers** are complete only when the number returned equals the
  total the tool reports and every blocker has its open or closed state. Fewer
  returned than the total, a blocker without a state, or a failed read: read the
  rest, and when that is not possible leave the Issue out with an unknown
  dependency state. "No open blocker" — and "this blocker is absent", wherever
  the skill says it — is concluded only from a complete blocker list.
- **An Issue's labels** are complete only when every label was read (the number
  returned equals the total), or when the read answers for each of the five triage labels
  whether the Issue carries it. Otherwise read the rest, or leave the Issue out
  with an unknown state: an unread page can hide a second triage label.
- **An Issue's assignees** are complete only when the read covers every kind of
  account the platform can assign — accounts that are not users, such as bots,
  included — and the number returned equals the total. A field that returns only
  user accounts is not complete. Otherwise leave the Issue out with an unknown
  state.

### Step 6 — Report

Report the ordered list with each Issue's number, title, and URL, and say
whether the list is complete. With a complete list and nothing takeable, say
that no Issue can be taken and give the count for each reason. List the Issues
left out for inconsistent triage labels, an unknown state, or an unknown
dependency state by number, so someone can fix them. Nothing is claimed here:
taking an Issue is a separate request.

## Operation: claim

`claim` takes an Issue by assigning the acting account and reading the Issue
back. The acting account is the account the selected tool actually acts as
(`viewer.read`) — not the git author and not the model. Claim writes only its own
assignee: it changes no label, posts no comment, and never assigns or removes
anyone else. The assignee is the signal that the Issue is taken.

In Step 3 the tool must be able to read the acting account, read the Issue as
completely as "Operation: next" requires, and add and remove one assignee
without sending the whole assignee list ("Queue writes change one item at a
time"). A tool that can only replace the whole list is missing the operation,
decided before any write.

### Step 4 — Read the account and the Issue

Run `viewer.read` for the acting account, then `issue.read` for the Issue's
state, assignees, labels, and blockers, each judged complete by the
"Completeness" rules of "Operation: next".

### Step 5 — Decide whether it can be taken

Each stop below writes nothing and reports `not-takeable` with its reason,
except `already-claimed`:

- **Closed** — stop.
- **Another account is assigned** — a user, a bot, or any other assignable
  account: stop and name the holders. Do not join it or take it over.
- **Only the acting account is assigned** — `already-claimed`; nothing is
  written. It may be another session's claim, an earlier claim that was not
  confirmed, or a manual assignment; GitHub cannot tell them apart, so whether to
  continue is the user's decision.
- **An open blocker, or an unknown dependency state** — stop.
- **Assignees or labels not read completely** (unknown state) — stop.
- **Its triage label is not `ready-for-agent`, or it has none** — claim it anyway
  when the user named this Issue: a person may take a `ready-for-human` Issue.
  State the current triage label, or that it has none, in the result; an Issue
  without a triage label may be one whose create has not finished.

### Step 6 — Assign, then read back

Run `issue.assign` for the acting account. It is this session's first write for
the Issue — before any comment, label, branch, commit, or code change for it.
Then run `issue.read`, and decide only from this read-back:

- **Exactly the acting account** — `claimed`.
- **The acting account and someone else** — a collision. Run `issue.unassign`
  for the acting account only, then `issue.read`, and report `collision` with the
  other accounts and the withdrawal result. Start no work.
- **The acting account is not there** — `failed` (for example the account cannot
  be assigned). Start no work and do not send the assignment again.
- **The read-back cannot show every assignee, or it failed** — `unconfirmed`.

| Situation | Result | What may follow |
|---|---|---|
| The platform denies the assignment | `failed`, the denial reported | No other tool, no resend |
| The assignment times out or its result is unknown, or the read-back fails or is incomplete | `unconfirmed` | No work and no resend; run `issue.read` first. Reading only the acting account later is `already-claimed`, and the user decides |
| Collision, withdrawal read back | `collision`, `withdrawal=confirmed` | No work |
| Collision, withdrawal denied or unknown | `collision`, `withdrawal=failed` or `withdrawal=unconfirmed` | No work and no other tool; say the acting account may still be assigned, for the user to handle |

After a collision, claim does not take another Issue on its own; taking one is a
new request.

When the claim holds and the body has a `## Dependencies` section, quote that
section unchanged in the result for the claimer to check. It does not block the
claim; only native blockers do.

### With no Issue named

1. Run "Operation: next". When its list is incomplete, stop and claim nothing:
   its first entry cannot be shown to be the lowest number.
2. Take the first Issue and run Steps 4 and 5 on a fresh read. Before writing,
   confirm again all four conditions of `next`, including that `ready-for-agent`
   is still its only triage label. An Issue that no longer meets them is skipped
   for the next one in the list — that is not a collision. Then Step 6.
3. When the list runs out, report that no Issue can be taken, with the counts
   `next` gives; nothing is written.

### Known limits

Checking and then assigning is not atomic: two accounts can assign themselves in
the same moment. The one that reads back first may see only itself and start;
the later one sees both and withdraws, so the earlier claim stands, which is the
right outcome. Only when each sees the other do both withdraw. Two sessions on
the same account cannot tell each other apart through the assignee; the user
arranges that one account does not run two sessions that pick Issues on their
own. There is no lock.

## Operation: release

`release` gives a claimed Issue back: first one comment that says where the work
stands, read back, then the acting account's own assignee removed and the Issue
read back. Labels and other assignees are not changed. The comment is a post, so
it ends with the attribution trailer.

It needs the Issue, the reason, and the user's authorization. In Step 3 the tool
must be able to read the acting account; read the Issue and every comment on it
to the last page, with each comment's author, identifier, and time; post and
read back one comment; remove one assignee without sending the whole list
("Queue writes change one item at a time"); and read the acting account's
assignment events on the Issue.

### Step 4 — Check the claim and set the boundary

Run `viewer.read` and `issue.read`. When the Issue's complete assignee list does
not include the acting account, stop: there is no claim to release, and nothing
is written.

Read all of the Issue's comments with `issue.read`, to the last page, and record
the identifier of the last one — or "none" — as this attempt's **boundary**.
Without a complete read there is no boundary: stop and report.

### Step 5 — Compose the comment

Use the update comment layout and write it as "Pause and transfer summaries"
asks: the current progress, the confirmed decisions, the unfinished work, the
reason the Issue is given back, and Next actions, then the trailer. Keep the
prepared text exactly; a rerun compares it word for word.

### Step 6 — Post the comment and read it back

Run `issue.comment`, then `comment.read`, which returns the comment's parent
Issue, author, creation time, and text. Confirm that the comment is on this
Issue, by the acting account, and has the prepared text; keep its creation time
for the checks below. This is a read-back, not the returned-URL level of a
progress comment. When the read-back shows no author, keep the assignee and report the
comment as `unconfirmed`: neither the text nor the account the tool signed in
with stands in for the author. When it shows another author, keep the assignee:
that comment is not this release's.

### Step 7 — Remove the own assignee and read back

Only after the comment is confirmed, run `issue.unassign` for the acting account,
then `issue.read`. The read-back must show that the acting account is no longer
assigned, with the other assignees and every label as they were; someone
assigned in between stays.

### Partial results and reruns

The comment and the removal are reported separately, each `confirmed`,
`unconfirmed`, or `failed`.

| Situation | Report | On a rerun |
|---|---|---|
| The comment times out or its result is unknown | Comment `unconfirmed`; nothing removed | With the prepared text and the boundary still in this session: read every comment past the boundary, reuse one that qualifies, and post again only when all were read and none qualifies |
| Comment confirmed, removal denied or failed | The comment URL, removal `failed`, the Issue still held by the acting account | With the comment URL this same attempt reported: read it back to confirm it is on this Issue and by the acting account, confirm the same claim (below), then only remove |
| Removal sent, read-back failed | The comment URL, removal `unconfirmed` | Run `issue.read` first. The acting account gone: done, nothing resent. Still assigned: confirm the same claim (below) before sending the removal again |

**This release's comment.** An existing comment counts as this release's only
when it is on this Issue, by the acting account, and either
(a) its text equals the prepared text word for word and it lies after the boundary, or
(b) its URL is the one this same attempt reported — this session's own result, or
a URL the caller hands back together with that result.
Text alone is not enough: the same account may have used the same words when it
released the Issue last week, and that comment lies before the boundary. A URL
known only as "some earlier comment" is not (b).

**Posting again.** Post a second comment only after every comment past the
boundary was read, to the last page, and none qualifies. When the comments past
the boundary were not all read, when more than one qualifies, when the earlier
post may still be taking effect, or when the boundary is lost (another session
without the earlier result), remove nothing and post nothing: list the acting
account's recent comments on the Issue as candidates and report the uncertainty
or ask.

**The same claim.** A comment that qualifies is still not enough on a rerun: the
earlier removal may in fact have succeeded with only its read-back lost, and the
account may have been assigned again since. Before a rerun sends the removal,
run `issue.assign-history` for the acting account on this Issue and compare it
with the release comment's time:

- an unassignment of the acting account later than the comment — the earlier
  release completed. Report it as completed; a current assignment is a new claim
  and is left alone;
- every assignment and unassignment of the acting account earlier than the
  comment, and the acting account still assigned — the same claim: remove it;
- an event in the same second as the comment, or any event whose order against the comment cannot be established — times are kept only to
  the second, so an unassignment and a new assignment can share the comment's
  second — keep the assignee and report the removal as `unconfirmed`;
- events that cannot be read, or were not read completely — keep the assignee and
  report the removal as `unconfirmed`; never resend the removal on the strength
  of the old comment.

## Operation: triage

`triage` sets an Issue's triage state on the user's instruction. The user must
name the state — the label itself, or words whose meaning is clear, such as
"this one can go to an agent now". When the meaning is unclear, ask before any
write. An agent never decides on its own judgement to promote an Issue to
`ready-for-agent`, or to change any triage label it was not asked to change.

The five triage labels and the fixed description each is created with:

| Label | Description |
|---|---|
| `needs-triage` | Maintainer needs to evaluate this issue |
| `needs-info` | Waiting on reporter for more information |
| `ready-for-agent` | Fully specified, ready for an AFK agent |
| `ready-for-human` | Requires human implementation |
| `wontfix` | Will not be actioned |

Triage does not close the Issue — `wontfix` included; closing is `close` — and it
does not change assignees, state, body, or comments. Creating a missing triage
label is part of the triage authorization, not a separate question.

### Step 4 — Check the tool and read the Issue

In Step 3 the tool must be able to read the repository's labels, create a label,
add one label to an Issue, and remove one label from it, each without replacing
the whole set. A gap is handled before any write, by the tool order.

Run `issue.read`. When the Issue's only triage label is already the requested
one, write nothing and report that the state already holds.

### Step 5 — Make sure the label exists

Run `label.ensure` for the requested label: when the repository does not have
it, create it with the description in the table above and read it back; report
that it was created. An existing label is used as it is — its colour and
description are never changed. A refused creation stops the operation before
any Issue is written; it is not retried through another tool and not replaced
by text in a post.

### Step 6 — Add the new label, confirm, then remove the old ones

1. Run `issue.label` to add the requested label (one label, not the whole set),
   then `issue.read`. Continue only after this read shows the requested label on
   the Issue. When it does not, or the read fails, stop: remove nothing, and
   report the addition as `failed` or `unconfirmed`.
2. For each other triage label on the Issue, one at a time: run `issue.label` to
   remove it, then `issue.read`, and go on to the next only after the read shows
   the requested label still there and this one gone. A read that disagrees or
   fails stops here; the remaining removals are not sent.
3. The final read must show the requested label as the only triage label, with
   every non-triage label the Issue had before still there. A label someone else
   added in the meantime stays and is not a difference.

Adding before removing means that whatever step fails, the Issue still carries
its old triage label or two of them, and two triage labels make it untakeable
by `next` — never an Issue with no triage label that silently drops out of every
list. Old triage labels are removed only after the new one is confirmed.

### Partial results and reruns

Report each part separately: whether the repository label was created, whether
the requested label was added, and which old triage labels are still on the
Issue. A created repository label is kept even when a later step fails. A rerun
starts from `issue.read` of the current labels and does only the missing steps.

## Operation: block

`block` adds or removes one native blocked-by relationship: the blocked Issue
waits for its blocker to close. The native relationship is the only thing the
queue reads for "blocked". It can express only "wait until another Issue
closes"; a wait for a merge, a deployment, or an acceptance stays in the body's
`## Dependencies` section, which keeps stating every dependency with its release
condition. `block` never edits either Issue's body, labels, or assignees.

### Step 4 — Confirm before the first write

1. `tool.check` shows that the selected tool can add, remove, and read native
   dependencies. Only a gap found here moves the operation to the next tool in
   the order. When no tool has it, write nothing and report that the
   relationship was not recorded; the `## Dependencies` text stays as written.
2. Both Issues are fixed by their full identity — host, owner, repository, and
   number — and both can be read (`issue.read`).
3. Refuse, writing nothing: the blocked Issue and the blocker are the same Issue;
   or the blocker is on another host — a native relationship does not span hosts.

### Step 5 — Compare, write one relationship, read back

Run `issue.read` for the blocked Issue's complete blocker list (complete as
"Operation: next" defines it). Compare by host, owner, repository, and number:
an Issue with the same number in another repository is a different Issue. When
the relationship to add is already there, or the one to remove is already gone,
write nothing and report that it already holds.

Run `issue.block` to add, or `issue.unblock` to remove, that one relationship —
never a whole list. Then run `issue.read` for the complete blocker list again
and match it by full identity: the added blocker present, or the removed one
absent. When the list cannot be read completely, the result is `unconfirmed`.

### Write errors are write results

An error returned by a dependency write is that write's result, not a missing capability. A refusal — the platform says the relationship would form a
cycle, or permission is denied — is reported as a denial and stops. A `404` may
mean the endpoint is missing or the Issue was not found, and the two cannot be
told apart, so it is a failed write. Neither is resent through another tool;
"missing capability" is decided only in Step 4, before any write.

## Reporting

Say what now exists remotely (Issue, comment, or Closure URL, and the read-back
state and reason after close), what was read but not changed, and what is still
open — for example a source that is still local-only, an omitted
`AI-Assisted-By`, or a trailer override that was ignored and why. When one step
succeeded and a later one failed, report both. A simulated or replayed run is
never reported as a real write.

## References

- Read [references/examples.md](references/examples.md) when writing a kind of body or comment you have not
  written in this session, or for a human author, an unknown model, a
  repository trailer override, a relayed report, or a legacy Issue: it follows one piece of work from create
  through progress, a handover summary, and closure.
