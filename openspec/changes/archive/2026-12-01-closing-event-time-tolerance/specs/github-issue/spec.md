## MODIFIED Requirements

### Requirement: The Issue close operation is authorized and evidenced
Close SHALL require a selected Issue and a supported completed or not-planned reason, use the shared Closure-before-state-change sequence, verify state and reason, and preserve linked PRs, dependencies and parent work. Unmet required acceptance SHALL prevent a completed verdict. Cancellation SHALL explain replacement or remaining work. Retries SHALL reconcile without duplicate writes or reopening. An Issue that is already closed SHALL be reported as it is, not closed again.

#### Scenario: Completed work
- **WHEN** required acceptance has evidence and close is authorized
- **THEN** Closure links results and remaining independent work, then only the selected Issue is closed completed and verified

#### Scenario: Validation pending
- **WHEN** a PR is merged but required real-data acceptance is unavailable
- **THEN** the skill reports pending acceptance without closing the Issue as completed

#### Scenario: Cancellation
- **WHEN** the user authorizes cancelling an Issue
- **THEN** Closure explains why and the Issue is closed not planned without closing linked PRs

#### Scenario: Retry after partial failure
- **WHEN** the comment or state change may have succeeded
- **THEN** readback resolves existing steps, reuses valid evidence and reports any reason mismatch

#### Scenario: Issue was closed by a merged pull request
- **WHEN** close is requested for an Issue that is already closed, and the closing event behind its current closed state names a merged pull request
- **THEN** the skill reports the closed state and that pull request, and writes nothing unless a missing Closure was explicitly requested

#### Scenario: Closing pull request cannot be read
- **WHEN** close is requested for an already closed Issue and the tool returns no closing event, only pull requests linked to the Issue
- **THEN** the skill reports only the Issue's actual state and reason and does not say which pull request closed it

#### Scenario: An earlier close came from a pull request
- **WHEN** close is requested for an Issue that a pull request closed, that was reopened, and that a person closed again, and the read returns the reopen and the manual close after the pull request's close
- **THEN** the skill does not name the pull request as the source of the current closed state

#### Scenario: Closing event is recorded a second after the close time
- **WHEN** close is requested for an already closed Issue whose close time is 22:54:40Z and whose last close or reopen event is a close at 22:54:41Z that names a merged pull request
- **THEN** the event counts under the shared closing-event rule, and the skill reports the closed state and that pull request as its source

#### Scenario: Issue was reopened while its closing event was read
- **WHEN** close is requested, the first read shows the Issue closed, and the read its closing event was decided on shows it open
- **THEN** the skill reports that the state changed, writes nothing, and does not treat the Issue as closed or close it on the earlier reading

#### Scenario: Issue was closed again with another reason while its closing event was read
- **WHEN** close is requested, the first read shows the Issue closed as completed, and the read its closing event was decided on shows it closed as not planned at a later close time by a person
- **THEN** the skill reports not planned, the later close time, and the manual close as the source, never the earlier completed reason, and writes nothing
