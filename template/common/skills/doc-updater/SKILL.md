---
name: doc-updater
description: >
  Update repository documentation from exactly one committed Git scope, given
  as a change name, a branch, or a commit range. Use for a documentation sync
  after code is committed. Leave all document edits in the working tree.
license: MIT
compatibility: Requires Bash and Git.
metadata:
  author: wkchen
  version: "2.0"
---

# Doc Updater

Update the documents affected by the selected commits to describe the repository
as committed at `HEAD`. Keep edits in the working tree for review.

## 1. Resolve the scope

Accept exactly one of `--change <id>`, `--branch <name>` (optionally with
`--base <ref>`, default `main`), or `--range <A>..<B>`. The caller may also
provide `docs_dir` (default `docs/`), `change_id`, and `archive_path`.
When no other scope was given, use `change_id` as the change name. With no
scope, ask for one if the host can ask and otherwise report the missing input.
With multiple scopes, report the conflict. In either case stop before invoking
the resolver or editing. Never infer a scope from the current branch,
working-tree state, or a commit count.

From the target repository, run the executable `scripts/resolve-range` in this
skill's own directory with the chosen scope. A `status=none` result, a usage
error, or a failed invocation stops the update. Report the reason and edit
nothing. Do not widen or substitute the scope.

Use `commit=` and `path=` to identify what changed. Each path begins after
`path=present ` or `path=absent ` and runs to the end of the line. Preserve spaces
and backslashes. Use `git show <sha>` on the listed commits to find removed or
renamed names. Read the contents to document from committed `HEAD`, using
`git show HEAD:<path>` for every source listed as `dirty=`. A path marked
`absent` has no current file at `HEAD`. Report `merge=` commits separately
and explain that their integration changes were not examined.

If `archive_path` is supplied, validate that exact directory and read its
`proposal.md` and available `specs/**/*.md` before choosing doc targets. Stop
without editing if the path is invalid or the required context cannot be read.
Use the archive as discovery context. Claims about implementation require
evidence from the selected commits and committed `HEAD`.

## 2. Find rules and affected documents

Before editing, find and read the repository's documentation rules via its
agent entry document, the files it points to, and conventions in the selected
documentation directory. When none are stated, follow existing documents of the
same kind. Record the actual rules files or examples used.

Inventory the selected documentation directory, including nested documents,
examples and diagrams there, plus the root `README.md` and `AGENTS.md`. If the
directory is missing, report it and limit candidates to the root entry files.
Inspect candidate titles, metadata, content, links, and diagrams. Compare with
the touched paths and affected modules, commands, endpoints, fields, and other
names. Search for names removed or renamed by the selected commits as well as
for current names. Choose targets from the repository's actual content and
structure.

For every affected subject, plan the smallest current-state update:

- Replace outdated statements, add missing facts, and preserve unaffected text,
  language, structure, and metadata. For a new agent or skill entry in
  `AGENTS.md`, insert only the new entry after the existing entries.
- Create a document for an undocumented new subject of a kind the directory
  covers. Use the location and format of existing documents of that kind.
- Delete a document when the scope removed its entire subject. Update stale
  diagrams in the format the repository requires.
- Include every affected index entry and link in the candidate documents when
  a document or diagram is created, moved, renamed, or deleted. Search beyond
  candidates for references to report. Edit only eligible candidate files.

## 3. Check all targets before the first edit

Apply these checks to every planned write, including link fixes and the source
and destination of a move:

- **Existing file** — it must resolve to a regular file whose actual location
  is inside the selected documentation directory or is the root `README.md`
  or `AGENTS.md` itself. Check symlink ancestors and the final component.
- **New file** — create it only inside the selected documentation directory,
  with its nearest existing parent a directory whose resolved location is
  inside that directory. Check that nothing occupies the destination with
  `lstat` or an equivalent check that also detects dangling symlinks. A
  non-directory ancestor also makes the destination ineligible.
- **Both** — the path and resolved location must stay in the target repo and
  be eligible under its rules. Skip managed paths, including outputs which are
  not yet generated. Report that they need an update at their source.

Skip and report ineligible targets while continuing with eligible ones. If
dropping a target makes a planned move or link edit invalid, keep its current
document and links. List remaining links in skipped files and files outside the
candidate set in the final report.

Check staged, unstaged and untracked state for **all** eligible targets and
their resolved locations with a read-only Git status check before the first
edit. Use `--ignore-submodules=dirty`, as the resolver does, and check targets
absent from its `dirty=` list. If the check finds uncommitted changes in any
eligible target, list them and stop the whole update before writing.

Treat edits hidden by `assume-unchanged` or `skip-worktree` as the user's
instruction for Git to ignore them. The status check excludes modifications
inside submodules and ignored files.

## 4. Edit and report

Apply only the planned, eligible changes. Inspect each changed file's diff,
check affected links, and open changed diagrams in a renderer if available.
Leave the changes unstaged and uncommitted. Do not push.

Report the scope kind and input, resolved base and head where present, listed
commits and merge exclusions, the rules or existing conventions used, and each
created, updated, deleted or skipped path with its reason. Include remaining
links and checks performed and unperformed (including visual inspection when
rendering is unavailable). If there is no documentation impact, report why and
leave the working tree unchanged.
