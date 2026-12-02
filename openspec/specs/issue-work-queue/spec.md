# issue-work-queue Specification

## Purpose

Let people and agents use Issues as a work queue: a triage label says where a ticket stands, the assignee says who holds it, native dependencies say what blocks it, and one read-only query answers which tickets can be taken next.

## Requirements

### Requirement: Triage state is one of five fixed labels
The skill SHALL express an Issue's triage state with at most one of the labels `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, and `wontfix`. A triage write SHALL leave exactly the requested one and MUST NOT change non-triage labels, assignees, state, body, or comments. It SHALL require a user instruction that identifies the state, and MUST NOT promote an Issue on the agent's own judgement.

#### Scenario: User marks an Issue ready for an agent
- **WHEN** the user asks to mark Issue #12, which carries `needs-triage` and `bug`, as ready for an agent
- **THEN** the read-back labels of #12 are `ready-for-agent` and `bug`
- **AND** its assignees, state, body, and comments are unchanged

#### Scenario: Instruction does not identify a state
- **WHEN** the user asks to "sort out" Issue #12 without saying which state it should get
- **THEN** the skill asks which triage state is meant before any write

#### Scenario: Marking as wontfix does not close
- **WHEN** the user asks to mark Issue #12 as `wontfix`
- **THEN** #12 carries `wontfix` as its only triage label and is still open

#### Scenario: Agent thinks an Issue is well specified
- **WHEN** an agent reads an Issue labelled `needs-triage` during other work and judges it fully specified, and the user gave no triage instruction
- **THEN** the agent changes no label

#### Scenario: Issue carries several triage labels
- **WHEN** the user asks to mark as `needs-info` an Issue that carries both `needs-triage` and `ready-for-agent`
- **THEN** the read-back shows `needs-info` as its only triage label

#### Scenario: Issue already has the requested state
- **WHEN** the user asks to mark as `ready-for-agent` an Issue whose only triage label is `ready-for-agent`
- **THEN** nothing is written and the result says the state already holds

### Requirement: A triage write adds the new label before removing the old ones
A triage write SHALL add the requested label and read the Issue back, and SHALL remove another triage label only after a read shows the requested label present. Each removal SHALL be a separate write followed by a read-back before the next. When a step fails or cannot be confirmed it SHALL stop, report which labels the Issue carries and what is still to do, and remove nothing further. A rerun SHALL start from the Issue's current labels and perform only the missing steps.

#### Scenario: New label is not confirmed
- **WHEN** adding `ready-for-agent` to an Issue carrying `needs-triage` reports success but the read-back does not show it, or the read-back fails
- **THEN** `needs-triage` is not removed and the result reports the addition as failed or unconfirmed

#### Scenario: Removal fails after the new label was added
- **WHEN** `ready-for-agent` is added and confirmed on an Issue carrying `needs-triage` and removing `needs-triage` is refused
- **THEN** the result reports that the Issue carries both triage labels and that `needs-triage` is still to be removed
- **AND** the Issue is not takeable while it carries both

#### Scenario: First of two removals is not confirmed
- **WHEN** an Issue carries `needs-triage` and `needs-info`, `ready-for-agent` is added and confirmed, and the read-back after removing `needs-triage` still shows it or fails
- **THEN** the removal of `needs-info` is never sent, and the result reports each step separately

#### Scenario: Rerun after a partial triage
- **WHEN** triage to `ready-for-agent` runs again on an Issue that carries `ready-for-agent` and `needs-triage`
- **THEN** only `needs-triage` is removed and the read-back shows `ready-for-agent` as the only triage label

#### Scenario: Non-triage labels present before the write are kept
- **WHEN** an Issue carries `bug` before a triage write and someone adds `docs` while it runs
- **THEN** the final read-back shows `bug` still present, and `docs` is neither removed nor reported as a difference

### Requirement: A missing triage label is created with its fixed description
When the repository lacks the triage label a write needs, the skill SHALL create it with the fixed description defined for its name, read it back, report the creation, and leave every existing label definition unmodified. A refused creation SHALL stop the operation before any Issue is written, and MUST NOT be retried through another tool or replaced by text in a post. A created label SHALL be kept when a later step fails.

#### Scenario: Label does not exist yet
- **WHEN** a triage write needs `ready-for-agent` and the repository has no such label
- **THEN** the label is created with the description `Fully specified, ready for an AFK agent` and read back before the Issue is labelled
- **AND** the report says that the label was created

