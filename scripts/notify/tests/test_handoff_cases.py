"""Handoff events (add-handoff-notifications), moved from the former Bash suite."""

from __future__ import annotations

import shutil
import unittest

from shellcases import PATH, SCRIPT_DIR, ShellCase, add_case, has, hook_layout, jq_c

DEFAULT_AGENT = "Claude / claude-opus-5-5 / high"
ALL_OFF = {"NOTIFY_HANDOFF_IMPLEMENT": "false", "NOTIFY_HANDOFF_REVIEW": "false", "NOTIFY_HANDOFF_FINISH": "false",
           "NOTIFY_COMPLETION": "false", "NOTIFY_AUTHORIZATION": "false", "NOTIFY_USER_INPUT": "false",
           "NOTIFY_FAILURE": "false", "NOTIFY_LEVEL": "attention_required"}


def handoff_payload(kind: str, verdict: str = "", agent: str = DEFAULT_AGENT, detail: str = "") -> str:
    """One handoff event as the handoff hook sends it."""
    return jq_c({"kind": kind, "change": "add-export", "round": "2", "verdict": verdict, "commit": "3f2a91c",
                 "next": "已請審查者審查第 2 輪", "detail": detail, "agent": agent,
                 "session_id": "6ec9b3e2-cf84-4574-923c-b58a23964d1b", "cwd": "/tmp/handoff-project"})


