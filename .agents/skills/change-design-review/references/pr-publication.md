# Publish to the specified PR

Use this procedure outside handoff loops, after the report is ready. The
expected-head mismatch procedure ends before publication. Record the source
of the posting Skill apart from reviewed content, with its commit when known
and file fingerprints for an uncommitted source.

Invoking this review with a pull request authorizes posting the report for any verdict — `pass`,
`changes-required` or `blocked` — through `repo-pr reply`, using `gh` or a
configured GitHub MCP after its own target and operation checks. Before
posting, read the PR head again: if it moved, keep the report bound to the
reviewed head and mark it **stale** — a note, not a fourth verdict — saying the
new head needs its own round. After posting, read back the repository,
parent PR, reviewed head, Review-ID, and complete comment. Record its URL.
A denial, timeout, or failed readback is a failed or unconfirmed delivery.
Return the complete report in the current reply. Do not resend or change
channels in this round.

When no receiving session is specified, include this transferable message in
the reply. If a receiving session is specified, report its actual delivery
result using the file and session delivery procedure.

```text
PR: <URL>
Report: <report URL>
Reviewed head: <SHA>
Findings: <Finding IDs or none>
Next: <next action and owner>
Delivery: <delivery result>
```
