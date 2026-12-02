# repo-issue — Queue operations (`next`, `claim`, `release`, `triage`, `block`)

Read this file when the operation is `next`, `claim`, `release`, `triage`, or
`block`. Target resolution, tool order, write checks, the shared post frame
(including "Pause and transfer summaries" used by `release`), attribution
trailers, and reporting live in [SKILL.md](../SKILL.md). Commands or MCP calls
live in the selected tool reference (`tool-gh.md` or `tool-github-mcp.md`).

## Queue state

The work queue answers three questions, each with one mechanism that no other
mechanism repeats:

| Question | Mechanism | Value |
|---|---|---|
| Where triage left the Issue | Its triage label: at most one of the five | `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix` |
| Whether someone is on it | Its assignees | Any assignee means it is claimed |
| Whether another Issue blocks it | The platform's native blocked-by relationship | Any open blocker means it is blocked |

There is no in-progress or blocked label: a label says only where triage left the
Issue. The body's `## Dependencies` section still states every dependency and its
release condition for people, but the queue never reads it.

**Queue writes change one item at a time.** An assignee, label, or dependency
write adds or removes exactly the named account, label, or relationship. It
never sends a whole replacement set built from an earlier read: someone assigned
or labelled between that read and the write would be dropped, and a later
read-back could not show it. A tool that can only replace the whole set is
missing the operation; that is decided before any write, and the next tool in
the order is checked. No operation assigns or removes an account other than the
acting one.

## Operation: next

`next` lists the Issues that can be taken. It is read-only: it needs the target
(Step 2) and a tool that can read the queue (Step 3), but no write
authorization, and it writes nothing — no label, assignee, comment, or
dependency. A target the resolver leaves open is asked about before any remote
call, as for every operation.

In Step 3 the tool must be able to read every open Issue to the last page, and
for each Issue its labels, all of its assignees, and its blockers with their
state, in a way that shows whether each set was read completely. A tool that
cannot is missing the operation.

### Step 4 — Read the open Issues

Run `issue.queue`: every open Issue of the target with its labels, assignees,
and blockers. When an Issue's labels, assignees, or blockers were not all
returned, read the rest with `issue.read` for that Issue.

### Step 5 — Keep the takeable ones

Pass the collected observations and completeness evidence as JSON on stdin to
`scripts/queue-next` (in this skill's own directory; requires `python3`, uses
standard library only, makes no network calls, reads no credentials, and writes
nothing). Equivalent observations from `gh` or a GitHub MCP produce the same
stdout JSON: `list_complete`, `takeable` (ascending numeric order), `excluded`
(with `reason`, `holders`, or `blockers`), `reason_counts`, and
`attention_numbers`. A malformed input exits non-zero with a diagnostic on
stderr and no stdout JSON.

`scripts/queue-next` enforces the four takeability conditions:

1. It is open.
2. Of the five triage labels it carries exactly one, and that one is `ready-for-agent`.
3. It has no assignee.
4. It has no open blocker in the platform's native dependencies.

Only these four machine-readable facts decide. The body and comments are not
read for this: a `## Dependencies` section, a "waiting for" comment, or a
mention of another Issue neither adds an Issue nor removes one.

Order the takeable Issues by Issue number, ascending. Every Issue left out gets
the first of these reasons that applies:

- **not ready for an agent** — no triage label, or its one triage label is another;
- **inconsistent triage labels** — two or more of the five;
- **claimed** — it has an assignee (name the holders);
- **blocked** — it has an open blocker (name the blockers);
- **unknown state** — its labels or assignees were not read completely;
- **unknown dependency state** — its blockers were not read completely.

**Completeness.** A judgement about a whole set rests only on a read that shows
the set is whole:

- **The Issue list** is complete only when the tool shows the last page was
  read. Otherwise report the known takeable Issues as an incomplete list and say
  that its first entry may not be the lowest number. An incomplete list with no
  takeable Issue is reported as incomplete — never as "nothing can be taken".
- **An Issue's blockers** are complete only when the number returned equals the
  total the tool reports and every blocker has its open or closed state. Fewer
  returned than the total, a blocker without a state, or a failed read: read the
  rest, and when that is not possible leave the Issue out with an unknown
  dependency state. "No open blocker" — and "this blocker is absent", wherever
  the skill says it — is concluded only from a complete blocker list.
- **An Issue's labels** are complete only when every label was read (the number
  returned equals the total), or when the read answers for each of the five triage labels
  whether the Issue carries it. Otherwise read the rest, or leave the Issue out
  with an unknown state: an unread page can hide a second triage label.
