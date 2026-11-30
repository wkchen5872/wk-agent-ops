# repo-pr with `gh`

Read this file only after `gh` is the tool selected for the operation. Each section is one action
named in `SKILL.md`; the body decides when and why an action runs, this file only says how. Git
commit and push are not here: they stay in the body and use local Git.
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

Read the closing event behind the Issue's current closed state. Take the last of the Issue's
close and reopen events: it counts only when it is a `ClosedEvent`, no `ReopenedEvent` follows
it, and its `createdAt` equals the Issue's `closedAt`; its `closer` (a pull request, a commit, or
none for a close by hand, with `actor` the account) is the source. When no event meets that, or
the read fails, the result is unknown — never an earlier event. Linked pull requests
(`closedByPullRequestsReferences`) are not closing events and are not used.

```bash
gh api graphql --hostname <host> -F owner=<owner> -F name=<repo> -F number=<number> -f query='
query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){issue(number:$number){
  state closedAt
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
