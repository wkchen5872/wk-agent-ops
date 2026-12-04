# agent-start Specification

## Purpose

Open one coding agent by hand with an explicit agent, model and effort, optionally on a chosen branch and in a chosen
worktree, without starting a handoff loop.

## Requirements

### Requirement: A branch name is resolved against existing local branches
`agent-start <name>` SHALL use the local branch named exactly `<name>` when it exists. Otherwise it SHALL look for the
local branches `feature/<name>`, `fix/<name>` and `session/<name>`: exactly one match is used, and more than one match
SHALL stop the command with the matching names listed. The command MUST NOT pick among several matches.

#### Scenario: Full name
- **WHEN** `agent-start fix/fix123 --agent claude` runs and `fix/fix123` exists
- **THEN** the branch used is `fix/fix123`

#### Scenario: Name without a prefix
- **WHEN** `agent-start feature12345 --agent codex` runs and only `feature/feature12345` exists
- **THEN** the branch used is `feature/feature12345`

#### Scenario: Several branches match
- **WHEN** `agent-start x1 --agent claude` runs and both `feature/x1` and `fix/x1` exist
- **THEN** it exits non-zero, lists both names, and changes no branch, worktree or session

### Requirement: A missing branch is created only from a full name
When no local branch matches, a name that contains `/` SHALL be created from the current `HEAD`; a name without `/` SHALL
stop the command with no branch created.

#### Scenario: Full name that does not exist
- **WHEN** `agent-start fix/new1 --agent claude` runs and no branch matches
- **THEN** `fix/new1` is created at the current `HEAD` and used

#### Scenario: Bare name that does not exist
- **WHEN** `agent-start new1 --agent claude` runs and no branch matches
- **THEN** it exits non-zero, says no branch matches `new1`, and creates nothing

### Requirement: Without --worktree the branch is checked out in the current directory
With a branch and no `--worktree`, the command SHALL switch the current checkout to the branch and start the agent there.
When Git refuses the switch, the command SHALL stop with Git's message and start no agent.

#### Scenario: Switch in place
- **WHEN** `agent-start fix/fix123 --agent claude` runs in a clean checkout on `main`
- **THEN** the checkout is on `fix/fix123` and the agent starts in that directory

#### Scenario: Already on the branch
- **WHEN** the current checkout is already on `fix/fix123`
- **THEN** the agent starts there and the checkout is unchanged

#### Scenario: Branch is checked out elsewhere
- **WHEN** `fix/fix123` is checked out in another worktree and `--worktree` is not given
- **THEN** it exits non-zero with Git's message and starts no agent

### Requirement: --worktree chooses the worktree path
`--worktree` without a value SHALL use `<parent of the main worktree>/<main worktree name>-<branch>`, where `<branch>` is
the branch name without its first `feature/`, `fix/` or `session/` prefix and with any remaining `/` replaced by `-`.
`--worktree <name>` without a path separator SHALL use `<parent of the main worktree>/<name>`; a value with a path
separator SHALL be used as a path. `--worktree` with neither a value nor a branch SHALL stop the command.

#### Scenario: Default path
- **WHEN** `agent-start fix/fix123 --agent claude --worktree` runs in `/src/wk-agent-ops`
- **THEN** the worktree `/src/wk-agent-ops-fix123` is on `fix/fix123` and the agent starts there

#### Scenario: Default path from a bare name
- **WHEN** `agent-start feature12345 --agent codex --worktree` runs in `/src/wk-agent-ops`
- **THEN** the worktree `/src/wk-agent-ops-feature12345` is on `feature/feature12345`

#### Scenario: Named directory
- **WHEN** `agent-start fix123 --agent claude --worktree=scratch` runs in `/src/wk-agent-ops`
- **THEN** the worktree is `/src/scratch`

#### Scenario: No branch
- **WHEN** `agent-start --agent claude --worktree` runs
- **THEN** it exits non-zero and starts no agent

### Requirement: The worktree is created or reused on the branch
A missing worktree path SHALL be created with `git worktree add` on the branch. An existing worktree already on the
branch SHALL be reused. Any other existing path, or a branch checked out in a different worktree, SHALL stop the command.

#### Scenario: New worktree
- **WHEN** `agent-start fix/fix123 --agent claude --worktree` runs and the path does not exist
- **THEN** the path becomes a worktree on `fix/fix123`

#### Scenario: Run again
- **WHEN** the same `--worktree` command runs a second time
- **THEN** the existing worktree is reused and the agent starts there

#### Scenario: Path is taken
- **WHEN** the worktree path exists and is not a worktree on that branch
- **THEN** it exits non-zero, names the path, and starts no agent

### Requirement: A worktree can be opened without naming a branch
`--worktree <dir>` without a branch SHALL start the agent in that worktree and leave what it has checked out unchanged.
When the path does not exist, the worktree SHALL be created detached at the current `HEAD`. An existing path that is not
a worktree of the repository SHALL stop the command.

#### Scenario: Existing worktree
- **WHEN** `agent-start --agent codex --worktree=wk-agent-ops-fix123` runs and that worktree is on `fix/fix123`
- **THEN** Codex starts there and the worktree stays on `fix/fix123`

#### Scenario: New worktree without a branch
- **WHEN** `agent-start --agent claude --worktree=scratch` runs in `/src/wk-agent-ops` and `/src/scratch` does not exist
- **THEN** `/src/scratch` is a worktree detached at the commit the current checkout is on, and Claude Code starts there

#### Scenario: Path is not a worktree
- **WHEN** the path exists and is not a worktree of this repository
- **THEN** it exits non-zero, names the path, and starts no agent

### Requirement: Without a branch or worktree the agent starts in the current directory
With no branch argument and no `--worktree` the command SHALL start the agent in the current directory without running
any Git write, inside or outside a repository. A branch or `--worktree` outside a Git repository SHALL stop the command.

