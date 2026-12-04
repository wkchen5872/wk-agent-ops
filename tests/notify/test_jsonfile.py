from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "notify"))

from notify_runtime.jsonfile import BackupRun, Settings, atomic_write


class JsonFileTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.path = self.root / "hooks.json"
        self.backups = self.root / "backups"
        self.run_backup = BackupRun(self.backups)

    def test_preserves_mode_and_applies_umask_to_new_files(self):
        umask = os.umask(0o027)
        self.addCleanup(os.umask, umask)
        settings = Settings.read(self.path)
        settings.data["keep"] = True
        settings.save(self.run_backup)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o640)
        self.assertFalse(self.backups.exists())
        self.path.chmod(0o604)
        settings = Settings.read(self.path)
        settings.data["again"] = True
        settings.save(self.run_backup)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o604)

    def test_backup_is_first_content_and_private(self):
        self.path.write_bytes(b'{"original": true}')
        for change in (1, 2):
            settings = Settings.read(self.path)
            settings.data["change"] = change
            settings.save(self.run_backup)
        backup, = self.run_backup.path.iterdir()
        self.assertEqual(backup.name, str(self.path).replace("/", "_"))
        self.assertEqual(backup.read_bytes(), b'{"original": true}')
        self.assertEqual(stat.S_IMODE(self.run_backup.path.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)

    def test_failed_backup_leaves_old_runs_and_no_empty_run(self):
        original = b'{"original": true}'
        self.path.write_bytes(original)
        self.backups.mkdir()
        old_runs = [self.backups / f"20200101-0000{i:02}-42" for i in range(10)]
        for old in old_runs:
            old.mkdir()
            (old / "saved").write_bytes(original)
        settings = Settings.read(self.path)
        settings.data["change"] = True
        actual_writer = atomic_write

        def fail_in_backups(path, content, mode):
            if self.backups in path.parents:
                raise PermissionError("backup directory is unwritable")
            actual_writer(path, content, mode)

        with patch("notify_runtime.jsonfile.atomic_write", side_effect=fail_in_backups):
            with self.assertRaisesRegex(OSError, "backup failed"):
                settings.save(self.run_backup)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(set(self.backups.iterdir()), set(old_runs))
        for old in old_runs:
            self.assertEqual((old / "saved").read_bytes(), original)

    def test_no_change_keeps_original_bytes_without_a_backup(self):
        original = b'{ "original":true }'
        self.path.write_bytes(original)
        Settings.read(self.path).save(self.run_backup)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse(self.backups.exists())

    def test_eleventh_successful_backup_prunes_oldest_run(self):
        self.path.write_bytes(b"{}")
        self.backups.mkdir()
        old_runs = [self.backups / f"20200101-0000{i:02}-42" for i in range(10)]
        for old in old_runs:
            old.mkdir()
        settings = Settings.read(self.path)
        settings.data["change"] = 1
        settings.save(self.run_backup)
        self.assertEqual(
            set(self.backups.iterdir()), {*old_runs[1:], self.run_backup.path}
        )

    def test_output_matches_jq_on_documented_fixture(self):
        original = (
            '{"text":"設置","count":15,"negative":-3,"flag":true,'
            '"nested":{"list":[null,false,{"command":"other"}]}}'
        )
        self.path.write_text(original, encoding="utf-8")
        settings = Settings.read(self.path)
        settings.data["added"] = True
        settings.save(self.run_backup)
        expected = subprocess.run(
            ["jq", ".added = true"], input=original.encode(), capture_output=True, check=True
        ).stdout
        self.assertEqual(self.path.read_bytes(), expected)

    def test_round_trip_ordinary_numbers_keep_their_values(self):
        original = b'{"numbers":[15,-3,0.25,1.50]}'
        self.path.write_bytes(original)
        settings = Settings.read(self.path)
        settings.data["changed"] = True
        settings.save(self.run_backup)
        self.assertEqual(
            json.loads(self.path.read_bytes())["numbers"], json.loads(original)["numbers"]
        )
