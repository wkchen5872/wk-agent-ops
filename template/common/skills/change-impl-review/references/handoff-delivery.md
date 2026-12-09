# Deliver a handoff loop review

Keep the draft in memory until you have prepared the directory named in the
instruction. Write the report directly to a new file there, for example
`<reviewer>-<change-id>-rNN.md`. Preserve existing reports. Do not write any
part of the report elsewhere, including to a temporary file.

After saving, use `agent-handoff` to run `handoff-write --role review` with
the reviewed `--head`, the saved `--report`, a one-sentence `--note`, and the
verdict as `--status`: `pass` is `--status done`, `changes-required` is
`--status failure`, `blocked` is `--status blocked`. The report keeps the
verdict itself. Use `--status done` when the report passes and lists tasks
pending final acceptance. If directory
preparation or saving fails, write no review record. Give the concrete error
and the complete report in the reply only.

The handoff hook routes the record. Use no PR or session messaging, even if
one was named in the instruction.
