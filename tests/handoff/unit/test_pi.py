"""pi.verify against the fake pi CLI on PATH (component test). Cases moved from tests/handoff/pi.sh (2.2 and 3.4)
keep their names and expected values."""
import json
import os
import re
import shutil
import tempfile
import unittest

from handoff_runtime import HandoffError, kvfile, pi
from test_harness import between, example_lines

FAKES = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fakes"))
MODELS = ["openai gpt-6.2-sol yes", "openai-codex gpt-6.2-sol yes", "openai-codex gpt-6.1-terra yes",
          "openai gpt-api-only yes", "anthropic claude-opus-4-7 yes", "openai-codex plain-1 no"]


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = {k: os.environ.get(k) for k in ("PATH", "FAKE_PI_DIR")}
        os.environ["FAKE_PI_DIR"] = self.dir
        os.environ["PATH"] = FAKES + os.pathsep + self.saved["PATH"]
        with open(os.path.join(self.dir, "models"), "w") as f:
            f.write("\n".join(MODELS) + "\n")
        self.auth("openai-codex", "ready", "oauth")
        self.auth("openai", "ready", "api_key")
        self.auth("anthropic", "ready", "api_key")
        self.all = ""

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.dir)

    def auth(self, provider, status, auth_type):
        with open(os.path.join(self.dir, "auth-%s.json" % provider), "w") as f:
            f.write(json.dumps({"status": status, "provider": provider, "authType": auth_type, "token": "tok-SECRET-1"}) + "\n")

    def switch(self, name, text):
        with open(os.path.join(self.dir, name), "w") as f:
            f.write(text)

    def v(self, *args, warn=False):
        """(ok, message): the message is the refusal, or the warning when verify passes."""
        try:
            out = True, pi.verify(*args, warn=warn)
        except HandoffError as e:
            out = False, str(e)
        self.all += out[1]
        return out

    def test_verify(self):
        rows = [
            ("a model listed under two providers is accepted for the declared one",
             ("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription"), True, []),
            ("a model listed only under another provider is refused",
             ("implement", "openai-codex", "gpt-api-only", "high", "subscription"), False, ["not listed", "openai-codex"]),
            ("an alias is not a model ID", ("implement", "anthropic", "opus", "high", "api"), False, ["not listed"]),
            ("a model without thinking is refused unless effort is off",
             ("implement", "openai-codex", "plain-1", "high", "subscription"), False, ["thinking"]),
            ("effort off accepts a model without thinking", ("implement", "openai-codex", "plain-1", "off", "subscription"), True, []),
            ("oauth with billing api is refused naming the role, the declared and the actual billing",
             ("review", "openai-codex", "gpt-6.2-sol", "high", "api"), False, ["review", "'api'", "subscription"]),
            ("api_key with billing api is accepted", ("review", "openai", "gpt-6.2-sol", "high", "api"), True, []),
            ("api_key with billing subscription is refused", ("review", "openai", "gpt-6.2-sol", "high", "subscription"),
             False, ["'subscription'"]),
        ]
        for name, args, ok, words in rows:
            with self.subTest(name):
                got, msg = self.v(*args)
                self.assertEqual(got, ok, msg)
                for w in words:
                    self.assertIn(w, msg)
        for st in ("not_ready", "invalid"):
            with self.subTest("a %s credential is refused" % st):
                self.auth("openai-codex", st, "oauth")
                got, msg = self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription")
                self.assertFalse(got)
                self.assertIn(st, msg)
        with self.subTest("an unknown credential type is a mismatch"):
            self.auth("openai-codex", "ready", "aws-sso")
            got, msg = self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription")
            self.assertFalse(got)
            self.assertIn("aws-sso", msg)
        self.auth("openai-codex", "ready", "oauth")
        with self.subTest("without the pi command every Pi role is refused"):
            nopi = tempfile.mkdtemp()
            os.environ["PATH"] = nopi + os.pathsep + "/usr/bin:/bin"
            try:
                got, msg = self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription")
            finally:
                os.environ["PATH"] = FAKES + os.pathsep + self.saved["PATH"]
                os.rmdir(nopi)
            self.assertFalse(got)
            self.assertIn("pi", msg)
        with self.subTest("a matching Anthropic subscription is accepted with the extra usage warning"):
            self.auth("anthropic", "ready", "oauth")
            got, msg = self.v("implement", "anthropic", "claude-opus-4-7", "high", "subscription", warn=True)
            self.assertTrue(got)
            self.assertIn("extra usage", msg)
        with self.subTest("Anthropic API keys and other subscriptions get no warning"):
            self.auth("anthropic", "ready", "api_key")
            out = self.v("implement", "anthropic", "claude-opus-4-7", "high", "api", warn=True)[1]
            out += self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription", warn=True)[1]
            self.assertNotIn("extra usage", out)
        with self.subTest("a mismatched Anthropic subscription is refused without the warning"):
            got, msg = self.v("implement", "anthropic", "claude-opus-4-7", "high", "subscription", warn=True)
            self.assertFalse(got)
            self.assertNotIn("extra usage", msg)
        with self.subTest("a failing credential check is refused even when it prints ready (codex-pi-handoff-r03/F-04)"):
            self.switch("auth-rc", "9\n")
            got, msg = self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription")
            os.remove(os.path.join(self.dir, "auth-rc"))
            self.assertFalse(got)
            self.assertIn("credential check", msg)
        with self.subTest("a credential answer that is not one complete JSON object is refused (codex-pi-handoff-r04/F-02)"):
            self.switch("auth-tail", '{"status":')
            got, msg = self.v("implement", "openai-codex", "gpt-6.2-sol", "high", "subscription")
            os.remove(os.path.join(self.dir, "auth-tail"))
            self.assertFalse(got)
            self.assertIn("unreadable", msg)
        with self.subTest("verification output never contains credential values"):
            self.assertNotIn("SECRET", self.all)

    def test_pi_example_verifies(self):
        """the commented Pi example in roles.example.yaml passes verification"""
        block = between(example_lines(), r"^# --- Pi role example ---$", r"^# --- end of Pi role example ---$")
        body = [re.sub(r"^# ?", "", l, count=1) for l in block if re.match(r"^# ?(review:|  )", l)]
        self.assertTrue(body)
        text = "\n".join(body) + "\n"
        kv = kvfile.KV(text)
        pi.verify("review", kv.value("review.provider"), kv.value("review.model"), kv.value("review.effort"),
                  kv.value("review.billing"))
        self.assertEqual(kv.value("review.worktree"), "new")
        self.assertIn("/skill:", text)


if __name__ == "__main__":
    unittest.main()
