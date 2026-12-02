"""handoff-pi-trust <dir>: the Pi trigger's trust check. Exit 0 only when pi.trusts_worktree(dir); anything else
exits 1 and Pi decides as usual. Never writes trust.json."""
from __future__ import annotations

from typing import List

from .. import pi


def main(args: List[str]) -> int:
    return 0 if args and args[0] and pi.trusts_worktree(args[0]) else 1
