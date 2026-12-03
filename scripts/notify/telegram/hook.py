#!/usr/bin/env python3
"""Telegram notification hook for AI CLIs.

Deployed to ~/.config/ai-notify/hooks/telegram-notify.py with notify_runtime/ beside it.
Called with: $1 = provider event type, $2 = tool name (optional), JSON on stdin.
Always exits 0, so it never blocks the calling AI CLI.
"""

import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
# Deployed, the package sits beside this file; in the source tree it is one level up.
sys.path.insert(0, HERE if os.path.isdir(os.path.join(HERE, "notify_runtime")) else os.path.dirname(HERE))

from notify_runtime.hook import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.path.abspath(__file__)))
