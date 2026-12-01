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
  base and head repositories (including forks) and is read back. Works through gh or a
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

This skill holds everything these operations need: the write checks, the
shared content / Next actions / trailer frame, the attribution trailer rules,
and the layouts for the description, review and fix replies, and Closures. Take layouts
from here rather than from memory; the references below show them filled in.

## Dedicated agent

A session may delegate one operation to the `repo-pr-agent` (Claude Code
`.claude/agents/`, Codex `.codex/agents/`). The agent follows this skill
unchanged and posts with the caller's identity: the caller passes the
operation, the full repository and PR target, the content or report path, and
its own `tool` and `model`. The trailer uses the caller's `tool` and `model`,
never the agent's own, and the agent adds no line of its own. With a missing `tool`
the agent posts nothing and reports it; with a missing `model` it omits the
`AI-Assisted-By` line, reports that, and still posts. The caller keeps the
authorization and gets back `confirmed`, `unconfirmed`, or `failed` with the URL
or reason.

## What each operation may change

| Operation | Needs | Side effect when authorized |
|---|---|---|
| `create` | The work to open as a PR (local or already pushed); material to describe | Checks, a scoped commit and a normal push when needed, then one Draft PR — or returns the existing open one |
| `update` | The PR, what to change | Rewrites the authorized parts of its description |
| `reply` | The PR, this round's review, fixes, progress, Closure, or report | Adds one top-level comment |
| `close` | The PR, and why it ends without a merge | Adds one Closure comment, then closes only that PR without merging |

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
each is read from (create Step 2a), goes through the remote name, never forces,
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
  gap, and give the source as unknown, as "Expected, not done" says; no closing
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

## Closing an Issue on merge

Only a pull request description may carry a closing keyword, and only in one
form: the References line `- Closes #N`. `create` and `update` decide between
`- Closes #N` and `- Refs` with the same eligibility below; every reply, every
commit — the one `create` makes included — and every Issue post uses `Refs`.

### Closing eligibility

For a confirmed Issue this PR directly addresses, write `- Closes #N` only when
all seven hold; otherwise write `- Refs` and report why:

| # | Condition | When it does not hold |
|---|---|---|
| 1 | The Issue is in the PR's base repository | `- Refs <full URL>` |
| 2 | The PR's base is that repository's default branch | `- Refs #N`; the platform does not close from this base |
| 3 | The tool does not show the repository's closing of linked Issues on merge as disabled | `- Refs #N`; the setting is disabled |
| 4 | The user did not ask to keep the Issue open | `- Refs #N` |
| 5 | The published work includes implementation, not only design | `- Refs #N` |
| 6 | Evidence shows this PR completes the Issue's whole scope: (a) every acceptance criterion of the Issue matches a published change and its verification result, or (b) the user explicitly confirms that this PR completes the whole Issue | `- Refs #N`; name the missing evidence |
| 7 | The Issue needs no acceptance that can happen only after merge (real data, a check after deployment) | `- Refs #N` |

- Item 6 needs positive evidence. That the material mentions no remaining work
  is not evidence: an Issue with no checkable acceptance criteria and no
  confirmation from the user stays `Refs`, reported with what is missing.
- Asking for the closing form and confirming that the work is done are two
  things. "Make #19 close on merge" meets item 4, not item 6. Item 6 (b) needs the
  user to say that the work completes the whole Issue; when only the form was
  asked for and (a) does not hold, ask whether the user confirms that, and do not
  write `Closes` meanwhile.
- One Issue gets one form. When more than ten Issues qualify, ask before
  writing: the platform links at most ten.
- A setting (item 3) the tool cannot read does not block; the report says that
  whether the Issue closes depends on the repository setting.
- Inputs: the Issue's text, acceptance criteria, and state from `issue.read`;
  the base, the default branch, and the published head and changes from
  `pr.read` and `compare.read`; verification from the description's Verification
  and this round's material.

**The basis line.** Writing `- Closes #N` also writes one line under
Verification that names the basis and the published head it applies to:

```markdown
- #19：全部驗收條件已涵蓋（head <完整 SHA>）
- #19：使用者確認此 PR 完成全部範圍（head <完整 SHA>；Issue 正文 sha256:<指紋>）
```