- **An Issue's assignees** are complete only when the read covers every kind of
  account the platform can assign — accounts that are not users, such as bots,
  included — and the number returned equals the total. A field that returns only
  user accounts is not complete. Otherwise leave the Issue out with an unknown
  state.

### Step 6 — Report

Report the ordered list with each Issue's number, title, and URL, and say
whether the list is complete. With a complete list and nothing takeable, say
that no Issue can be taken and give the count for each reason. List the Issues
left out for inconsistent triage labels, an unknown state, or an unknown
dependency state by number, so someone can fix them. Nothing is claimed here:
taking an Issue is a separate request.

## Operation: claim

`claim` takes an Issue by assigning the acting account and reading the Issue
back. The acting account is the account the selected tool actually acts as
(`viewer.read`) — not the git author and not the model. Claim writes only its own
assignee: it changes no label, posts no comment, and never assigns or removes
anyone else. The assignee is the signal that the Issue is taken.

In Step 3 the tool must be able to read the acting account, read the Issue as
completely as "Operation: next" requires, and add and remove one assignee
without sending the whole assignee list ("Queue writes change one item at a
time"). A tool that can only replace the whole list is missing the operation,
decided before any write.

### Step 4 — Read the account and the Issue

Run `viewer.read` for the acting account, then `issue.read` for the Issue's
state, assignees, labels, and blockers, each judged complete by the
"Completeness" rules of "Operation: next".

### Step 5 — Decide whether it can be taken

Each stop below writes nothing and reports `not-takeable` with its reason,
except `already-claimed`:

- **Closed** — stop.
- **Another account is assigned** — a user, a bot, or any other assignable
  account: stop and name the holders. Do not join it or take it over.
- **Only the acting account is assigned** — `already-claimed`; nothing is
  written. It may be another session's claim, an earlier claim that was not
  confirmed, or a manual assignment; GitHub cannot tell them apart, so whether to
  continue is the user's decision.
- **An open blocker, or an unknown dependency state** — stop.
- **Assignees or labels not read completely** (unknown state) — stop.
- **Its triage label is not `ready-for-agent`, or it has none** — claim it anyway
  when the user named this Issue: a person may take a `ready-for-human` Issue.
  State the current triage label, or that it has none, in the result; an Issue
  without a triage label may be one whose create has not finished.

### Step 6 — Assign, then read back

Run `issue.assign` for the acting account. It is this session's first write for
the Issue — before any comment, label, branch, commit, or code change for it.
Then run `issue.read`, and decide only from this read-back:

- **Exactly the acting account** — `claimed`.
- **The acting account and someone else** — a collision. Run `issue.unassign`
  for the acting account only, then `issue.read`, and report `collision` with the
  other accounts and the withdrawal result. Start no work.
- **The acting account is not there** — `failed` (for example the account cannot
  be assigned). Start no work and do not send the assignment again.
- **The read-back cannot show every assignee, or it failed** — `unconfirmed`.

| Situation | Result | What may follow |
|---|---|---|
| The platform denies the assignment | `failed`, the denial reported | No other tool, no resend |
| The assignment times out or its result is unknown, or the read-back fails or is incomplete | `unconfirmed` | No work and no resend; run `issue.read` first. Reading only the acting account later is `already-claimed`, and the user decides |
| Collision, withdrawal read back | `collision`, `withdrawal=confirmed` | No work |
| Collision, withdrawal denied or unknown | `collision`, `withdrawal=failed` or `withdrawal=unconfirmed` | No work and no other tool; say the acting account may still be assigned, for the user to handle |

After a collision, claim does not take another Issue on its own; taking one is a
new request.

When the claim holds and the body has a `## Dependencies` section, quote that
section unchanged in the result for the claimer to check. It does not block the
claim; only native blockers do.

### With no Issue named

1. Run "Operation: next" (which evaluates via `scripts/queue-next`). When its
   list is incomplete (`list_complete` is `false`), stop and claim nothing: its
   first entry cannot be shown to be the lowest number.
2. On a complete list (`list_complete` is `true`), take the first Issue and run
   Steps 4 and 5 on a fresh read. Before writing, confirm again all four conditions
   of `next`, including that `ready-for-agent` is still its only triage label.
   An Issue that no longer meets them is skipped for the next one in the list —
   that is not a collision. Then Step 6.
3. When the list runs out, report that no Issue can be taken, with the counts
   `next` gives; nothing is written.

When the user named a specific Issue, skip this section and follow Steps 4–6 directly.

### Known limits

Checking and then assigning is not atomic: two accounts can assign themselves in
the same moment. The one that reads back first may see only itself and start;
the later one sees both and withdraws, so the earlier claim stands, which is the
right outcome. Only when each sees the other do both withdraw. Two sessions on
the same account cannot tell each other apart through the assignee; the user
arranges that one account does not run two sessions that pick Issues on their
own. There is no lock.

## Operation: release

`release` gives a claimed Issue back: first one comment that says where the work
stands, read back, then the acting account's own assignee removed and the Issue
read back. Labels and other assignees are not changed. The comment is a post, so
it ends with the attribution trailer.

It needs the Issue, the reason, and the user's authorization. In Step 3 the tool
must be able to read the acting account; read the Issue and every comment on it
to the last page, with each comment's author, identifier, and time; post and
read back one comment; remove one assignee without sending the whole list
("Queue writes change one item at a time"); and read the acting account's
assignment events on the Issue.

### Step 4 — Check the claim and set the boundary

Run `viewer.read` and `issue.read`. When the Issue's complete assignee list does
not include the acting account, stop: there is no claim to release, and nothing
is written.

Read all of the Issue's comments with `issue.read`, to the last page, and record
the identifier of the last one — or "none" — as this attempt's **boundary**.
Without a complete read there is no boundary: stop and report.

### Step 5 — Compose the comment

Write a `## Changes` / `## Next actions` comment following "Pause and transfer
summaries" and "Attribution trailer" in [SKILL.md](../SKILL.md): the current
progress, the confirmed decisions, the unfinished work, the reason the Issue is
given back, and Next actions, then the trailer. Keep the prepared text exactly;
a rerun compares it word for word.

### Step 6 — Post the comment and read it back

Run `issue.comment`, then `comment.read`, which returns the comment's parent
Issue, author, creation time, and text. Confirm that the comment is on this
Issue, by the acting account, and has the prepared text; keep its creation time
for the checks below. This is a read-back (`read-back`), not the returned-URL
level of a progress comment. When the read-back shows no author, keep the assignee and report the
comment as `unconfirmed`: neither the text nor the account the tool signed in
with stands in for the author. When it shows another author, keep the assignee:
that comment is not this release's.

### Step 7 — Remove the own assignee and read back

Only after the comment is confirmed, run `issue.unassign` for the acting account,
then `issue.read`. The read-back must show that the acting account is no longer
assigned, with the other assignees and every label as they were; someone
assigned in between stays.

### Partial results and reruns

The comment and the removal are reported separately, each `confirmed`,
`unconfirmed`, or `failed`.

| Situation | Report | On a rerun |
|---|---|---|
| The comment times out or its result is unknown | Comment `unconfirmed`; nothing removed | With the prepared text and the boundary still in this session: read every comment past the boundary, reuse one that qualifies, and post again only when all were read and none qualifies |
| Comment confirmed, removal denied or failed | The comment URL, removal `failed`, the Issue still held by the acting account | With the comment URL this same attempt reported: read it back to confirm it is on this Issue and by the acting account, confirm the same claim (below), then only remove |
| Removal sent, read-back failed | The comment URL, removal `unconfirmed` | Run `issue.read` first. The acting account gone: done, nothing resent. Still assigned: confirm the same claim (below) before sending the removal again |

**This release's comment.** An existing comment counts as this release's only
when it is on this Issue, by the acting account, and either
(a) its text equals the prepared text word for word and it lies after the boundary, or
(b) its URL is the one this same attempt reported — this session's own result, or
a URL the caller hands back together with that result.
Text alone is not enough: the same account may have used the same words when it
released the Issue last week, and that comment lies before the boundary. A URL
known only as "some earlier comment" is not (b).

**Posting again.** Post a second comment only after every comment past the
boundary was read, to the last page, and none qualifies. When the comments past
the boundary were not all read, when more than one qualifies, when the earlier
post may still be taking effect, or when the boundary is lost (another session
without the earlier result), remove nothing and post nothing: list the acting
account's recent comments on the Issue as candidates and report the uncertainty
or ask.

**The same claim.** A comment that qualifies is still not enough on a rerun: the
earlier removal may in fact have succeeded with only its read-back lost, and the
account may have been assigned again since. Before a rerun sends the removal,
run `issue.assign-history` for the acting account on this Issue and compare it
with the release comment's time:

- an unassignment of the acting account later than the comment — the earlier
  release completed. Report it as completed; a current assignment is a new claim
  and is left alone;
- every assignment and unassignment of the acting account earlier than the
  comment, and the acting account still assigned — the same claim: remove it;
- an event in the same second as the comment, or any event whose order against the comment cannot be established — times are kept only to
  the second, so an unassignment and a new assignment can share the comment's
  second — keep the assignee and report the removal as `unconfirmed`;
- events that cannot be read, or were not read completely — keep the assignee and
  report the removal as `unconfirmed`; never resend the removal on the strength
  of the old comment.

## Operation: triage

`triage` sets an Issue's triage state on the user's instruction. The user must
name the state — the label itself, or words whose meaning is clear, such as
"this one can go to an agent now". When the meaning is unclear, ask before any
write. An agent never decides on its own judgement to promote an Issue to
`ready-for-agent`, or to change any triage label it was not asked to change.

The five triage labels and the fixed description each is created with:

| Label | Description |
|---|---|
| `needs-triage` | Maintainer needs to evaluate this issue |
| `needs-info` | Waiting on reporter for more information |
| `ready-for-agent` | Fully specified, ready for an AFK agent |
| `ready-for-human` | Requires human implementation |
| `wontfix` | Will not be actioned |

Triage does not close the Issue — `wontfix` included; closing is `close` — and it
does not change assignees, state, body, or comments. Creating a missing triage
label is part of the triage authorization, not a separate question.

### Step 4 — Check the tool and read the Issue

In Step 3 the tool must be able to read the repository's labels, create a label,
add one label to an Issue, and remove one label from it, each without replacing
the whole set. A gap is handled before any write, by the tool order.

Run `issue.read`. When the Issue's only triage label is already the requested
one, write nothing and report that the state already holds.

### Step 5 — Make sure the label exists

Run `label.ensure` for the requested label: when the repository does not have
it, create it with the description in the table above and read it back; report
that it was created. An existing label is used as it is — its colour and
description are never changed. A refused creation stops the operation before
any Issue is written; it is not retried through another tool and not replaced
by text in a post.

### Step 6 — Add the new label, confirm, then remove the old ones

1. Run `issue.label` to add the requested label (one label, not the whole set),
   then `issue.read`. Continue only after this read shows the requested label on
   the Issue. When it does not, or the read fails, stop: remove nothing, and
   report the addition as `failed` or `unconfirmed`.
2. For each other triage label on the Issue, one at a time: run `issue.label` to
   remove it, then `issue.read`, and go on to the next only after the read shows
   the requested label still there and this one gone. A read that disagrees or
   fails stops here; the remaining removals are not sent.
3. The final read must show the requested label as the only triage label, with
   every non-triage label the Issue had before still there. A label someone else
   added in the meantime stays and is not a difference.

Adding before removing means that whatever step fails, the Issue still carries
its old triage label or two of them, and two triage labels make it untakeable
by `next` — never an Issue with no triage label that silently drops out of every
list. Old triage labels are removed only after the new one is confirmed.

### Partial results and reruns

Report each part separately: whether the repository label was created, whether
the requested label was added, and which old triage labels are still on the
Issue. A created repository label is kept even when a later step fails. A rerun
starts from `issue.read` of the current labels and does only the missing steps.

## Operation: block

`block` adds or removes one native blocked-by relationship: the blocked Issue
waits for its blocker to close. The native relationship is the only thing the
queue reads for "blocked". It can express only "wait until another Issue
closes"; a wait for a merge, a deployment, or an acceptance stays in the body's
`## Dependencies` section, which keeps stating every dependency with its release
condition. `block` never edits either Issue's body, labels, or assignees.

### Step 4 — Confirm before the first write

1. `tool.check` shows that the selected tool can add, remove, and read native
   dependencies. Only a gap found here moves the operation to the next tool in
   the order. When no tool has it, write nothing and report that the
   relationship was not recorded; the `## Dependencies` text stays as written.
2. Both Issues are fixed by their full identity — host, owner, repository, and
   number — and both can be read (`issue.read`).
3. Refuse, writing nothing: the blocked Issue and the blocker are the same Issue;
   or the blocker is on another host — a native relationship does not span hosts.

### Step 5 — Compare, write one relationship, read back

Run `issue.read` for the blocked Issue's complete blocker list (complete as
"Operation: next" defines it). Compare by host, owner, repository, and number:
an Issue with the same number in another repository is a different Issue. When
the relationship to add is already there, or the one to remove is already gone,
write nothing and report that it already holds.

Run `issue.block` to add, or `issue.unblock` to remove, that one relationship —
never a whole list. Then run `issue.read` for the complete blocker list again
and match it by full identity: the added blocker present, or the removed one
absent. When the list cannot be read completely, the result is `unconfirmed`.

### Write errors are write results

An error returned by a dependency write is that write's result, not a missing capability. A refusal — the platform says the relationship would form a
cycle, or permission is denied — is reported as a denial and stops. A `404` may
mean the endpoint is missing or the Issue was not found, and the two cannot be
told apart, so it is a failed write. Neither is resent through another tool;
"missing capability" is decided only in Step 4, before any write.
