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

### `issue.create`

Create the Issue from a body file. The output is the new Issue's URL.

```bash
gh issue create -R <host>/<owner>/<repo> --title "<title>" --body-file <file>
```

### `issue.comment`

Add one comment from a body file. The output is the new comment's URL
(`https://<host>/<owner>/<repo>/issues/<number>#issuecomment-<id>`).

```bash
gh issue comment <number> -R <host>/<owner>/<repo> --body-file <file>
```

### `comment.read`

Read one comment back by the id at the end of its URL; `issue_url` names its parent Issue.

```bash
gh api --hostname <host> repos/<owner>/<repo>/issues/comments/<comment-id> \
  --jq '{url: .html_url, issue: .issue_url, body: .body}'
```

### `issue.close`

Close with exactly one of the two reasons, then read the state back with `issue.read`.

```bash
gh issue close <number> -R <host>/<owner>/<repo> --reason completed
gh issue close <number> -R <host>/<owner>/<repo> --reason "not planned"
```
