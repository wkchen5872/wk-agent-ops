# repo-pr — Close a PR without merging (`close`)

Read this file when the operation is `close`. Target resolution, tool order,
write checks, Steps 1–4, the shared post frame, attribution trailers, and
reporting live in [SKILL.md](../SKILL.md). Commands or MCP calls live in the
selected tool reference ([tool-gh.md](tool-gh.md) or [tool-github-mcp.md](tool-github-mcp.md)).
Use the Closure layout in [reply.md](reply.md#reply-layouts); if the PR is
already merged and the user asks for a post-merge Closure covering linked
Issues, read [closing-eligibility.md](closing-eligibility.md) for the
three-layer report.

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
   layouts" ([reply.md](reply.md#reply-layouts)): Outcome (about to close, and why — never "closed" yet), Result, Verification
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
