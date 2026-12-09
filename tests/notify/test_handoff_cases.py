"""Handoff events (add-handoff-notifications), moved from the former Bash suite."""

from __future__ import annotations

import shutil
import unittest

from shellcases import PATH, SCRIPT_DIR, ShellCase, add_case, has, hook_layout, jq_c

DEFAULT_AGENT = "Claude / claude-opus-5-5 / high"
ALL_OFF = {"NOTIFY_HANDOFF_NEXT": "false", "NOTIFY_HANDOFF_FAILURE": "false", "NOTIFY_HANDOFF_END": "false",
           "NOTIFY_COMPLETION": "false", "NOTIFY_AUTHORIZATION": "false", "NOTIFY_USER_INPUT": "false",
           "NOTIFY_FAILURE": "false", "NOTIFY_LEVEL": "attention_required"}


def handoff_payload(kind: str, stage: str = "deployment", agent: str = DEFAULT_AGENT, detail: str = "",
                    target: str = "log") -> str:
    """One handoff event as the handoff hook sends it: the stage that wrote the record and the one given the work."""
    return jq_c({"kind": kind, "change": "add-export", "round": "2", "stage": stage, "target": target,
                 "commit": "3f2a91c", "next": "已請審查者審查第 2 輪", "detail": detail, "agent": agent,
                 "session_id": "6ec9b3e2-cf84-4574-923c-b58a23964d1b", "cwd": "/tmp/handoff-project"})


