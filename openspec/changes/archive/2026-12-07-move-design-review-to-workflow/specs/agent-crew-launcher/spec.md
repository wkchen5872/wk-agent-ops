## MODIFIED Requirements

### Requirement: The implementer gets its own worktree by default
By default `handoff-start` SHALL prepare a new worktree checked out on `feature/<change-id>`; `--worktree here` SHALL use the current checkout only if it is already on that branch. If the branch is checked out in another worktree, the command SHALL stop and name that path. This applies to an implementation loop. `handoff-start <change-id> --workflow design-review-flow` SHALL use the current checkout and MUST NOT create a worktree.

#### Scenario: Default keeps the main worktree on its branch
- **WHEN** `handoff-start add-export` runs from the main worktree on `main`
- **THEN** the implementer works in a new worktree on `feature/add-export` and the main worktree stays on `main`

#### Scenario: Branch is already in use
- **WHEN** `feature/add-export` is checked out in another worktree
- **THEN** the command exits non-zero and prints that worktree's path

#### Scenario: Design start uses the current checkout
- **WHEN** `handoff-start add-export --workflow design-review-flow` runs in a checkout on `feature/add-export`
- **THEN** no worktree is created and the loop's implementer worktree is that checkout

### Requirement: Start opens only the implementer and records the loop
In an implementation loop, `handoff-start` SHALL open only the implementer session, with the implement stage's prompt followed by its role's instructions, and write `loop.yaml` with the implementer's host, session, and worktree, the round limit, the finish settings, and the review and finish templates. A design loop starts as `agent-handoff-design-loop` specifies and opens no implementer session.

#### Scenario: Loop is recorded after start
- **WHEN** `handoff-start add-export` succeeds
- **THEN** exactly one session exists for the loop and `loop.yaml` names it as the implementer

#### Scenario: herdr implementer is recorded
- **WHEN** `handoff-start add-export` succeeds with the implement role on `host: herdr`
- **THEN** `loop.yaml` records `host: herdr`, the herdr session, and the implementer's pane ID

#### Scenario: Design start opens the reviewer
- **WHEN** `handoff-start add-export --workflow design-review-flow` succeeds with no reviewer session given
- **THEN** no implementer session is opened and the design reviewer is opened for round 1

### Requirement: Start options override templates for one loop
`handoff-start` SHALL accept per-loop overrides for the implement and review tool, model, and effort, the implementer worktree mode, the workflow, and an existing reviewer session to reuse. A Pi override SHALL take the form `pi:<provider>/<model>:<effort>:<billing>` and be verified like a Pi template. Overrides SHALL be recorded in `loop.yaml`, never in `roles.yaml` or `workflows.yaml`. For a design loop, only `--review` and `--reviewer-session` SHALL be accepted.

#### Scenario: Reuse an existing reviewer
- **WHEN** `handoff-start add-export --reviewer-session <id>` runs and the review role's host confirms the session exists
- **THEN** `loop.yaml` records that session as the reviewer and no new reviewer session is opened later

#### Scenario: Pi override without billing
- **WHEN** `handoff-start add-export --review pi:openai-codex/gpt-6.2-sol:high` runs
- **THEN** it exits non-zero, shows the expected override form, and opens nothing

#### Scenario: Implementation override refused for a design loop
- **WHEN** `handoff-start add-export --workflow design-review-flow --impl claude:opus:high` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

#### Scenario: Workflow refused for a design loop
- **WHEN** `handoff-start add-export --workflow design-review-flow --worktree here` runs
- **THEN** it exits non-zero naming the refused option and writes nothing

### Requirement: Start verifies every Pi role before opening any session
`handoff-start` SHALL verify the model, credential, and billing of every Pi role in effect for the loop, including the review and finish roles that open later, before opening the implementer session. When any Pi role fails, it SHALL exit non-zero, name the role and the failed check, and open no session and create no worktree. In a design loop (`phase: design`) the only role verified this way is the design review role, before any file is written or the reviewer is opened.

#### Scenario: Finish role fails while implement role passes
- **WHEN** the implement role passes verification and the Pi finish role declares `billing: subscription` while its provider uses an API key
- **THEN** `handoff-start` exits non-zero naming the finish role, and no session or worktree is created

#### Scenario: Every Pi role passes
- **WHEN** all Pi roles of an implementation loop pass verification
- **THEN** `handoff-start` opens only the implementer session, as before

#### Scenario: Pi design reviewer passes
- **WHEN** `handoff-start <id> --workflow design-review-flow` runs with a Pi `design_review` template that passes verification
- **THEN** no implementer session is opened and the Pi reviewer is opened in the author's checkout for round 1

#### Scenario: Pi design reviewer fails
- **WHEN** the Pi `design_review` template names a model not listed under its provider
- **THEN** design start exits non-zero naming the review role, writes no file, and opens no session

### Requirement: Handoff commands take a feature branch or a change id
`handoff-start` in loop mode, `handoff-cleanup`, `handoff-finish`, `handoff-set`, and `handoff-doctor` SHALL accept `feature/<change-id>` or the bare `<change-id>` and treat them identically: the change id is the argument with one leading `feature/` removed. Any other branch prefix MUST be refused before anything is created, changed, or opened, saying which forms are accepted. `handoff-start --role` SHALL resolve its optional branch as `agent-start` does instead.

#### Scenario: Full branch name starts the loop
- **WHEN** `handoff-start feature/add-export` runs and `feature/add-export` holds the active change `add-export`
- **THEN** it starts the same loop as `handoff-start add-export`: the implementer worktree is checked out on `feature/add-export` and `loop.yaml` records `change: add-export`

#### Scenario: Bare change id still works
- **WHEN** `handoff-start add-export` runs
- **THEN** it behaves as before this change

