## MODIFIED Requirements

### Requirement: Metadata operations do not inherit create publication side effects
Update, reply and close SHALL retain their existing operation scope and MUST NOT stage, commit or push merely because create can publish Git. They SHALL end applicable current content with the shared trailer, preserve unrelated text and history, and retain their write-confirmation and close-scope guarantees. The removed publish operation SHALL remain removed.

#### Scenario: Reviewer posts a reply from a dirty checkout
- **WHEN** repo-pr reply is requested while local code changes exist
- **THEN** it appends the requested comment with the shared trailer and no Git publication
- **AND** the current posting identity remains distinct from the implementer referenced in the report

#### Scenario: Description update or close is requested
- **WHEN** the user requests only PR description changes or closure
- **THEN** the operation preserves its existing authorized scope without creating commits or pushing
- **AND** close affects only its PR, preserves branches and leaves linked Issue states unchanged

### Requirement: Every operation verifies stored results and uncertain writes
The skill SHALL use the tool selected by the shared tool order with explicit host, owner, repository, target, and authorized operation. Each write SHALL be confirmed at the level its kind requires: read back by its returned identifier and checked for target and content or state, or, for a Changes or progress reply, confirmed from the returned result. Uncertain writes SHALL be reconciled before retrying, and known denial SHALL stop the affected action without credential changes or probe writes.

#### Scenario: Reply returns a URL
- **WHEN** comment creation reports success for a Review, Closure, or approval reply
- **THEN** the skill reads that specific comment and verifies its parent PR, repository, and stored content

#### Scenario: A create, update, reply, or close response is uncertain
- **WHEN** a write times out or readback fails
- **THEN** the skill checks the target's actual content, recent records, or state before any retry
- **AND** it reports unresolved uncertainty instead of resending through either channel

#### Scenario: Changes or progress reply returns a URL
- **WHEN** comment creation reports success for a Changes or progress reply and returns its URL
- **THEN** the skill confirms that the URL names the target host, owner, repository, and pull request, and reports the URL without fetching the comment again

#### Scenario: Returned reply URL names another target
- **WHEN** the tool reports success for a Changes or progress reply but returns no URL, or a URL whose host, owner, repository, or pull request number differs from the target
- **THEN** the skill treats the result as uncertain and looks up the pull request's actual comments before reporting or retrying

#### Scenario: Reply kind is unclear
- **WHEN** a reply cannot be classified as a Changes or progress reply
- **THEN** the skill reads it back as it would a Review reply

#### Scenario: Reply serves two purposes
- **WHEN** one reply reports fixes and also carries a Review, a Closure, or an approval record
- **THEN** the skill reads it back, because the stricter level applies

### Requirement: Shared review and approval integrations retain their meaning
The repo-pr skill SHALL hold the PR description and reply templates, including approval records, and change-review SHALL use compatible presentation without changing its review criteria. Version binding, finding identity, technical verdicts, and human approval SHALL retain their evidence and authority. Authorized approval replies SHALL be independently discoverable. Recording or reading an approval SHALL NOT require a human GitHub identifier or separate recorder qualification. Whether work is authorized SHALL be decided by the workflow that owns the lifecycle, not by this capability.

#### Scenario: Local record policy is independent of GitHub publication
- **WHEN** GitHub skills read a Work Item as source material
- **THEN** the Work Item policy remains usable without GitHub workflow rules, contract links, or publication fields
- **AND** the GitHub entries define their own remote review schema and finding states without importing the local record policy

#### Scenario: change-review publishes a new round
- **WHEN** an authorized change-review round posts to a PR
- **THEN** it can publish the simplified reply with the required reviewed version and findings while preserving earlier rounds
- **AND** it does not invoke create, update the PR body, close work, or perform Git writes

#### Scenario: A recorded design approval is needed
- **WHEN** a workflow asks whether the PR carries a published design approval
- **THEN** the lookup reads the PR's approval events for their actual source, approved scope and revision without a separate recorder-account qualification
- **AND** a technical pass, a body edit, and the absence of a mandatory approval block are not reported as an approval record

