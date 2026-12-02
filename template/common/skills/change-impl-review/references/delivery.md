# Deliver to a file or session

- Work Item or file path. Write the report at the requested location without
  overwriting another reviewer's report. If the directory is absent, create
  it and write only the report. A requested path is the report destination,
  without additional Work Item files.
- Session. Send the result using the given identifier exactly, through a tool
  that accepts that kind of identifier and resolves it to one session.
  Record "sent" separately from proof it was read or that a repair started.
- Several destinations. Deliver to each one and report each result separately.
- Failure. State the concrete cause, such as an unresolved identifier, denial,
  timeout, or failed readback. Keep the technical verdict and return the
  complete report in the reply. Do not resend or substitute another destination.