#### Scenario: Label exists with another description
- **WHEN** the repository already has `wontfix` with a description and colour of its own
- **THEN** the skill uses it as it is and changes neither

#### Scenario: Label creation is refused
- **WHEN** the platform refuses to create the missing label
- **THEN** the skill reports the refusal and labels or creates no Issue
- **AND** it does not try the creation through another tool

#### Scenario: Issue write fails after the label was created
- **WHEN** the missing label was created and confirmed and the following Issue write fails
- **THEN** the result reports the created label separately from the failed Issue write and does not delete the label

### Requirement: New Issues enter the queue with a triage state
Create SHALL give a new Issue the triage label the user named, `needs-triage` when none was named, and no triage label when the user asked for none. The label SHALL be confirmed when the Issue is read back. Creating an Issue found by the duplicate check SHALL NOT happen, and that existing Issue's labels and dependencies SHALL be left unchanged.

#### Scenario: No state was named
- **WHEN** the user asks to open an Issue without mentioning triage
- **THEN** the created Issue's read-back labels include `needs-triage` and no other triage label

#### Scenario: State was named
- **WHEN** the user asks to open an Issue that an agent can pick up right away
- **THEN** the created Issue carries `ready-for-agent` as its only triage label

#### Scenario: User wants no label
- **WHEN** the user asks to open an Issue without any label
- **THEN** the created Issue carries no triage label and no label is created in the repository

#### Scenario: Create finds an existing Issue for the same work
- **WHEN** create finds one existing Issue confirmed for the same work, and that Issue has no triage label
- **THEN** it returns that Issue and writes no label and no dependency

### Requirement: The takeable list is derived from machine-readable state only
The `next` operation SHALL list, without writing, the Issues that are open, carry `ready-for-agent` as their only triage label, have no assignee, and have no open blocker in the platform's native dependencies, ordered by ascending Issue number. Text in bodies or comments MUST NOT add or remove an Issue. An Issue left out for inconsistent triage labels SHALL be reported with that reason.

#### Scenario: Mixed set of open Issues
- **WHEN** the repository has open Issues #3 (`ready-for-agent`, unassigned, no blocker), #5 (`ready-for-agent`, assigned), #7 (`ready-for-human`, unassigned), #8 (`ready-for-agent`, unassigned, blocked by open #3), and #9 (`ready-for-agent`, unassigned, blocked by closed #2)
- **THEN** the list is #3 then #9
- **AND** nothing is written

#### Scenario: Body mentions a dependency
- **WHEN** Issue #3 is otherwise takeable and its body has a Dependencies section naming an unmerged pull request
- **THEN** #3 is still listed

#### Scenario: Two triage labels
- **WHEN** an open, unassigned, unblocked Issue carries both `ready-for-agent` and `needs-info`
- **THEN** it is not listed and is reported as having inconsistent triage labels

#### Scenario: Nothing can be taken
- **WHEN** no open Issue meets all four conditions
- **THEN** the result says so and counts the Issues left out by each reason

### Requirement: Incomplete data never makes an Issue takeable
The skill SHALL treat the Issue list and each Issue's blocker list as complete only when the tool shows that nothing was cut off. An Issue whose blockers were not all read, or whose blocker state is missing, SHALL be left out as having an unknown dependency state. An Issue list that was not read to its end SHALL be reported as incomplete, and no Issue SHALL be claimed from it without being named. A blocker SHALL be reported absent only from a complete blocker list.

#### Scenario: Open blocker lies beyond the returned page
- **WHEN** the tool returns 50 closed blockers for an Issue and reports 51 blockers in total
- **THEN** the remaining blocker is read, or the Issue is left out as having an unknown dependency state

#### Scenario: Blocker state is missing
- **WHEN** an Issue has a blocker whose open or closed state the tool does not return
- **THEN** it is not listed and is reported as having an unknown dependency state

#### Scenario: Issue list was cut off
- **WHEN** the tool cannot show that the last page of open Issues was read
- **THEN** `next` reports the known takeable Issues as an incomplete list whose first entry may not be the lowest number

#### Scenario: Automatic claim from an incomplete list
- **WHEN** the user asks to take the next ticket and the Issue list is incomplete
- **THEN** nothing is claimed and the result says why

### Requirement: Label and assignee state is judged only from a complete read
A judgement that an Issue has exactly one triage label, has no assignee, or is held only by the acting account SHALL rest on a read that is shown to cover all of the Issue's labels, or each of the five triage labels, and all of its assignees, including assignable accounts that are not users where the platform has them. When the read cannot show that, the Issue SHALL be left out of the takeable list as having an unknown state, and a claim read-back SHALL be unconfirmed.

