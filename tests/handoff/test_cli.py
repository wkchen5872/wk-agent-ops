import io
import runpy
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import handoffcases as handoffcases
from handoff_runtime import HandoffError, change_from_arg, cli

class CliTest(unittest.TestCase):
    def test_entry_rejects_python_38_before_loading_runtime(self):
        required = "Python 3.9 or later is required as python3 (found python3 3.8.0)\n"
        for command, code, stdout, stderr in (
            ("route", 0, "", ""),
            ("pi-trust", 1, "", ""),
            ("cleanup", 1, "", "handoff-cleanup: " + required),
            ("start", 1, "", "handoff-start: fail base " + required),
            ("role", 1, "", "handoff-role: fail base " + required),
            ("finish", 1, "", "handoff-finish: fail base " + required),
            ("doctor", 1, "fail base " + required, ""),
        ):
            with self.subTest(command=command):
                entry = str(handoffcases.entry(command))
                out, err = io.StringIO(), io.StringIO()
                with patch.object(sys, "version_info", (3, 8, 0)), patch.object(sys, "argv", [entry]):
                    with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exited:
                        runpy.run_path(entry, run_name="__main__")
                self.assertEqual((exited.exception.code, out.getvalue(), err.getvalue()), (code, stdout, stderr))

    def run_main(self, argv):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli.main(argv)
        return rc, err.getvalue()

    def test_change_from_arg(self):
        self.assertEqual(change_from_arg("add-export"), "add-export")
        self.assertEqual(change_from_arg("feature/add-export"), "add-export")
        for arg in ("fix/add-export", "feature/a/b"):
            with self.subTest(arg=arg), self.assertRaises(HandoffError):
                change_from_arg(arg)

    def test_unknown_command(self):
        """cli: an unknown command prints an error and exits 1"""
        self.assertEqual(self.run_main(["nosuch", "x"]), (1, 'handoff: unknown command "nosuch"\n'))

    def test_handoff_error(self):
        """cli: a HandoffError prints handoff-<cmd>: <message> and exits 1"""
        def boom(args):
            raise HandoffError("change %s has no loop" % args[0])

        cli.COMMANDS["boom"] = boom
        try:
            self.assertEqual(self.run_main(["boom", "add-export"]), (1, "handoff-boom: change add-export has no loop\n"))
        finally:
            del cli.COMMANDS["boom"]

    def test_isolated_from_working_directory(self):
        """cli: run as the shim runs it, a json.py in the working directory is not imported"""
        with tempfile.TemporaryDirectory() as d:
            with (Path(d) / "json.py").open("w") as f:
                f.write("raise SystemExit('planted json.py was imported')\n")
            # Without -I the planted module does shadow json, so the case below can fail.
            plain = subprocess.run([sys.executable, "-B", "-c", "import json"], cwd=d, capture_output=True, text=True)
            self.assertIn("planted json.py was imported", plain.stderr)
            shim = subprocess.run([sys.executable, handoffcases.entry("start"), "--help"],
                                  cwd=d, capture_output=True, text=True)
            self.assertEqual((shim.returncode, shim.stderr), (0, ""))
            self.assertIn("handoff-start", shim.stdout)
            self.assertEqual(list(Path(d).iterdir()), [Path(d) / "json.py"])


if __name__ == "__main__":
    unittest.main()