#### Scenario: Approval reply is requested with an unknown human account
- **WHEN** the user authorizes recording an explicit instruction but their GitHub account is unknown
- **THEN** reply records source, scope, revision and posting metadata without asking whether the API login is the user
- **AND** it omits the unknown human identifier, reads back the result and preserves earlier events

#### Scenario: Apply is requested without publication
- **WHEN** the current user explicitly requests implementation but has not requested a GitHub approval reply
- **THEN** no approval reply is posted and the missing PR event is not reported as a blocker
- **AND** permission to implement does not implicitly authorize platform writes

### Requirement: PR entry holds its own format and write checks
The repo-pr skill and its own references SHALL contain everything needed to create, update, reply to, and close a pull request, including the description and reply layouts, the trailer rules, the review identity rules those replies use, the target resolver, the tool order, and one reference per supported tool. Completing an authorized operation MUST NOT require reading the workflow handoff document or another skill's files.

#### Scenario: Only the PR skill is available
- **WHEN** an agent has the repo-pr skill and its references but not the workflow handoff document
- **THEN** it can complete an authorized create, update, reply, or close with the frame, trailer, checks, and write confirmation this capability defines
- **AND** association with existing pull requests, base and head checks, explicit account restrictions, and description update rules come from the skill's own files
- **AND** it does not stop to look for an external format document

#### Scenario: First-round review reply with only the PR skill
- **WHEN** the repo-pr skill alone is used to post a first-round review reply with findings
- **THEN** the reply carries the reviewed head, a review ID assigned before publication, the verdict, the phase when it is a design review, and each finding under an `<origin-review-id>/F-NN` ID
- **AND** the agent does not read the review skill or the workflow handoff document to find those rules

#### Scenario: Re-review and fix replies keep finding identity
- **WHEN** a later reply reports fixes or a re-review of earlier findings
- **THEN** each finding keeps its original ID and the stated status follows the Open, Accepted, Rejected, and Resolved meanings
- **AND** an implementer's fix reply does not mark a finding Resolved

#### Scenario: An approval record is recorded or read
- **WHEN** a reply records a design approval or a published approval is looked up
- **THEN** the skill states that its approval-record reference is to be read for that operation
- **AND** other operations do not need that reference

#### Scenario: Another skill publishes through this entry
- **WHEN** a review or completion workflow publishes a reply, an update, or a Closure
- **THEN** it invokes this entry, which supplies the reply frame and write checks
- **AND** the calling skill does not carry a second copy of the reply layout

#### Scenario: The tool reference is read once the tool is chosen
- **WHEN** the skill has selected its tool for an operation
- **THEN** it reads the reference for that tool, which is one of the skill's own files, and no reference for another tool

### Requirement: A dedicated PR agent can execute PR operations for a caller
A dedicated PR agent named `repo-pr-agent` SHALL be available for Claude Code and Codex to perform `repo-pr` operations on behalf of a calling session, following this capability's format, write checks, and write confirmation. The Claude Code agent SHALL use Sonnet.

#### Scenario: Caller delegates a reply
- **WHEN** a review session asks the PR agent to post a saved report as a reply on a confirmed PR
- **THEN** the agent verifies the full repository and PR target, posts once, reads the comment back, and returns its URL and publication state
- **AND** its result is `confirmed` with the level `read-back`

#### Scenario: Caller needs the reply as evidence
- **WHEN** a caller will base a review record, a ready-to-merge claim, or a close on a delegated reply
- **THEN** it accepts the reply as that evidence only when the agent's result is `confirmed` and states the level `read-back`
- **AND** a result that is `confirmed` at the level `returned-url` is not treated as that evidence

## ADDED Requirements

### Requirement: PR operations take their base repository from the resolved target
The skill SHALL obtain the base repository for create, update, reply, and close from the shared target resolution when the request does not name one, and MUST NOT require the user to state a repository that local git configuration already identifies. A pull request named by full URL SHALL fix the target by that URL. The head repository SHALL still be established from where the head branch is published, and the base and head checks for forks SHALL apply unchanged.

#### Scenario: Create without a named repository
- **WHEN** the user asks to open a PR in a checkout whose remotes identify one repository and whose only push destination is that same repository
- **THEN** the skill uses that repository as both base and head without asking which repository is meant

