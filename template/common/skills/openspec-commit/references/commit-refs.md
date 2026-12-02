# Identify directly addressed Issues and PRs

Use the URLs from the user's instruction or an already confirmed association
between this Change and its PR. For posts already read, interpret the source
as follows.

- An Issue with `- OpenSpec change: <id>` in References names the Change.
- A PR description with `- Refs #N` or `- Closes #N` in References identifies
  Issue N in its base repository. Commit messages use `Refs:` for both.
- For older posts, use a confirmed association from the Handoff fields
  `openspec-change`, `issue`, or `pull-request`.
- Dependencies, legacy `depends-on` lines, passing mentions, background
  links and `references` need separate confirmation that the Change directly
  addresses them. Closing words outside References are background.

Omit unconfirmed or conflicting associations and report why.
