# Spec Delta

## ADDED Requirements

### Requirement: Records carry one status and their evidence
A record SHALL contain `change`, `round`, `role`, `status` (`done`, `failure`, or `blocked`), `head` (the commit handed over or reviewed), `note` (one sentence, never empty), and `at` (ISO 8601 with offset). A record MAY contain `report` (a path to a file relative to the root of the worktree that holds the record), and a `failure` record SHALL contain it. A record SHALL NOT contain `verdict`.

#### Scenario: Failure record is complete
- **WHEN** a reviewer records that the round needs changes
- **THEN** the record has `role: review`, `status: failure`, the reviewed `head`, the `report` path, a `note`, and no `verdict`

#### Scenario: Passing review record
- **WHEN** a reviewer records a passing round
- **THEN** the record has `role: review`, `status: done`, the reviewed `head`, a `note`, and no `verdict`

#### Scenario: Blocked review states the reason
- **WHEN** a reviewer cannot finish its round and needs the user
- **THEN** the record has `status: blocked`, a `note` stating why it is blocked, and no `verdict`

#### Scenario: Implement record
- **WHEN** an implementer records a finished round
- **THEN** the record has `role: implement`, `status: done`, `head`, a `note`, and no `verdict`

#### Scenario: Any role may attach a report
- **WHEN** a finish role records `status: done` with `--report` naming a file in its worktree
- **THEN** the record contains that `report` path

### Requirement: The writer checks a record before writing it
The `handoff-write` command SHALL reject a record with a missing required field, an empty `note`, an unknown role or status, a `--verdict` argument, `status: failure` from a role other than `review`, `status: failure` without a `report`, a `head` that is not a commit in the current repository, or a `report` that is not an existing file whose resolved path lies inside the worktree. A rejected record MUST NOT leave a partial file.

#### Scenario: Unknown status is rejected
- **WHEN** `handoff-write` is called with `--role review --status approve`
- **THEN** it exits non-zero, names the allowed values, and writes nothing

#### Scenario: Verdict argument is rejected
- **WHEN** `handoff-write` is called with `--role review --status done --verdict pass`
- **THEN** it exits non-zero and writes nothing; the message says that `--verdict` was removed, that a call whose status or verdict was `blocked` uses `--status blocked`, and that otherwise `pass` becomes `--status done` and `changes-required` becomes `--status failure`

#### Scenario: Failure from a role with no failure route
- **WHEN** `handoff-write` is called with `--role implement --status failure`
- **THEN** it exits non-zero, says that only a review record can be `failure`, and writes nothing

#### Scenario: Failure without a report
- **WHEN** `handoff-write` is called with `--role review --status failure` and no `--report`
- **THEN** it exits non-zero, says that a failure record needs `--report`, and writes nothing

#### Scenario: Missing note
- **WHEN** `handoff-write` is called with every other argument valid and no `--note`, or a `--note` that is blank
- **THEN** it exits non-zero, says that `--note` is required, and writes nothing

#### Scenario: Head must exist
- **WHEN** `--head` names a commit that does not exist in the repository
- **THEN** it exits non-zero and writes nothing

#### Scenario: Report path leaves the worktree
- **WHEN** `--report` is `../notes/r.md`, or names a symbolic link inside the worktree whose target is a file outside it
- **THEN** it exits non-zero, says that the report must be inside this worktree, and writes nothing

#### Scenario: Report inside the worktree
- **WHEN** `--report` is the absolute path of an existing file inside the worktree
- **THEN** the record is written with that file's path relative to the worktree root

#### Scenario: Passing review without a report
- **WHEN** `handoff-write` is called with `--role review --status done`, a note, and no `--report`
- **THEN** the record is written without a `report` field

### Requirement: The handoff runtime provides the only writer
The handoff runtime SHALL provide `handoff-write`, installed by the runtime installer at `~/.config/wk-workflow/handoff/handoff-write`, and it SHALL be the only writer of handoff records. The `agent-handoff` skill SHALL ship no script; it SHALL document the command's path, when each role writes a record, and what each field means.

#### Scenario: Runtime installer provides the writer
- **WHEN** the runtime installer has run
- **THEN** `~/.config/wk-workflow/handoff/handoff-write` exists and is executable

#### Scenario: Record of a first implement round
- **WHEN** an implementer runs the runtime's `handoff-write --change add-export --role implement --status done --head HEAD --note "round one"` in a worktree with no records
- **THEN** `.agent-handoff/add-export/01-implement.yaml` holds `change`, `round: 1`, `role`, `status`, the full `head`, `note`, and `at`, in that order, and the command prints the record's path

#### Scenario: Rejection is reported on stderr
- **WHEN** the runtime's `handoff-write` is called with `--role review --status approve`
- **THEN** it exits 1, prints one line starting with `handoff-write:` on stderr, and writes nothing

