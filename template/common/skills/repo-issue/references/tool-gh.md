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

Read one Issue's body, state, stored close reason, close time, and comments.

```bash
gh issue view <number> -R <host>/<owner>/<repo> --json body,url,state,stateReason,closedAt,comments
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

**Input for `scripts/queue-next`.** Assemble one JSON object from the observations and pass it on
stdin to `scripts/queue-next`:

- `list_complete`: `true` only when `--paginate` finished with `pageInfo.hasNextPage == false`;
  `false` if pagination failed or was interrupted.
- Each Issue carries `number` (integer), `title`, `url`, `state`, and three evidence objects (omit
  or set to `null` rather than `[]` when a set was not read):
  - `labels`: `{ "items": [...], "total_count": <totalCount> }` from GraphQL (or `"complete": true`
    after full REST pagination of `labels`).
  - `assignees`: `{ "items": [{"login": ..., "type": ...}], "total_count": <totalCount>, "covers_all_actor_types": true }`
    from `assignedActors` (set `"covers_all_actor_types": false` if any fallback could only read users).
  - `blockers`: `{ "items": [{"id": "<owner>/<repo>#<number>", "state": "OPEN"|"CLOSED"|null}], "total_count": <totalCount> }`
    from GraphQL (or `"complete": true` after full REST pagination of `dependencies/blocked_by`).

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
