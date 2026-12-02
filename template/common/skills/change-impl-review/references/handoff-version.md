# Fix the version for a handoff loop round

Use the round and handed-over commit in the instruction. The existence or
contents of `.agent-handoff/` do not determine whether this is a loop round.
Check that the worktree's `HEAD` equals the handed-over SHA and that it has no
uncommitted non-ignored changes. If either check fails, stop with `blocked`
and record both SHAs or the dirty paths. Use the handed-over commit as the
reviewed version. Compute no fingerprint of its diff or tree.

Never query, read, or post to a PR, including when the instruction names one.
Say in the report that no PR was used. When the instruction supplies the
previous report, use the [re-review procedure](re-review.md). When the
instruction says the previous report is unavailable, use first-round methods
and record that fact.
