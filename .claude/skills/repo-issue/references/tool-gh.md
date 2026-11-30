# repo-issue with `gh`

Read this file only after `gh` is the tool selected for the operation. Each section is one action
named in `SKILL.md`; the body decides when and why an action runs, this file only says how.
Every command names the full target, `-R <host>/<owner>/<repo>` or `--hostname <host>`, so `gh`
cannot fall back to another repository or its own default. Fill in the target the skill fixed.

### `tool.check`

Confirm `gh` is signed in to the target host and read what it reports about the repository and
the viewer's permission. A role or read access is not proof that Issue or comment creation is
allowed; use it only for what it covers.

```bash
gh auth status --hostname <host>
gh api --hostname <host> repos/<owner>/<repo> --jq '{full_name: .full_name, permissions: .permissions}'
```

`gh` can create Issues, create comments, and close with a state reason. It never needs an Issue
body edit for this skill.

### `issue.search`

Search the repository with one identifier, or list recent Issues to compare bodies directly
after an uncertain create (search can lag just after a write).

```bash
gh issue list -R <host>/<owner>/<repo> --state all \
  --search '"<change-id or WI ID>" in:body,comments' --json number,title,url,state
gh issue list -R <host>/<owner>/<repo> --state all --limit 50 --json number,url,body,author,createdAt
```

### `issue.read`

Read one Issue's body, state, stored close reason, and comments.

```bash
gh issue view <number> -R <host>/<owner>/<repo> --json body,url,state,stateReason,comments
```

For the queue, read the Issue's labels, every assignee, and its blockers in a way that shows
whether each set is complete. `gh issue view --json assignees` returns only user accounts and is
not enough (gh v2.106.0 `api/query_builder.go`); `assignedActors` covers bots and every other
assignable kind, and each connection carries `totalCount`:

```bash
gh api graphql --hostname <host> -F owner=<owner> -F name=<repo> -F number=<number> -f query='
query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){issue(number:$number){
  number url state
  labels(first:100){totalCount nodes{name}}
  assignedActors(first:100){totalCount nodes{__typename ...on User{login} ...on Bot{login} ...on Mannequin{login} ...on Organization{login}}}
  blockedBy(first:50){totalCount nodes{number url state repository{nameWithOwner}}}
}}}'
```

A set is complete only when its `nodes` count equals its `totalCount`. `blockedBy` returns at most
50; when `totalCount` is larger, or a node has no `state`, read the whole list from the REST
endpoint, which pages until the last page (`html_url` gives each blocker's host, owner, and
repository, `id` is its database id):

```bash
gh api --hostname <host> --paginate repos/<owner>/<repo>/issues/<number>/dependencies/blocked_by \
  --jq '.[] | {id, number, url: .html_url, state}'
gh api --hostname <host> --paginate repos/<owner>/<repo>/issues/<number>/labels --jq '.[].name'
```

A failed or interrupted page leaves that set incomplete.

To list every comment — for `release`'s boundary and its search for an earlier post — read the REST
list to the last page; each comment has its identifier, author, time, and URL. `gh issue view
--json comments` returns at most 100 and is not enough for this.

```bash
gh api --hostname <host> --paginate repos/<owner>/<repo>/issues/<number>/comments \
  --jq '.[] | {id, author: .user.login, created_at, url: .html_url, body}'
```

A failed or interrupted page leaves the comment list incomplete.

### `issue.queue`

List every open Issue with its labels, assignees, and blockers. `--paginate` follows
`pageInfo.endCursor` until `hasNextPage` is false; the list is complete only when the last page
was read that way. A failed or interrupted page leaves the list incomplete.

```bash
gh api graphql --hostname <host> --paginate -F owner=<owner> -F name=<repo> -f query='
query($owner:String!,$name:String!,$endCursor:String){repository(owner:$owner,name:$name){
  issues(states:OPEN,first:50,after:$endCursor,orderBy:{field:CREATED_AT,direction:ASC}){
    pageInfo{hasNextPage endCursor}
    nodes{number title url state
      labels(first:100){totalCount nodes{name}}
      assignedActors(first:100){totalCount nodes{__typename ...on User{login} ...on Bot{login} ...on Mannequin{login} ...on Organization{login}}}
      blockedBy(first:50){totalCount nodes{number url state repository{nameWithOwner}}}
}}}}'
```

For each Issue, a connection whose `nodes` count is below its `totalCount`, or a blocker without
`state`, is incomplete: read that Issue with `issue.read`.

### `issue.create`

Create the Issue from a body file, with its triage label when `SKILL.md` adds one at creation
(leave out `--label` when it creates the Issue without a triage label). The output is the new
Issue's URL.

```bash
gh issue create -R <host>/<owner>/<repo> --title "<title>" --body-file <file> --label <triage-label>
gh issue create -R <host>/<owner>/<repo> --title "<title>" --body-file <file>
```

