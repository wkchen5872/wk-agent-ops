#!/usr/bin/env bash
# ai-notify-capability: handoff-events
# Transition forwarder (port-notify-hook-to-python); removed by remove-notify-sh-forwarder.
command -v python3 >/dev/null 2>&1 || exit 0
exec python3 "$(dirname "$0")/telegram-notify.py" "$@"
