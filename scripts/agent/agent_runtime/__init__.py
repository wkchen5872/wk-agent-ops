"""Agent tooling shared by agent-start and the handoff runtime: running CLIs, Git queries and agent command lines."""


class AgentError(Exception):
    """A failure the user sees: the message is printed as it is."""
