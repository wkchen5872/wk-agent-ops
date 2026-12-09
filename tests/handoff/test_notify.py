"""Which notification hook handoff runs, and how (remove-notify-sh-forwarder design D2).

A temporary HOME holds fake hooks that record each call (which hook, interpreter, arguments, stdin) to a log.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import handoffcases as handoffcases
from handoff_runtime import notify

FAKE_PY = '''import json, os, sys
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "calls"), "a") as f:
    f.write(json.dumps({"hook": os.path.basename(__file__), "exe": sys.executable, "argv": sys.argv[1:],
                        "stdin": sys.stdin.read()}) + "\\n")
'''
FAKE_SH = '''#!/usr/bin/env bash
jq -cn --arg hook "$(basename "$0")" --arg stdin "$(cat)" '{hook:$hook, argv:$ARGS.positional, stdin:$stdin}' \\
  --args "$@" >> "$(dirname "$0")/calls"
'''
MARKER = "# ai-notify-capability: handoff-events"  # what the transition shell hook declared
CTX = {"change": "add-export", "cwd": "/tmp/p", "round": 1}


class NotifierChoice(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.hooks = os.path.join(self.home, ".config/ai-notify/hooks")
        os.makedirs(self.hooks)
        env = {k: v for k, v in os.environ.items() if k != "HANDOFF_NOTIFY"}
        env["HOME"] = self.home
        patcher = mock.patch.dict(os.environ, env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.home)

    def hook(self, name, body, directory=None):
        path = os.path.join(directory or self.hooks, name)
        with open(path, "w") as f:
            f.write(body)
        return path

    def calls(self, directory=None):
        try:
            with open(os.path.join(directory or self.hooks, "calls")) as f:
                return [json.loads(line) for line in f]
        except FileNotFoundError:
            return []

    def send(self, kind):
        with mock.patch("sys.stdout"):
            notify.notify(CTX, kind, "review", "detail-" + kind)

    def assert_handoff_events(self, calls, hook):
        self.assertEqual([c["hook"] for c in calls], [hook, hook])
        for c, kind in zip(calls, ("next", "attention")):
            self.assertEqual(c["exe"], sys.executable)
            self.assertEqual(c["argv"], ["handoff"])
            self.assertEqual(json.loads(c["stdin"]), dict(CTX, stage="", target="", kind=kind, next="review",
                                                          detail="detail-" + kind))

    def test_only_py(self):
        """only telegram-notify.py: implement and attention run it with this Python as handoff events"""
        self.hook("telegram-notify.py", FAKE_PY)
        self.send("next")
        self.send("attention")
        self.assert_handoff_events(self.calls(), "telegram-notify.py")

    def test_both(self):
        """both hooks installed: only telegram-notify.py runs"""
        self.hook("telegram-notify.py", FAKE_PY)
        self.hook("telegram-notify.sh", FAKE_SH)
        self.send("next")
        self.send("attention")
        self.assert_handoff_events(self.calls(), "telegram-notify.py")

    def test_only_unmarked_sh(self):
        """only an old unmarked telegram-notify.sh: it is not run and nothing is sent"""
        self.hook("telegram-notify.sh", FAKE_SH)
        self.send("next")
        self.send("attention")
        self.assertEqual(self.calls(), [])

    def test_only_marked_sh(self):
        """only a telegram-notify.sh that declares handoff events: it is not run and nothing is sent"""
        self.hook("telegram-notify.sh", MARKER + "\n" + FAKE_SH)
        self.send("next")
        self.send("attention")
        self.assertEqual(self.calls(), [])

    def test_none(self):
        """no hook installed: nothing is sent"""
        self.send("next")
        self.send("attention")
        self.assertEqual(os.listdir(self.hooks), [])

    def test_override_py(self):
        """HANDOFF_NOTIFY naming a .py hook runs it with this Python as handoff events"""
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other)
        os.environ["HANDOFF_NOTIFY"] = self.hook("custom.py", FAKE_PY, other)
        self.send("next")
        self.send("attention")
        self.assert_handoff_events(self.calls(other), "custom.py")

    def test_override_wins(self):
        """HANDOFF_NOTIFY naming a .py hook wins over the installed telegram-notify.py"""
        other = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, other)
        self.hook("telegram-notify.py", FAKE_PY)
        os.environ["HANDOFF_NOTIFY"] = self.hook("custom.py", FAKE_PY, other)
        self.send("next")
        self.assertEqual(self.calls(), [])
        self.assertEqual([(c["hook"], c["argv"]) for c in self.calls(other)], [("custom.py", ["handoff"])])


if __name__ == "__main__":
    unittest.main()
