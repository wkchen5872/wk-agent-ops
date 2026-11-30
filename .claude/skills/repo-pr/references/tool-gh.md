# repo-pr with `gh`

Read this file only after `gh` is the tool selected for the operation. Each section is one action
named in `SKILL.md`; the body decides when and why an action runs, this file only says how. Git
commit and push are not here: they stay in the body and use local Git.
Every command names the full target, `-R <host>/<owner>/<repo>` or `--hostname <host>`, with the
base repository as `<owner>/<repo>`, so `gh` cannot fall back to another repository or its own
default. Fill in the target the skill fixed.

### `tool.check`

Confirm `gh` is signed in to the base host and read what it reports about the base repository and
the viewer's permission. A role or read access is not proof that PR creation, edits, or comments
are allowed; use it only for what it covers.

```bash
gh auth status --hostname <host>
gh api --hostname <host> repos/<owner>/<repo> --jq '{full_name: .full_name, permissions: .permissions}'
```

### `pr.find`

List PRs whose head branch has this name, in any state. `--head` filters by branch name only, so
the result still needs the base/head checks in the body.

```bash
gh pr list -R <host>/<owner>/<repo> --head <head-branch> --state all \
  --json number,url,state,headRefName,headRefOid,headRepository,headRepositoryOwner,baseRefName,isCrossRepository
```

### `pr.read`

Read one PR: body, state, head and base identities, comments, and reviews (approval events are
looked up among comments and reviews).

```bash
gh pr view <number> -R <host>/<owner>/<repo> \
  --json body,url,state,headRefName,headRefOid,headRepository,headRepositoryOwner,baseRefName,isCrossRepository,comments,reviews
```

### `compare.read`

Read the published comparison of the base branch with the head, naming the head owner.

```bash
gh api --hostname <host> repos/<owner>/<repo>/compare/<base-branch>...<head-owner>:<head-branch> \
  --jq '{status, ahead_by, head: .commits[-1].sha, files: [.files[].filename]}'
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