#### Scenario: Issue is held by a bot
- **WHEN** an open `ready-for-agent` Issue's only assignee is a bot account that the user-assignee field does not return
- **THEN** the Issue is not listed as takeable, and a named claim of it reports the bot as the holder

#### Scenario: Second triage label lies beyond the returned labels
- **WHEN** the tool returns 100 labels for an Issue including `ready-for-agent`, reports more labels than it returned, and the unread ones include `needs-info`
- **THEN** the remaining labels are read, or the Issue is left out as having an unknown state

#### Scenario: Claim read-back cannot show every assignee
- **WHEN** the read-back after an assignment shows the acting account but cannot show whether other assignable accounts are assigned
- **THEN** the result is unconfirmed and no work starts

### Requirement: Queue writes change one item at a time
Assignee, label, and dependency writes SHALL add or remove exactly the named account, label, or relationship, and MUST NOT send a whole replacement set built from an earlier read. A tool that can only replace the whole set SHALL count as lacking the operation, decided before any write. No operation SHALL assign or remove an account other than the acting one.

#### Scenario: Another account is assigned between read and write
- **WHEN** `alice` reads Issue #3 with no assignee, `bob` is assigned, and then `alice`'s assignment is written
- **THEN** the Issue's assignees are `alice` and `bob`, and `alice`'s read-back shows both

#### Scenario: Another account is assigned during a release
- **WHEN** `alice` holds #3, `bob` is assigned after `alice`'s last read, and `alice`'s own assignee is removed
- **THEN** `bob` is still assigned

#### Scenario: Tool can only set the whole assignee list
- **WHEN** nothing named a tool and the first tool in the order offers only a field that replaces all assignees
- **THEN** that tool is reported as lacking the operation and the next tool in the order is checked before any write

#### Scenario: Label added by someone else survives a triage write
- **WHEN** a non-triage label is added to the Issue between the skill's read and its triage write
- **THEN** that label is still on the Issue after the write

### Requirement: A claim assigns the acting account first and is read back
Claim SHALL assign the account the selected tool acts as to an open Issue that has no assignee and no open blocker, as the session's first write for that Issue, and SHALL read the Issue back. The claim holds only when the read-back assignees are exactly that account. Claim MUST NOT change labels or post a comment. An unknown assignment result or a failed read-back SHALL be reported as unconfirmed, with no work started and nothing resent.

#### Scenario: Named Issue can be taken
- **WHEN** the user asks to take open Issue #3, which has no assignee and no open blocker, and the tool acts as `alice`
- **THEN** `alice` is assigned, the read-back assignees are exactly `alice`, and the result is claimed
- **AND** no comment, label change, branch, or commit preceded the assignment

#### Scenario: Named Issue belongs to someone else
- **WHEN** the named Issue is assigned to `bob` and the tool acts as `alice`
- **THEN** nothing is written and the result names `bob` as the holder

#### Scenario: Named Issue is already held by the acting account
- **WHEN** the named Issue's only assignee is the acting account
- **THEN** nothing is written, the result is already claimed by this account, and whether to continue is left to the user

#### Scenario: Named Issue is blocked or closed
- **WHEN** the named Issue is closed, has an open blocker, or has an unknown dependency state
- **THEN** nothing is written and the result gives that reason

#### Scenario: Named Issue is not labelled for agents
- **WHEN** the user names an unassigned, unblocked open Issue labelled `ready-for-human`
- **THEN** it is claimed and the result states its current triage label

#### Scenario: Named Issue has no triage label
- **WHEN** the user names an unassigned open Issue that has no triage label and no open native blocker
- **THEN** it is claimed, and the result states that it has no triage label and quotes its Dependencies section when it has one

#### Scenario: Assignment does not take effect
- **WHEN** the assignment call reports success but the read-back assignees do not include the acting account
- **THEN** the result is failed, no work starts, and the assignment is not sent again

#### Scenario: Assignment result is unknown
- **WHEN** the assignment call times out, or the read-back after it fails
- **THEN** the result is unconfirmed, no work starts, and the assignment is not sent again until the Issue has been read

#### Scenario: Claimed Issue has written dependencies
- **WHEN** a claimed Issue's body has a Dependencies section
- **THEN** the result quotes that section for the claimer to check