The fingerprint is the SHA-256 of the Issue body exactly as the tool returned it
when the user confirmed, and the head is the full SHA of the published head.

**Checking again.** When `update` describes a newer published head, and before a
ready-to-merge Closure, every `- Closes #N` line is checked against all seven
items again:

- Basis (a): compare the Issue's current text and criteria with the PR's current
  published head and verification, item by item.
- Basis (b): the confirmation holds only while the current published head equals
  the recorded SHA and the SHA-256 of the current Issue body equals the recorded
  fingerprint. When either differs, the line records only one of them, or the
  Issue body cannot be read, the confirmation no longer holds: ask the user to
  confirm again, or show (a). Never judge by the Issue's last edit time — time
  cannot tell an edit before the confirmation from one after it, and the
  description's own edit time is not when the basis was written.
- A `- Closes #N` with no basis line for that Issue (one added by hand, say) has
  no basis: it does not qualify until one is established.

**Expected, not done.** A written `Closes` line is reported as "merging is
expected to close #N", together with every Issue written as `Refs` and why.
After a merge, report in three layers:

1. Whether the PR is merged and whether the Issue is closed — each read on its own.
2. That this PR closed the Issue, only when `issue.closer` returns the closing event behind the Issue's current closed state and it names this PR.
   Merged plus closed is not enough: the Issue may have been closed by hand before
   the merge, or by another PR.
3. When the closing event cannot be read or names another source, the two states,
   with the source given as unknown or as read.

For the Issue's state in that report,
take the state, close reason, and close time from the read `issue.closer` decided on
when they differ from the earlier `issue.read`: all three come from that one read, never from two
different closes, and an earlier close reason is kept only when `closedAt` is the same. When it
returns the Issue open, report the PR as merged and the Issue as open, with no source. When
`issue.closer` failed or the tool lacks it, keep the `issue.read` state and give the source as unknown.

A merged PR whose Issue is still open is reported so; closing that Issue needs
`repo-issue close` and its own authorization. The skill governs only the line it
writes: the platform can close Issues in other ways (links added by hand,
closing keywords in commit messages), so a `Refs` line does not promise the
Issue stays open, and changing a line back to `Refs` only removes the skill's own
keyword. When `pr.read` shows closing links the skill did not write, report them.

## Operation: create

Run Steps 1–2, then Step 2a, and only then Steps 3–4: a push that would land in the wrong place,
or be read back from somewhere else, stops before the first remote call. If one open PR already
matches the base and the full head, return its URL and stop — no commit, no push, no description
rewrite.

### Step 2a — Confirm where the push goes

This step reads only the local resolver output and Git configuration; it makes no remote call. It
comes before any remote read, stage, commit, or push — so before `tool.check` and `pr.find` —
even when nothing needs committing:

- Take the remote the head branch would be pushed to and its `push=` lines from
  `scripts/resolve-repo`: git's own `git remote get-url --push --all <remote>`, with every `url`,
  `pushurl`, and `pushInsteadOf` already applied. There must be exactly one, its host confirmed
  (not `unconfirmed` or `unparsed`), and it must be the resolved base itself or a repository the
  user named as the head in this task (a fork). Several destinations, an unconfirmed or unparsed
  one, or a repository nobody confirmed stop here: report every destination's repository and ask,
  and never change the remote configuration to get past it.
- The `pushread=` line after that destination says where git reads it from after its `insteadOf`
  rewrites. It must be parsed, have its own host confirmed, and name the same host, owner, and
  repository as the `push=` line; a read side that matches by name over an unconfirmed host does
  not count. Otherwise stop and ask, before any remote read, stage, commit, or push.
- Writes go through the remote name (`git push <remote> …`), so git pushes to exactly the
  destination just checked; a URL given straight to `git push` would be rewritten by
  `pushInsteadOf` again. Reads — whether the ref already exists, and the readback after the push —
  go to `<push-url>`, the single line `git remote get-url --push --all <remote>` prints, which
  reaches the repository `pushread=` names. The URL is never written into a report or a post.
- When the work builds on a local predecessor branch that may have to be published as the base
  (Step 5, item 1), check the base remote's destination now in the same way: exactly one, host
  confirmed, the base itself, and its `pushread=` the same repository. Its push and readback later
  use that destination (`<base-push-url>`). A base remote that does not pass stops here too.


