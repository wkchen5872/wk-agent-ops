# Publish a saved local report

Creating a PR never publishes a
saved report. When the user later asks to post one, read the report and the
confirmed PR, then compare: recompute the snapshot's fingerprints at the PR
head for the same paths (`git show <head>:<path>`), and look for anything the
PR adds beyond them. A matching name or branch proves nothing.

- **Same content** — post through `repo-pr reply` and read it back, keeping
  the original review-id and findings, with `reviewed-head` set to the PR head
  and the original baseline and snapshot digest stated as what was actually
  reviewed. The trailer is the posting session's (`repo-pr`'s shared frame); when a
  session other than the original reviewer posts, it names the saved report as its
  source — a link when it was published, otherwise a local-only record — instead of
  naming an original author.
- **Different content** — name the difference. A verdict for the current head
  needs a new round, with the original finding IDs carried forward;
  a local result never inherits to a different head. Only an explicit request to post
  the historical report posts it, labeled with its original scope and
  snapshot — its `reviewed-head` names the local baseline and says it is not
  the PR head — and never as the current head's verdict.
- **Snapshot unavailable or not comparable** — report the limit; the old report
  does not attest the current head.
