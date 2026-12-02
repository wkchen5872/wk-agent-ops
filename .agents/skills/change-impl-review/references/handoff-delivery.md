# Deliver a handoff loop review

Save the report in the directory named in the instruction. Create the
directory if needed and write a new report for the round, for example
`<reviewer>-<change-id>-rNN.md`. Preserve existing reports.

After saving, use `agent-handoff` to run `handoff-write --role review` with
the verdict, reviewed `--head`, and saved `--report`. Use `verdict: pass`
when the report passes and lists tasks pending final acceptance. If saving
fails, write no review record. Give the error and complete report in the
reply.

The handoff hook routes the record. Use no PR or session messaging, even if
one was named in the instruction.
