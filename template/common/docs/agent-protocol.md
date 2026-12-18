---
type: Reference
title: Agent Operating Protocol
description: Shared task classification, implementation, verification, and completion rules for AI agents.
tags: [agents, protocol, testing]
generated: { by: codex/GPT-6, at: 2026-11-11T12:07:41+08:00 }
---

<!-- Managed by wk-agent-ops · do not edit here — re-running install.sh overwrites this file. -->

# Agent Operating Protocol

> This file is the **portable operating contract**.
> Every rule here holds for any AGENTS.md-aware tool. Tool-specific
> commands appear only as parenthetical examples; specialized playbooks remain
> separate and load on demand.

| Field   | Value                                                     |
| ------- | --------------------------------------------------------- |
| Version | 2.12.0                                                    |
| Scope   | Operational framework for all AI agent tasks in this repo |

---

## 1. Before You Start (read only what the task needs)

- **Always:** `docs/architecture.md` (module boundaries, data flow) and
  `docs/conventions.md` (style, naming, prohibited patterns).
- **When the task touches `openspec/`:** the relevant specs in
  `openspec/specs/` — source of truth for requirements.
- **When authoring documentation or diagrams:** `docs/okf-conventions.md` —
  shared writing, OKF and visual delivery rules, including README, nested module docs
  and Work Item diagrams (also read `work-items/AGENTS.md` for their storage
  and handoff rules). Schema-owned artifacts retain their own format.
  (Not needed for code-only tasks.)
- **When the user asks to draft or revise a document:** §7 decides whether a
  Writer does it and how to brief, reuse and review one.
- **When the task needs cross-session temporary collaboration records:**
  `work-items/AGENTS.md` — the Work Item convention, and the single source of its
  rules. (Not needed otherwise; records are local and disposable.)
- **When the task creates, updates, replies to, or closes a GitHub Issue or pull
  request, publishes a review report, or works the Issue queue — lists the
  takeable Issues, claims or releases one, triages it, or records a dependency
  (`next`, `claim`, `release`, `triage`, `block`):** use the installed `repo-issue`,
  `repo-pr`, `change-design-review`, or `change-impl-review` skill; each holds its own post formats,
  write-time checks, and readback. Whatever the tool, before each write
  confirm the full repository target, the operation, and its authorization with
  the available gh or GitHub MCP, and afterward confirm the result at the level the skill defines; Git
  handles commit, push, and its own authentication.

## 2. Hard Prohibitions (apply to every task, no exceptions)

- ❌ **No direct edits to vendored / generated agent config.** Do not manually
  create, edit, or delete installed skills, workflows, rules, or agents.
  Updates must go through the designated installation tooling within its
  documented scope. Follow the target project's instructions for the source
  and installation workflow; if these are unknown, **stop and ask the human.**
- ❌ **No warning suppression:** never use `// @ts-ignore`, `any`, or skip lint
  errors to force a pass.
- ❌ **No scope creep:** implement only what the active OpenSpec change (or the
  explicit request) defines.
- ❌ **No structural breach:** never violate the dependency rules in
  `docs/architecture.md`.

> **Enforcement note:** this prohibition is normative policy. A target project
> may back it with provider-specific permission controls or pre-tool hooks.
> When configured, that mechanism owns the authoritative protected-directory
> list; this portable document does not.

## 3. Protocol by Task Scale

### Planning authority

OpenSpec is the source of truth for development requirements, design, and
implementation tasks. When formal planning is needed, use OpenSpec; do not
substitute provider-native Plan, Workflow, or Task artifacts. Provider tools may
support execution or display progress derived from OpenSpec, but must not
maintain a competing development plan.

Use an applicable existing OpenSpec change rather than creating a duplicate.
Lightweight work needs no new formal plan, not an alternative planning system.
Before OpenSpec work, read [OpenSpec Workflow](openspec-workflow.md).

### Classify by effect and risk

Classify the requested outcome, not the file extension, diff size, or number
of modules. Markdown skills and rules can change behavior; a cross-module
rename may preserve it. Reclassify if investigation reveals greater scope or risk.

| Task | Required workflow |
|---|---|
| Read-only analysis, review, or diagnosis | Inspect evidence and report findings; no implementation, formal plan, or archival is required. |
| Non-behavioral edits | Make the minimum change and validate the artifact; no new formal plan or test-first cycle is required. |
| Clear, low-risk local behavior changes or bug fixes | State acceptance criteria, use §4, and verify affected behavior; no new formal plan is required. |
| New features, unresolved requirements or material design choices, or high-risk behavior changes | Use OpenSpec for formal planning and design review, then implement with §4. |

