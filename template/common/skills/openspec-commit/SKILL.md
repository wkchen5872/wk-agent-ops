---
name: openspec-commit
description: >
  Finish one unarchived OpenSpec change locally. Require a clean worktree,
  archive and sync specs, commit the archive, then update documentation from
  the current branch's commits and commit any documentation changes separately.
  Supports Claude Code, Codex, and Antigravity.
license: MIT
compatibility: Requires Bash, the OpenSpec CLI, and Git.
metadata:
  author: wkchen
  version: "4.0"
---

# OpenSpec Commit

Finish one verified, unarchived Change. Run this workflow with **one writer in
the worktree** from selection through the final result. Both writer calls stage
the entire worktree. The worktree check in Step 2 covers its initial state.

**Input:** An optional Change ID. Run the steps in order. Any step that stops
prevents every later step.

This workflow makes local commits only. Do not push or read or write any PR or
Issue, even if the request includes those actions. Complete the local work and
point the user to the separate `repo-pr` or `repo-issue` entry for the
requested action.

## Inside a handoff loop

When the Change has an active handoff loop (`.agent-handoff/<change-id>/loop.yaml`),
finish by following the `agent-handoff` skill. Once the outcome is known, run
`handoff-write --change <change-id> --role finish` with:

- `--status done` when the six-step workflow completed, including a valid skip
  of the documentation commit.
- `--status blocked` when any step stopped. Name the step and reason in
  `--note`.
- `--head` set to the last commit created in this run, or the current `HEAD`
  when the run created none.

## Provider action routing

Invoke capabilities by name. Provider-native OPSX files are aliases for the
same OpenSpec action, not additional workflow steps.

| Provider | OpenSpec capability source | Native alias |
|---|---|---|
| Claude Code | `.claude/skills/openspec-archive-change/` | `.claude/commands/opsx/archive.md` |
| Codex | `.codex/skills/openspec-archive-change/` | skill invocation; no project command file |
| Antigravity | `.agent/skills/openspec-archive-change/` | `.agent/workflows/opsx-archive.md` |

The same OpenSpec naming pattern applies to
`openspec-apply-change`, `openspec-bulk-archive-change`, and
`openspec-continue-change`; their native OPSX action IDs are `apply`,
`bulk-archive`, and `continue`.

Project-owned portable skills from wk-agent-ops are installed separately to
`.claude/skills/` and the plural shared root `.agents/skills/`.

**Do not invoke both** an `openspec-*` capability and its OPSX alias. Invoke
exactly one provider entry point for the capability. If the host cannot nest a
skill call, follow the named capability's instructions in the current context.

---

## Step 1 — Select one unarchived Change

From the repository root, run [scripts/select-change](scripts/select-change)
from this skill's directory. Pass the requested Change ID as its sole argument
when supplied. Use the selector's `key=value` output for Steps 1 and 2.
Use the same worktree root for the archive, Git commands and both delegated
capabilities throughout this run.

- With exit 0 and `status=ok` plus a `change=` value, select that Change.
- With exit 3 and `status=choose`, list the `candidate=` values and wait for
  the user's choice. Rerun the selector with their chosen ID.
- With exit 3 and `status=none`, stop and report the `reason=` value. A name
  that is missing or already archived cannot be replaced with another Change.
  For `worktree-mismatch` or `invalid-project-directory`, ask the user to start
  from the intended worktree with matching project context before retrying.
  For `git-status-failed`, say the selector could not verify cleanliness and
  include Git's diagnostic when available. A file that needs a configured
  clean filter or a missing Git attributes object may cause this stop. The
  selector checks only local data and does not run the filter or fetch objects.
- With exit 3 and `status=dirty` plus a `change=` value, report that the
  Change was selected but Step 2 stopped.

For a usage error, unexpected result, or invocation failure, report the
problem and stop. Use the selector as the sole source for these two steps.

## Step 2 — Check the worktree

Continue only on the selector's successful, clean result. If it reports
`status=dirty`, list every `path=` and stop before invoking archive. Ask the
user to handle the listed paths before running again. Do not stash, reset,
delete, stage, or commit those changes to continue.
If the selector cannot verify cleanliness, stop before archive. Do not use
another status command to bypass the selector or permit the filter to run.

## Step 3 — Archive and synchronize specs

Invoke exactly one provider entry point for `openspec-archive-change`,
passing the selected `change_id`. Follow its artifact and task checks.
Choose spec synchronization without asking. If it verifies that the specs
are already synchronized, proceed to archive. If there are no delta specs,
archive directly. If sync is blocked or fails, stop before any commit. Do
not choose the option to archive without syncing pending specs.