### Requirement: An unnamed claim takes the first Issue that is still takeable
With no Issue named, claim SHALL take the first Issue of a complete takeable list and SHALL confirm all four takeable conditions again from a fresh read before writing. An Issue that no longer meets them SHALL be skipped for the next one in the list. When none remains, nothing SHALL be written.

#### Scenario: No Issue is named
- **WHEN** the user asks to take the next ticket and the complete takeable list is #3 then #9
- **THEN** #3 is claimed

#### Scenario: First Issue changed before the write
- **WHEN** the list is #3 then #9 and the fresh read of #3 shows its triage label is now `needs-info`
- **THEN** #3 is not assigned and #9 is checked and claimed

#### Scenario: Nothing to take
- **WHEN** the user asks to take the next ticket and the takeable list is empty
- **THEN** nothing is written and the result says no Issue can be taken

### Requirement: A collision withdraws the claim
When the read-back after a claim shows another assignee beside the acting account, the skill SHALL remove only its own assignee, read the Issue back, report the collision and the other account, and start no work. It MUST NOT take another Issue on its own. A withdrawal that is refused or unknown SHALL be reported as such, with the acting account possibly still assigned, and MUST NOT be retried through another tool.

#### Scenario: Two accounts claim at the same time
- **WHEN** `alice` assigns herself to #3 and the read-back assignees are `alice` and `bob`
- **THEN** `alice` is removed, the next read-back assignees are exactly `bob`, and the result is a collision with `bob`
- **AND** no other Issue is claimed in that operation

#### Scenario: Only the later reader sees the collision
- **WHEN** `bob`'s read-back showed only `bob` and `alice`'s later read-back shows `alice` and `bob`
- **THEN** `alice` withdraws and `bob`'s claim stands

#### Scenario: Withdrawal is refused
- **WHEN** the collision is seen and removing the acting account is refused
- **THEN** the result is a collision with a failed withdrawal, says the acting account may still be assigned, and no work starts

### Requirement: Releasing a claim leaves a summary and removes only the own assignee
Release SHALL apply only to an Issue the acting account is assigned to. It SHALL first post and read back one comment stating progress, confirmed decisions, unfinished work, and the reason, then remove only its own assignee and read the Issue back. Labels and other assignees SHALL be unchanged. The comment and the removal SHALL be reported separately, each as confirmed, unconfirmed, or failed.

#### Scenario: Claimer gives the Issue back
- **WHEN** `alice` holds #3, labelled `ready-for-agent`, and asks to release it because an external decision is missing
- **THEN** one comment with the progress and that reason is posted and read back, then `alice` is removed
- **AND** the read-back shows no assignee and the label `ready-for-agent`

#### Scenario: Acting account does not hold the Issue
- **WHEN** release is asked for an Issue whose assignees do not include the acting account
- **THEN** nothing is written and the result says there is no claim to release

#### Scenario: Comment posted but removal failed
- **WHEN** the release comment is confirmed and the assignee removal is refused
- **THEN** the result keeps the comment URL and reports the Issue as still held by the acting account

#### Scenario: Removal sent but not read back
- **WHEN** the removal call returns and the read-back of the Issue fails
- **THEN** the removal is reported as unconfirmed and is not sent again until the Issue has been read

### Requirement: A release is resumed only with evidence of the same release
Before posting, release SHALL read all of the Issue's comments and record the last as the attempt's boundary. An existing comment SHALL count as this release's only when it is on the Issue, by the acting account, and either equals the prepared text and lies after the boundary, or has a URL the same attempt reported. It SHALL be posted again only after every comment past the boundary was read and none qualifies. Otherwise it SHALL keep the assignee, post nothing, and report uncertainty.

#### Scenario: Rerun with the URL the same attempt reported
- **WHEN** release runs again with the comment URL its own earlier result reported, the acting account is still assigned, and the Issue's events show no assignment or unassignment of that account after the comment
- **THEN** the comment is read back as belonging to this Issue and written by the acting account, and only then is the assignee removed

#### Scenario: Comment result was unknown in the same session
- **WHEN** the release comment timed out and the session still has the prepared text and the boundary
- **THEN** the comments past the boundary are all read, one that equals the text and is by the acting account is reused, and a second comment is posted only when none qualifies

#### Scenario: Same text was used in an earlier release
- **WHEN** `alice` released #3 last week with a comment, claimed it again, prepares the same text today, and today's post times out without being stored
- **THEN** last week's comment lies before the boundary and is not treated as this release, and the assignee is not removed on its strength

