# Spec Delta

## MODIFIED Requirements

### Requirement: PR posts have no Handoff or Author block
A new pull request description or reply MUST NOT contain a `## Handoff` or `## Author` section, the head branch, a Work Item identifier, or session identifiers. Under References, a directly addressed Issue SHALL be one line, `- Refs #N` or, in a description that qualifies, `- Closes #N`, and a confirmed OpenSpec Change `- OpenSpec change: <change-id>`; a dependency goes under Dependencies with its release condition. Agent-assisted posts SHALL end with the shared attribution trailer.

#### Scenario: Description for a Change that addresses an Issue
- **WHEN** an agent creates a pull request for Change `add-export` that directly addresses Issue #19 in the same repository
- **THEN** the description's References contain `- OpenSpec change: add-export` and exactly one line for Issue 19, `- Refs #19` or `- Closes #19` as the closing eligibility decides
- **AND** it has no `## Handoff` or `## Author` heading, no branch line, and ends with the two trailer lines

#### Scenario: Reply on a pull request
- **WHEN** an agent posts a Review, Changes, progress or Closure reply
- **THEN** the reply does not restate the pull request URL, branch, or Change in a Handoff block and ends with the two trailer lines

#### Scenario: Addressed Issue is in another repository
- **WHEN** the pull request directly addresses an Issue in a different repository
- **THEN** the reference is written as `Refs` followed by that Issue's full URL

#### Scenario: Description never closes an Issue by keyword
- **WHEN** the pull request directly addresses an Issue that does not qualify for closing on merge
- **THEN** the description uses `Refs` and contains no `Closes` or `Fixes` keyword for it
- **AND** no description uses `Fixes` or `Resolves` for any Issue

#### Scenario: New reply follows a legacy description
- **WHEN** a reply is added to a pull request whose description has earlier Handoff and Author blocks
- **THEN** the description is unchanged and the new reply has neither block

### Requirement: Closing a PR affects only confirmed corresponding Issues
Close SHALL use the shared Closure-before-state-change sequence and close only the selected PR without merging. Closing without merging MUST NOT close any Issue, including one the description names with `Closes`, and the Closure SHALL say such Issues stay open. Linked Issues, dependencies, other PRs and branches SHALL remain unchanged. Already closed or merged PRs SHALL report actual state and receive only missing explicitly authorized summary work.

#### Scenario: PR links both task and dependency Issues
- **WHEN** close targets a PR directly addressing Issue A and depending on Issue B or another PR
- **THEN** only the selected PR is closed after its Closure summary is verified
- **AND** Issues A and B and the dependency PR remain unchanged

#### Scenario: No corresponding Issue or ambiguous relationships
- **WHEN** no corresponding Issue exists
- **THEN** close can close only the PR without creating an Issue
- **AND** uncertain optional Issue links are disclosed and remain untouched

#### Scenario: PR closure fails or Issue closure partially succeeds
- **WHEN** the summary or PR closure cannot be confirmed
- **THEN** no Issue is mutated and summary publication and PR state are reported separately
- **AND** a later invocation reconciles state and attempts only the remaining authorized work

#### Scenario: Target is already closed or merged
- **WHEN** close is requested for an already closed or merged PR
- **THEN** the skill reports its actual existing state without reopening, merging, or repeating a completed closure
- **AND** an Issue that a merge did not close requires its own explicit close operation and authorization

#### Scenario: Abandoned PR named an Issue with Closes
- **WHEN** close targets an unmerged PR whose description has `- Closes #19`
- **THEN** only the PR is closed, Issue #19 stays open, and the Closure says #19 was not closed

## ADDED Requirements

### Requirement: Closes requires evidence that the merge resolves the Issue
A description SHALL name a confirmed directly addressed Issue with `- Closes #N` only when the published work includes implementation and evidence shows it completes the Issue's whole scope: every acceptance criterion of the Issue matches a published change and its verification, or the user confirms that the work completes the Issue. A request to use the closing form, or a lack of mentioned remaining work, MUST NOT count as that evidence. An Issue requiring acceptance after merge MUST be `Refs`.