#### Scenario: Fork with a recorded default
- **WHEN** the checkout has a fork remote and a parent remote, and the parent is the recorded default repository
- **THEN** the skill uses the parent as the base and the remote the head branch is published to as the head
- **AND** it verifies both repository identities before creating and when reading the result back

#### Scenario: Fork without a recorded default
- **WHEN** the checkout has remotes for two different repositories and no default is recorded or stated
- **THEN** the skill lists the candidates and asks which is the base before any remote call or push

### Requirement: Create confirms every push destination before it commits or pushes
Before create stages, commits, or pushes, the skill SHALL establish every destination git would actually push the head branch to, and SHALL proceed only when there is exactly one, its host is confirmed, and it is the resolved base or a repository the user named as the head in this task. The location its existence check and readback will read SHALL be confirmed on its own and be that same repository; otherwise the skill SHALL stop. The skill MUST NOT change remote configuration to get past this.

#### Scenario: Remote pushes somewhere else
- **WHEN** the only remote is read from `acme/widgets` but pushes to `me/widgets`, and nothing confirms `me/widgets` as the head
- **THEN** the skill reports both repositories and asks before any commit or push

#### Scenario: Remote has two push destinations
- **WHEN** the remote the head branch would be pushed to has push URLs for two repositories
- **THEN** the skill stops before any commit or push and reports both destinations
- **AND** it does not push to one of them and describe the result as published

#### Scenario: Confirmed fork head
- **WHEN** the user states that the head is their fork `me/widgets` and the push remote's single destination is `me/widgets`
- **THEN** the skill pushes there and verifies the remote head as before

#### Scenario: Remote has two URLs and no push URL
- **WHEN** the remote the head branch would be pushed to has two URLs for different repositories and no push URL of its own
- **THEN** the skill keeps the first as the base, reports both push destinations, and stops before any stage, commit, or push

#### Scenario: Push destination cannot be confirmed
- **WHEN** the single push destination is reached through an SSH host the resolver reports as unconfirmed
- **THEN** the skill asks which repository it is and performs no commit or push until answered

#### Scenario: Remote is read from the base and pushes to the confirmed fork
- **WHEN** the user confirms their fork as the head, and the chosen remote is read from the base while its single push destination is the fork
- **THEN** the skill checks whether the head ref already exists, pushes, and reads the published commit back at the fork
- **AND** the create succeeds with the fork as head and the resolved repository as base

#### Scenario: Only the base holds a ref of the same name and commit
- **WHEN** the base repository has a branch with the head branch's name and commit, and the fork does not have it yet
- **THEN** the skill does not report the head as already published, and reads the fork back after pushing

#### Scenario: Predecessor base branch is published
- **WHEN** create needs to publish an existing predecessor base branch that is not on the remote yet
- **THEN** the skill confirms the base destination the same way and reads that branch back at the base repository

#### Scenario: Passing the push URL directly would be rewritten
- **WHEN** the remote has an explicit push URL for the confirmed fork and a push-only URL rewrite would send that same URL, given directly to git, to another repository
- **THEN** the skill pushes through the remote, whose reported destination is the fork, and the commit arrives at the fork and nowhere else

#### Scenario: Push-only rewrite on a remote with one URL
- **WHEN** the remote has one URL and no push URL of its own, and a push-only URL rewrite sends pushes to another repository
- **THEN** the skill treats that other repository as the push destination and stops before any stage, commit, or push unless it is the confirmed head

#### Scenario: Read and write cannot be shown to reach the same repository
- **WHEN** the address the skill would read the head ref from resolves, after git's URL rewrites, to a repository other than the verified push destination
- **THEN** the skill stops before any stage, commit, or push and reports both repositories

#### Scenario: Read side has the same name but an unconfirmed host
- **WHEN** the push destination is confirmed over HTTPS, and the location git would read it from is the same host, owner, and repository by name but over an SSH connection whose host cannot be confirmed
- **THEN** the skill asks before going on and performs no remote read, stage, commit, or push until answered

#### Scenario: Predecessor base read side is unconfirmed
- **WHEN** a predecessor base branch must be published and the location git would read the base destination from cannot be confirmed
- **THEN** the skill stops before any remote read, stage, commit, or push