### `issue.comment`

Add one comment from a body file. The output is the new comment's URL
(`https://<host>/<owner>/<repo>/issues/<number>#issuecomment-<id>`).

```bash
gh issue comment <number> -R <host>/<owner>/<repo> --body-file <file>
```

### `comment.read`

Read one comment back by the id at the end of its URL; `issue_url` names its parent Issue,
`user.login` its author, and `created_at` its creation time (`release` needs both).

```bash
gh api --hostname <host> repos/<owner>/<repo>/issues/comments/<comment-id> \
  --jq '{url: .html_url, issue: .issue_url, author: .user.login, created_at: .created_at, body: .body}'
```

### `viewer.read`

Read the account `gh` acts as on the target host. This is the acting account for the queue
operations; the git author is not.

```bash
gh api --hostname <host> user --jq .login
```

### `issue.assign`

Add exactly one account — the acting account — to the Issue's assignees with the single-item REST
endpoint, which leaves everyone already assigned in place ("Users already assigned to an issue are
not replaced", GitHub REST docs, Assignees). Do not use the assignee flags of gh's Issue edit command: in gh
v2.106.0 they read the current list and write the whole list back
(`pkg/cmd/pr/shared/editable_http.go`), which drops anyone assigned in between. An account that
cannot be assigned is silently ignored, so only the read-back with `issue.read` shows the result.

```bash
gh api --hostname <host> -X POST repos/<owner>/<repo>/issues/<number>/assignees -f 'assignees[]=<login>'
```

### `issue.unassign`

Remove exactly one account — the acting account — with the single-item REST endpoint; other
assignees are left in place. Read the result back with `issue.read`.

```bash
gh api --hostname <host> -X DELETE repos/<owner>/<repo>/issues/<number>/assignees -f 'assignees[]=<login>'
```

### `issue.assign-history`

Read the Issue's assignment and unassignment events to the last page and keep those of the acting
account (`event` is `assigned` or `unassigned`, `assignee.login` the account, `created_at` the
time). A failed or interrupted page leaves the history incomplete.

```bash
gh api --hostname <host> --paginate repos/<owner>/<repo>/issues/<number>/events \
  --jq '.[] | select(.event == "assigned" or .event == "unassigned") | {event, assignee: .assignee.login, created_at}'
```

### `label.ensure`

Read the repository label first. Found: use it as it is — never edit its colour or description.
Not found (HTTP 404): create it with the fixed description `SKILL.md` gives for that name, then
read it again; only a successful second read confirms it. Any other error on the first read is an
unknown result, not "missing". The colour is optional and only set at creation.

```bash
gh api --hostname <host> repos/<owner>/<repo>/labels/<name> --jq '{name, description, color}'
gh api --hostname <host> -X POST repos/<owner>/<repo>/labels -f name=<name> -f description='<fixed description>'
```

### `issue.label`

Add or remove exactly one label with the single-item REST endpoints; every other label on the Issue
stays. Do not use the label flags of gh's Issue edit command — in gh v2.106.0 one command's add and
remove are two separate writes that can half succeed — and do not use the endpoint that replaces
all labels (`PUT`). Read the result back with `issue.read`.

```bash
gh api --hostname <host> -X POST repos/<owner>/<repo>/issues/<number>/labels -f 'labels[]=<name>'
gh api --hostname <host> -X DELETE repos/<owner>/<repo>/issues/<number>/labels/<name>
```

### `issue.block`

Add one blocked-by relationship with the REST endpoint: the blocked Issue's number in the path,
the blocker's database id (not its number) in the body. Read the blocker's id first; a blocker in
another repository on the same host is read with its own owner and repository. The gh v2.106.0
flags for dependencies also write one relationship per mutation (`api/queries_issue.go`
`AddBlockedBy`), but several values or `gh issue create --blocked-by` send them in parallel, so the
skill uses the REST endpoint for one write at a time and the same endpoint's list for the read-back.

```bash
gh api --hostname <host> repos/<blocker-owner>/<blocker-repo>/issues/<blocker-number> --jq .id
gh api --hostname <host> -X POST repos/<owner>/<repo>/issues/<number>/dependencies/blocked_by -F issue_id=<blocker-id>
```

Read the result back with `issue.read` (the paginated `dependencies/blocked_by` list).

### `issue.unblock`

Remove one blocked-by relationship by the blocker's database id, then read the complete list back
with `issue.read`.

```bash
gh api --hostname <host> -X DELETE repos/<owner>/<repo>/issues/<number>/dependencies/blocked_by/<blocker-id>
```

### `issue.close`

Close with exactly one of the two reasons, then read the state back with `issue.read`.

```bash
gh issue close <number> -R <host>/<owner>/<repo> --reason completed
gh issue close <number> -R <host>/<owner>/<repo> --reason "not planned"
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