#### Scenario: PR resolves its Issue
- **WHEN** create publishes implementation for confirmed Issue #19, whose three acceptance criteria each match a published change with a passing verification, and the other conditions hold
- **THEN** the description's References contain `- Closes #19` and no `- Refs #19`

#### Scenario: Design-only pull request
- **WHEN** create publishes a pull request that contains only the design for Issue #19
- **THEN** the description contains `- Refs #19`

#### Scenario: Evidence of full coverage is missing
- **WHEN** Issue #19 has no checkable acceptance criteria and the user did not say the pull request completes it
- **THEN** the description contains `- Refs #19` and the report says which evidence is missing

#### Scenario: User only asks for the closing form
- **WHEN** the published work covers part of Issue #19 and the user asks only that the pull request close #19 on merge
- **THEN** the line stays `- Refs #19`, and the skill asks whether the user confirms that the work completes the Issue

#### Scenario: PR covers part of the Issue
- **WHEN** the material says the PR delivers the first of two parts of Issue #19
- **THEN** the description contains `- Refs #19` and the report says #19 will stay open because the work is partial

#### Scenario: Acceptance is required after merge
- **WHEN** Issue #19 requires a check against real data after deployment
- **THEN** the description contains `- Refs #19` and no `Closes`, even when the user asks for the Issue to close on merge

### Requirement: The basis for Closes is recorded and checked again
A description that names an Issue with `Closes` SHALL state, under Verification, the basis and the full published head it applies to, and for a user confirmation also a fingerprint of the Issue text read at that time. A later check SHALL re-evaluate a criteria basis against the Issue's current text and head. A user confirmation SHALL stay valid only while the head and the Issue text's fingerprint both equal the recorded ones; otherwise, or with no recorded basis, the line no longer qualifies.

#### Scenario: Confirmation still applies at ready-to-merge
- **WHEN** the description records the user's confirmation with a head and an Issue-text fingerprint, and the current head and the current Issue text's fingerprint equal them
- **THEN** the `Closes` line still qualifies and the ready-to-merge Closure can be posted

#### Scenario: Issue scope changed after the confirmation
- **WHEN** the description records the user's confirmation and Issue #19's current text has a different fingerprint from the recorded one
- **THEN** the line no longer qualifies on that confirmation, and the skill asks the user to confirm again or shows the criteria are met

#### Scenario: Issue was edited before the confirmation
- **WHEN** Issue #19 was edited, the user then confirmed completion, the recorded fingerprint is of the edited text, and the text is unchanged since
- **THEN** the confirmation is still valid, whatever the Issue's last edit time is

#### Scenario: Pull request description was edited after the Issue changed
- **WHEN** the user confirmed, Issue #19's text then changed, and the pull request description was later edited for another reason without a new confirmation
- **THEN** the recorded fingerprint still differs from the current text and the confirmation is not valid

#### Scenario: Head moved after the confirmation
- **WHEN** the description records the user's confirmation for head `abc1234` and the current head is `def5678`
- **THEN** the confirmation is not carried over to the new head

#### Scenario: Closes line has no recorded basis
- **WHEN** a description has `- Closes #19` and no basis line for Issue 19
- **THEN** a later check treats the line as not qualifying until a basis is established

#### Scenario: Confirmation line lacks its fingerprint
- **WHEN** the basis line says the user confirmed and records no Issue-text fingerprint, or the Issue text cannot be read
- **THEN** the confirmation is treated as no longer valid

### Requirement: Closes is written only where the platform would act on it as intended
In addition to the evidence, `- Closes #N` SHALL require that the Issue is in the base repository, the base is that repository's default branch, the repository's automatic closing of linked Issues is not shown as disabled, and the user did not ask to keep the Issue open; otherwise the line SHALL be `Refs`. One Issue SHALL have one form. When more than ten Issues qualify, the skill SHALL ask before writing.

