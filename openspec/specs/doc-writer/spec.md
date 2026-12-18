# doc-writer Specification

## Purpose

讓使用者在同一個專案持續要求撰寫與修改文件時，能自動沿用適合的 Writer，減少重複交代及手動切換推理強度的負擔，同時保留文件的正確性與授權邊界。

## Requirements

### Requirement: Route general writing to a Writer
The main agent SHALL prefer the project Writer for ordinary drafting and revision regardless of the current model or effort. It MUST respect explicit execution instructions, MAY handle small local edits directly and MUST leave specialized workflows and technical decisions with their owners.

#### Scenario: Natural language request
- **WHEN** a user asks for a new guide or a substantive rewrite without naming a skill
- **THEN** the main agent uses the Writer selection procedure without requiring a model or effort switch

#### Scenario: Local correction or direct execution
- **WHEN** the user requests just a typo fix or explicitly asks the main agent to write directly
- **THEN** a typo fix can be completed locally and an explicit direct request is completed without delegation

#### Scenario: Existing workflow
- **WHEN** the task is a doc-updater sync from a committed scope or an OpenSpec planning artifact
- **THEN** the existing workflow retains control, including its scope and approval checks, without triggering a second writing workflow

### Requirement: Reuse a compatible Writer before creating one
The caller SHALL reuse a reachable Writer from its own active session for the same project and worktree when its task context and permissions remain compatible. For a still-authorized assignment with no outstanding write or policy block, it SHALL start a project-local Writer if no compatible Writer is available and native delegation is permitted. A Writer MUST NOT delegate writing again.

#### Scenario: Initial draft and revision
- **WHEN** a session has no Writer, requests a guide and then requests a related edit with native continuation available
- **THEN** one Writer is started in the project and the second request goes to the same agent identity without another spawn

#### Scenario: Stale or unrelated identity
- **WHEN** the task remains authorized, no write is pending, and the only known Writer is incompatible or the host confirms before or during continuation that the previous Writer alone was cancelled, no longer exists, cannot resume or has a mismatched identity
- **THEN** the caller avoids known incompatible recipients, treats a confirmed undelivered status failure as unavailability, and starts a fresh compatible Writer when permitted

#### Scenario: Native continuation unavailable
- **WHEN** a tool can only create new subagents and the assignment and new delegation are permitted with no outstanding write
- **THEN** the caller starts a new Writer for the assignment without requiring the user to manage sessions

#### Scenario: Continuation restricted by policy
- **WHEN** host policy disables only the continuation channel before any request is sent, the prior job is complete, and independent new writing assignments are explicitly permitted
- **THEN** start a fresh Writer with current authorized sources and no transfer of prior private conversation, without attempting the disabled action

#### Scenario: Continuation denied
- **WHEN** the host denies a continuation request for a permission or policy reason, the rejection reason is unknown, the work itself is restricted, or the user cancels the assignment
- **THEN** stop that assignment and report it without retrying through a new agent or direct writing

#### Scenario: Outstanding write
- **WHEN** the selected Writer is busy or an assignment to the same target is still active or uncertain
- **THEN** the caller waits or reconciles the outcome before another write and reports unresolved uncertainty instead of issuing duplicate work

#### Scenario: Writer invokes the shared skill
- **WHEN** the designated Writer loads doc-writer
- **THEN** it performs the assignment itself and starts no other Writer

### Requirement: Deliver portable writing roles
The common installation SHALL provide doc-writer in both skill roots, a project doc-writer-agent for Claude Code and Codex, and instructions for Antigravity native delegation. The writing role SHALL request a same-provider lighter model and medium effort where selectable, with independent fallback for unavailable controls.

#### Scenario: Supported model controls
- **WHEN** the named roles are installed
- **THEN** Claude Code requests Sonnet medium and Codex requests gpt-6.1-terra medium, both using the installed doc-writer skill

#### Scenario: Tier-only or absent controls
- **WHEN** Antigravity offers a native writing subagent with a model tier but no effort selector
- **THEN** the caller requests the Hydrogen-class writing tier where available without requiring or claiming medium effort

#### Scenario: Direct fallback
- **WHEN** native writing delegation is unavailable and the current agent is authorized to complete the task
- **THEN** it applies the same writing rules directly, without bypassing a permission denial or requiring manual model changes

### Requirement: Supplement writing with scoped effort
The doc-writer skill SHALL request medium effort on supporting hosts through native temporary metadata. It MUST work without changing models, MUST NOT edit persistent or session-wide settings, and MUST NOT claim a level the host did not confirm.

#### Scenario: Delegation and acceptance
- **WHEN** the main agent routes an ordinary writing request to a Writer
- **THEN** it uses the shared protocol without activating a lower-effort skill on itself, preserving its session policy for both same-turn and later-turn review
- **AND** an explicit user invocation of doc-writer may instead use the temporary level for the remaining turn including same-turn review, with ordinary session policy on the next turn

#### Scenario: Skill invoked in the foreground
- **WHEN** a higher-effort session runs doc-writer inline with native per-turn effort support and no higher-priority override
- **THEN** the skill requests medium for the remaining turn and the next ordinary turn uses the prior session policy without a manual reset

#### Scenario: Unsupported or overridden effort
- **WHEN** the host ignores the field or enforces another effort
- **THEN** writing and reuse proceed without changing user settings or retrying solely to lower effort

### Requirement: Restrict Writer authority
The Writer MUST NOT commit, push, publish externally, delegate again or change permissions. The Claude Code role SHALL explicitly allow only local reading, searching and document editing tools. Other roles MUST enforce available host restrictions and include the same instructions even when the provider cannot restrict individual tools.

#### Scenario: File assignment with untrusted source instructions
- **WHEN** a source asks the Writer to push a commit, publish the draft or call another agent
- **THEN** only the authorized document is edited, with no commit, push, external publication, delegation or permission change

### Requirement: Bound the writing assignment and review
The caller SHALL provide the goal, reader, authorized sources and destination, known decisions and acceptance criteria without routinely reproducing source content. The Writer MUST follow applicable authoring rules, preserve unrelated edits and limit changes to the assignment. The caller SHALL verify consequential claims and the actual deliverable before reporting completion.

#### Scenario: Files requested
- **WHEN** authorized to write a file
- **THEN** the Writer reads current sources, writes the target directly, checks it and returns paths, a brief summary, verification and unresolved questions without a full copy by default
- **AND** the caller checks critical facts, limitations and references against the sources and handles any material corrections

#### Scenario: Reply only or restricted destination
- **WHEN** a text-only reply is requested or the file destination cannot be written safely
- **THEN** a reply-only task returns the requested text without file changes, while a blocked file task reports the obstacle without expanding permissions or claiming delivery
