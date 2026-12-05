"""Dispatch handoff-<cmd> to its command; a HandoffError becomes "handoff-<cmd>: <message>" on stderr and exit 1."""
from __future__ import annotations

import sys
from typing import Callable, Dict, List

from . import HandoffError
from .commands import cleanup, doctor, finish, pi_trust, role, route, start, write

# Command name (handoff-<name>) to its main(args) -> exit code.
COMMANDS: Dict[str, Callable[[List[str]], int]] = {"cleanup": cleanup.main, "doctor": doctor.main, "finish": finish.main,
                                                   "pi-trust": pi_trust.main, "role": role.main,
                                                   "route": route.main, "start": start.main,
                                                   "write": write.main}


def main(argv: List[str]) -> int:
    cmd = argv[0] if argv else ""
    run = COMMANDS.get(cmd)
    if run is None:
        print('handoff: unknown command "%s"' % cmd, file=sys.stderr)
        return 1
    # Line by line, so stdout keeps its order with stderr and with the output of the CLIs a command passes on.
    sys.stdout.reconfigure(line_buffering=True)
    try:
        return run(argv[1:])
    except HandoffError as e:
        print("handoff-%s: %s" % (cmd, e), file=sys.stderr)
        return 1
