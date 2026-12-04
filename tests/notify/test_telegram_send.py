"""Telegram delivery through a fake curl: accepted, rejected, and curl failure."""
import json
import os
import sys
from pathlib import Path
import tempfile
import textwrap
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
sys.path.insert(0, str(ROOT))
from notify_runtime import hook  # noqa: E402

TOKEN = "123:fixture-token"


class SendTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        bin_dir = self.folder / "bin"
        bin_dir.mkdir()
        curl = bin_dir / "curl"
        curl.write_text("#!" + sys.executable + "\n" + textwrap.dedent("""
            import json, os, sys
            folder = os.environ["FIXTURE_DIR"]
            with open(os.path.join(folder, "calls"), "a") as f:
                f.write(json.dumps({"argv": sys.argv[1:], "stdin": sys.stdin.read()}) + "\\n")
            sys.stdout.write(open(os.path.join(folder, "reply")).read())
            sys.exit(int(open(os.path.join(folder, "code")).read()))
        """))
        curl.chmod(0o755)
        patch = mock.patch.dict(os.environ, {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                                             "FIXTURE_DIR": str(self.folder), "HOME": str(self.folder)})
        patch.start()
        self.addCleanup(patch.stop)
        self.state = self.folder / "state"

    def send(self, reply, code):
        (self.folder / "reply").write_text(reply)
        (self.folder / "code").write_text(str(code))
        notice = hook.Notice(values={"tool": "Codex", "project": "p"}, data_dir=str(ROOT / "telegram"),
                             token=TOKEN, chat_id="42", delivery_log=True, state_dir=str(self.state),
                             event_key="codex-stop")
        notice.deliver("completion")
        return (self.state / "deliveries.log").read_text().splitlines()[-1]

    def test_three_outcomes_are_logged_apart(self):
        self.assertRegex(self.send('{"ok":true,"result":{"message_id":77}}', 0),
                         r"event=codex-stop template=completion ok=true message_id=77$")
        self.assertRegex(self.send('{"ok":false,"description":"Bad Request"}', 0),
                         r"template=completion ok=false message_id=-$")
        self.assertRegex(self.send("", 28), r"template=completion ok=false message_id=-$")
        self.assertEqual(0o600, (self.state / "deliveries.log").stat().st_mode & 0o777)

    def test_curl_arguments_keep_credentials_on_stdin(self):
        self.send('{"ok":true,"result":{"message_id":1}}', 0)
        call = json.loads((self.folder / "calls").read_text().splitlines()[-1])
        argv = call["argv"]
        self.assertEqual(["--silent", "--max-time", "4", "-X", "POST", "--config", "-",
                          "-d", "parse_mode=Markdown"], argv[:9])
        self.assertTrue(argv[-1].startswith("text=🟢 **Task Complete**"))
        self.assertNotIn(TOKEN, " ".join(argv))
        self.assertEqual(f'url = "https://api.telegram.org/bot{TOKEN}/sendMessage"\ndata = "chat_id=42"\n',
                         call["stdin"])

    def test_invalid_credentials_never_call_curl(self):
        notice = hook.Notice(data_dir=str(ROOT / "telegram"), token="bad token", chat_id="42",
                             delivery_log=True, state_dir=str(self.state))
        notice.deliver("completion")
        self.assertFalse((self.folder / "calls").exists())
        self.assertFalse((self.state / "deliveries.log").exists())


if __name__ == "__main__":
    unittest.main()
