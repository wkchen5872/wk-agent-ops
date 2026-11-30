---
name: git-commit-writer
description: >
  Stage the completed worktree, generate a Conventional Commits message, and
  execute the commit. Uses explicit OpenSpec archive context when supplied and
  auto-detects context only for standalone use.
license: MIT
compatibility: "Requires git. Optional: openspec CLI."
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
tool_name=<executing agent tool>
assisting_model=<current root-session model>
commit_repository=<host/owner/repo of the repository being committed>
github_references=<list of: url=<Issue or PR URL> evidence=<how it was confirmed>>
subject=<optional caller-supplied subject line>
```

When archive_path and change_id are provided, use them directly. They are a
pair: if only one is provided, stop and report the invalid input.

`tool_name` identifies the collaborating tool, such as `Codex`, `Claude Code`, or `Pi`.
`assisting_model` is optional. Record the most specific model name actually
known for the current collaborating root session. Accept `GPT-5`, `GPT-5.6`, or `GPT-6`;
do not invent a variant, version, or context size to make the name more precise.
Preserve a user-supplied model name for this work verbatim; otherwise use the
model name available in the current runtime context automatically.
Apply the same rule to later standalone commits in that session while the root
model remains unchanged. You MUST NOT ask the user to repeat it or provide a
more precise model name just to commit.

Provider-native documentation and commit subagents MUST NOT replace or make root-session attribution ambiguous.
This records current collaboration, not original code authorship. Pre-existing
changes, another implementation session, or a commit-only root session MUST NOT
cause omission of a known current model. After a root model switch, use the
currently known model; do not reuse a stale name from before the switch.
Tool names such as `OpenAI Codex` are not model names. Only when no model name
is known for the current root session, omit `AI-Assisted-By` and report the omission;
do not block the commit. A known `GPT-5` MUST be recorded, not omitted.
You MUST NOT guess attribution from environment variables, documentation,
session logs, Git history, or the commit-only agent's identity.

**Pi root-session exception.** In any Pi session, `tool_name` is `Pi` even when no
caller supplied it, so the commit always carries `Co-Authored-By: Pi`.
Pi does not state its model in the prompt; it
publishes it as runtime state in each shell command. When this writer itself
runs in a Pi root session — `PI_CODING_AGENT=true` with no `PI_SUBAGENT_PARENT_SESSION` —
and neither the user nor the caller supplied a model, read `PI_MODEL` at commit time
and record its value verbatim as the model ID, without the provider (for example
`claude-opus-5-5`). This is not a guess, and it follows `/model` switches.
An empty `PI_MODEL` counts as an unknown model. In a Pi subagent
(`PI_SUBAGENT_PARENT_SESSION` is set), `PI_MODEL` is the subagent's own model and MUST NOT be used
as root-session attribution: use the caller-supplied `assisting_model`, or omit
and report. The exception belongs to Pi alone; Claude Code, Codex, Antigravity,
and every other tool MUST NOT use `PI_MODEL` even when it is present in the environment.

**Delegated commit record (Pi subagent only).** When this writer runs in a Pi
subagent (`PI_SUBAGENT_PARENT_SESSION` is set), it is a delegated commit writer:
after the root-session trailers add `Committed-By: git-commit-writer (<PI_MODEL>)`
with the subagent's own `PI_MODEL`, never the caller's `assisting_model`. With an
empty `PI_MODEL`, write `Committed-By: git-commit-writer` and report the omission;
it never blocks the commit. A root-session commit MUST NOT add `Committed-By`:
in Claude Code, Codex, Antigravity, or a Pi root session the trailers stay
`Co-Authored-By` and the optional `AI-Assisted-By`.

`assisting_model` is Git attribution metadata only. It identifies the known
current root-session collaboration model, at the available precision.
It MUST NOT select or override this writer's runtime model or reasoning effort.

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

Content an agent composes or posts — a commit message, an Issue body or comment,
a PR description or reply — ends with the attribution trailer. By default it is
two lines:

```text
Co-Authored-By: <tool> <email>
AI-Assisted-By: <model>
```

- **Tool** — the tool writing now. Add an email only from this verified
  mapping; every other tool, including Pi, is written by name alone, and an
  address is never guessed:

  | Tool | First line |
  |---|---|
  | `Codex` | `Co-Authored-By: Codex <noreply@openai.com>` |
  | `Claude Code` | `Co-Authored-By: Claude Code <noreply@anthropic.com>` |
  | any other (`Pi`, `Antigravity`, …) | `Co-Authored-By: <tool>` |

- **Model** — the model the current root session knows when it writes, at the
  precision it is known. A model the launcher stated when starting the session
  counts as known only while the session has no later information about its
  model; after a switch, write the current one. Unknown: omit the whole `AI-Assisted-By` line,
  report the omission, and still complete the write.
  Never write a tool name, a placeholder, or a model taken from source records,
  history, or another agent.
- Each write describes the session writing now and never accumulates earlier
  rounds' attribution. The trailer carries no session identifier, posting-agent
  line, role, machine alias, time, absolute local path, hostname, or credential.
- Content a human writes and posts with no agent involved carries no trailer.
  Content an agent composes or posts — even at a human's request — carries that
  agent's trailer.

**Repository override.** A repository may replace the default with
`docs/agent-trailers.md`, a repository-owned, version-controlled Markdown file
with exactly one fenced code block; that block is the template. Read the file as
it is in the working tree the write is made from, uncommitted edits included.
It applies only when the write targets that checkout's own repository — for a
PR, when the base or the head is that repository. A write to another
repository, or one made with no working tree of the target, uses the default;
an override is never fetched over the network. The installer never creates or
changes this file. No file: use the default and report nothing.

The template is valid only when all of these hold:

- exactly one `Co-Authored-By` line, whose value is `{tool} {email}` or `{tool}`;
- exactly one `AI-Assisted-By` line, whose value is `{model}`;
- every other line is literal `Key: value` text with no placeholder — `{tool}`,
  `{email}`, and `{model}` are the only placeholders, filled as in the default;
- no line uses a reserved key: `Committed-By`, `Refs`, `Closes`, `Fixes`, `Resolves`, `SESSION-ID`, `XIRP-SESSION-ID`, `Posted-By`;
- no literal value contains an absolute local path, a hostname, a credential, or a session identifier,
  or pairs a closing keyword (any form of close, fix, or resolve) with an Issue
  or PR reference — `Note: Fixes #19` is invalid, `Team: platform fixes squad`
  is not.

