"""Fake notification hook: records each call on one line in $FAKE_XIRP_DIR/notified
(handoff events also in handoff.jsonl). Exits with $FAKE_NOTIFY_RC (default 0)."""
import os
import sys

payload = sys.stdin.read().rstrip("\n")
event = sys.argv[1] if len(sys.argv) > 1 else ""
calls = os.environ["FAKE_XIRP_DIR"]
with open(calls + "/notified", "a", encoding="utf-8") as f:
    f.write("event=%s action_required=%s %s\n" % (event, os.environ.get("NOTIFY_ACTION_REQUIRED") or "unset", payload))
if event == "handoff":
    with open(calls + "/handoff.jsonl", "a", encoding="utf-8") as f:
        f.write(payload + "\n")
sys.exit(int(os.environ.get("FAKE_NOTIFY_RC") or 0))
