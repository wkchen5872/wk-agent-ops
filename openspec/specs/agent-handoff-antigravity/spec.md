# agent-handoff-antigravity Specification

## Purpose

Lets a handoff loop role run on the Antigravity CLI (`agy`): which role templates and hosts are accepted, how the role is started, and when an Antigravity stop hands off.

## Requirements

### Requirement: An Antigravity role template is accepted
A role template SHALL accept `harness: agy` with `model` and `effort`, and `--set <stage>=<override>` SHALL accept `agy:<model>:<effort>` as the override. The role SHALL start with `agy --model <model> --effort <effort>`, and its prompt SHALL be stored and sent as written. For Herdr app the command SHALL end in `-i`; for herdr the host SHALL send the first prompt after launch. `provider`, `billing`, and `profile` SHALL be refused as for Claude Code.

#### Scenario: Antigravity reviewer from the roles file
- **WHEN** the role of the `review` stage sets `harness: agy`, `model: gemini-4-neon-high`, `effort: high`, and `host: herdr-app`
- **THEN** `handoff-doctor` reports that role as `ok` and its session opens with model `gemini-4-neon-high`, effort `high`, and the first task supplied to `-i`

#### Scenario: Antigravity override
- **WHEN** the role of the `review` stage is `codex` with name `codex - review - {change}`, and a loop starts with `--set review=agy:gemini-4-neon-high:high`
- **THEN** the template of the `review` stage in `loop.yaml` has `harness: agy`, that model and effort, and the name `agy - review - {change}`, and the stage's prompt is stored as written

#### Scenario: Pi-only field on an Antigravity template
- **WHEN** an Antigravity template sets `provider`
- **THEN** the template check fails naming that field, and no session opens

#### Scenario: Old override option
- **WHEN** a loop is started with `--review agy:gemini-4-neon-high:high`
- **THEN** `handoff-start` exits non-zero naming `--set <stage>=<override>`, and opens nothing

### Requirement: Antigravity trusts only the role worktree for this launch
When launching an Antigravity role, the harness SHALL provide the role worktree's real absolute path as the sole entry in the CLI's session-local `trustedWorkspaces` list. It MUST NOT change the persistent Antigravity settings or tool permissions.

#### Scenario: A new linked worktree has never been trusted
- **WHEN** the loop opens an Antigravity role in a newly created worktree
- **THEN** the role starts without a workspace trust prompt for that worktree, and the persistent trust list keeps its original values

### Requirement: An Antigravity role runs only on a herdr host
An Antigravity role SHALL open only on the `herdr` or `herdr-app` host. When the role's host is decided as `xirp`, from any setting or from the session running the command, the template check SHALL fail with a message naming the role and the hosts it can use, and `handoff-start`, `handoff-set`, and `handoff-finish` SHALL open no session.

#### Scenario: No host set
- **WHEN** no file sets a `host`, the implement template sets `harness: agy`, and the command runs in a Xirp session
- **THEN** `handoff-doctor` prints `fail` for the implement role naming `herdr` and `herdr-app`, and `handoff-start` opens nothing

#### Scenario: herdr-app host
- **WHEN** the implement template sets `harness: agy` and `host: herdr-app`
- **THEN** `handoff-start` opens the implementer as a tab in the Herdr app running `agy`

### Requirement: An Antigravity stop routes only when the agent is fully idle
When the Stop hook input reports `fullyIdle` as anything other than `true`, routing SHALL do nothing for that stop and MUST NOT mark any record as processed. The next stop that reports `fullyIdle: true` SHALL route as any other stop. Stops whose input has no `fullyIdle` field SHALL route as before.

#### Scenario: Background work still running
- **WHEN** an Antigravity implementer writes its record and stops while a background command still runs, and the hook input has `fullyIdle: false`
- **THEN** the reviewer is not messaged or opened and the record stays unprocessed

#### Scenario: Not idle, then idle twice
- **WHEN** the same record is followed by three stops of that agent with `fullyIdle: false`, then `true`, then `true`
- **THEN** the first stop sends nothing and marks nothing, and the two later stops together route the record exactly once

#### Scenario: Claude Code stop
- **WHEN** a Claude Code agent stops and its hook input has no `fullyIdle` field
- **THEN** routing behaves as before this change

### Requirement: Only the author's own stop makes the first routing attempt of an Antigravity record
For a record whose role template has `harness: agy`, a stop SHALL make the first routing attempt only when it is identified as that role's session in `loop.yaml`: its herdr pane (`HERDR_PANE_ID` with `HERDR_ENV=1`) or Herdr app terminal (`HC_TERMINAL_ID`) matches, and, when a native session is recorded for the role, the hook input's `conversationId` equals it. Any other stop SHALL do nothing for that record and MUST NOT mark it. Manual runs and retries work as before.