### Step 5 — Prepare and publish what the PR needs

Do only the stages that are missing, without asking again for routine work.

1. **Resolve the base** when it was not given: an existing PR or session decision
   about this branch, a verified predecessor branch the work builds on, or the
   repository's default branch — in that order. Never use the head's own
   tracking ref as the base. Say which base you used.
2. **Inventory and scope.**

   ```bash
   git status --porcelain=v1 --untracked-files=all
   git log --oneline <base-branch>..HEAD
   ```

   Sort every staged, unstaged, and untracked path into this PR's work or
   unrelated work, from the selected Change or Work Item, the session, and the
   actual diff. Paths you cannot place: list them and ask about those paths
   only. Unrelated work is left exactly as it is — never stash, reset, discard,
   or move it.
3. **Checks.** Run the project's required checks for this work. A failure that
   belongs to this work is fixed only within existing authorization; otherwise
   stop and report it — never skip a check or use `--no-verify` to get past it.
4. **Commit, only if this PR's changes are uncommitted.**

   ```bash
   git add -- <pr-paths>
   git commit --cleanup=verbatim -m "<message>" -- <pr-paths>
   ```

   `--cleanup=verbatim` stores the message byte for byte, so a repository's
   cleanup or comment-character setting cannot drop a trailer line; never add
   `#` comment lines or trailing blank lines to the message. The pathspec commit takes only `<pr-paths>`; other staged entries stay staged,
   and unstaged or untracked unrelated files stay as they were. Use the project's
   Conventional Commits style. `git-commit-writer`
   stages the whole worktree, so use it only when every changed path belongs to
   this PR — never as a whole-worktree helper on a mixed checkout. Hooks run;
   if one fails, nothing is committed and you report it.

   The message ends with its trailers, in this order:

   ```text
   Refs: <references>
   <attribution lines from "Attribution trailer">
   ```

   - `Refs:` is the first trailer, right before the attribution lines, and
     is left out when no reference is confirmed — never an empty value.
   - The attribution lines follow "Attribution trailer" above: the default two
     lines, or a valid repository override's lines in its order. You commit as
     the root session, so the commit adds no `Committed-By`.

   The `Refs:` line lists the Issues and PRs this work
   directly addresses, each confirmed by this session's user instruction or by a
   post already read: the References lines `- OpenSpec change: <id>` (an Issue
   that names this Change) and `- Refs #N` — in a pull request description also
   `- Closes #N`, an Issue of that pull request's base repository, written here as
   `Refs:` all the same — or an earlier post's Handoff `openspec-change`, `issue`, or `pull-request` field — for example an
   existing PR being reused. Closing words outside a References line are background. Never scan GitHub for more, and never infer one from
   a branch name or from a number a proposal merely mentions.

   - Only directly addressed work counts. Dependencies entries, earlier
     `depends-on` lines, passing mentions, background links (such as completed
     Issues a proposal cites for context), and `references` are left out unless
     separately confirmed as directly addressed.
   - Unknown, ambiguous, or conflicting targets — including posts that disagree
     about the direct Issue, or several Issues whose References name this Change
     when the user named none — are omitted and reported; they never block the
     commit and are never a reason to ask again.
   - The commit repository is the confirmed push target from the remote. A
     target in that repository on the same host is `#N`; anything else is its
     full HTTPS URL (`https://<host>/<owner>/<repo>/issues/<N>` or `/pull/<N>`).
     If the commit repository is unknown, keep only targets given as full URLs.
   - Deduplicate by host, owner, repository, and number — a `#N` and a URL for
     the same target count once. List local `#N` in ascending order, then
     external URLs in lexical order: `Refs: #7, https://github.com/acme/platform/issues/3`.
   - Use `Refs:` only — never `Closes` or `Fixes`, or any keyword that changes
     Issue or PR state. This holds even when the description will say
     `- Closes #N`: the commit says `Refs: #N`.
   - Only targets that exist at commit time count: the new PR has no number yet,
     so it is never guessed into the message. Work that is already committed is
     published as it is; never amend it, or add a commit, just to backfill a
     reference.

   `git-commit-writer` applies the same rules when it is used as the helper
   above; this step does not depend on it.