class HandoffTests(ShellCase):
    def out(self, payload, **env):
        """Dry-run output of the source hook."""
        return self.hook("handoff", stdin=payload, clean=True, env=env)

    def test_ho_tpl_01(self):
        """HO-TPL-01: implementation title carries the agent and the session label"""
        self.assertEqual("true", has(self.out(handoff_payload("implement")),
                                     "實作完成** · Agent Handoff (Claude / claude-opus-5-5 / high) (#6ec9b3e2)"))

    def test_ho_tpl_02(self):
        """HO-TPL-01: implementation shows change, round, short commit and the next step"""
        output = self.out(handoff_payload("implement"))
        self.assertEqual("true true true true", " ".join(
            has(output, part) for part in ("add-export", "第 2 輪", "3f2a91c", "已請審查者審查第 2 輪")))

    def test_ho_tpl_03(self):
        """HO-TPL-02: changes-required review is titled as a review asking for changes"""
        self.assertEqual("true", has(self.out(handoff_payload("review", "changes-required")), "審查退回"))

    def test_ho_tpl_04(self):
        """HO-TPL-02: passing review is titled as a pass"""
        self.assertEqual("true", has(self.out(handoff_payload("review", "pass")), "審查通過"))

    def test_ho_tpl_05(self):
        """HO-TPL-03: finish event is titled as finish completed"""
        self.assertEqual("true", has(self.out(handoff_payload("finish")), "收尾完成"))

    def test_ho_tpl_06(self):
        """HO-TPL-04: attention event is titled as needing the user and shows the detail"""
        output = self.out(handoff_payload("attention", "", DEFAULT_AGENT, "reply timed out"))
        self.assertEqual("true true", f"{has(output, '需要你處理')} {has(output, 'reply timed out')}")

    def test_ho_tpl_07(self):
        """HO-TPL-05: an unknown effort is left out of the agent label"""
        self.assertEqual("true", has(self.out(handoff_payload("implement", "", "Codex / gpt-6.1-sol")),
                                     "Agent Handoff (Codex / gpt-6.1-sol) (#6ec9b3e2)"))

    def test_ho_tpl_08(self):
        """HO-TPL-05: with no agent part known the label is Agent Handoff"""
        output = self.out(handoff_payload("implement", "", ""))
        self.assertEqual("true false", f"{has(output, '· Agent Handoff (#6ec9b3e2)')} {has(output, 'Agent Handoff ()')}")

    def test_ho_tpl_09(self):
        """HO-TPL-06: formatting characters in agent values are escaped"""
        self.assertEqual("true", has(self.out(handoff_payload("implement", "", "Codex / gpt_6*x / x_high")),
                                     "Codex / gpt\\_6\\*x / x\\_high"))

    # Switches: a missing key is on; each switch covers only its own kind.
    def test_ho_sw_01(self):
        """HO-SW-01: with no handoff keys every progress kind is sent"""
        self.assertEqual("true true true", " ".join((
            has(self.out(handoff_payload("implement")), "實作完成"),
            has(self.out(handoff_payload("review", "pass")), "審查通過"),
            has(self.out(handoff_payload("finish")), "收尾完成"))))

    def test_ho_sw_02(self):
        """HO-SW-02: NOTIFY_HANDOFF_FINISH=false silences finish only"""
        off = {"NOTIFY_HANDOFF_FINISH": "false"}
        self.assertEqual("| true true", f'|{self.out(handoff_payload("finish"), **off)} '
                         f'{has(self.out(handoff_payload("implement"), **off), "實作完成")} '
                         f'{has(self.out(handoff_payload("review", "pass"), **off), "審查通過")}')

    def test_ho_sw_03(self):
        """HO-SW-03: NOTIFY_HANDOFF_IMPLEMENT=false silences implementation only"""
        off = {"NOTIFY_HANDOFF_IMPLEMENT": "false"}
        self.assertEqual("| true true", f'|{self.out(handoff_payload("implement"), **off)} '
                         f'{has(self.out(handoff_payload("review", "changes-required"), **off), "審查退回")} '
                         f'{has(self.out(handoff_payload("finish"), **off), "收尾完成")}')

    def test_ho_sw_04(self):
        """HO-SW-04: NOTIFY_HANDOFF_REVIEW=false silences reviews only"""
        off = {"NOTIFY_HANDOFF_REVIEW": "false"}
        self.assertEqual("| true", f'|{self.out(handoff_payload("review", "pass"), **off)} '
                         f'{has(self.out(handoff_payload("implement"), **off), "實作完成")}')

    def test_ho_sw_05(self):
        """HO-SW-05: a switch in the config file is honored"""
        home = self.tmp / "handoff-switch-home"
        (home / ".config/ai-notify").mkdir(parents=True)
        (home / ".config/ai-notify/config").write_text("NOTIFY_HANDOFF_REVIEW=false\n")
        self.assertEqual("", self.hook("handoff", stdin=handoff_payload("review", "pass"), home=home, clean=True))

    def test_ho_sw_06(self):
        """HO-SW-06: attention is sent with every switch and category off"""
        self.assertEqual("true", has(self.out(handoff_payload("attention"), **ALL_OFF), "需要你處理"))

    # Telegram delivery: observed through a fake curl, never the network.
    def telegram(self, enabled):
        """Whether curl was called for an attention event."""
        home, fake_bin = self.tmp / "handoff-telegram-home", self.tmp / "handoff-telegram-bin"
        (home / ".config/ai-notify").mkdir(parents=True, exist_ok=True)
        fake_bin.mkdir(exist_ok=True)
        (fake_bin / "curl").write_text(f'#!/usr/bin/env bash\ntouch "{home}/curl-called"\n')
        (fake_bin / "curl").chmod(0o755)
        (home / "curl-called").unlink(missing_ok=True)
        (home / ".config/ai-notify/config").write_text(
            f'TELEGRAM_ENABLED={enabled}\nTELEGRAM_BOT_TOKEN="t"\nTELEGRAM_CHAT_ID="1"\n')
        self.hook("handoff", stdin=handoff_payload("attention"), home=home, clean=True, dry_run=False,
                  env={"PATH": f"{fake_bin}:{PATH}"})
        return "sent" if (home / "curl-called").exists() else "none"

    def test_ho_sw_07(self):
        """HO-SW-07: attention is delivered when Telegram is enabled"""
        self.assertEqual("sent", self.telegram("true"))

    def test_ho_sw_08(self):
        """HO-SW-07: attention is not delivered when Telegram is disabled"""
        self.assertEqual("none", self.telegram("false"))

    def test_ho_fb_01(self):
        """HO-FB-01: attention without its row or template uses the built-in text with change, detail and next step"""
        # A partial deployment without the attention row or template still sends attention.
        layout = self.tmp / "handoff-partial/telegram"
        layout.mkdir(parents=True)
        hook = hook_layout(layout, "hook")
        rows = (SCRIPT_DIR / "events.tsv").read_text().splitlines(keepends=True)
        (layout / "events.tsv").write_text("".join(row for row in rows if not row.startswith("handoff:attention")))
        shutil.copytree(SCRIPT_DIR / "templates", layout / "templates")
        (layout / "templates/handoff-attention.md").unlink()
        output = self.hook("handoff", hook=hook, stdin=handoff_payload("attention", "", "", "push rejected"), clean=True)
        self.assertEqual("true true true", " ".join(
            has(output, part) for part in ("add-export", "push rejected", "已請審查者審查第 2 輪")))


for number, kind in enumerate(("implement", "review", "finish", "attention"), 10):
    @add_case(HandoffTests, f"test_ho_tpl_{number:02d}",
              f"HO-TPL-07: {kind} does not use the waiting-for-response or generic template")
    def _(self, kind=kind):
        output = self.out(handoff_payload(kind, "pass"))
        self.assertEqual("false false", f"{has(output, 'Waiting for Your Response')} {has(output, 'AI CLI Event')}")


if __name__ == "__main__":
    unittest.main()