#### Scenario: Another session stops first in a shared worktree
- **WHEN** Antigravity implementer A in terminal `t1` writes its record and stops with `fullyIdle: false`, then session B in terminal `t2` of the same worktree stops with `fullyIdle: true`, then A stops with `fullyIdle: true`
- **THEN** B's stop sends nothing, marks nothing, and is not logged as A; A's second stop routes the record exactly once with A's `conversationId` and `modelName`

#### Scenario: New conversation in the author's pane
- **WHEN** a herdr implementer whose `loop.yaml` records native session `c-1` left an unrouted record, and conversation `c-2` in the same pane stops with `fullyIdle: true`
- **THEN** that stop sends nothing, marks nothing, and is not logged as the implementer

#### Scenario: Recorded native session but no conversation ID in the input
- **WHEN** the role's native session is recorded and a stop from its pane has no `conversationId`
- **THEN** that stop does not route or mark the record, and `handoff-route --foreground` still routes it

#### Scenario: No native session recorded
- **WHEN** a herdr-app implementer has no native session in `loop.yaml` and a stop from its terminal reports `fullyIdle: true`
- **THEN** the terminal match alone identifies the implementer and the record is routed once

#### Scenario: Stopping session cannot be identified
- **WHEN** an Antigravity implementer's record has not been routed and an agent outside any herdr pane or Herdr app terminal stops in the same worktree with `fullyIdle: true`
- **THEN** the record is not routed or marked by that stop

#### Scenario: Claude Code author
- **WHEN** a Claude Code role on herdr writes a record and another session in the same worktree stops first
- **THEN** routing behaves as before this change

### Requirement: Doctor checks the Antigravity trigger and command
For each Antigravity role in use, `handoff-doctor` SHALL check that the `agy` command exists and print its version, and that `handoff-route` is registered as a Stop hook in `~/.gemini/config/hooks.json`. A missing command or registration SHALL be `fail harness` naming the fix. For an Antigravity role on `herdr`, the integration check SHALL look for herdr's `antigravity-cli` integration.

#### Scenario: Hook not registered
- **WHEN** an Antigravity role is in use and no Stop handler in `~/.gemini/config/hooks.json` runs `handoff-route`
- **THEN** doctor prints `fail harness` telling the user to run `scripts/handoff/install.sh`

#### Scenario: Ready
- **WHEN** `agy` is installed and the Stop hook is registered
- **THEN** doctor prints `ok harness` lines with the `agy` version and the registered hook

#### Scenario: herdr integration installed
- **WHEN** an Antigravity role uses `host: herdr` and `herdr integration status` lists `antigravity-cli` as installed
- **THEN** doctor prints `ok` for the integration instead of a warning

### Requirement: Registering the Antigravity hook keeps other hook groups
When no `Stop` handler in `~/.gemini/config/hooks.json` runs `handoff-route`, the installer SHALL add one to the `Stop` list of the group `agent-handoff`, creating the file or group when missing and keeping that group's other handlers, and SHALL report that it added it. When one or more exist, under any group name, it MUST leave the file untouched and SHALL report that the hook was already registered. Other groups keep their JSON values; formatting is not preserved.

#### Scenario: No registration, run twice
- **WHEN** `~/.gemini/config/hooks.json` holds only the `herdr` and `telegram-notify` groups, laid out by hand, and the installer runs twice
- **THEN** the first run reports that it added the hook, the second reports it was already registered, those two groups have the same JSON values as before, and exactly one Stop handler runs `handoff-route`

#### Scenario: Hooks file missing
- **WHEN** `~/.gemini/config/hooks.json` does not exist and the installer runs
- **THEN** the file is created with one Stop handler that runs `handoff-route`

#### Scenario: One registration in a renamed group
- **WHEN** the user renamed the `agent-handoff` group to `my-handoff`, which still has a Stop handler that runs `handoff-route`, and the installer runs twice
- **THEN** the file is byte-for-byte unchanged, exactly one Stop handler runs `handoff-route`, and `handoff-doctor` reports the hook as registered

#### Scenario: Two registrations already present
- **WHEN** two groups each have a Stop handler that runs `handoff-route` and the installer runs twice
- **THEN** the file is byte-for-byte unchanged and both handlers remain

#### Scenario: Existing agent-handoff group without the handoff handler
- **WHEN** a group named `agent-handoff` already has a `Stop` handler running `my-check.sh` and a `PreInvocation` handler, none runs `handoff-route`, and the installer runs twice
- **THEN** the group keeps both original handlers and gains exactly one Stop handler that runs `handoff-route`; the second run leaves the file unchanged

#### Scenario: Hooks file is a relative symlink
- **WHEN** `hooks.json` is a relative symlink to an existing settings file with no handoff registration and the installer runs twice
- **THEN** the first run preserves the symlink and appends one handler to its target while preserving other hook values, and the second run leaves both unchanged

#### Scenario: Hook symlink has no existing file target
- **WHEN** the installer cannot resolve a `hooks.json` symlink to an existing regular file
- **THEN** it reports the failure, exits non-zero, and preserves the symlink