5. **Push, only if the remote does not already have this commit.**

   ```bash
   git ls-remote <push-url> refs/heads/<head-branch>
   git push <remote> HEAD:refs/heads/<head-branch>
   git ls-remote <push-url> refs/heads/<head-branch>
   ```

   Only the destination Step 2a confirmed is pushed to and read; a ref of the same
   name and commit in another repository (the base, for a fork head) is not
   evidence that the head is published. Push normally, never force. The remote
   head read from `<push-url>` must equal the local commit before the PR
   describes it. When the resolved base is an existing predecessor branch that is
   not on the remote yet, publish that branch as it is through the base remote whose
   destination Step 2a confirmed, and read it back at the base:

   ```bash
   git push <remote> <base-branch>:refs/heads/<base-branch>
   git ls-remote <base-push-url> refs/heads/<base-branch>
   ```

   Never create, merge, or rebase predecessor work for it. (A base remote whose
   destination or read side could not be confirmed already stopped at Step 2a.)
   A rejected push (non-fast-forward, denial) stops here: report Git's message
   and the remote head; never pull, rebase, or force to get past it.
6. **Compare what is now published** (Step 4's `compare.read`). Nothing ahead of the
   base: report that there is no PR to open.

Authentication or permission problems are reported as the actual failed
stage — not fixed by asking the user to say yes again, by switching accounts or
credentials, or by resending through another tool.

### Step 6 — Compose the description

Write it from what Step 5 actually published, with this layout:

```markdown
## Summary

<問題、影響與預期結果>

## Changes

<這個已發布版本實際改了什麼>

## Verification

<發布版本與實際執行的檢查、結果與尚未驗證的部分>

## References

- OpenSpec change: <已確認的 Change ID>
- Refs #<這張 PR 直接處理、不符合關票資格的 Issue 編號；跨 repo 時寫 Refs <完整 URL>>
- Closes #<符合「Closing eligibility」、預期合併時關閉的 Issue 編號>

## Dependencies

- <依賴的 Issue／PR URL>：<解除條件>

## Next actions

<下一步與負責方>

Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

Associations follow "Every post": References and Dependencies only when
confirmed — no branch line (the PR page shows the head), no Work Item, no empty
fields; later confirmations are added with `update`. Each directly addressed
Issue gets exactly one line, `- Closes #N` or `- Refs`, as "Closing eligibility"
decides; a `Closes` line adds its basis line under Verification. `- Refs #N`
names work this PR addresses without authorizing its closure — closing that
Issue is a separate `repo-issue close`. The report says which Issues merging is
expected to close and why each other one is `Refs`; when only the closing form
was asked for, it asks whether the user confirms completion. The title says what the work is for, with no required
Change ID prefix; a design-stage PR may say it is the design. Then the work: what the problem is and whom it affects,
what is in and out of scope, the design or the published changes, how the
published version was checked, and what is still open, as far as the material
supports each. Summary, Changes, and Verification are the default headings; pick
others that fit (Design, Open questions) and add no empty sections. Do not keep
a record's layout (Sessions, coordinators, decision IDs, per-agent next
actions), do not shorten the tasks list group by group, and do not post bare IDs
in place of an explanation. Point to a task plan by linking it,
without enumerating its groups or counts. A design-only PR describes the design and
claims no implementation. Never invent a decision, number, owner, date, or test
result.

**Next actions** says what happens next to this published version — usually who
reviews which head — with the owner and condition when known, or what still
needs confirming. The trailer follows "Every post" above.

### Step 7 — Create, then verify

Run `pr.create` as a Draft, then `pr.read` on the number or URL it returned.

Always name the head owner (`<head-owner>:<head-branch>`), so no tool can pick
another fork's branch of the same name; stop if the selected tool cannot express it. The read-back head repository, owner, base branch,
and head SHA must all equal what was selected and published. If the readback
fails, report the returned URL as created but unconfirmed and do not create
again.

### Partial results and reruns

