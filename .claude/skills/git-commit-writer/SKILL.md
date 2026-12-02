---
name: git-commit-writer
description: >
  Create one Conventional Commits commit for specified paths or the whole
  worktree. Accepts optional change context, references, and subject.
license: MIT
compatibility: "Requires Bash and git."
metadata:
  author: wkchen
  version: "1.9"
---

# Git Commit Writer

Run Git from the repository root. Invocation authorizes one local commit for the resolved scope without a separate confirmation.

## Optional input

```text
paths=<one or more repository-relative paths>
change_id=<OpenSpec change ID to use as scope>
archive_path=<archived change directory, requires change_id>
refs=<one or more #N or full Issue or PR URLs confirmed by the caller>
subject=<caller-supplied subject line>
```

| Request | Resolve to |
| --- | --- |
| No scope specified | Omit `paths` to commit all changes |
| A directory or file | Pass its exact path |
| An unarchived change | Pass `paths=openspec/changes/<id>/` and `change_id=<id>` |
| Archived change via `openspec-commit` | Pass `archive_path` and `change_id`, omit `paths` |
| The edits just made | Pass the files edited in the calling session |
| Updated skills or agent settings | Pass the changed source and installed paths under `template/`, `.claude/`, `.agents/`, or `.codex/agents/` as applicable |

Resolve natural-language scope in the session that knows the edits. For delegation,
pass resolved paths. If a named scope cannot be resolved, ask which paths to use.
If you cannot ask, stop and report the ambiguity.

## Step 1 — Validate input

Require at least one path when `paths` is supplied. When `archive_path` is supplied,
require `change_id` and an existing archive directory. Stop on invalid input before staging.

## Step 2 — Stage and read the diff

| | With paths | Without paths |
| --- | --- | --- |
| Stage | `git add -A -- <paths>` | `git add -A` |
| Check for changes | `git diff --cached --quiet -- <paths>` | `git diff --cached --quiet` |
| Inspect | `git diff --cached -- <paths>` | `git diff --cached` |

Pass each path as its own quoted argument and use `GIT_LITERAL_PATHSPECS=1` for
the scoped commands in Steps 2 and 5. If staging fails, stop and report the Git
error, including any path that matched nothing. If the quiet check returns 0,
report "Nothing to commit" and stop. Continue only on exit 1.

## Step 3 — Choose scope and type

Use `change_id` when provided. Otherwise use the name from a branch that is
exactly `feature/<name>` (one component after `feature/`). Omit scope on other
branches or detached HEAD. Read `<archive_path>/proposal.md` when using an archive,
or `openspec/changes/<scope>/proposal.md` when there is a scope, if the file exists.
Use it for intent. The staged diff defines what the commit contains.

| Change | Type |
| --- | --- |
| New capability | `feat` |
| Bug fix | `fix` |
| Restructuring without behavior change | `refactor` |
| Documentation | `docs` |
| Scripts, configuration, tooling, or maintenance | `chore` |
| Tests | `test` |

## Step 4 — Write the message

Write `<type>(<scope>): <subject>` or `<type>: <subject>` when there is no scope.
Use imperative mood, at most 72 characters for the title, and no trailing period.
When the caller supplies `subject`, use it verbatim as the subject line. If it is
empty or longer than 72 characters, report that and derive the title. Then leave
a blank line and write 2–5 lines explaining what changed and why.

Use only the supplied `refs`. Omit and report malformed values. Use
`git remote get-url origin` to match the host, owner, and repository of each full
HTTPS URL (`/issues/<N>` or `/pull/<N>`). Normalize matching URLs to `#N`; keep
other URLs in full. If origin is absent or cannot be parsed, keep valid inputs
as given. Deduplicate by host, owner, repository, and number. Sort local numbers
numerically and then full URLs lexically. Put a blank line after the body, then
write one `Refs: #19, #20` line immediately followed by the attribution with no
blank line between them. Omit `Refs:` without valid refs. Never use `Closes` or `Fixes`. Create no
extra commit for refs and never amend to add them.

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

## Step 5 — Commit

With paths, run `git commit --cleanup=verbatim -m "<message>" -- <paths>` using the
same paths as Step 2. Without paths, run `git commit --cleanup=verbatim -m "<message>"`.
Use the full message with its final attribution block. If pre-commit fails,
read the error and fix the in-scope issue. Repeat Step 2 with the same scope,
update the message if the diff warrants it, and retry without `--no-verify`.
If the issue cannot be fixed within scope, stop and report it.

## Step 6 — Report the result

After a successful commit, read `git log -1 --format='%h %s'` and `git show --name-status --format= HEAD`.
Report the hash, title, committed paths (both for a rename), refs written or omitted, and any omitted model line.