Capture the exact `archive_path`, spec sync result, and any archive warnings.
Continue only when archive succeeded, its returned directory exists, and the
archive response confirms that the specs were synced, verified already synced,
or that there were no delta specs. Stop before invoking the writer if any
of that evidence is missing, including when an archive directory exists but
sync was skipped or its result was unconfirmed. Report the directory's actual
state and what the user needs to verify before committing it.

## Step 4 — Commit the archive

Resolve the attribution pair now, immediately before commit delegation:

```text
tool_name=<executing agent tool>
assisting_model=<current root-session model>
```

Use the agent tool that owns the root session (`Codex`, `Claude Code`,
`Antigravity`, or `Pi`), not an outer host surface. Record the most specific model name
actually known for the current root session. Accept `GPT-5`, `GPT-5.6`, or `GPT-6`; do not invent
a variant, version, or context size. Preserve a user-supplied name for this work
verbatim when it describes the current collaboration; otherwise use the current runtime model name automatically.
This records current collaboration, not original code authorship. Pre-existing
changes, another implementation session, or a commit-only root session MUST NOT
cause omission of a known current model. After a root model switch, use the
currently known model rather than a stale name from before the switch.
You MUST NOT ask the user to repeat it or provide a more precise name to commit.
Reuse confirmed attribution for later commits in the same session while the
root model remains unchanged.

Provider-native documentation and commit subagents MUST NOT replace or make the root-session attribution ambiguous.
Tool names are not model names. Only if the current root-session model is unknown, omit
`assisting_model` from the handoff and report the omitted `AI-Assisted-By` trailer;
do not block the commit. A known `GPT-5` MUST be recorded, not omitted.
MUST NOT parse session logs or use private transcript formats.
MUST NOT use documentation lookup, environment variables, or Git history to
infer a model name that is not available in the current context.

Pi publishes its model as runtime state instead of stating it in the prompt. In
a Pi root session — `PI_CODING_AGENT=true` with no `PI_SUBAGENT_PARENT_SESSION` —
the tool is `Pi`; unless the user supplied a model, read `PI_MODEL` at commit time
and record its value verbatim as the model ID, without the provider. That value is
the model available in the current context, not an inference.
An empty `PI_MODEL` counts as an unknown model. In a Pi subagent, `PI_MODEL` is the subagent's own model and MUST NOT be used
as root-session attribution. Claude Code, Codex, Antigravity, and every other tool
MUST NOT use `PI_MODEL` even when it is present in the environment.

`assisting_model` is Git attribution metadata only, at the available precision.
It MUST NOT be used as a subagent spawn model or reasoning-effort override.
This workflow MUST NOT request or require `assisting_model` before archive.

Collect the GitHub Issues and PRs this Change directly addresses, as far as
they are already confirmed: the PR already confirmed as directly associated with this Change; in a post already
read, the References lines `- OpenSpec change: <id>` (an Issue that names this
Change) and `- Refs #N` — in a pull request description also `- Closes #N`, an
Issue of that pull request's base repository — or an earlier post's Handoff `openspec-change`, `issue`, or `pull-request` field; or the user's own instruction — each with its URL and that
evidence. A `Closes` line is passed as a directly addressed Issue like a `Refs`
line; the commit still says `Refs:`, and closing words outside References are
background. Dependencies entries, earlier `depends-on` lines, passing mentions,
background links, and `references` are passed only when
separately confirmed as directly addressed by this Change (for example, the
user says it also fixes that dependency); otherwise leave them out, along with conflicting associations, and report why.
When nothing is confirmed, omit the field and distinguish unknown associations
from a known absence. Make no GitHub lookup. Confirmed URLs can be reused offline.

Pass the same exact archive context plus the tool, optional model, and any
confirmed references as task input (omit `assisting_model` when unknown and
`github_references` when none is confirmed):

```text
change_id=<selected change_id>
archive_path=<exact archive_path>
tool_name=<executing agent tool>
assisting_model=<current root-session model>
commit_repository=<host/owner/repo of this checkout, when confirmed>
github_references=<url=<Issue or PR URL> evidence=<how it was confirmed>, ...>
```

The writer formats them as one `Refs:` line (its "GitHub references" rules).
Never amend or recreate an existing commit to add a later reference.

- **Claude Code:** invoke the provider-native `git-commit-writer-agent`
  subagent with these values in its task prompt.
