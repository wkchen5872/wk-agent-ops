# Fix the version for a specified PR

Use this path outside handoff loops. A request that also selects another
commit or uncommitted local content needs clarification. Ask which version to
review before reading the PR or starting checks. An `expected-head` is a
condition on the PR's head.

Confirm the named repository and PR. With an available `gh` or configured
GitHub MCP, read the base and head first. If the observed head differs from
`expected-head`, report both values only to the caller and stop. Do not run
implementation checks, post to the PR, or notify a session.

For a matching or unspecified expected head, read the diff, description, and
implementation, repair and review comments. Review the observed head in a
clean checkout at that SHA. Use a safe isolated checkout if the current one
does not match or has changes. Never stash, reset, discard, or commit the
user's work to obtain it. If a safe matching checkout cannot be obtained,
limit or block the affected conclusion. Count only content at the PR head.

When a PR includes planning for multiple Changes, review the selected Change
and its actual dependencies. Name excluded Changes in the report. Ask for a
Change when the request and selection rules leave it unresolved. Resolve any
archive in the fixed reviewed version.
