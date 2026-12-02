---
name: git-commit-writer
description: >
  Stage the completed worktree, generate a Conventional Commits message, and
  execute the commit. Uses explicit OpenSpec archive context when supplied and
  auto-detects context only for standalone use.
license: MIT
compatibility: "Requires Bash and git. Optional: openspec CLI."
metadata:
  author: wkchen
  version: "1.8"
---

# Git Commit Writer

Create one conventional commit from the completed worktree.

**No confirmation prompt — invocation authorizes final staging and commit.**

## Optional input

The caller may provide:

```text
archive_path=<exact archived change directory>
change_id=<OpenSpec change id without date prefix>
commit_repository=<host/owner/repo of the repository being committed>
github_references=<list of: url=<Issue or PR URL> evidence=<how it was confirmed>>
subject=<optional caller-supplied subject line>
```

When archive_path and change_id are provided, use them directly. They are a
pair: if only one is provided, stop and report the invalid input.

### GitHub references

`github_references` lists GitHub Issues and PRs that the staged work directly
addressed, each with evidence that confirms it: this session's user
instruction; in a post that was read, the References lines `- OpenSpec change: <id>`
(an Issue that names this work's Change) and `- Refs #N` — in a pull request
description also `- Closes #N`, which names an Issue of that pull request's base
repository and is still written as `Refs:` — or an earlier post's
Handoff `openspec-change`, `issue`, or `pull-request` field. Dependencies entries,
earlier `depends-on` lines, and passing mentions — closing words such as "closes
#19" outside a References line included — are not direct references.
Without the input, use only associations
already confirmed in this session; never scan GitHub, and never infer one from
a branch name or from an Issue number a proposal merely mentions.

- Only directly addressed work is kept. Links that are background (for example
  completed Issues a proposal cites as context), `references`, or `depends-on`
  targets are dropped unless separately confirmed as directly addressed.
- Unknown, ambiguous, or conflicting targets — including several Issues whose
  References name this work's Change when none was named directly — are omitted
  and reported; they
  never block an otherwise authorized commit, and an optional reference is
  never a reason to ask the user again or to log in.
- `commit_repository` comes from the caller, or from the confirmed `origin`
  remote (`git remote get-url origin`) without changing it. When it is unknown,
  keep only targets given as full URLs; a bare number is never attached to a
  guessed repository.

Format one line, `Refs: #19, #20`:

- A target in the commit repository on the same host is `#N`; anything else is
  its full HTTPS URL (`https://<host>/<owner>/<repo>/issues/<N>` or
  `/pull/<N>`).
- Deduplicate by host, owner, repository, and number — a `#N` and a URL for
  the same target count once. List local `#N` in ascending order, then
  external URLs in lexical order.
- Use `Refs:` only — never `Closes` or `Fixes`, or any keyword that would
  change Issue or PR state.
- References apply only to an already authorized, nonempty commit; never amend,
  rewrite, or create an empty commit to add or update a reference — a PR
  created later appears only in a future commit that is needed anyway.

## Attribution

<!-- attribution-trailers:start — keep identical in git-commit-writer, repo-issue, and repo-pr -->
### Attribution trailer

Run `scripts/trailer` in this Skill's directory with `--tool` for your own tool and
`--model` for your own model at write time. Use the full runtime ID for a model
configured by alias. A launcher-stated model is a fallback when newer runtime
information is unavailable. If your model is unknown or cannot be disclosed,
omit `--model` (pass an empty value to suppress Pi's runtime fallback when
disclosure is restricted). Report an omitted model line and continue.
Append stdout unchanged as the final block without a heading. Keep only this
write's attribution and exclude private metadata. Human-direct posts carry no trailer.

<!-- attribution-trailers:end -->

---

## Step 1 — Validate optional OpenSpec input

### Explicit context

When archive_path and change_id are provided, verify the exact archive before
staging:

```bash
if [ ! -d "$archive_path" ]; then
  echo "❌ Archive not found: $archive_path"
  exit 1
fi
```

Keep the verified pair as explicit context. Never replace an invalid explicit
path with auto-detection. Do not resolve standalone context yet.

---

## Step 2 — Stage and gather the final diff

Stage all changes before inspecting the commit content:

```bash
git add -A

if git diff --cached --quiet; then
  echo "ℹ️ Nothing to commit"
  exit 0
fi

git diff --cached --name-only
git diff --cached --stat
git diff --cached
```

---

## Step 3 — Resolve OpenSpec context

### Explicit context

When the pair from Step 1 is valid, use it directly and read
`<archive_path>/proposal.md`, focusing on **Why** and **What Changes**.

### Standalone context resolution

Only when explicit context is absent, inspect the current branch, active
changes, and final staged paths:

```bash
git branch --show-current
openspec list --json
git diff --cached --name-only
```

Build a candidate set using exact path components, never substring matching:

- An active change is associated only when it appears in `openspec list --json`
  and either the branch is exactly `feature/<change-id>` or a staged path is
  beneath `openspec/changes/<change-id>/`.
- An archive is associated only when a staged path is beneath its exact
  `openspec/changes/archive/<archive-directory>/` directory. Derive its change
  ID only after that directory is associated.

The number of active changes does not create an association.
A sole active change without either association is not context.

Resolve the filtered set:

- **Zero associated candidates** — use only the staged diff and omit the
  OpenSpec scope. Do not read an unrelated proposal.
- **One associated candidate** — use its change ID and proposal as context.
- **Multiple associated candidates** — ask the user to select one when the host
  supports interaction; otherwise stop and list them. Never choose the first.

---

## Step 4 — Infer commit type

| Change nature | type |
|---|---|
| New feature or capability | `feat` |
| Bug fix | `fix` |
| Restructuring without behavior change | `refactor` |
| Documentation only | `docs` |
| Scripts, config, tooling, maintenance | `chore` |
| Tests | `test` |

Use both the staged diff and proposal when archive context exists. The staged
diff is authoritative for what the commit actually contains.

---

## Step 5 — Format the message

With OpenSpec context:

```text
<type>(<change_id>): <subject>

<body>
```

Without OpenSpec context:

```text
<type>: <subject>

<body>
```

Rules:

- Subject uses imperative mood, has at most 72 characters, and no trailing
  period.
- When the caller supplies `subject`, use it verbatim as the subject line and
  still write the body and trailers. If it is empty or longer than 72 characters,
  report that and use the derived subject instead; do not block the commit.
- Body is 2–5 lines explaining what changed and why.
- Never claim a proposal item that is absent from the staged diff.
- When confirmed references exist, add the `Refs:` line from "GitHub
  references" as the first trailer, right before the attribution trailers.

---

## Step 6 — Commit

Generate the trailer using "Attribution trailer" above and save its output as `trailers`.

```bash
git commit --cleanup=verbatim -m "<message>

Refs: <references>
$trailers"
```

`--cleanup=verbatim` keeps the message byte for byte, so a supplied `subject` is
not trimmed; never add trailing blank lines or `#` comment lines to the message.

Omit the `Refs:` line when no reference is confirmed — never write an empty
value or a placeholder.

If a pre-commit hook fails:

1. Read the failure output and fix the in-scope issue.
2. **Re-run `git add -A`** so hook or formatter changes enter the commit.
3. Confirm `git diff --cached` still contains the intended change.
4. Retry `git commit` without `--no-verify`.

---

## Step 7 — Output

```bash
git log -1 --format='%h %s'
```

Report:

```text
💾 Commit: <short-hash> <type>(<change_id>): <subject>
```

Omit `(<change_id>)` when no OpenSpec context exists. Report the references
written, and any that were omitted as unknown, conflicting, or background.
