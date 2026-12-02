"""What only Pi roles need. A Pi role declares provider and billing; every check fails closed."""
from __future__ import annotations

from typing import TYPE_CHECKING

from . import HandoffError

if TYPE_CHECKING:
    from .model import RoleTemplate

EFFORTS = ("off", "minimal", "low", "medium", "high", "xhigh", "max")


def check_template(t: RoleTemplate, sec: str) -> None:
    """Pi's template rules (the pi branch of ho_harness_template_check)."""
    if t.billing not in ("subscription", "api"):
        raise HandoffError("%s template billing must be subscription or api, got '%s'" % (sec, t.billing))
    # A substring test on the space-joined list, as bash checked it (so "low medium" passes).
    if " %s " % t.effort not in " %s " % " ".join(EFFORTS):
        raise HandoffError("%s template effort must be one of %s for Pi, got '%s'" % (sec, ", ".join(EFFORTS), t.effort))
    if "/" in t.model:
        raise HandoffError("%s template model must be the model ID without a provider/ prefix, got '%s'" % (sec, t.model))
