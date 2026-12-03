from __future__ import annotations

from contextlib import redirect_stderr
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SETUP = Path(__file__).resolve().parents[1] / "telegram" / "setup.py"


class SetupEntryTest(unittest.TestCase):
    def test_old_python_exits_before_import_or_writes(self):
        stderr = io.StringIO()
        before = set(SETUP.parents[1].rglob("*"))
        with tempfile.TemporaryDirectory() as home:
            with patch.dict(os.environ, HOME=home), patch.object(sys, "version_info", (3, 8, 0)):
                with patch.object(sys, "argv", [str(SETUP), "install"]), redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as result:
                        runpy.run_path(str(SETUP), run_name="__main__")
            self.assertEqual(result.exception.code, 1)
            self.assertEqual(list(Path(home).iterdir()), [])
        self.assertIn("需要 Python 3.9 以上（目前為 3.8.0）", stderr.getvalue())
        self.assertEqual(set(SETUP.parents[1].rglob("*")), before)

    def test_unknown_subcommand_prints_usage(self):
        result = subprocess.run([sys.executable, str(SETUP), "unknown"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stderr)
