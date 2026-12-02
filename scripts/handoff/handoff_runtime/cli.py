"""Dispatch handoff-<cmd> to its command; a HandoffError becomes "handoff-<cmd>: <message>" on stderr and exit 1."""
from __future__ import annotations

import sys
from typing import Callable, Dict, List

from . import HandoffError

# Command name (handoff-<name>) to its main(args) -> exit code.
COMMANDS: Dict[str, Callable[[List[str]], int]] = {}


def main(argv: List[str]) -> int:
    cmd = argv[0] if argv else ""
    run = COMMANDS.get(cmd)
    if run is None:
        print('handoff: unknown command "%s"' % cmd, file=sys.stderr)
        return 1
    try:
        return run(argv[1:])
    except HandoffError as e:
        print("handoff-%s: %s" % (cmd, e), file=sys.stderr)
        return 1