#### Scenario: URL of an older or foreign comment
- **WHEN** a rerun is given the URL of last week's release comment, or of a comment written by another account
- **THEN** it is not accepted as this release's comment, and the assignee is not removed on its strength

#### Scenario: Posted comment lies on a page that was not read
- **WHEN** the comments past the boundary could not all be read
- **THEN** no second comment is posted, the assignee is kept, and the result reports the comment as unconfirmed

#### Scenario: Boundary is lost
- **WHEN** a rerun in another session has neither the earlier result nor the boundary
- **THEN** the skill lists the acting account's recent comments on the Issue and asks before any write

### Requirement: A rerun removes only the assignment the release was for
Before a release rerun sends the removal, it SHALL read the acting account's assignment and unassignment events on the Issue. An unassignment after the release comment SHALL mean the earlier release completed: it is reported so and any current assignment stays. The removal SHALL be sent only when neither an assignment nor an unassignment of that account follows the comment and the account is still assigned. Events not read completely SHALL leave the assignee in place, reported as unconfirmed.

#### Scenario: Earlier removal had succeeded and the account was assigned again
- **WHEN** `alice`'s release comment was confirmed, her removal succeeded but its read-back timed out, she was assigned again later, and release is rerun with that comment's URL
- **THEN** the unassignment recorded after the comment shows the earlier release completed, the result reports it as completed, and the current assignment is not removed

#### Scenario: Assignment history cannot be read
- **WHEN** a rerun has the comment URL of its earlier attempt, the acting account is assigned, and the Issue's assignment events cannot be read completely
- **THEN** the assignee is kept and the result reports the removal as unconfirmed

#### Scenario: Same assignment is still in place
- **WHEN** a rerun has the comment URL of its earlier attempt, the acting account is assigned, and no assignment or unassignment of that account follows the comment
- **THEN** the assignee is removed and read back

### Requirement: Blocking between Issues is recorded as a native dependency
The skill SHALL record that one Issue waits for another Issue to close as the platform's native blocked-by relationship, through the `block` operation or when create is given such a dependency, and SHALL read the blocked Issue's complete blocker list back, matching Issues by host, owner, repository, and number. A wait the relationship cannot express SHALL stay only in the Dependencies section, which SHALL still state every dependency with its release condition.

#### Scenario: Relationship is added
- **WHEN** the user says Issue #8 is blocked by Issue #3
- **THEN** the read-back blockers of #8 include #3

#### Scenario: Relationship is removed
- **WHEN** the user says #8 no longer waits for #3
- **THEN** the complete read-back blocker list of #8 does not include #3 and neither Issue's body is changed

#### Scenario: Relationship already holds
- **WHEN** the user says #8 is blocked by #3 and #8's blockers already include #3
- **THEN** nothing is written and the result says the relationship already exists

#### Scenario: Issue would block itself
- **WHEN** the blocked Issue and the blocker are the same Issue
- **THEN** nothing is written and the request is reported as invalid

#### Scenario: Blocker in another repository has the same number
- **WHEN** #8 is to be blocked by Issue #3 of another repository on the same host, and #8's blockers already include this repository's #3
- **THEN** the other repository's #3 is not treated as already present, and the read-back must show it by its full identity

#### Scenario: Blocker is on another host
- **WHEN** the blocker is an Issue on a different host
- **THEN** nothing is written and the result says the relationship cannot span hosts

#### Scenario: New Issue waits for a pull request
- **WHEN** create is given a dependency released when pull request #20 is merged
- **THEN** the dependency appears only in the Dependencies section and no native relationship is written

### Requirement: Dependency capability is settled before the first write
The skill SHALL confirm, before the first write of an operation, that the selected tool can add, remove, and read native dependencies and that both Issues are identified and readable. Only a gap found then SHALL move the operation to the next tool. An error returned by a dependency write, including a not-found response or a refusal such as a cycle, SHALL be reported as that write's failure or denial and MUST NOT be resent through another tool.

#### Scenario: No allowed tool has native dependencies
- **WHEN** no tool in the order can write the relationship on the target platform
- **THEN** nothing is written, the result reports that the relationship was not recorded, and the Dependencies text is left as written

#### Scenario: Write returns not found
- **WHEN** the capability check passed and the dependency write returns a not-found response
- **THEN** the result is a failed write, and the relationship is not sent through another tool

#### Scenario: Platform refuses a cycle
- **WHEN** #3 is already blocked by #8 and the user asks to block #8 by #3, and the platform refuses
- **THEN** the refusal is reported and nothing else is tried