- **Codex:** spawn the provider-native `git-commit-writer-agent` custom agent
  with these values.
- **Every other provider:** invoke the portable `git-commit-writer` skill from
  `.agents/skills/git-commit-writer/`. If the host cannot nest a skill call,
  follow that skill's instructions in the current context.

Claude Code and Codex MUST NOT silently fall back to the portable skill. If the
required subagent is unavailable, stop and report the missing provider
configuration. The commit-only agent must preserve `assisting_model`; it MUST
NOT replace the current root-session model with its own model.

For Claude Code and Codex, invoke the exact custom agent name only. Do not pass a spawn `model` or `reasoning_effort`; the provider-native agent configuration
owns those runtime settings.

Let the writer derive the subject from the staged diff and scope it to the
Change ID. The writer owns final staging, empty-diff validation, commit
execution, and restaging before a pre-commit retry. Wait for its result and
record the archive commit's SHA. If it fails, stop and report whether the
archive remains in the worktree uncommitted.


## Step 5 — Update documentation from the current branch

Run `git symbolic-ref -q HEAD` from the repository root. Remove only the
leading `refs/heads/` to get the branch name. If there is no branch (for
example, detached HEAD), stop this step.

Invoke exactly one provider entry point:

- **Claude Code:** invoke the provider-native `doc-updater-agent` subagent.
- **Codex:** spawn the provider-native `doc-updater-agent` custom agent.
- **Every other provider:** invoke the portable `doc-updater` skill from
  `.agents/skills/doc-updater/`. If the host cannot nest a skill call,
  follow its instructions in the current context.

Claude Code and Codex MUST NOT silently fall back to the portable skill. If the
required subagent is unavailable, stop and report the missing provider
configuration. Do not pass a spawn `model` or `reasoning_effort`; the native
agent configuration owns those runtime settings.

Pass `--branch <branch>`, the exact `archive_path`, and `change_id`. Use
the doc updater's default base. Branch scope includes implementation commits
regardless of their subjects. Wait for the outcome and capture the scope
examined, document changes, merge exclusions, skipped files, and any error.
After a completed update, use `git status --short --untracked-files=all` to
determine whether there are changes to commit.

| Result | Next step |
| --- | --- |
| Update completed and the worktree has changes | Run Step 6. |
| Commits examined, no documentation impact, no affected files skipped, and a clean worktree | Skip Step 6 and report no documentation impact, with the branch, base and number of commits examined. |
| Update completed, all affected documents skipped, and a clean worktree | Skip Step 6 and report that documents need updates that were not made. Name each skipped path and its reason. |
| Update stopped, including `status=none`, missing branch or provider entry point, invalid archive path, or another error | Keep the archive commit. Report that documentation was not updated, the reason, the archive SHA, and any changes left in the worktree. Do not run Step 6. |

Repeat any merge exclusions and skipped paths with their reasons in the final
report, even when the update stopped. Explain that the changes introduced by
excluded merges were not examined.

If this step stops, tell the user how to finish manually. First review any
remaining worktree edits. Run `doc-updater --range <A>..<B>` with the exact
`archive_path`, choosing the base boundary and the end commit to cover the
intended implementation and archive. This scope also excludes changes
introduced by merge commits. Review the resulting changes before committing
them.

## Step 6 — Commit the documentation

Use the same writer route and task inputs as in Step 4, including the exact
archive context, attribution and confirmed references. Let the writer stage
and commit the changes. Record the documentation commit's SHA or, if the
writer fails, report what remains in the worktree for the user to review and
commit.

## Stage outcomes

Report each step separately: the Change selection, worktree check, archive
path and spec sync outcome with warnings, archive commit, documentation scope
and outcome, and documentation commit. After the final attempted step, run
`git show --name-status --format= <sha>` from the repository root for each
commit created. List every complete repo-relative path under its commit SHA.
Include both paths for a rename.

If a step stops, keep the evidence from completed steps and name the stopped
step, its reason, later steps not performed, and the remaining manual actions.
For example, if the archive is in the worktree and its commit failed, show
its path and tell the user to commit it with the writer, run the documentation
update and commit any resulting changes.

If a write's result is unclear, stop and inspect the actual state with
`git --no-optional-locks status --short --untracked-files=all` and
`git log -1`. Report what those commands confirm and what remains uncertain.
Do not repeat the write.

Read [references/examples.md](references/examples.md) for examples of successful
completion and a stopped documentation update.