#### Scenario: Outside a repository
- **WHEN** `agent-start --agent codex --effort medium --model gpt-6.2-sol` runs in a directory that is not a repository
- **THEN** Codex starts there with that model and effort

#### Scenario: Branch outside a repository
- **WHEN** `agent-start fix123 --agent claude` runs in a directory that is not a repository
- **THEN** it exits non-zero and starts no agent

### Requirement: The agent starts with an explicit model and effort
The command SHALL start `claude`, `codex`, `pi` or `agy` with model and effort always passed explicitly, so the agent's
own saved defaults do not apply. Each value SHALL come from the command line, else the user's settings file, else the
built-in default. A value that none of them provides SHALL stop the command and name the missing value. An unknown agent
SHALL stop the command with the allowed names.

#### Scenario: Built-in defaults
- **WHEN** `agent-start --agent claude` runs with no settings file
- **THEN** Claude Code starts with model `opus` and effort `medium`

#### Scenario: Antigravity default follows the effort
- **WHEN** `agent-start --agent agy --effort high` runs with no settings file
- **THEN** Antigravity starts with model `gemini-4-hydrogen-high` and effort `high`

#### Scenario: Settings file overrides a default
- **WHEN** the settings file sets the Codex model to `gpt-6.1-terra` and `agent-start --agent codex` runs
- **THEN** Codex starts with model `gpt-6.1-terra`

#### Scenario: Command line overrides the settings file
- **WHEN** the settings file sets effort `high` and `agent-start --agent claude --effort low` runs
- **THEN** Claude Code starts with effort `low`

#### Scenario: Pi without a provider
- **WHEN** `agent-start --agent pi` runs and neither the command line nor the settings file gives a provider and model
- **THEN** it exits non-zero and names what is missing

#### Scenario: Unknown agent
- **WHEN** `agent-start --agent gemini` runs
- **THEN** it exits non-zero and lists `claude`, `codex`, `pi` and `agy`

### Requirement: The agent opens in the terminal when there is one
When standard input and output are a terminal and `--host` is not given, the command SHALL replace itself with the agent
in the target directory, including when that terminal belongs to a session host.

#### Scenario: In a terminal
- **WHEN** `agent-start fix123 --agent claude --worktree` runs in an interactive terminal
- **THEN** Claude Code runs in that terminal with the worktree as its working directory

#### Scenario: In a terminal tab of the Herdr app
- **WHEN** the same command is typed at a shell prompt in a Herdr app terminal, where `HC_TERMINAL_ID` is set
- **THEN** Claude Code runs in that same terminal and no new tab opens

### Requirement: Without a terminal the current session host opens the agent
Without a terminal and without `--host`, the command SHALL choose the host from the environment, in this order:
`HC_TERMINAL_ID` set means `herdr-app`; `HERDR_ENV=1` with `HERDR_PANE_ID` set means `herdr`; `CHIRP_SESSION_ID` set means
`xirp`. `--host` SHALL select the host regardless of the environment or a terminal. When no host is found, the command
SHALL prepare the branch and worktree, print the directory and the command line to run by hand, and exit non-zero.

#### Scenario: From an agent in the Herdr app
- **WHEN** the command runs without a terminal and `HC_TERMINAL_ID` is set
- **THEN** the Herdr app opens a tab in the worktree running the agent, and the command prints the worktree and exits 0

#### Scenario: From an agent in herdr
- **WHEN** the command runs without a terminal, `HERDR_ENV` is `1`, and `HERDR_PANE_ID` and `CHIRP_SESSION_ID` are both set
- **THEN** herdr opens a tab in the worktree running the agent, and Xirp is not called

#### Scenario: From an agent in Xirp
- **WHEN** the command runs without a terminal with `--prompt "review the diff"` and only `CHIRP_SESSION_ID` is set
- **THEN** Xirp opens a session in the worktree running the agent with that prompt

#### Scenario: Host forced from a terminal
- **WHEN** `agent-start fix123 --agent codex --worktree --host herdr-app` runs in an interactive terminal
- **THEN** the Herdr app opens a tab running Codex and the terminal returns to its prompt

#### Scenario: No terminal and no host
- **WHEN** the command runs without a terminal and none of the three variables is set
- **THEN** the worktree is prepared, the directory and command line are printed, and it exits non-zero

#### Scenario: Unknown host
- **WHEN** `--host tmux` is given
- **THEN** it exits non-zero, lists `herdr-app`, `herdr` and `xirp`, and changes no branch or worktree

### Requirement: A first prompt is optional except on Xirp
`--prompt <text>` SHALL be given to the agent as its first message, in the terminal and through every host. Without
`--prompt` the agent SHALL start with no message. Because Xirp cannot open a session without a prompt, a command that
would open through `xirp` without `--prompt`, or with a prompt that is empty or only whitespace, SHALL stop before any
branch or worktree is changed and say that Xirp needs `--prompt`.

#### Scenario: Prompt in the terminal
- **WHEN** `agent-start --agent codex --prompt "run the tests"` runs in an interactive terminal
- **THEN** Codex starts and its first message is `run the tests`

#### Scenario: Xirp without a prompt
- **WHEN** the command would open through `xirp` and `--prompt` is not given
- **THEN** it exits non-zero, says Xirp needs `--prompt`, and creates no branch, worktree or session

#### Scenario: Antigravity on Xirp
- **WHEN** the command would open `agy` through `xirp`
- **THEN** it exits non-zero, says Xirp cannot run `agy`, and creates no branch, worktree or session

#### Scenario: Host cannot open the agent
- **WHEN** the chosen host refuses or is not running
- **THEN** it exits non-zero with the host's message and keeps the prepared worktree
