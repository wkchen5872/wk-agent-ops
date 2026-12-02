# Compare evidence on a re-review

Read the previous report named by the request, or the previous round in this
conversation, and the author's per-finding replies. Identify the previously
reviewed A and the fixed B. Compare actual contents to locate affected
behaviour, including changes to agent instructions. Use paths, rename
detection, and diff statistics to find changes. Compare what each check reads:
implementation, tests, configuration, dependencies, commands, and execution
conditions. For an archive move, match the old and new artifacts and check
whether the path change affects the check.

Recheck each finding and the behaviour it affects on B before marking it
Resolved. Keep its original ID. Use first-round methods for changed behaviour
and when evidence is missing or cannot be compared. If an agent instruction
changed affected behaviour, use a real session with B's installed rule as the
[checklist](checklist.md) requires.

After completeness passes, run every per-revision check on B. For other
checks, carry forward the prior result when comparison establishes that it
still applies. Bind the new verdict to B. In Verification, name A, B, the
result and comparison basis of each reused check, and the fresh evidence.
