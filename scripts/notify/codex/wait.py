#!/usr/bin/env python3
"""Codex wait checker entry; deployed as ~/.config/ai-notify/hooks/codex-wait.py.

The checker itself is notify_runtime.codex_wait, deployed beside this file.
"""

import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
# Deployed, the package sits beside this file; in the source tree it is one level up.
sys.path.insert(0, HERE if os.path.isdir(os.path.join(HERE, "notify_runtime")) else os.path.dirname(HERE))

from notify_runtime.codex_wait import main  # noqa: E402

if __name__ == "__main__":
    main(os.path.abspath(__file__))
