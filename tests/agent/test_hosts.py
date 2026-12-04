"""Which session host opens the agent (hosts.detect and hosts.choose, design D6)."""
import itertools
import unittest

from agent_runtime import AgentError
from agent_runtime.hosts import choose, detect

VARS = {"HC_TERMINAL_ID": "t1", "HERDR_ENV": "1", "HERDR_PANE_ID": "w1:p1", "CHIRP_SESSION_ID": "s1"}


def expected(env):
    if "HC_TERMINAL_ID" in env:
        return "herdr-app"
    if env.get("HERDR_ENV") == "1" and env.get("HERDR_PANE_ID"):
        return "herdr"
    if "CHIRP_SESSION_ID" in env:
        return "xirp"
    return None


class DetectTest(unittest.TestCase):
    def test_every_combination(self):
        for n in range(len(VARS) + 1):
            for keys in itertools.combinations(VARS, n):
                env = {k: VARS[k] for k in keys}
                with self.subTest(env=env):
                    self.assertEqual(detect(env), expected(env))

    def test_order(self):
        self.assertEqual(detect(VARS), "herdr-app")
        self.assertEqual(detect({"HERDR_ENV": "1", "HERDR_PANE_ID": "p", "CHIRP_SESSION_ID": "s"}), "herdr")
        self.assertEqual(detect({"HERDR_ENV": "0", "HERDR_PANE_ID": "p", "CHIRP_SESSION_ID": "s"}), "xirp")


class ChooseTest(unittest.TestCase):
    def test_terminal_starts_in_place(self):
        self.assertIsNone(choose(None, True, VARS))

    def test_without_terminal_detects(self):
        self.assertEqual(choose(None, False, {"CHIRP_SESSION_ID": "s"}), "xirp")
        self.assertIsNone(choose(None, False, {}))

    def test_forced(self):
        for host in ("herdr-app", "herdr", "xirp"):
            self.assertEqual(choose(host, True, {}), host)
            self.assertEqual(choose(host, False, VARS), host)

    def test_unknown(self):
        with self.assertRaises(AgentError) as e:
            choose("tmux", True, {})
        for host in ("herdr-app", "herdr", "xirp"):
            self.assertIn(host, str(e.exception))


if __name__ == "__main__":
    unittest.main()