The local-fix route requires clear acceptance criteria, bounded impact, and
straightforward validation and rollback. Changes to permissions, money handling,
data migration, or public contracts require formal planning even when small.
If an applicable OpenSpec change exists, follow it and keep its artifacts current.

### Rules for execution

- Make only requested changes; do not refactor adjacent code, remove unrelated
  dead code, or add abstractions or configurability beyond the task.
- State material assumptions. Ask before dependent work when ambiguity affects
  requirements, scope, safety, or irreversible outcomes. For low-risk, reversible
  implementation choices, state the assumption and proceed. While awaiting a
  required answer, continue only work that does not depend on it.
- Reuse an existing design approval while its scope and decisions remain valid;
  do not ask for the same approval again on resumption.
- Behavior-changing work and bug fixes use test-first regardless of whether a
  formal plan is needed. When automation is impractical, record the reason,
  replayable acceptance steps, and expected results before implementation;
  record actual results after implementation.
- Validate the changed artifact or behavior and report results before claiming
  implementation complete. Keep implementation completion separate from delivery
  actions such as archival and commit, as defined in §5.

## 4. TDD Implementation Loop (Behavior Changes)

1. **Define observable behavior** — derive the test from the approved spec or
   acceptance criteria, not from implementation details.
2. **Red — Expected Red evidence** — write and run the smallest focused test
   before production code. Record the command, failing test name, non-zero exit
   code, expected behavioral reason, and a sanitized minimal output excerpt.
   Syntax, fixture, dependency, setup, or unrelated failures are not a valid
   Red. A test that passes immediately also is not Red: confirm the behavior
   already exists or correct the test.
3. **Green — Test integrity** — implement the minimum behavior needed to pass.
   Do not weaken assertions or skip, delete, or rewrite requirement tests to
   manufacture Green. If a test conflicts with the approved spec, update the
   artifact or obtain human confirmation before changing the test.
4. **Refactor** — improve structure only while the focused test remains green;
   do not add unrequested behavior.
5. **Layered verification** —
   - each Red/Green iteration: run the focused test;
   - each task boundary: run the focused test and affected suite;
   - seal or commit: run the project's full required checks from AGENTS.md, CI,
     or its native manifest.
6. **Conditional causal checks** — a trustworthy test-first Red already proves
   the basic causal link, so do not require a revert-check for every task. When
   Red evidence is missing, risk is high, or causality is unclear, use a safe
   revert-check or equivalent check that preserves unrelated worktree changes.
7. **Mutation quality review (optional unless required by project policy)** —
   run only after normal tests pass, at a module, PR, scheduled, or release
   boundary; never after every Red/Green iteration.
   - Triage survivors; return to TDD only for confirmed test gaps.
   - Invalid or incomparable runs must not update baselines or produce score
     verdicts.
   - Repository policy overrides third-party instructions. Preserve unrelated
     work, use project-local tooling without global fallback, and disclose
     dependency/configuration changes before obtaining any required consent.
   - Before running, read [Mutation Testing Playbook](mutation-testing.md)
     for runner selection, survivor decisions, cadence, and score policy.
8. **Verify and self-heal** — run the applicable native linter, type check, and
   required tests; for an OpenSpec change, also run its verify stage. Reuse
   passing results for unchanged code and inputs; do not rerun solely because
   another checklist repeats the gate. Fix in-scope failures and recheck; report
   external or out-of-scope blockers without claiming a pass.

## 5. Completion and Delivery

Read-only work is complete when findings and their evidence are reported.
Non-behavioral edits require artifact validation. For behavior changes,
implementation is complete only when the applicable gates below pass:

- [ ] For an OpenSpec change, its verify stage passes and artifacts reflect the work.
- [ ] Each behavior-changing task has valid Red evidence, or a documented
      reason plus replayable acceptance evidence when automation is impractical.
- [ ] Focused tests and affected suites pass; the project-defined full required
      checks pass before seal or commit.
- [ ] Related docs, examples, diagrams and links synced with changes, following
      `docs/okf-conventions.md`; report unperformed visual or runtime checks.

Archive and commit according to the requested delivery scope and project workflow.
If the user asks to review first, leave the work uncommitted and the change
unarchived, and report that state. Before committing, pass the configured
pre-commit gate; never bypass it with `git commit --no-verify`.
Do not describe implementation completion as archival or delivery completion.

