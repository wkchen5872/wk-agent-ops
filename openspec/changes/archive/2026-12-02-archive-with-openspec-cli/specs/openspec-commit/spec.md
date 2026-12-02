## MODIFIED Requirements

### Requirement: Coordinate the completion workflow in order
`openspec-commit` SHALL run, in this order: select the change, check the working tree, archive and synchronize specs through its archive script, invoke `git-commit-writer` for the archive, invoke `doc-updater`, and invoke `git-commit-writer` again when documentation changed. A step that fails or stops SHALL prevent every later step.

#### Scenario: Successful ordered completion
- **WHEN** a selected OpenSpec change archives successfully
- **THEN** the workflow invokes `git-commit-writer` for the archive before `doc-updater`
- **AND** invokes `git-commit-writer` a second time only after `doc-updater` left documentation changes

#### Scenario: Archive failure
- **WHEN** the archive script stops or does not report `status=ok` with an archive path
- **THEN** the workflow stops without invoking `git-commit-writer` or `doc-updater`

#### Scenario: Archive commit fails
- **WHEN** the archive commit cannot be created
- **THEN** the workflow stops without invoking `doc-updater`
- **AND** the report states that the archive exists in the working tree and is not committed

### Requirement: Preserve exact archive context
The workflow SHALL retain `change_id`, `archive_path`, and the spec synchronization result with its counts as reported by the archive script. It MUST pass the exact `archive_path` and `change_id` to downstream capabilities and MUST NOT select an archive by newest modification time.

#### Scenario: Archive completes
- **WHEN** the archive script reports `archive_path=openspec/changes/archive/YYYY-MM-DD-<change>`
- **THEN** documentation and commit steps use that exact path
- **AND** no `ls -t` or equivalent newest-directory heuristic is used

### Requirement: Archive always synchronizes specs
`openspec-commit` SHALL archive the selected change through its `archive-change` script, which runs `openspec archive <change-id> -y --json` and reports the archive path and spec synchronization result from that output. The agent MUST NOT edit main specs, move the change directory, or bypass synchronization or validation. Only a `synced`, `already-synced`, or `none` result SHALL continue; anything else SHALL stop before any commit.

#### Scenario: Change has delta specs
- **WHEN** the selected change has delta specs with ADDED, MODIFIED and REMOVED requirements and every task is complete
- **THEN** the script reports `status=ok`, `specs=synced`, the exact `archive_path`, and the added, modified, removed and renamed counts
- **AND** the resulting `openspec/` tree is identical to running `openspec archive <change-id> -y` directly on the same repository

#### Scenario: Change has no delta specs
- **WHEN** the selected change has no delta specs
- **THEN** the script reports `status=ok` and `specs=none` and the change is archived

#### Scenario: Delta specs are already in the main specs
- **WHEN** every delta requirement already matches the main specs
- **THEN** the script reports `status=ok` and `specs=already-synced` with zero counts

#### Scenario: Tasks are incomplete
- **WHEN** the selected change has an unchecked task
- **THEN** the script stops with `reason=incomplete-tasks` and the incomplete count before running `openspec archive`
- **AND** the change stays unarchived, main specs are unchanged, and no commit is created

#### Scenario: Synchronization fails
- **WHEN** `openspec archive` fails validation or cannot apply a delta, for example an ADDED requirement that already exists with different content
- **THEN** the script stops with `reason=archive-failed` and the CLI's error code and message
- **AND** the workflow creates no commit and runs no documentation update

#### Scenario: Synchronization is not confirmed
- **WHEN** the CLI archives the change but its output does not match a confirmed `synced`, `already-synced`, or `none` result
- **THEN** the script stops with `reason=sync-unconfirmed` and the archive path
- **AND** the workflow reports the directory's state and asks the user to verify it before committing

## REMOVED Requirements

### Requirement: Use provider-neutral OpenSpec actions
**Reason**: Archive and synchronization run through the `archive-change` script and the OpenSpec CLI, the same in every provider; no OpenSpec archive capability or OPSX alias is invoked.
**Migration**: None for callers. Provider-native `opsx:archive` aliases remain available for manual use outside `openspec-commit`.
