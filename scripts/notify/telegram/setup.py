#!/usr/bin/env python3
"""Install, update, or uninstall Telegram notifications."""

import sys

if sys.version_info < (3, 9):
    sys.stderr.write("需要 Python 3.9 以上（目前為 %d.%d.%d）\n" % tuple(sys.version_info[:3]))
    sys.exit(1)

import os

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from notify_runtime.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