### Requirement: A new Issue with blockers is not listed until they are recorded
When create must record native blockers, it SHALL create the Issue without a triage label, add each relationship and read it back before the next, and only after all are confirmed add the triage label and read it back. A relationship that is not confirmed SHALL stop the remaining writes. When the user asked for no label, the label steps SHALL be skipped and the relationships still recorded. Until its label is added the Issue SHALL NOT appear in the takeable list or be taken by an unnamed claim.

#### Scenario: New Issue ready for agents waits for another Issue
- **WHEN** create is asked for an Issue that is ready for an agent and waits for open Issue #3 to close
- **THEN** the Issue is created without a triage label, its read-back blockers include #3, and then `ready-for-agent` is added and read back
- **AND** its Dependencies section names #3 with the release condition

#### Scenario: First relationship is not confirmed
- **WHEN** the new Issue waits for #3 and #4, and the read-back after adding #3 does not show it
- **THEN** #4 is not written, no triage label is added, and the result reports the Issue URL, the unconfirmed relationship, and what remains

#### Scenario: Listing while relationships are being recorded
- **WHEN** another session runs `next` after the Issue was created and before its triage label is added
- **THEN** the new Issue is not in the list

#### Scenario: No label was wanted
- **WHEN** create is asked for an Issue without any label that waits for open Issue #3 to close
- **THEN** no label is created or added, and the Issue's read-back blockers include #3

#### Scenario: Final label write cannot be read back
- **WHEN** every relationship is confirmed, the triage label is sent, and the read-back times out
- **THEN** the result reports the label as unconfirmed, and a rerun reads the Issue before writing anything

### Requirement: A partial create is completed only by the session that made it
Create SHALL report an Issue it created but could not finish with its URL and, separately, each relationship and the triage label as confirmed, unconfirmed, or failed, and SHALL name the operations that would finish it. It SHALL complete the missing steps only for an Issue it created itself in the same session. An Issue found by the duplicate check SHALL be returned unchanged.

#### Scenario: Same session completes its own partial create
- **WHEN** the session that created the Issue runs create again with that Issue's URL from its earlier result
- **THEN** only the missing relationship and then the triage label are written, and no second Issue is created

#### Scenario: Another session finds the unfinished Issue
- **WHEN** a different session's create finds that Issue through the duplicate check
- **THEN** it returns the Issue and writes no relationship and no label

### Requirement: Queue writes follow the shared target, tool, and confirmation rules
Every queue operation SHALL use the resolved target and the shared tool order, name the full host, owner, and repository in each call, confirm the capabilities it needs before its first write, and confirm each write by reading it back. A denial or an unknown result SHALL be handled as for any other write. Update and close MUST NOT change labels, assignees, or dependencies.

#### Scenario: Update leaves queue state alone
- **WHEN** an authorized update adds a progress comment to an Issue that is assigned and labelled
- **THEN** its labels, assignees, and blockers are the same after the update

#### Scenario: Assignment is denied
- **WHEN** the platform denies the assignment
- **THEN** the claim stops with the denial reported and is not sent through another tool

#### Scenario: Repository is ambiguous
- **WHEN** the user asks for the next ticket and target resolution reports several candidate repositories
- **THEN** the skill lists the candidates and asks before any remote call

### Requirement: Takeable queue decisions are replayable offline
The Issue skill SHALL provide a read-only local evaluator of queue observations with completeness evidence. Equivalent observations from either supported tool SHALL yield the same numeric order, list completeness, exclusions and reason counts under the existing takeability rules. Evaluation MUST NOT access the network or claim an Issue.

#### Scenario: Two eligible numbers and a bot assignment
- **WHEN** the same complete observations are supplied in different orders for eligible Issues 10 and 2 and a third assigned to a bot
- **THEN** the result lists 2 then 10 and accounts for the third as claimed

#### Scenario: Incomplete sets carry uncertainty
- **WHEN** labels lack complete coverage of the five triage labels or a blocker's state is unavailable on an otherwise eligible Issue
- **THEN** the evaluator excludes the affected Issue with unknown state or unknown dependency state respectively

#### Scenario: Interrupted outer pagination
- **WHEN** an Issue list ends without evidence of its last page
- **THEN** the known eligible Issues are reported as a partial list even when empty
- **AND** an unnamed claim cannot proceed from that list

#### Scenario: Candidate changes after evaluation
- **WHEN** the first candidate of a complete list is assigned after the observations were collected
- **THEN** the unnamed claim checks fresh eligibility before any assignment and skips the stale candidate
