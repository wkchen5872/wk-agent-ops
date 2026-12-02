import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr

from handoff_runtime import HandoffError, cli

RUNTIME = os.path.dirname(os.path.dirname(os.path.abspath(cli.__file__)))
# How handoff-shim starts the runtime (design D3): only the runtime directory is put on sys.path.
SHIM_BOOT = "import sys; sys.path.insert(0, sys.argv[1]); from handoff_runtime.cli import main; sys.exit(main(sys.argv[2:]))"


class CliTest(unittest.TestCase):
    def run_main(self, argv):
        err = io.StringIO()
        with redirect_stderr(err):
            rc = cli.main(argv)
        return rc, err.getvalue()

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
            with open(os.path.join(d, "json.py"), "w") as f:
                f.write("raise SystemExit('planted json.py was imported')\n")
            # Without -I the planted module does shadow json, so the case below can fail.
            plain = subprocess.run([sys.executable, "-B", "-c", "import json"], cwd=d, capture_output=True, text=True)
            self.assertIn("planted json.py was imported", plain.stderr)
            # The runtime does not import json on this path yet, so the case imports it before the shim's code.
            shim = subprocess.run(["python3", "-I", "-B", "-c", "import json; " + SHIM_BOOT, RUNTIME, "nosuch"],
                                  cwd=d, capture_output=True, text=True)
            self.assertEqual((shim.returncode, shim.stderr), (1, 'handoff: unknown command "nosuch"\n'))
            self.assertEqual(os.listdir(d), ["json.py"])


if __name__ == "__main__":
    unittest.main()
