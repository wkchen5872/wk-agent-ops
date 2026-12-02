# repo-pr with a GitHub MCP

Read this file only after a configured GitHub MCP is the tool selected for the operation. Each
section is one action named in [SKILL.md](../SKILL.md) and its operation references and states the capability it needs and the parameters
to pass. Tool names differ between servers: the names below are examples from the official GitHub
MCP server (`github/github-mcp-server`, README read 2026-11-30). Use the configured server's tool
that has the capability after confirming it takes the target and performs that operation. A
capability the server does not have is a missing operation for this tool, handled as [SKILL.md](../SKILL.md)
says; it is never approximated with another tool or another operation. Git commit and push are
not here: they stay in [create.md](create.md) and use local Git.

Every call passes the target explicitly: `owner` and repository (`repo`) of the base repository as
the skill fixed them, and the head owner wherever a head is named. The MCP has no host parameter;
the server's own configuration decides which host it serves (for the official server, `--gh-host`
or `GITHUB_HOST`). Use it only when that host is the target host.

### `tool.check`

Confirm the server is configured for the base host and exposes every capability this operation
needs (below), and read whatever it reports about the authenticated account and its access to
`owner`/`repo`. Example: `get_me`, plus the tools listed for the actions you will use. When a
description names Issues, it also needs the base repository's default branch; the repository
setting that closes linked Issues on merge is unknown unless the server reports it.

### `pr.find`

Capability: list PRs in `owner`/`repo` in any state whose head is `<head-owner>:<head-branch>`,
returning each PR's head repository and owner, base branch, and head SHA. Parameters: `owner`,
`repo`, `head`, `state`. Example: `list_pull_requests` (`head: <head-owner>:<head-branch>`,
`state: all`). A server that cannot report the head repository cannot confirm a candidate.

### `pr.read`

Capability: read one PR's body, state, whether and when it was merged, head and base identities,
head SHA, conversation comments, and reviews, and — when the server returns them — the Issues it
is linked to close. Parameters: `owner`, `repo`, `pullNumber`. Example: `pull_request_read` with
`method: get`, `get_comments`, and `get_reviews`.

### `compare.read`

Capability: compare the base branch with `<head-owner>:<head-branch>` and return whether the head
is ahead, its newest commit SHA, and the changed files. Parameters: `owner`, `repo`, base, and the
head with its owner. The official server has no compare tool; for an existing PR,
`pull_request_read` with `method: get_commits` and `get_files` gives the same evidence. A server
that cannot name the head owner lacks this operation.

### `issue.read`

Capability: read one Issue's body, state, close reason, and close time. Parameters: `owner`, `repo`,
`issue_number`. Example: `issue_read` with `method: get`.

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

### `pr.create`

Capability: open a Draft PR on `owner`/`repo` with a base branch, a head that names its owner,
title, and body, returning its number or URL. Parameters: `owner`, `repo`, `base`,
`head: <head-owner>:<head-branch>`, `title`, `body`, `draft: true`. Example: `create_pull_request`.
A server that cannot express a fork's head lacks this operation; report the limit, never guess.

### `pr.edit-body`

Capability: replace a PR's description and return it. Parameters: `owner`, `repo`, `pullNumber`,
`body`. Example: `update_pull_request` with `body`.

### `pr.comment`

Capability: add one top-level conversation comment to the PR, returning its URL or id.
Parameters: `owner`, `repo`, the PR number, `body`. Example: `add_issue_comment` with
`issue_number` set to the PR number (a PR conversation comment is an issue comment).

### `comment.read`

Capability: read a comment back with its parent PR and body. Parameters: `owner`, `repo`, the PR
number (and the comment id when the server can read one comment). Example: `pull_request_read`
with `method: get_comments`, then select the comment by its id or URL.

### `pr.close`

Capability: set a PR's state to closed without merging. Parameters: `owner`, `repo`,
`pullNumber`, `state: closed`. Example: `update_pull_request` with `state: closed`. Never use a
merge tool for this action.
