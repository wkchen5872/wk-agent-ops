"""The agent handoff runtime. Entry points reach it through the handoff-shim (cli.main)."""


class HandoffError(Exception):
    """A failure the user sees: the message is printed as it is, so its text is part of the contract."""