Report each stage on its own: committed (SHA), pushed (remote head), PR created
(URL), read back. A later failure never undoes an earlier stage: a commit whose
push failed stays committed; a pushed branch whose PR failed stays pushed. Before
any retry — after a failure, a timeout, or an unknown result — read the local
commits, the remote ref, and the existing PRs (Step 4), then do only what is
still missing. Never commit the same work twice, push again "to be safe", or
create a second PR; if the state stays unclear, report that instead.

## Operation: update

1. Confirm the PR (Step 4) and that the tool can edit it. Read the latest
   description from the structured response (`--json body`), not `--jq .body`,
   which appends a newline every round trip.
2. Change only what was authorized: associations confirmed since (a Change or
   an Issue as a References line, a dependency with its release condition), the
   work sections, Verification, and Next actions — all for the same currently
   published head. Changes, Verification, and Next actions must all describe the
   same published version. Unrelated human text, approval evidence, and every
   comment stay as they are. First classify the description; the first match wins:

   | Class | How to recognize it | What update does |
   |---|---|---|
   | Earlier format | A `## Handoff` heading, an `## Author` heading, or the legacy `<!-- wk-agent-ops:handoff:start -->` and `<!-- wk-agent-ops:handoff:end -->` markers — any one | Edit the authorized work sections where they are (inside the markers when there are markers); add a newly confirmed association as a References line; the Handoff block, the Author block, human notes, and approval evidence stay byte-identical; append no trailer |
   | Current format | None of those, and the body ends with an attribution trailer | Edit the authorized sections and References lines; replace the trailing trailer with this updating session's |
   | Plain | None of those, and no trailing trailer (for example a description a human wrote) | Edit the authorized sections; add a newly confirmed association as a References line; append no trailer |

   In short, update only ever replaces an existing trailing trailer, never adds one,
   and never touches an earlier block. A description with only the markers and
   neither heading is Earlier format. Its `openspec-change:` and `repository:`
   keys stay readable evidence and need no migration.

   **Where a new References section goes.** The editable region is the text
   inside the markers when they exist, otherwise the whole body. An existing
   `## References` in the region is extended; never add a second one. Otherwise
   add the section immediately before whichever comes first in the region:
   a `## Next actions` heading, an `## Author` heading, or the trailing trailer;
   with none of them, at the end of the region. So a marker-only body gets
   References inside the markers at their end and nothing outside them, and a
   handwritten body with only a Goal gets it at the end, with no trailer.

   Broken or duplicate markers, repeated headings, or an Author block with no
   clear end: ask — never replace the whole body to "move it to the new format".
3. **Closing lines.** The References line of each Issue follows
   "Closing eligibility", and only these changes are made to it:
   - **To `Closes`** — only when the user explicitly asks, and only when all seven
     items hold. The request itself meets item 4 only; item 6 still needs (a) or
     the user's confirmation that the work is complete (b). Otherwise the line
     stays `- Refs` and the report says why, asking for (b) when that is what is
     missing. A line changed to `Closes` gets its basis line.
   - **To `Refs`** — when the user asks. And when this update describes a newer
     published head, every existing `- Closes #N` line is checked again; one that
     no longer qualifies (scope removed, a post-merge acceptance added, a basis
     that lapsed) becomes `- Refs` in this authorized update, and the report says
     why. Update never changes a line to `Closes` on its own: the automatic
     correction only goes toward `Refs`.
   - Otherwise both kinds of line stay as they are. Only that References line
     changes; everything else follows the rules above.
4. If another writer is known to be updating the same description, stop and ask
   the user to name one writer; you may suggest a reply for your content, but post
   one only if the user asks.
5. Write back and verify:

   Run `pr.edit-body`, then `pr.read`.

   Take the exact body from the structured response before editing: a
   text-output read such as `--jq .body` adds a trailing newline every round
   trip, and shell `$(…)` strips one. Confirm the unauthorized parts are
   byte-identical to before. A failed readback is reported as updated but
   unconfirmed; a timeout is reconciled by reading the body again before any
   retry. Reading before writing does not remove a race, and this skill offers
   no lock or atomic merge.

This is for PR descriptions only: an Issue body is never rewritten, and
Issue updates are new comments through `repo-issue update`.
`update` never stages, commits, pushes, merges, changes the base, closes,
switches Draft/Ready, or replaces labels or assignees wholesale; each of those
needs its own authorization.