> **Enforcement scales with the project.** The pre-commit hook is the boundary
> for small/solo projects; projects with CI run the same checks server-side on
> push. Only what the configured gate actually enforces is guaranteed here.

## 6. Cross-Tool Notes

- This managed document is the shared operational policy. `AGENTS.md` is the
  tool-neutral entrypoint that requires agents to read it.
- If a tool-specific config file exists (e.g. a Claude-only `CLAUDE.md`), keep
  it lean and have it **import or point to** the shared entrypoint or this
  document rather than duplicating policy.
- Use each provider's OpenSpec integration for the same artifacts and workflow.
  Provider-native planning artifacts do not replace OpenSpec.

## 7. Writing Delegation

Ordinary drafting and substantial revision go to a project Writer, whatever
the current model or effort. The Writer follows the installed `doc-writer`
skill, Part B. Natural-language routing does not invoke that skill here, so the
main agent keeps its own effort for review in this turn and later ones. An
explicit user invocation of `doc-writer` may lower effort for the rest of that
turn, review included; the next turn uses the session policy again.

### Route

| Request | Who handles it |
| --- | --- |
| User says to write it yourself, or not to delegate | Main agent, with the skill's Part B rules |
| Typo, one link, a few-word local fix | Main agent, directly |
| Documentation sync from a committed change, branch or range | `doc-updater` |
| OpenSpec proposals, specs, designs, tasks | The OpenSpec workflow |
| Issue, PR, review report, handoff record, commit message | Their own skills |
| Ordinary questions answered in chat | Main agent; not a writing task |
| Technical decisions, research judgment, authorization scope | Main agent, before assigning |

A specialized workflow keeps its scope and approvals and is never re-routed to
a Writer. A Writer never delegates writing again.

### Brief

Start with `You are the Writer for this assignment. Follow the installed
doc-writer skill, Part B. Do not delegate.` Then give only: goal and reader;
sources to read (paths or links, not pasted content); the destination files it
may change, or `reply only`; known decisions and limits; acceptance criteria.
Do not pre-read every source or draft the document just to delegate.

### Reuse or start

Consider only Writers this conversation started or the host returned to it.
Never scan other sessions or store a Writer ID in the project.

1. **Reuse** a Writer the host can continue by ID (Claude Code `SendMessage`
   when available and allowed; Codex `send_input`, after `resume_agent` when
   needed; Antigravity only through an explicit continuation entry for that
   subagent) when it is for the same tool, project and worktree with compatible
   sources and permissions. A display name is not an identity.
2. **Start a new Writer** in the current worktree, with current sources and no
   transfer of the old conversation, when the assignment is still authorized,
   new delegation is allowed, no write is outstanding, and one of these holds:
   no compatible Writer is known or the host runs one-shot subagents only; the
   host confirms, before or after sending, that only the old Writer was
   cancelled, is gone, cannot resume or has another identity, and the work was
   not delivered; policy disabled only the continuation channel before
   anything was sent, the previous job is finished and independent new
   assignments are allowed (do not attempt the disabled action, or resend it
   through another tool).
3. **Stop and report**, with no new Writer and no direct writing, when a
   continuation is denied for a permission or policy reason, the reason is
   unknown, the work itself is restricted, or the user cancelled it.
4. **One writer at a time.** If the Writer is still writing, timed out or its
   delivery is uncertain, wait and read the host result and the target. If that
   does not settle it, report the block instead of starting a second writer.
   After a stop with partial output, check the target before continuing.
5. **Degrade.** Without a named Writer role, brief a same-provider general
   subagent. Without subagents, follow Part B yourself within the original
   authorization. Never bypass a permission denial by switching tools, and
   never edit persistent or session settings to change model or effort.

| Tool | Writer | Model and effort |
| --- | --- | --- |
| Claude Code | `doc-writer-agent` | Sonnet, medium |
| Codex | `doc-writer-agent` | `gpt-6.1-terra`, medium |
| Antigravity | Native subagent with the brief | Hydrogen-class tier when offered, otherwise flash; medium only if effort is selectable separately. A tier is not a verified medium. |

### Review

Check the actual diff or reply, not the Writer's summary. Verify important
numbers, sources, limits, references and operating contracts against the
sources. Fix trivial slips yourself and send substantive rework to the same
Writer. Report completion only after this review.
