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

Capability: read one Issue's body, state, close reason, and comments. Parameters: `owner`, `repo`,
`issue_number`. Example: `issue_read` with `method: get`, and `method: get_comments` for comments.

### `issue.create`

Capability: create an Issue with a title and body, returning its number or URL. Parameters:
`owner`, `repo`, `title`, `body`. Example: `issue_write` with `method: create`.

### `issue.comment`

Capability: add one comment to an Issue, returning the comment's URL or id. Parameters: `owner`,
`repo`, `issue_number`, `body`. Example: `add_issue_comment`.

### `comment.read`

Capability: read a comment back with its parent Issue and body. Parameters: `owner`, `repo`,
`issue_number` (and the comment id when the server can read one comment). Example: `issue_read`
with `method: get_comments`, then select the comment by its id or URL.

### `issue.close`

Capability: set an Issue's state to closed with a state reason. Parameters: `owner`, `repo`,
`issue_number`, `state: closed`, `state_reason: completed` or `state_reason: not_planned`.
Example: `issue_write` with `method: update`. A server that cannot set `state_reason` lacks this
operation.
