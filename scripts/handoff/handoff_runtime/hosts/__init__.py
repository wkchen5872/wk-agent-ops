"""Session hosts, picked by a role template's host. Each module's check(kv, templates, roles, main) gives
handoff-doctor's host lines once its command was found; open, message, exists and close come with the commands
that use them."""
from __future__ import annotations

from . import herdr, herdr_app, xirp

HOSTS = {"xirp": xirp, "herdr": herdr, "herdr-app": herdr_app}
