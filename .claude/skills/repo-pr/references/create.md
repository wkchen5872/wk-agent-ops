# repo-pr — Create a Draft PR (`create`)

Read this file when the operation is `create`. Target resolution, tool order,
write checks, Steps 1–4, the shared post frame, attribution trailers, and
reporting live in [SKILL.md](../SKILL.md). Commands or MCP calls live in the
selected tool reference ([tool-gh.md](tool-gh.md) or [tool-github-mcp.md](tool-github-mcp.md)).
Read [closing-eligibility.md](closing-eligibility.md) when the PR directly
addresses an Issue and you need to evaluate `- Closes #N`.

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
   <output of scripts/trailer>
   ```

   - `Refs:` is the first trailer, right before the attribution lines, and
     is left out when no reference is confirmed — never an empty value.
   - Generate the attribution lines using "Attribution trailer" in [SKILL.md](../SKILL.md) and reuse
     the same output at the end of the PR description.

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

Associations follow "Every post" in [SKILL.md](../SKILL.md): References and Dependencies only when
confirmed — no branch line (the PR page shows the head), no Work Item, no empty
fields; later confirmations are added with `update`. Each directly addressed
Issue gets exactly one line, `- Closes #N` or `- Refs`, as "Closing eligibility"
([closing-eligibility.md](closing-eligibility.md)) decides; a `Closes` line adds its basis line under Verification. `- Refs #N`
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
needs confirming. The trailer follows "Every post" in [SKILL.md](../SKILL.md).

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