class HandoffTests(ShellCase):
    def out(self, payload, **env):
        """Dry-run output of the source hook."""
        return self.hook("handoff", stdin=payload, clean=True, env=env)

    def test_ho_tpl_01(self):
        """HO-TPL-01: a hand-over to the next stage carries the agent and the session label"""
        self.assertEqual("true", has(self.out(handoff_payload("next")),
                                     "交給下一階段** · Agent Handoff (Claude / claude-opus-5-5 / high) (#6ec9b3e2)"))

    def test_ho_tpl_02(self):
        """HO-TPL-01: a hand-over shows change, round, short commit, both stages and the next step"""
        output = self.out(handoff_payload("next"))
        self.assertEqual("true true true true true", " ".join(
            has(output, part) for part in ("add-export", "第 2 輪", "3f2a91c", "deployment → log", "已請審查者審查第 2 輪")))

    def test_ho_tpl_03(self):
        """HO-TPL-02: a failure is titled as sent back, from the gate to its failure stage"""
        output = self.out(handoff_payload("failure", "log", target="deployment"))
        self.assertEqual("true true", f"{has(output, '退回')} {has(output, 'log → deployment')}")

    def test_ho_tpl_04(self):
        """HO-TPL-02: the end of the loop names its stage and no target, with no empty line or separator for it"""
        output = self.out(handoff_payload("end", "log", target=""))
        self.assertEqual("true true false", f"{has(output, '迴圈完成')} {has(output, 'log')} {has(output, '→')}")

    def test_ho_tpl_05(self):
        """HO-TPL-03: formatting characters in stage names are shown literally"""
        self.assertEqual("true", has(self.out(handoff_payload("next", "post_log*x", target="a_b")),
                                     "post\\_log\\*x → a\\_b"))

    def test_ho_tpl_06(self):
        """HO-TPL-04: attention event is titled as needing the user and shows the detail"""
        output = self.out(handoff_payload("attention", "", DEFAULT_AGENT, "reply timed out"))
        self.assertEqual("true true", f"{has(output, '需要你處理')} {has(output, 'reply timed out')}")

    def test_ho_tpl_07(self):
        """HO-TPL-05: an unknown effort is left out of the agent label"""
        self.assertEqual("true", has(self.out(handoff_payload("next", "deployment", "Codex / gpt-6.1-sol")),
                                     "Agent Handoff (Codex / gpt-6.1-sol) (#6ec9b3e2)"))

    def test_ho_tpl_08(self):
        """HO-TPL-05: with no agent part known the label is Agent Handoff"""
        output = self.out(handoff_payload("next", "deployment", ""))
        self.assertEqual("true false", f"{has(output, '· Agent Handoff (#6ec9b3e2)')} {has(output, 'Agent Handoff ()')}")

    def test_ho_tpl_09(self):
        """HO-TPL-06: formatting characters in agent values are escaped"""
        self.assertEqual("true", has(self.out(handoff_payload("next", "deployment", "Codex / gpt_6*x / x_high")),
                                     "Codex / gpt\\_6\\*x / x\\_high"))

    # Switches: a missing key is on; each switch covers only its own kind.
    def test_ho_sw_01(self):
        """HO-SW-01: with no handoff keys every progress kind is sent"""
        self.assertEqual("true true true", " ".join((
            has(self.out(handoff_payload("next")), "交給下一階段"),
            has(self.out(handoff_payload("failure")), "退回"),
            has(self.out(handoff_payload("end", target="")), "迴圈完成"))))

    def test_ho_sw_02(self):
        """HO-SW-02: NOTIFY_HANDOFF_END=false silences the loop's end only"""
        off = {"NOTIFY_HANDOFF_END": "false"}
        self.assertEqual("| true true", f'|{self.out(handoff_payload("end", target=""), **off)} '
                         f'{has(self.out(handoff_payload("next"), **off), "交給下一階段")} '
                         f'{has(self.out(handoff_payload("failure"), **off), "退回")}')

    def test_ho_sw_03(self):
        """HO-SW-03: NOTIFY_HANDOFF_NEXT=false silences hand-overs to the next stage only"""
        off = {"NOTIFY_HANDOFF_NEXT": "false"}
        self.assertEqual("| true true", f'|{self.out(handoff_payload("next"), **off)} '
                         f'{has(self.out(handoff_payload("failure"), **off), "退回")} '
                         f'{has(self.out(handoff_payload("end", target=""), **off), "迴圈完成")}')

    def test_ho_sw_04(self):
        """HO-SW-04: NOTIFY_HANDOFF_FAILURE=false silences failures only"""
        off = {"NOTIFY_HANDOFF_FAILURE": "false"}
        self.assertEqual("| true", f'|{self.out(handoff_payload("failure"), **off)} '
                         f'{has(self.out(handoff_payload("next"), **off), "交給下一階段")}')

    def test_ho_sw_05(self):
        """HO-SW-05: a switch in the config file is honored"""
        home = self.tmp / "handoff-switch-home"
        (home / ".config/ai-notify").mkdir(parents=True)
        (home / ".config/ai-notify/config").write_text("NOTIFY_HANDOFF_FAILURE=false\n")
        self.assertEqual("", self.hook("handoff", stdin=handoff_payload("failure"), home=home, clean=True))

    def test_ho_old_switch(self):
        """an old switch has no effect: NOTIFY_HANDOFF_REVIEW=false still sends a failure, FINISH=false an end"""
        old = {"NOTIFY_HANDOFF_REVIEW": "false", "NOTIFY_HANDOFF_FINISH": "false", "NOTIFY_HANDOFF_IMPLEMENT": "false"}
        self.assertEqual("true true true", " ".join((
            has(self.out(handoff_payload("failure"), **old), "退回"),
            has(self.out(handoff_payload("end", target=""), **old), "迴圈完成"),
            has(self.out(handoff_payload("next"), **old), "交給下一階段"))))

    def test_ho_old_kind(self):
        """an event of an old kind is not sent"""
        for kind in ("implement", "review", "finish"):
            with self.subTest(kind):
                self.assertEqual("", self.out(handoff_payload(kind)))

    def test_ho_old_user_template(self):
        """a user template under an old name is not used; one under the new name is"""
        home = self.tmp / "handoff-user-templates"
        (home / ".config/ai-notify/templates").mkdir(parents=True)
        (home / ".config/ai-notify/templates/handoff-review.md").write_text("OLD {stage}\n")
        out = self.hook("handoff", stdin=handoff_payload("failure"), home=home, clean=True)
        self.assertEqual("false true", f"{has(out, 'OLD')} {has(out, '退回')}")
        (home / ".config/ai-notify/templates/handoff-failure.md").write_text("NEW {stage} {verdict}\n")
        out = self.hook("handoff", stdin=handoff_payload("failure"), home=home, clean=True)
        self.assertEqual("true true", f"{has(out, 'NEW deployment')} {has(out, '{verdict}')}")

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


for number, kind in enumerate(("next", "failure", "end", "attention"), 10):
    @add_case(HandoffTests, f"test_ho_tpl_{number:02d}",
              f"HO-TPL-07: {kind} does not use the waiting-for-response or generic template")
    def _(self, kind=kind):
        output = self.out(handoff_payload(kind))
        self.assertEqual("false false", f"{has(output, 'Waiting for Your Response')} {has(output, 'AI CLI Event')}")


if __name__ == "__main__":
    unittest.main()