#### Scenario: Full branch name starts a design loop
- **WHEN** `handoff-start feature/add-export --workflow design-review-flow` runs from a clean checkout on `feature/add-export`
- **THEN** it starts the design loop of `add-export`, as `handoff-start add-export --workflow design-review-flow` does

#### Scenario: Other prefix is refused
- **WHEN** `handoff-start fix/add-export`, `handoff-cleanup session/add-export`, `handoff-finish fix/add-export`, `handoff-set fix/add-export review`, or `handoff-doctor fix/add-export` runs
- **THEN** it exits non-zero, says only `feature/<change-id>` or a change id is accepted, and creates no worktree, session, or loop file and removes nothing

#### Scenario: Empty or nested name after the prefix is refused
- **WHEN** `handoff-start feature/` or `handoff-start feature/a/b` runs
- **THEN** it exits non-zero as for a change id that is not kebab-case, and creates nothing

#### Scenario: Cleanup by branch name
- **WHEN** the loop of `add-export` is finished and clean and `handoff-cleanup feature/add-export --yes` runs
- **THEN** it cleans up that loop exactly as `handoff-cleanup add-export --yes` does, and `feature/add-export` still exists

#### Scenario: Finish, role, and doctor by branch name
- **WHEN** `handoff-finish feature/add-export`, `handoff-set feature/add-export review <override>`, or `handoff-doctor feature/add-export` runs
- **THEN** each acts on the change `add-export` exactly as it does when given `add-export`

#### Scenario: Other prefix with a role
- **WHEN** `handoff-start fix/typo --role reviewer --prompt "review"` runs
- **THEN** the role opens in a worktree on `fix/typo`, which is created when it does not exist, as `agent-start fix/typo --worktree` does

#### Scenario: Bare name with a role
- **WHEN** `handoff-start typo --role reviewer --prompt "review"` runs and `fix/typo` is the only local branch `agent-start` resolves `typo` to
- **THEN** the role opens in a worktree on `fix/typo`, and the same command without `--role` treats `typo` as a change id

### Requirement: A role template must not set prompt
A role template in `roles.yaml` that sets `prompt` SHALL be refused before any session opens, with a message that names the role and says to move standing duties to `instructions` and a round's task to the stage's `prompt` in `workflows.yaml`; for `design_review`, whose task is built in and cannot be replaced, it names only `instructions`. The two spellings SHALL NOT both be accepted.

#### Scenario: Old roles file
- **WHEN** the `reviewer` template sets `prompt: "$change-impl-review {change}…"`
- **THEN** `handoff-start` exits non-zero naming `reviewer.prompt`, `instructions`, and `workflows.yaml`, and opens nothing

#### Scenario: Design review template sets prompt
- **WHEN** the `design_review` template sets `prompt`
- **THEN** `handoff-start --workflow design-review-flow` exits non-zero naming `design_review.prompt`, says the design review task is built in and that standing text goes to `instructions`, and opens nothing

#### Scenario: Doctor gives the same verdict
- **WHEN** `handoff-doctor` checks that roles file
- **THEN** it prints a `fail` line with the same message

### Requirement: A role that has not opened can be changed during the loop
In an implementation loop, `handoff-set <change-id> <review|finish> <override>` SHALL replace that role's tool, model, effort, provider and billing in `loop.yaml` while its session has not opened, after the checks `handoff-start` applies. A failed check, or an open session without `--replace`, SHALL exit non-zero and leave `loop.yaml` unchanged; `roles.yaml` is never modified. On a design loop `handoff-set` SHALL refuse every role change.

#### Scenario: Reviewer changed before the first handoff
- **WHEN** no reviewer has opened and `handoff-set add-export review pi:openai/gpt-6.2-sol:high:api` runs with that model listed and an API-key credential ready
- **THEN** `loop.yaml` holds a Pi review template with those values, and the hook later opens the reviewer from it

#### Scenario: Reviewer already open
- **WHEN** `loop.yaml` records a reviewer session and `handoff-set add-export review codex:gpt-6.2-sol:high` runs without `--replace`
- **THEN** it exits non-zero naming that session and suggesting `--replace`, and `loop.yaml` is unchanged

#### Scenario: Pi role fails verification
- **WHEN** `handoff-set add-export review pi:openai/not-a-model:high:api` runs and the model is not listed under `openai`
- **THEN** it exits non-zero naming the check, and `loop.yaml` is unchanged

#### Scenario: Second Pi role in one worktree
- **WHEN** the implementer is a Pi role, the review role uses the implementer's worktree, and `handoff-set add-export review pi:openai/gpt-6.2-sol:high:api` runs
- **THEN** it exits non-zero explaining that a worktree holds one Pi role, and `loop.yaml` is unchanged

#### Scenario: Role change on a design loop
- **WHEN** `handoff-set add-export review codex:gpt-6.2-sol:high` runs while the loop of `add-export` is a design loop
- **THEN** it exits non-zero, `loop.yaml` is unchanged, and no session is opened or closed

## ADDED Requirements

### Requirement: A design loop's round limit can be changed
On a design loop, `handoff-set <branch> implement --max-round <n>` SHALL behave as on an implementation loop, and `review --max-round` SHALL be refused because a design loop's review stage has no limit: it writes the implement stage's limit in `loop.yaml` and, when the loop was stopped at that limit and the new limit allows another round, routes the stopped review again so the author is asked to continue.

#### Scenario: Design loop stopped at its limit
- **WHEN** the third review of a design loop with implement limit 3 returned `changes-required`, the limit notice was sent, and `handoff-set add-export implement --max-round 5` runs
- **THEN** `loop.yaml` holds limit 5 and the author receives the repair request for that review once
