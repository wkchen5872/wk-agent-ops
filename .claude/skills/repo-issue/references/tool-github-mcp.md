# repo-issue with a GitHub MCP

Read this file only after a configured GitHub MCP is the tool selected for the operation. Each
section is one action named in `SKILL.md` and states the capability it needs and the parameters
to pass. Tool names differ between servers: the names below are examples from the official GitHub
MCP server (`github/github-mcp-server`, README read 2026-11-30). Use the configured server's tool
that has the capability after confirming it takes the target and performs that operation. A
capability the server does not have is a missing operation for this tool, handled as `SKILL.md`
says; it is never approximated with another tool or another operation.

Every call passes the target explicitly: `owner` and repository (`repo`) as the skill fixed them.
The MCP has no host parameter; the server's own configuration decides which host it serves (for
the official server, `--gh-host` or `GITHUB_HOST`). Use it only when that host is the target host.

### `tool.check`

Confirm the server is configured for the target host and exposes every capability this operation
needs (below), and read whatever it reports about the authenticated account and its access to
`owner`/`repo`. Example: `get_me`, plus the tools listed for the actions you will use.

### `issue.search`

Capability: find Issues in `owner`/`repo` by an identifier in the body or comments, and list
recent Issues in any state with their bodies. Parameters: `owner`, `repo`, a query or `state`.
Example: `search_issues` (`query` such as `repo:<owner>/<repo> "<id>" in:body,comments`),
`list_issues` (`owner`, `repo`, `state`).

### `issue.read`

Capability: read one Issue's body, state, close reason, close time, and comments. Parameters:
`owner`, `repo`, `issue_number`. Example: `issue_read` with `method: get`, and `method: get_comments` for comments.

For the queue, the read must also return, each in a way that shows it is complete: every label
(`issue_read` with `method: get_labels`, paged with `page` and `perPage` until a page returns fewer
than `perPage`), every assignee including accounts that are not users (bots and the like), and
every blocker with its state (`issue_dependency_read` with `method: get_blocked_by`, paged the same
way; available only when the server enables its `issue_dependencies` feature, official server
v2.3.0). A server whose assignee field cannot show non-user accounts, or that has no blocker read,
cannot show those sets are complete: for `next` that is a missing operation.

To list every comment, page `issue_read` with `method: get_comments` (`page`, `perPage`) until a
page returns fewer than `perPage`; each comment needs its identifier, author, and time. A server
that does not return the author or cannot page lacks this for `release`.

### `issue.queue`

Capability: list every open Issue of `owner`/`repo`, paging until the last page, with each
Issue's labels, assignees, and blockers. Parameters: `owner`, `repo`, `state: OPEN`, and the
paging cursor. Example: `list_issues` (`owner`, `repo`, `state`), following its page cursor until
the response says there is no next page, then `issue.read` for each Issue's complete labels,
assignees, and blockers. A response that cannot show it reached the last page leaves the list
incomplete.

**Input for `scripts/queue-next`.** Assemble the same JSON object from the MCP observations and
pass it on stdin to `scripts/queue-next`:

- `list_complete`: `true` only when outer paging reached a final page with no next page; `false` if
  paging failed, was interrupted, or cannot prove it reached the last page.
- Each Issue carries `number` (integer), `title`, `url`, `state`, and three evidence objects (omit
  or set to `null` rather than `[]` when a set was not read):
  - `labels`: `{ "items": [...], "complete": true|false }` (or `"triage_answers"` with boolean values
    for all five triage labels when queried individually).
  - `assignees`: `{ "items": [...], "complete": true|false, "covers_all_actor_types": true|false }`
    (`true` only when the server covers bots and all assignable actor types).
  - `blockers`: `{ "items": [{"id": "<owner>/<repo>#<number>", "state": "OPEN"|"CLOSED"|null}], "complete": true|false }`.

### `issue.create`

Capability: create an Issue with a title and body, and with one label when `SKILL.md` adds the
triage label at creation, returning its number or URL. Parameters: `owner`, `repo`, `title`,
`body`, and `labels: [<triage-label>]` when it applies (a new Issue has no labels to replace).
Example: `issue_write` with `method: create`.

### `issue.comment`

Capability: add one comment to an Issue, returning the comment's URL or id. Parameters: `owner`,
`repo`, `issue_number`, `body`. Example: `add_issue_comment`.

