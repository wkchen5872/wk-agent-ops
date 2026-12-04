"""The Python delayed authorization check with short delays: verdicts, wait identity, timing."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

ROOT = Path(__file__).resolve().parents[2] / "scripts" / "notify"
sys.path.insert(0, str(ROOT))
from notify_runtime import authwait  # noqa: E402

SESSION = "abcdef12-3456-7890-abcd-ef1234567890"
CONFIRMED = "Waiting for Your Approval"
UNCONFIRMED = "may be waiting for approval, but this could not be confirmed"


def tool_use(call_id, name="Bash"):
    return json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-5", "content": [
        {"type": "tool_use", "id": call_id, "name": name, "input": {"command": "PRIVATE"}}]}}) + "\n"


def tool_result(call_id):
    return json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": call_id}]}}) + "\n"


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.state = self.home / ".config/ai-notify/state"
        self.record = self.home / "transcript.jsonl"
        self.record.write_text(tool_use("toolu_A"))
        self.sent = []

    def deliver(self, template, request_tool, at):
        self.sent.append((template, request_tool, at))

    def check(self, call_id="toolu_A", delay=1, record=None):
        return authwait.Check("claude", str(self.state / "claude-s.pending"), call_id, delay,
                              str(record or self.record))

    def begin(self, check, label="Bash"):
        authwait.start(check, bool(check.id), label, 600, dry_run=False, deliver=self.deliver, spawn=lambda: None)

    def marker(self):
        return authwait.read(self.state / "claude-s.pending")


class CheckTests(Fixture):
    def test_resolved_within_the_delay_sends_nothing(self):
        check = self.check()
        self.begin(check)
        with self.record.open("a") as stream:
            stream.write(tool_result("toolu_A"))
        authwait.run_check(check, self.deliver)
        self.assertEqual([], self.sent)
        self.assertIsNone(self.marker())

    def test_still_pending_sends_one_authorization(self):
        check = self.check()
        self.begin(check)
        authwait.run_check(check, self.deliver)
        self.assertEqual(["authorization"], [s[0] for s in self.sent])
        self.assertGreater(self.marker().notified, 0)
        authwait.run_check(check, self.deliver)
        self.assertEqual(1, len(self.sent), "a notified wait is not sent again")

    def test_unreadable_record_sends_one_unconfirmed_notice(self):
        check = self.check(record=self.home / "missing.jsonl")
        self.begin(check)
        authwait.run_check(check, self.deliver)
        self.assertEqual(["authorization-unconfirmed"], [s[0] for s in self.sent])

    def test_an_old_check_never_acts_on_a_replaced_wait(self):
        check = self.check()
        self.begin(check)
        authwait.write(self.state / "claude-s.pending", authwait.Wait("toolu_B", "1", 1, 0, "Edit"))
        authwait.run_check(check, self.deliver)
        self.assertEqual([], self.sent)
        self.assertEqual("toolu_B", self.marker().id)

    def test_notice_takes_its_time_at_sending_and_the_tool_from_the_marker(self):
        check = self.check(delay=2)
        self.begin(check, label="Bash")
        wait = self.marker()
        authwait.write(self.state / "claude-s.pending",
                       authwait.Wait(wait.id, wait.ided, wait.started, 0, "Edit"))
        authwait.run_check(check, self.deliver)
        (template, request_tool, at), = self.sent
        self.assertEqual(("authorization", "Edit"), (template, request_tool))
        self.assertGreaterEqual(at, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 1)))
        self.assertGreater(at, time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(wait.started)))

    def test_delay_zero_decides_before_returning(self):
        check = self.check(delay=0)
        self.begin(check)
        self.assertEqual([("authorization", "Bash", None)], self.sent)


class HookTests(Fixture):
    def setUp(self):
        super().setUp()
        self.config = self.home / ".config/ai-notify/config"
        self.config.parent.mkdir(parents=True)
        bin_dir = self.home / "bin"
        bin_dir.mkdir()
        curl = bin_dir / "curl"
        curl.write_text("#!" + sys.executable + "\n" + textwrap.dedent("""
            import json, os, sys
            text = next((a[5:] for a in sys.argv if a.startswith('text=')), '')
            with open(os.path.join(os.environ['HOME'], 'messages'), 'a') as f:
                f.write(json.dumps({'text': text, 'stdin': sys.stdin.read()}) + '\\n')
        """))
        curl.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("NOTIFY_", "TELEGRAM_", "CLAUDE_", "GITHUB_COPILOT_"))}
        # Apple's python3 caches bytecode under $HOME; a hook still exiting would write into the home being removed.
        self.env.update(HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1", PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        # Run the hook through a link in this test's home, so cleanup stops only this test's background checks
        # and never those of a test running in parallel.
        (self.home / "notify").symlink_to(ROOT)
        self.hook = self.home / "notify/telegram/hook.py"
        self.addCleanup(lambda: subprocess.run(["pkill", "-f", f"{self.hook} --auth-check"], capture_output=True))

    def prompt(self, **env):
        payload = {"hook_event_name": "Notification", "notification_type": "permission_prompt",
                   "session_id": SESSION, "transcript_path": str(self.record), "cwd": "/tmp/project"}
        result = subprocess.run([sys.executable, str(self.hook), "notification", "Claude Code"], text=True,
                                input=json.dumps(payload), capture_output=True, env={**self.env, **env}, timeout=10)
        self.assertEqual(0, result.returncode, result.stderr)
        return result.stdout

    def messages(self):
        path = self.home / "messages"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def test_delay_zero_dry_run_prints_before_returning(self):
        output = self.prompt(TELEGRAM_DRY_RUN="true", NOTIFY_AUTHORIZATION_DELAY_SECONDS="0")
        self.assertIn(CONFIRMED, output)
        self.assertIn("(Bash)", output)

    def test_positive_delay_dry_run_only_writes_the_marker(self):
        self.assertEqual("", self.prompt(TELEGRAM_DRY_RUN="true", NOTIFY_AUTHORIZATION_DELAY_SECONDS="1"))
        marker = next(self.state.glob("claude-*.pending")).read_text()
        time.sleep(1.8)
        self.assertEqual(marker, next(self.state.glob("claude-*.pending")).read_text())
        self.assertIn("notified=0", marker)
        self.assertEqual([], self.messages())

    def test_worker_sends_with_credentials_only_in_the_config(self):
        self.config.write_text('TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="1:fixture"\nTELEGRAM_CHAT_ID=77\n'
                               'NOTIFY_AUTHORIZATION_DELAY_SECONDS=1\n')
        self.assertEqual("", self.prompt())
        deadline = time.time() + 8
        while not self.messages() and time.time() < deadline:
            time.sleep(.05)
        message, = self.messages()
        self.assertIn(CONFIRMED, message["text"])
        self.assertNotIn("PRIVATE", message["text"])
        self.assertIn("bot1:fixture/sendMessage", message["stdin"])

    def test_unreadable_record_through_the_worker_is_unconfirmed(self):
        self.config.write_text('TELEGRAM_ENABLED=true\nTELEGRAM_BOT_TOKEN="1:fixture"\nTELEGRAM_CHAT_ID=77\n'
                               'NOTIFY_AUTHORIZATION_DELAY_SECONDS=1\n')
        self.record.unlink()
        self.prompt()
        deadline = time.time() + 8
        while not self.messages() and time.time() < deadline:
            time.sleep(.05)
        message, = self.messages()
        self.assertIn(UNCONFIRMED, message["text"])


if __name__ == "__main__":
    unittest.main()
