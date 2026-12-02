# skill-acceptance-cases Specification

## Purpose
Keep the replayable acceptance cases for instruction-only skills in the repository's test bank, where maintainers use them to check that a skill still decides correctly after it is edited, and keep them out of the skills that are shipped to other projects.

## Requirements

### Requirement: Shipped skills carry run-time material only
A shipped skill MUST NOT contain acceptance cases or refer to them. Content an agent needs while running the skill, such as a format or a complete example, SHALL stay in the skill when cases move out. Every reference file of a shipped skill SHALL be named in its SKILL.md together with the condition for reading it.

#### Scenario: Skill is installed in another project
- **WHEN** the skills are installed into a project
- **THEN** no skill directory contains an acceptance-cases file
- **AND** no installed skill file points to one

#### Scenario: A run-time example existed only inside a case
- **WHEN** the only complete example of a report or post is embedded in an acceptance case
- **THEN** the example is placed in the skill's own references before the case leaves the skill
- **AND** the case in the test bank refers to that example instead of being the sole copy

#### Scenario: A reference has no reading condition
- **WHEN** a skill ships a reference file that its SKILL.md does not name with a condition for reading it
- **THEN** the project's checks report that reference

### Requirement: Each skill has its own acceptance case file
Acceptance cases for instruction-only skills SHALL be kept under the repository's test directory, one file per skill, with the run method beside them. Each case SHALL state its setup, the instruction given to the agent, and the checks made on the result. A check that a command can decide SHALL be written as that command.

#### Scenario: Maintainer edits a skill
- **WHEN** a maintainer changes a skill and wants to check its behavior
- **THEN** the cases for that skill and the run method are found in the test bank

#### Scenario: A case is incomplete
- **WHEN** a case lacks its setup, its instruction, or its checks
- **THEN** the project's checks report that case

#### Scenario: A check can be decided by a command
- **WHEN** a case expects a commit to contain only files under `docs/`
- **THEN** the case states the command that lists the commit's files and the expected list

### Requirement: A case is run by a real agent against a disposable drill worktree
A case SHALL be run by starting a new agent session that executes the instruction for real, in a disposable worktree of the drill repository into which the skill under development has been installed. Its checks SHALL be made on what the run actually produced. A description of what an agent would do, or a simulated tool response, MUST NOT count as a run. The worktree SHALL be removed afterwards, and the drill repository's own checkout SHALL be left unchanged.

#### Scenario: Running a commit case
- **WHEN** a maintainer runs a case for the commit skill
- **THEN** the skill under development is installed into a new worktree of the drill repository
- **AND** an agent session executes the instruction there and the checks read the commit it made

#### Scenario: Drill repository is not available
- **WHEN** the drill repository's location is not given or is not a Git checkout
- **THEN** the worktree helper stops with an error and creates nothing

#### Scenario: After the run
- **WHEN** a run finishes, whether its checks passed or failed
- **THEN** the worktree is removed and the drill repository's main checkout has no new changes

### Requirement: The running agent uses its own harness
The agent that runs a case SHALL start the new session with the command-line harness of the tool it is itself running in. A run in one tool SHALL NOT be reported as evidence for another tool.

#### Scenario: Claude Code runs a case
- **WHEN** an agent working in Claude Code runs a case
- **THEN** the new session is started with Claude Code's non-interactive mode, and the result is recorded as a Claude Code run

#### Scenario: Codex runs the same case
- **WHEN** an agent working in Codex runs the same case in its own round
- **THEN** the new session is started with Codex's non-interactive mode, and the result is recorded as a Codex run

### Requirement: Cases cover common situations only
A skill's case file SHALL start with one to three cases chosen from the situations its purpose makes most frequent. A rare situation MUST NOT be added in advance; a case SHALL be added later only for a situation that was actually observed and is worth keeping. Only the cases of skills that a change affects SHALL be run for that change.

#### Scenario: A new skill gets its first cases
- **WHEN** a case file is written for a skill
- **THEN** it holds at most three cases, each for a situation the skill handles routinely

#### Scenario: A rare failure path is proposed
- **WHEN** someone proposes a case for a situation that has not been observed and is unlikely
- **THEN** the case is not added

#### Scenario: A change touches one skill
- **WHEN** a change modifies only the commit skill
- **THEN** only the commit skill's cases are run for that change

### Requirement: Run results are recorded outside the documentation tree
The result of a run SHALL be recorded in the Work Item for the change or on its pull request, and MUST NOT be written under the documentation directory. A record SHALL name the case, the tool and model that ran it, and the outcome of each check.

#### Scenario: A run is recorded
- **WHEN** a maintainer finishes running a skill's cases for a change
- **THEN** the Work Item or the pull request states each case, the tool and model used, and which checks passed or failed