#### Scenario: Base is not the default branch
- **WHEN** the PR's base is `release/2.x` and the repository's default branch is `main`
- **THEN** the description contains `- Refs #19` and the report says the platform would not close it from this base

#### Scenario: Issue is in another repository
- **WHEN** the directly addressed Issue is in a repository other than the base
- **THEN** the description contains `- Refs <full URL>` and no `Closes`

#### Scenario: User asks to keep the Issue open
- **WHEN** the user asks for the PR without closing Issue #19 automatically
- **THEN** the description contains `- Refs #19`

#### Scenario: Automatic closing is disabled
- **WHEN** the tool shows that the repository does not close linked Issues on merge
- **THEN** the description contains `- Refs #19` and the report says the setting is disabled

#### Scenario: Setting cannot be read
- **WHEN** every other condition holds and the tool cannot show the repository's automatic-closing setting
- **THEN** the description contains `- Closes #19` and the report says the close depends on that setting

### Requirement: Create and update apply the same closing eligibility
Update SHALL change an Issue's line to `Closes` only on the user's explicit request and only when every condition create applies holds; the request itself is not evidence that the work is complete. Update SHALL change a line to `Refs` on request, and, when it describes a newer published version, SHALL re-check every existing `Closes` line and change one that no longer qualifies to `Refs`, reporting it. Otherwise both forms SHALL be left as they are.

#### Scenario: User asks to stop the automatic close
- **WHEN** the user asks update to keep Issue #19 open after merge and the description has `- Closes #19`
- **THEN** that line becomes `- Refs #19`, the rest of the description follows the existing update rules, and the result is read back

#### Scenario: Switch to Closes from a non-default base
- **WHEN** the user asks update to close Issue #19 on merge and the PR's base is not the default branch
- **THEN** the line stays `- Refs #19` and the report gives the reason

#### Scenario: Switch to Closes while acceptance is pending
- **WHEN** the user asks update to close Issue #19 on merge and #19 requires acceptance after deployment
- **THEN** the line stays `- Refs #19` and the report says acceptance after merge is still required

#### Scenario: Newer head no longer completes the Issue
- **WHEN** an authorized update describes a newer head from which part of Issue #19's scope was removed, and the description has `- Closes #19`
- **THEN** the line becomes `- Refs #19` and the report says why

#### Scenario: Update without a closing request and with unchanged eligibility
- **WHEN** an authorized update describes a newer head, the user said nothing about closing, and every `Closes` line still qualifies
- **THEN** existing `Refs` and `Closes` lines are unchanged
- **AND** no `Refs` line is changed to `Closes`

### Requirement: Closing keywords appear only in a pull request description
`Closes` SHALL appear only as a References line of a pull request description. Issue posts, pull request replies, and commit messages, including the commit create makes, MUST use `Refs` and MUST NOT pair a closing keyword with an Issue reference. A reply that mentions the expected close SHALL do so in plain words.

#### Scenario: Commit made by create
- **WHEN** create commits work whose description will say `- Closes #19`
- **THEN** the commit message contains `Refs: #19` and no `Closes`

#### Scenario: Ready-to-merge reply
- **WHEN** a reply reports that the reviewed head is ready to merge and the current description has a `- Closes #19` line that still qualifies
- **THEN** the reply says in plain words that merging is expected to close Issue 19 and contains no `Closes #19`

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
- **WHEN** pull request #12 closed Issue #19 on merge, #19 was reopened, and a person closed it again
- **THEN** the event behind the current closed state is the manual close, and the reply does not say #12 closed it

#### Scenario: Closing source cannot be read
- **WHEN** the pull request is merged, the Issue is closed, and the tool cannot return the Issue's closing event
- **THEN** the reply reports the two states and gives the source of the close as unknown

#### Scenario: Other closing links exist
- **WHEN** the tool shows that the pull request is linked to close Issue #21, which the description names only with `Refs`
- **THEN** the report says #21 may also close on merge through a link the skill did not write
