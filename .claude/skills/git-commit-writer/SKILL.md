---
name: git-commit-writer
description: >
  Create one Conventional Commits commit for specified paths or the whole
  worktree. Accepts optional change context, references, and subject.
license: MIT
compatibility: "Requires Bash and Git with git hook run. Scoped writes with active hooks require macOS sandbox-exec."
metadata:
  author: wkchen
  version: "1.11"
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
| Stage | This Skill's `scripts/commit-scoped --stage -- <paths>` | `git add -A` |
| Check for changes | `git diff --cached --quiet -- <paths>` | `git diff --cached --quiet` |
| Inspect | `git diff --cached -- <paths>` | `git diff --cached` |

Quote paths separately. Use `GIT_LITERAL_PATHSPECS=1` for the scoped diff commands.
Report staging errors and stop. A quiet check of 0 means "Nothing to commit". Continue only on exit 1.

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

Use only supplied `refs`. Omit and report malformed values. Verify the recipient
using one parseable URL from `git remote get-url --push --all <remote>`, offline.
Use the remote for a stated destination, or the first configured of
`branch.<branch>.pushRemote`, `remote.pushDefault`, `branch.<branch>.remote`, or the sole
remote. A mismatch with a stated destination or an ambiguous result is unverified.
Match host, owner and repository. Shorten matching HTTPS Issue/PR URLs to `#N`.
Keep other full URLs. If the destination is unverified, keep full URLs and omit
and report bare `#N`. Deduplicate by host, owner, repository, and number. Sort local
numbers numerically, then full URLs lexically. Put one line such as `Refs: #19, #20`
directly above attribution in the same trailer block, after a blank line. Omit
`Refs:` without valid refs. Use no closing keywords and never amend or commit just for refs.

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

With paths, run this Skill's `scripts/commit-scoped "<message>" -- <paths>` using
the same paths as Step 2. Without paths, run `git commit --cleanup=verbatim -m "<message>"`.
Include the final attribution block. With active hooks, the helper requires the
macOS write sandbox. Hooks retain their Git settings, can write selected paths,
and cannot write the rest of the worktree. Report sandbox or outside-index
errors and stop. On a fixable in-scope hook failure, repeat Step 2 with the same
scope and retry with hooks enabled. Update the message if the diff warrants it.

## Step 6 — Report the result

After a successful commit, read `git log -1 --format='%h %s'` and `git show --name-status --format= HEAD`.
Report the hash, title, committed paths (both for a rename), refs written or omitted, and any omitted model line.