#### Scenario: Skill ships no script
- **WHEN** the project installer has run on a repository with no earlier installation
- **THEN** neither `.claude/skills/agent-handoff/scripts/` nor `.agents/skills/agent-handoff/scripts/` exists

#### Scenario: Writer does not need jq
- **WHEN** a Pi session writes a record on a machine where `jq` is not installed
- **THEN** the record is written with its `agent` section, and `billing` reflects the credential check

#### Scenario: Skill used where the runtime is absent
- **WHEN** an agent follows the skill on a machine where `~/.config/wk-workflow/handoff/handoff-write` does not exist
- **THEN** the skill tells it to write no record and to report that the handoff runtime is not installed

#### Scenario: Design start needs no script in the checkout
- **WHEN** design start runs in a checkout that holds no `handoff-write` under any skill directory
- **THEN** `01-implement.yaml` is written at `HEAD` with a note and the round is routed

### Requirement: Records written with a verdict are read by a fixed mapping
A record that contains `verdict`, written before that field was removed, SHALL be read as one status: `blocked` when its `status` or `verdict` is `blocked`, otherwise `failure` for `changes-required`, otherwise `done` for `pass`. Any other verdict SHALL make the record unreadable. Routing, `handoff-finish`, `handoff-cleanup`, and `handoff-set` SHALL all read it this way, and the record SHALL NOT be rewritten.

#### Scenario: Earlier changes-required review
- **WHEN** the newest record of a loop holds `role: review`, `status: done`, `verdict: changes-required` and the round limit is not reached
- **THEN** routing hands the report to the implementer, as for a `review`/`failure` record

#### Scenario: Earlier passing review
- **WHEN** the newest record of a loop holds `role: review`, `status: done`, `verdict: pass` at the clean `HEAD`
- **THEN** `handoff-finish` accepts it as a passing review, and the record file is unchanged

#### Scenario: Earlier blocked verdict
- **WHEN** a record holds `role: review`, `status: done`, `verdict: blocked`
- **THEN** it is read as `blocked`: the user is notified and no role is messaged

#### Scenario: Earlier blocked status with a passing verdict
- **WHEN** a record holds `role: review`, `status: blocked`, `verdict: pass`
- **THEN** it is read as `blocked`, and `handoff-finish` does not accept it as a passing review

#### Scenario: Earlier record with an unknown verdict
- **WHEN** the newest record of a loop whose review leads to finish holds `role: review`, `status: done`, `verdict: maybe`
- **THEN** routing stops for the user and asks for a new record, no finish session is opened, and neither `handoff-finish` nor `handoff-cleanup` treats the loop as passed

### Requirement: The project installer flags a runtime that still takes a verdict
When the project installer runs while the installed handoff runtime's writer still accepts `--verdict`, it SHALL print a warning that the runtime predates the single-status record and that names the runtime installer command, and SHALL still complete. With no runtime installed, or with a runtime whose writer rejects `--verdict`, it SHALL print no such warning.

#### Scenario: Project skills upgraded before the runtime
- **WHEN** the project installer runs while the installed runtime's writer accepts `--verdict`
- **THEN** it warns that loops must not be started until the runtime is upgraded, names `bash scripts/handoff/install.sh`, and exits successfully

#### Scenario: Runtime already upgraded
- **WHEN** the project installer runs while the installed runtime's writer rejects `--verdict`
- **THEN** it prints no such warning

#### Scenario: No runtime installed
- **WHEN** the project installer runs on a machine with no handoff runtime
- **THEN** it prints no such warning

## REMOVED Requirements

### Requirement: Records carry a fixed set of fields
**Reason**: The review-only `verdict` field is removed; one `status` now carries every stage's result.
**Migration**: See "Records carry one status and their evidence". Records that hold `verdict` are still read, by the mapping in "Records written with a verdict are read by a fixed mapping".

### Requirement: The writer validates before writing
**Reason**: Its rules named the verdict, which the writer no longer accepts.
**Migration**: See "The writer checks a record before writing it". Rewrite an earlier call by one rule: when its `--status` or its `--verdict` was `blocked`, use `--status blocked`; otherwise `--verdict pass` becomes `--status done` and `--verdict changes-required` becomes `--status failure`. So `--status blocked --verdict pass` and `--status blocked --verdict changes-required` both become `--status blocked`, as does `--status done --verdict blocked`. Pass `--note` on every call.

### Requirement: The writer is a command of the handoff runtime
**Reason**: It required the arguments, validation and messages of the writer the skill shipped before, which this change replaces.
**Migration**: See "The handoff runtime provides the only writer". The command's path and installation are unchanged.
