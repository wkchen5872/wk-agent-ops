# repo-pr with `gh`

Read this file only after `gh` is the tool selected for the operation. Each section is one action
named in [SKILL.md](../SKILL.md) and its operation references; those guides decide when and why an action runs, this file only says how. Git
commit and push are not here: they stay in [create.md](create.md) and use local Git.
Every command names the full target, `-R <host>/<owner>/<repo>` or `--hostname <host>`, with the
base repository as `<owner>/<repo>`, so `gh` cannot fall back to another repository or its own
default. Fill in the target the skill fixed.

### `tool.check`

Confirm `gh` is signed in to the base host and read what it reports about the base repository,
its default branch, and the viewer's permission. A role or read access is not proof that PR
creation, edits, or comments are allowed; use it only for what it covers. The repository setting
that closes linked Issues on merge is not exposed by the REST repository object or the GraphQL
`Repository` type (checked 2026-11-30), so with `gh` it cannot be read: treat it as unknown.

```bash
gh auth status --hostname <host>
gh api --hostname <host> repos/<owner>/<repo> --jq '{full_name: .full_name, default_branch: .default_branch, permissions: .permissions}'
```

### `pr.find`

List PRs whose head branch has this name, in any state. `--head` filters by branch name only, so
the result still needs the base/head checks in the body.

```bash
gh pr list -R <host>/<owner>/<repo> --head <head-branch> --state all \
  --json number,url,state,headRefName,headRefOid,headRepository,headRepositoryOwner,baseRefName,isCrossRepository
```

### `pr.read`

Read one PR: body, state, merge time, head and base identities, comments, reviews (approval events
are looked up among comments and reviews), and the Issues the platform will close on merge
(`closingIssuesReferences`, which includes links added by hand).

```bash
gh pr view <number> -R <host>/<owner>/<repo> \
  --json body,url,state,mergedAt,headRefName,headRefOid,headRepository,headRepositoryOwner,baseRefName,isCrossRepository,closingIssuesReferences,comments,reviews
```

### `compare.read`

Read the published comparison of the base branch with the head, naming the head owner.

```bash
gh api --hostname <host> repos/<owner>/<repo>/compare/<base-branch>...<head-owner>:<head-branch> \
  --jq '{status, ahead_by, head: .commits[-1].sha, files: [.files[].filename]}'
```

### `issue.read`

Read one Issue of the base repository: its body (the text acceptance criteria are read from and
the fingerprint is computed on, taken from the structured response), state, close reason, and
`closedAt`.

```bash
gh issue view <number> -R <host>/<owner>/<repo> --json body,url,state,stateReason,closedAt
```

### `issue.closer`

Read the closing event behind the Issue's current closed state. One query returns the Issue's
`state`, `stateReason`, `closedAt`, and its last close and reopen events. In that one reply, the
last of those events counts only when all three hold:

1. the Issue is `CLOSED` and has a `closedAt`;
2. that last event is a `ClosedEvent`, so no `ReopenedEvent` follows it;
3. its `createdAt` is not earlier than the Issue's `closedAt` and at most 5 seconds later.

Its `closer` (a pull request, a commit, or none for a close by hand, with `actor` the account) is
the source. An event earlier than `closedAt` never counts: it is what a lagging timeline leaves
from an earlier close, after a reopen and a new close moved `closedAt` past it. When no event
meets all three, the source is unknown — never an earlier event. Linked pull requests
(`closedByPullRequestsReferences`) are not closing events and are not used.

Measured 2026-12-01 (one sample, a merge with `- Closes #7`): `closedAt` 22:54:40Z and the
`ClosedEvent` naming the pull request 22:54:41Z; a read right after the merge returned no events,
a later read returned the event. GitHub documents no order or bound between the two fields. The
lower bound is what stops a stale event; the 5-second upper bound only keeps a far-off,
unexplained event from passing.

Accepted limit: a stale event still passes when a reopen and a new close both fall inside its
recording delay and the timeline shows neither. Pull request #12 closes the Issue at 10:00:00, it
is reopened at 10:00:01 and closed by hand at 10:00:02, and the pull request's event, recorded
late at 10:00:03, is the only one returned: 10:00:03 is one second after `closedAt`, the same as a
normal close, so pull request #12 is reported as the source. This is an accepted limit: the user
chose it on 2026-12-01, since it changes only the source named in a report and triggers no write.

One `issue.closer` sends at most two queries.
Only when the read succeeds, the Issue is `CLOSED`, and no event counts, run the same query once more
after about 5 seconds; only the second reply decides — its state, close reason, close time, and
events — and nothing from the first is used.
About 5 seconds is a bounded wait, not a measurement: all that was measured is that an immediate
read was empty and a later one was not. A failed read is not repeated; a failed second query also
gives an unknown source, and there is never a third.

| First query | Then |
|---|---|
| Succeeds, `CLOSED`, an event counts | Use it; no second query |
| Succeeds, `CLOSED`, no event counts (none returned, the last is a reopen, or its time is outside the window) | Wait about 5 seconds, run the same query once more, and decide on the second reply alone |
| Succeeds, not `CLOSED` | No second query; return that state with no source |
| Fails (an error, a timeout, an incomplete reply) | No second query; the source is unknown and the failure is reported |

The result carries the `state`, `stateReason`, and `closedAt` of the reply it was decided on; the
source (a pull request, a commit, the account of a manual close, or unknown); and, when unknown,
why (no qualifying event, or a failed read). It only reads, so the second query does not break the
rule against resending a write whose result is unknown.

```bash
gh api graphql --hostname <host> -F owner=<owner> -F name=<repo> -F number=<number> -f query='
query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){issue(number:$number){
  state stateReason closedAt
  timelineItems(itemTypes:[CLOSED_EVENT,REOPENED_EVENT], last:20){nodes{__typename
    ...on ClosedEvent{createdAt actor{login} closer{__typename ...on PullRequest{number url} ...on Commit{oid url}}}
    ...on ReopenedEvent{createdAt}}}
}}}'
```

### `pr.create`

Open a Draft PR. Always name the head owner, so `gh` cannot pick another fork's branch of the
same name. The output is the new PR's URL.

```bash
gh pr create -R <host>/<owner>/<repo> --draft --base <base-branch> \
  --head <head-owner>:<head-branch> --title "<title>" --body-file <file>
```

### `pr.edit-body`

Replace the description with the prepared body file. Read it back with `pr.read` (take `body`
from the structured response; a text read such as `--jq .body` adds a trailing newline).

```bash
gh pr edit <number> -R <host>/<owner>/<repo> --body-file <file>
```

### `pr.comment`

Add one top-level conversation comment. The output is the comment's URL
(`https://<host>/<owner>/<repo>/pull/<number>#issuecomment-<id>`).

```bash
gh pr comment <number> -R <host>/<owner>/<repo> --body-file <file>
```

### `comment.read`

Read one comment back by the id at the end of its URL; `issue_url` names its parent PR.

```bash
gh api --hostname <host> repos/<owner>/<repo>/issues/comments/<comment-id> \
  --jq '{url: .html_url, issue: .issue_url, author: .user.login, body: .body}'
```

### `pr.close`

Close the PR without merging and without deleting its branch, then read the state back with
`pr.read`.

```bash
gh pr close <number> -R <host>/<owner>/<repo>
```