### `comment.read`

Capability: read a comment back with its parent Issue and body — and, for `release`, its author and
creation time. Parameters: `owner`, `repo`, `issue_number` (and the comment id when the server can
read one comment). Example: `issue_read` with `method: get_comments`, then select the comment by its
id or URL. A server whose comment read does not return the author and creation time lacks this for
`release`.

### `viewer.read`

Capability: report the account the server acts as on its host. Parameters: none beyond the server's
own configuration; the result is used for `owner`/`repo` writes on that host. Example: `get_me`.

### `issue.assign`

Capability: add exactly one account to an Issue's assignees, leaving every other assignee in place.
Parameters: `owner`, `repo`, `issue_number`, the one account. A field that sets the whole assignee
list does not qualify, even when the list is built from a fresh read: it is a missing operation for
this tool. The official server (v2.3.0) has only `issue_write`'s `assignees`, which sets the whole
list, so it lacks this operation; use a server tool that adds one assignee, when one is configured.

### `issue.unassign`

Capability: remove exactly one account from an Issue's assignees, leaving every other assignee in
place. Parameters: `owner`, `repo`, `issue_number`, the one account. A field that sets the whole
assignee list does not qualify: it is a missing operation for this tool. The official server
(v2.3.0) lacks it for the same reason as `issue.assign`.

### `issue.assign-history`

Capability: list an Issue's assignment and unassignment events, to the last page, with the
assigned account and the time. Parameters: `owner`, `repo`, `issue_number`. The official server
(v2.3.0) has no Issue events or timeline tool, so it lacks this operation; a `release` rerun that
needs it stays `unconfirmed` on that server.

### `label.ensure`

Capability: read one repository label by name, and create a label with a name, description, and
colour. Parameters: `owner`, `repo`, `name`, and for creation `description` (the fixed one from
`SKILL.md`) and `color`. Example: `get_label` to read; `label_write` with `method: create` only when
the read finds no such label, then `get_label` again. Never use `label_write`'s `update` or
`delete`.

### `issue.label`

Capability: add exactly one label to an Issue, and remove exactly one, leaving every other label in
place. Parameters: `owner`, `repo`, `issue_number`, the one label. A field that sets the Issue's
whole label list does not qualify, even when the list comes from a fresh read: it is a missing
operation for this tool. The official server (v2.3.0) has only `issue_write`'s `labels`, which sets
the whole list, so it lacks this operation.

### `issue.block`

Capability: add one blocked-by relationship between two Issues on the server's host. Parameters:
`owner`, `repo`, `issue_number` of the blocked Issue, and the blocker's owner, repository, and
number. Example: `issue_dependency_write` with `method: add`, `type: blocked_by`, `related_owner`,
`related_repo`, `related_issue_number` (official server v2.3.0, only when its `issue_dependencies`
feature is enabled). A server without it lacks this operation.

### `issue.unblock`

Capability: remove one blocked-by relationship. Parameters: `owner`, `repo`, `issue_number` of the
blocked Issue, and the blocker's owner, repository, and number. Example:
`issue_dependency_write` with `method: remove`, `type: blocked_by`. A server without it lacks this
operation.

### `issue.close`

Capability: set an Issue's state to closed with a state reason. Parameters: `owner`, `repo`,
`issue_number`, `state: closed`, `state_reason: completed` or `state_reason: not_planned`.
Example: `issue_write` with `method: update`. A server that cannot set `state_reason` lacks this
operation.

### `issue.closer`

Capability: in one reply, read an Issue's state, close reason, and close time with its close and
reopen events and the closing source of each close, so the event behind the current closed state
can be chosen: the last event, a close with no reopen after it, whose time is
not earlier than the Issue's `closedAt` and at most 5 seconds later.
An event earlier than `closedAt` never counts, and no earlier event is used instead. Only when a
read succeeds, the Issue is closed, and no event counts is the same read made once more, after
about 5 seconds; only the second reply decides, a failed read is not repeated, and there is never
a third. The result carries the state, close reason, and close time of the reply it was decided
on. Parameters: `owner`, `repo`, `issue_number`. The official server (v2.3.0) has no timeline or
events tool; its `issue_read` `closed_by_pull_requests` lists linked pull requests, which is not a
closing event. Without the capability, send no query: the result is unknown and the missing
capability is reported.
