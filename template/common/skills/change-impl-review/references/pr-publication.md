# Publish to the specified PR

Use this procedure outside handoff loops, after the report is ready. The
expected-head mismatch procedure ends before publication. Record the source
of the posting Skill apart from reviewed content, with its commit when known
and file fingerprints for an uncommitted source.

Invoking this review with a
pull request authorizes posting the report for any verdict — `pass`,
`changes-required` or `blocked` — through `repo-pr reply`, using `gh` or a
configured GitHub MCP after its own target and operation checks. Before
posting, read the PR head again: if it moved, keep the report bound to the
reviewed head and mark it **stale** — a note, not a fourth verdict — saying the
new head needs its own round. After posting, **回讀** the stored comment:
parent PR, repository, reviewed head, Review-ID and full content, and note its
URL. Only a match is a confirmed publication. A denial, a timeout, or a failed
or mismatched readback is recorded as publication 「可能已發布／尚未確認」 or
failed — separately from the technical verdict — and reconciled by listing the
PR's comments before any retry; it is never resent blindly, never sent through
another tool after a denial, and never written to an unspecified location as a
substitute. A posted pass never notifies anyone to fix anything.

**Delegated PR reply.** The reply may be delegated to the `repo-pr-agent`
within this round. Pass the full repository and PR target, the report, the
Review-ID, and the reviewed version. The reply ends with the posting agent's
own trailer. The reply counts as a
published review only when the agent reports both `confirmed` and `read-back`.

Use a platform APPROVE or REQUEST_CHANGES only on a separate explicit request
when the account may; an Agent verdict is not a platform approval, and a posted
`pass` says so.

If the request names no session to receive the result, return a transferable
message. Report the actual delivery outcome if a session was named.

```text
PR: <URL>
Report: <report URL>
Reviewed head: <SHA>
Findings: <Finding IDs or none>
Next: <next action and owner>
Delivery: <delivery result>
```