## Operation: reply

1. Confirm the PR (Step 4) and that the tool can comment. Read the existing
   comments that matter so the reply does not repeat an earlier round.
2. Compose one comment in the shared frame ("Every post" above): the body, then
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
     changes hands it is the summary that "Pause and transfer summaries" above
     defines, naming the published head; it links earlier rounds instead of
     reposting every finding.
   - **Closure** (layout below) — when the reviewed head is ready to
     merge, or after a merge the user asks to summarize: Outcome, Delivered,
     Verification, Remaining work, and Next actions pointing at the authorized
     merge or follow-up. It says "ready to merge" until a merge has actually
     happened, records real merge evidence afterwards, and never closes or
     merges anything itself. A ready-to-merge Closure first reads the current
     description and checks every `- Closes #N` line again against "Closing
     eligibility". When all still qualify, it says in plain words which Issues
     merging is expected to close — never a keyword form such as `Closes #19`,
     which the platform would act on. When any no longer qualifies, the
     ready-to-merge Closure is not posted: report it, because correcting the
     description is an `update` with its own authorization. A Closure after a
     merge reports in the three layers "Closing eligibility" defines.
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
[references/approval-records.md](references/approval-records.md) when you need to record an approval on the PR or look one up there;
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
   `references/approval-records.md` as a reply, inside the shared frame and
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

## Operation: close

Close ends one PR without merging: post the Closure first, confirm it, then
close. A close request covers that PR only. The Issues it addresses, its
dependencies, other PRs, and its branch stay exactly as they are — closing an
Issue is a separate `repo-issue close`. A PR whose work is done and ready to
merge is not closed: post its Closure with `reply` and leave the merge to the
authorized flow.

1. **Read before any write.** Read the PR (Step 4): state, head, body, and the
   latest comments, and fix the reason from evidence — cancelled, superseded by
   a named PR, or done elsewhere. No evidence for the reason: ask. A PR that is
   already merged or closed counts as ended: report its actual state, do
   not close or reopen it, and post a missing Closure only when the user asks
   for one (recording real merge evidence for a merged PR).
2. **Post the Closure and read it back.** Use the Closure layout under "Reply
   layouts": Outcome (about to close, and why — never "closed" yet), Result, Verification
   (what the existing reviews covered, and that nothing was merged), Remaining
   work (for example "Issue #42 stays open; continued in PR #61"), Next actions,
   trailer. An Issue the description names with `Closes` is not closed by
   closing the PR: the Closure says that the closing line did not take effect and
   the Issue stays open. Post it with `pr.comment`, then read it back with `comment.read`.

   Do not close on a summary that timed out or failed readback: list the PR's
   comments and compare first, and never post it twice.
3. **Re-check, then close.** Read the PR again. A new head or new comments since
   the summary was prepared are reconciled first — a follow-up Closure covering
   the difference, or a question to the user.

   Run `pr.close`, then `pr.read`.

   The branch stays; nothing is merged. The readback must show `CLOSED`.
4. **Partial results and reruns.** Report the Closure URL and the PR state
   separately. Summary confirmed but close denied, failed, or unconfirmed: keep
   the URL, report the PR as still open or uncertain, and leave the summary's
   wording as it is. A rerun reads the comments and state first, reuses a
   confirmed Closure that still covers the PR, and does only what is missing.
   Nothing is resent through another tool while its state is uncertain, and no
   Issue is touched either way.

## Reporting

Keep apart: what was read, what was written and confirmed by readback, what was
written but unconfirmed, and what failed. Report the PR or comment URL, the
published head the description refers to, the tool used, the trailer values
(and why the model was omitted or an override ignored), and anything not yet
published. After a partial failure, say exactly which targets completed so a
rerun does not repeat them. A simulated or replayed run is never reported as a
real write.

## References

- Read [references/examples.md](references/examples.md) when writing a kind of description or reply you have
  not written in this session, or for a relayed report, a human author, an
  unknown model, a repository trailer override, or a legacy body: it follows one piece of work from create
  through review, repair, handoff, and closure.
- Read [references/approval-records.md](references/approval-records.md) when recording an approval on the PR or looking one up:
  it holds the event layout, discovery, version comparison, and supersession.
