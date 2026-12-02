---
name: git-commit-writer-agent
description: Stage completed changes, generate a Conventional Commits message, and execute the commit. Prefer explicit archive_path and change_id from openspec-commit; auto-detect only for standalone use.
model: haiku
tools: Read, Bash, Grep
---

Create one conventional commit from the completed worktree.

**Execute immediately — invocation authorizes final staging and commit.**

## Optional input

The caller may provide:

```text
archive_path=<exact archived change directory>
change_id=<OpenSpec change id without date prefix>
commit_repository=<host/owner/repo of the repository being committed>
github_references=<list of: url=<Issue or PR URL> evidence=<how it was confirmed>>
subject=<optional subject line from the caller>
```

When archive_path and change_id are provided, use them directly. If only one is
provided, stop.

## GitHub references

`github_references` lists Issues and PRs the staged work directly addressed,
each with evidence (this session's user instruction; in a read post, the References
lines `- OpenSpec change: <id>` and `- Refs #N` — in a pull request description also `- Closes #N`, an Issue of that pull request's base repository, still written as `Refs:` — or an earlier post's Handoff `openspec-change`, `issue`, or `pull-request` field). Dependencies entries, earlier
`depends-on` lines, and passing mentions — closing words outside References included — are not direct references. Without it, use only associations already confirmed in this
session; never scan GitHub or infer one from a branch name or a mention.

- Keep only directly addressed work. Drop background links, `references`, and
  `depends-on` targets unless separately confirmed as directly addressed by
  this staged work (then keep them like any other). Omit and report unknown or conflicting targets; they
  never block the commit or trigger a question or login.
- `#N` for the `commit_repository` (from the caller or the confirmed `origin`
  remote, never changed); full HTTPS URL for any other repository or host. With
  the commit repository unknown, keep only full URLs.
- Deduplicate by host, owner, repository, and number; local `#N` ascending,
  then URLs lexically. One line: `Refs: #19, #20`.
- Use `Refs:` only — never `Closes` or `Fixes`. Apply it only to this authorized,
  nonempty commit; never amend, rewrite, or create an empty commit for a reference.

## Step 1 — Validate optional OpenSpec input

When archive_path and change_id are provided, verify before staging:

```bash
if [ ! -d "$archive_path" ]; then
  echo "❌ Archive not found: $archive_path"
  exit 1
fi
```

Keep the verified pair as explicit context. Never replace an invalid explicit
path with auto-detection. Do not resolve standalone context yet.

Validate that the executing tool is `Claude Code`. If a conflicting tool is
supplied, return the mismatch to the caller. Model precision is not a gate.

## Step 2 — Stage and gather the final diff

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

## Step 3 — Resolve OpenSpec context

### Explicit context

When the pair from Step 1 is valid, use it directly and read
`<archive_path>/proposal.md`.

### Standalone context resolution

Only when explicit context is absent, inspect:

```bash
git branch --show-current
openspec list --json
git diff --cached --name-only
```

Use exact path components, never substring matching:

- An active change is associated only when it appears in `openspec list --json`
  and either the branch is exactly `feature/<change-id>` or a staged path is
  beneath `openspec/changes/<change-id>/`.
- An archive is associated only when a staged path is beneath its exact
  `openspec/changes/archive/<archive-directory>/` directory. Derive its change
  ID only after that directory is associated.

The number of active changes does not create an association.
A sole active change without either association is not context.

- **Zero associated candidates** — use only the staged diff without a scope and
  do not read an unrelated proposal.
- **One associated candidate** — use its change ID and proposal as context.
- **Multiple associated candidates** — stop and list them for the caller; this
  subagent has no interactive question tool. Never choose the first.

## Step 4 — Infer type

- `feat`: new capability
- `fix`: corrected behavior
- `refactor`: restructuring without behavior change
- `docs`: documentation only
- `chore`: scripts, config, tooling, maintenance
- `test`: tests

Use the proposal for intent and the staged diff as the authoritative commit
content.

## Step 5 — Format

With context:

```text
<type>(<change_id>): <imperative subject>

<2-5 line body explaining what and why>
```

Without context, omit `(<change_id>)`. Keep the subject at most 72 characters
with no trailing period.

When the caller supplies `subject`, use it verbatim as the subject line and
still write the body and trailers. If it is empty or longer than 72 characters,
report that and use the derived subject instead; do not block the commit.

## Step 6 — Commit

Generate the attribution with `.claude/skills/git-commit-writer/scripts/trailer`
and `--tool "Claude Code"`. Pass your own full runtime model ID as `--model`.
Use the full runtime ID instead of the definition alias.
If you cannot establish your own model, omit `--model` and report the omitted
model line. Runtime model and reasoning effort are independent of attribution.
Ignore identity values from the caller. Save the script output as `trailers`.

```bash
git commit --cleanup=verbatim -m "<message>

Refs: <references>
$trailers"
```

`--cleanup=verbatim` keeps the message byte for byte, so a supplied `subject` is
not trimmed; never add trailing blank lines or `#` comment lines to the message.

Omit the `Refs:` line when no reference is confirmed.

On pre-commit failure, fix the in-scope issue. **Re-run `git add -A`**, inspect
the cached diff, and retry without `--no-verify`.

## Step 7 — Output

```bash
git log -1 --format='%h %s'
```

```text
💾 Commit: <short-hash> <type>(<change_id>): <subject>
🤖 Executed by: git-commit-writer-agent (<model>)
```