Keys are compared without regard to letter case, as Git does: `refs: #33` is the
reserved `Refs`, and `Co-Authored-By` with `co-authored-by` is a duplicate. So an
override can only reorder the lines, keep or drop the email, and add literal
lines; it never hard-codes the tool or model or brings back a removed field.

An invalid or unreadable override falls back to the default and reports the reason; the
writer still completes the write, and only the trailer changes — the target,
content, references, and every other decision stay as they would be with no
override file.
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

### Attribution context

Preserve supplied attribution values. For standalone use, identify the executing
tool and resolve the optional model name using the rules above. A missing model
name or variant is not a staging or commit gate. Never substitute a tool name
for an unknown model.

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

Build the attribution lines from "Attribution trailer" above, with `tool_name`
as the tool and the model resolved under "Optional input" as the model. An
unmapped tool stays `Co-Authored-By: <tool_name>` without an email; preserve the
tool name and MUST NOT guess an address. When the current root-session model is
known, follow it immediately with the model trailer:

```bash
git commit --cleanup=verbatim -m "<message>

Refs: <references>
<resolved Co-Authored-By trailer>
AI-Assisted-By: <assisting_model>"
```

`--cleanup=verbatim` keeps the message byte for byte, so a supplied `subject` is
not trimmed; never add trailing blank lines or `#` comment lines to the message.

Omit the `Refs:` line when no reference is confirmed — never write an empty
value or a placeholder.

With a valid repository override (see "Attribution trailer"), read from
`docs/agent-trailers.md` in the working tree being committed, its lines replace
the two default lines in the template's order. Trailer order: `Refs:` (when
confirmed), the attribution lines, then `Committed-By` (delegated only, one
line). A root-session commit adds no `Committed-By`. An invalid or unreadable
template falls back to the default two lines with the reason in the result; an invalid override never blocks the commit.

In a Pi subagent only, add `Committed-By: git-commit-writer (<PI_MODEL>)` as the
last trailer, after the last attribution line (see "Delegated commit record").

When the model is unknown, omit the entire `AI-Assisted-By` line, not an empty
value or placeholder, and mention the omission in the result.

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
