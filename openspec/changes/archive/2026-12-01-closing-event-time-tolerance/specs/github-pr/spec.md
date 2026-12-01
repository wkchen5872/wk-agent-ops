## MODIFIED Requirements

### Requirement: An expected close is not reported as a close
Reports and replies SHALL describe a `Closes` line as an expected close. After a merge they SHALL report the pull request's and the Issue's states separately, and SHALL say the pull request closed the Issue only when the closing event behind the Issue's current closed state names it. A ready-to-merge Closure SHALL re-check every `Closes` line first and MUST NOT be posted while one no longer qualifies. A merged pull request whose Issue is still open SHALL be reported so, without closing it.

#### Scenario: Create reports the expectation
- **WHEN** create writes `- Closes #19`
- **THEN** the report says merging is expected to close #19 and lists every Issue written as `Refs` with its reason

#### Scenario: Closing line no longer qualifies at ready-to-merge
- **WHEN** a ready-to-merge Closure is requested and Issue #19, named with `Closes`, has gained a required post-merge acceptance
- **THEN** no ready-to-merge Closure is posted and the report says the description must be updated first

#### Scenario: Merged but the Issue is still open
- **WHEN** a summary is requested after merge, the description has `- Closes #19`, and the read-back shows the pull request merged and Issue #19 open
- **THEN** the reply records both facts and the skill does not close #19

#### Scenario: Closing event names this pull request
- **WHEN** the pull request is merged, Issue #19 is closed, and the closing event of #19 names this pull request
- **THEN** the reply may state that this pull request closed #19

#### Scenario: Issue was closed by hand before the merge
- **WHEN** Issue #19 was closed by a person before pull request #12 was merged, and #12's description has `- Closes #19`
- **THEN** the reply reports #12 as merged and #19 as closed, and does not say #12 closed it

#### Scenario: Another pull request closed the Issue
- **WHEN** the closing event of Issue #19 names pull request #11 and the summary is for pull request #12
- **THEN** the reply names #11 as what closed the Issue

#### Scenario: Issue was reopened and closed again by hand
- **WHEN** pull request #12 closed Issue #19 on merge, #19 was reopened, a person closed it again, and the read returns the reopen and the manual close after the pull request's close
- **THEN** the event behind the current closed state is the manual close, and the reply does not say #12 closed it

#### Scenario: Closing source cannot be read
- **WHEN** the pull request is merged, the Issue is closed, and the tool cannot return the Issue's closing event
- **THEN** the reply reports the two states and gives the source of the close as unknown

#### Scenario: Other closing links exist
- **WHEN** the tool shows that the pull request is linked to close Issue #21, which the description names only with `Refs`
- **THEN** the report says #21 may also close on merge through a link the skill did not write

#### Scenario: Closing event is recorded a second after the close time
- **WHEN** Issue #19's close time is 22:54:40Z and its last close or reopen event is a close at 22:54:41Z that names this pull request
- **THEN** the event counts under the shared closing-event rule, and the reply may state that this pull request closed #19

#### Scenario: Stale closing event names this pull request
- **WHEN** Issue #19's close time is 10:00:03Z and both reads of its closing event return only a close at 10:00:00Z that names this pull request
- **THEN** the reply reports the two states and gives the source of the close as unknown

#### Scenario: Issue was reopened while its closing event was read
- **WHEN** the earlier read showed Issue #19 closed and the read its closing event was decided on shows it open
- **THEN** the reply reports the pull request as merged and #19 as open, and names no source
