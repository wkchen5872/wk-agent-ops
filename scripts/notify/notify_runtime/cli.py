"""Interactive installer and lifecycle commands."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import sys

from . import NotifyError, deploy, hosts, menu, proc, telegram
from .config import Config, normalize_level

SETUP = "python3 scripts/notify/telegram/setup.py"
UPDATE_KEYS = "token|chat_id|types|notify_level|fix-hooks|copilot-hooks|status"
USAGE = f"Usage: {SETUP} {{install|update [{UPDATE_KEYS}]|uninstall}}"
TESTS = Path(__file__).resolve().parents[3] / "tests" / "notify"


def step(number: int, title: str) -> None:
    print(f"\n── Step {number}: {title} ──")


def required_value(prompt: str) -> str:
    while True:
        value = menu.read_prompt(f"{prompt}: ")
        if value:
            return value


class Setup:
    def __init__(self, root: Path):
        self.root = root
        self.config = Config(root / "config")
        self.hook = root / deploy.PYTHON_HOOK
        self.settings = {}

    @property
    def level(self) -> str:
        return normalize_level(self.settings.get("NOTIFY_LEVEL", ""))

    def deploy(self) -> None:
        deploy.deploy_notify_files(self.root)
        deploy.ensure_codex_runtime(self.config, self.level)

    def remove_transition_files(self) -> None:
        """After registration: remove telegram-notify.sh and lib/ unless a local setting still runs the shell hook."""
        deploy.remove_transition_files(self.root, hosts.previous_uses(self.hook))

    def codex_trust_hint(self, suffix: str) -> None:
        if (Path.home() / ".codex/hooks.json").is_file():
            print(f"  ℹ Review and trust Codex hooks with /hooks{suffix}")

    def _ask_token(self) -> str:
        """A Bot Token that Telegram accepts: the saved one when kept, else asked for until one validates."""
        existing_token = self.settings.get("TELEGRAM_BOT_TOKEN", "")
        while True:
            if existing_token:
                token = menu.read_prompt("Bot Token [existing token kept, press Enter to skip or type new]: ")
                if not token:
                    token = existing_token
                    print("↳ Using existing token.")
            else:
                token = required_value("Bot Token")
            print("  Validating token... ", end="", flush=True)
            if telegram.validate_token(token):
                print("✓ Valid")
                return token
            print("✗ Invalid or network error. Please check your token and try again.")
            existing_token = ""

    def _ask_chat_id(self, token: str) -> str:
        """The Chat ID: the saved one or its replacement, else detected from a message to the bot, else typed in."""
        chat = self.settings.get("TELEGRAM_CHAT_ID", "")
        if chat:
            print(f"  Existing Chat ID found: {chat}")
            return menu.read_prompt("  Press Enter to keep it or type a new Chat ID: ") or chat
        print("""
  To get your Chat ID automatically:
    1. Start your bot by sending it any message in Telegram
    2. Press Enter below to auto-detect
""")
        menu.read_prompt("  Press Enter after sending a message to your bot: ")
        print("  Detecting Chat ID... ", end="", flush=True)
        chat = telegram.get_chat_id(token)
        if chat:
            print(f"✓ Found: {chat}")
            return chat
        print("✗ Could not auto-detect.\n  請確認已傳訊給 Bot，或手動輸入 Chat ID。")
        return required_value("Enter your Chat ID manually")

    def install(self) -> int:
        print("""
╔══════════════════════════════════════════════════════╗
║      Telegram Notify — AI CLI Hook Install Wizard    ║
╚══════════════════════════════════════════════════════╝

This wizard will:
  1. Guide you through creating a Telegram Bot
  2. Validate your Bot Token
  3. Auto-detect your Chat ID
  4. 選擇通知類型（工作結束、授權要求、等待回應、異常停止、交件單三類），確認摘要後儲存
  5. Write the notification config
  6. Deploy the hook to ~/.config/ai-notify/
  7. Register supported hooks, including Antigravity approval when available
  8. Optionally register Copilot CLI hooks
  9. Send a test notification

Press Ctrl+C at any time to cancel.""")
        step(1, "Create a Telegram Bot")
        print("""
If you don't have a Bot yet:
  1. Open Telegram and search for @BotFather
  2. Send /newbot
  3. Follow the prompts to name your bot
  4. BotFather will give you a token like: 7123456789:ABCdef...
""")
        step(2, "Enter and Validate Bot Token")
        token = self._ask_token()

        step(3, "Detect Chat ID")
        chat = self._ask_chat_id(token)

        step(4, "選擇通知類型")
        print("亦可選用層級預設 all / attention_required（只改變工作結束）。")
        draft = menu.edit_notify_types(self.config, self.settings)
        if draft is None:
            return 0
        step(5, "Write Config")
        menu.save_notify_draft(self.config, draft, {
            "TELEGRAM_ENABLED": "true", "TELEGRAM_BOT_TOKEN": token, "TELEGRAM_CHAT_ID": chat,
        })
        self.settings["NOTIFY_LEVEL"] = draft.level
        print(f"  ✓ Config written to {self.config.path} (chmod 600)")

        step(6, "Deploy Hook Script")
        self.deploy()
        print(f"  ✓ Hook deployed to {self.hook}")

        step(7, "Register Hooks in AI CLI Settings")
        results = hosts.register_hook(self.hook)
        self.codex_trust_hint(" before they can run.")

        step(8, "Register Copilot CLI Hooks (optional)")
        print("""
  Copilot CLI hooks are stored in .github/hooks/hooks.json inside your repo.
  This file can be committed so all machines benefit automatically.
""")
        if menu.read_prompt("  Register Copilot CLI hooks? Writes .github/hooks/hooks.json in your repo. [y/N]: ").lower() == "y":
            results.append(hosts.register_hook_copilot(self.hook))
            print("  ℹ You may want to commit .github/hooks/hooks.json to your repository.")
        self.remove_transition_files()

        step(9, "Send Test Notification")
        print("  Sending test message to Telegram... ", end="", flush=True)
        if telegram.send_test_message(token, chat, draft.level):
            print("✓ Test message sent!")
        else:
            print("⚠ Could not send test message (network issue?). Installation is complete regardless.")
        print(f"""
╔══════════════════════════════════════════════════════╗
║              🎉 Installation Complete!               ║
╚══════════════════════════════════════════════════════╝

  Config:       {self.config.path}
  Hook:         {self.hook}
  Level:        {draft.level}
""")
        hosts.show_hook_status(self.hook)
        hosts.print_summary(results)
        print(f"\n  To update settings: {SETUP} update\n  To uninstall:       {SETUP} uninstall"
              "\n  Or use:             /notify-setup in Claude Code\n")
        return 0

    def update_credential(self, key: str, description: str) -> None:
        current = self.settings.get(key, "")
        if key == "TELEGRAM_BOT_TOKEN":
            print(f"\nCurrent token ends in: ...{current[-4:]}")
        else:
            print(f"\nCurrent Chat ID: {current or '<not set>'}")
        value = menu.read_prompt(f"New {description}: ")
        if not value:
            print("Aborted — no change made.")
            return
        self.config.update_keys({key: value})
        self.settings[key] = value
        print(f"✓ {key} updated.")

    def update_level(self) -> None:
        print(f"""
  all                — 工作結束也通知
  attention_required — 不通知工作結束；其他類別的開關維持原狀

Current level: {self.level}""")
        while True:
            try:
                level = menu.read_prompt(f"New level (all / attention_required) [{self.level}]: ") or self.level
            except EOFError:
                return
            if level in ("all", "attention_required"):
                break
            print("Invalid. Please enter 'all' or 'attention_required'.")
        self.config.update_keys({
            "NOTIFY_LEVEL": level, "NOTIFY_COMPLETION": "true" if level == "all" else "false",
        })
        self.settings["NOTIFY_LEVEL"] = level
        print(f"✓ NOTIFY_LEVEL updated to {level}.")

    def update_types(self) -> None:
        draft = menu.edit_notify_types(self.config, self.settings)
        if draft is None:
            return
        menu.save_notify_draft(self.config, draft)
        self.settings["NOTIFY_LEVEL"] = draft.level
        self.deploy()
        hosts.print_summary(hosts.register_hook(self.hook))
        self.remove_transition_files()
        print("✓ 通知類型已儲存。")
        print("Codex 新 hook 需在 /hooks 信任並啟用；可用 status 查看支援狀態。")

    def require_hook(self) -> None:
        # A deployment from before the Python hook has only telegram-notify.sh; deploying upgrades it.
        if not (self.hook.is_file() or (self.root / deploy.SHELL_HOOK).is_file()):
            print(f"ERROR: Deployed hook not found at {self.hook}")
            print(f"Please run {SETUP} install first.")
            raise SystemExit(1)

    def fix_hooks(self) -> None:
        print("\n── Re-registering hooks with correct format ──\n")
        self.require_hook()
        self.deploy()
        print(f"  ✓ Hook script updated at {self.hook}")
        results = hosts.register_hook(self.hook, repair=True)
        results.append(hosts.register_hook_copilot(self.hook, repair=True))
        hosts.print_summary(results)
        self.remove_transition_files()
        print("\n✓ Hooks re-registered. Restart active AI CLIs to apply changes.")
        self.codex_trust_hint(".")

    def register_copilot(self) -> None:
        print("\n── Register Copilot CLI Hooks ──\n")
        self.require_hook()
        # Deploy first, so the command written runs even on a machine with only the Bash hook.
        deploy.deploy_notify_files(self.root)
        result = hosts.register_hook_copilot(self.hook)
        hosts.print_summary([result])
        self.remove_transition_files()
        if result.status == "completed":
            print("  ℹ You may want to commit .github/hooks/hooks.json to your repository.")
            print("\n✓ Copilot CLI hooks registered.")

    def show_status(self) -> None:
        print("\n── Telegram Notify — Provider Status ──\n")
        hosts.show_hook_status(self.hook)
        menu.show_notify_draft(menu.init_notify_draft(self.config, self.settings))
        templates = self.root / "templates"
        names = [p.stem for p in sorted(templates.glob("*.md")) if os.access(p, os.R_OK) and p.stat().st_size]
        print("\n── 授權延遲與範本 ──")
        print(f"授權延遲：{menu.notify_authorization_delay(self.settings)} 秒（NOTIFY_AUTHORIZATION_DELAY_SECONDS）")
        if names:
            print(f"使用者範本：{', '.join(names)}")
        else:
            print(f"使用者範本：無（使用內建範本；可放在 {templates}/<名稱>.md）")
        deploy.show_codex_wait_status(self.config, self.level)

    def update(self, key: str) -> int:
        actions = {
            "types": self.update_types,
            "status": self.show_status,
            "token": lambda: self.update_credential("TELEGRAM_BOT_TOKEN", "Bot Token"),
            "chat_id": lambda: self.update_credential("TELEGRAM_CHAT_ID", "Chat ID"),
            "notify_level": self.update_level,
            "fix-hooks": self.fix_hooks,
            "copilot-hooks": self.register_copilot,
        }
        if key:
            if key not in actions:
                print(f"Unknown key: {key}")
                print(f"Usage: {SETUP} update [{UPDATE_KEYS}]")
                return 1
            actions[key]()
            return 0

        items = ("types", "status", "token", "chat_id", "fix-hooks", "copilot-hooks")
        while True:
            print("""
── Telegram 通知設定 ──

通知
  1) 通知類型
  2) 工具支援與按需檢查狀態
Telegram 連線設定
  3) Bot Token
  4) Chat ID
測試與修復
  5) 修復與更新 hook
  6) 註冊 Copilot CLI hooks
  7) 執行離線通知測試
  q) 離開
""")
            try:
                choice = menu.read_prompt("選擇：")
            except EOFError:
                return 0
            if choice.lower() == "q":
                print("\nDone.")
                return 0
            if choice == "7":
                status = proc.run([sys.executable, "-I", "-B", "-m", "unittest", "discover", "-s", TESTS, "-v"]).returncode
                if status:
                    return status
            elif choice in "123456" and len(choice) == 1:
                actions[items[int(choice) - 1]]()
            else:
                print("Invalid choice.")

    def _disable_notifications(self) -> None:
        self.config.remove_prefix("TELEGRAM_", replacement={"TELEGRAM_ENABLED": "false"})
        print(f"✓ Removed TELEGRAM_* keys from {self.config.path}")
        print("✓ 已寫入 TELEGRAM_ENABLED=false，停用通知 hook。")

    def _remove_deployed_hook(self) -> None:
        existed = any((self.root / name).exists() for name in (deploy.PYTHON_HOOK, deploy.SHELL_HOOK))
        for name in deploy.ALL_DEPLOYED:
            path = self.root / name
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
        print(f"✓ Removed {self.hook}" if existed else "  (Hook file not found — already removed)")

    def _unregister_copilot(self) -> hosts.HostResult | None:
        try:
            mode = hosts.copilot_path().stat().st_mode
        except FileNotFoundError:
            return None
        except OSError as error:
            return hosts.skipped_copilot(f"could not read settings: {error.strerror or error}")
        if not stat.S_ISREG(mode):
            return hosts.skipped_copilot("expected a regular settings file")
        try:
            answer = menu.read_prompt("Remove Copilot CLI hooks from .github/hooks/hooks.json? [y/N]: ")
        except EOFError:
            answer = "n"
        if answer.lower() == "y":
            return hosts.unregister_hook_copilot(self.hook)
        return hosts.skipped_copilot()

    def _clear_uninstall_flag(self) -> None:
        for name in deploy.ALL_DEPLOYED:
            path = self.root / name
            if path.exists() or path.is_symlink():
                raise NotifyError(f"Deployed file still present: {path}")
        self.config.remove_prefix("TELEGRAM_")
        print(f"✓ Removed TELEGRAM_* keys from {self.config.path}")

    def uninstall(self) -> int:
        print(f"""
── Telegram Notify — Uninstall ──

This will:
  • Remove hook entries from ~/.claude/settings.json
  • Remove owned Codex and Antigravity hook entries
  • Remove notification-owned legacy Gemini hook entries
  • Remove the owned Pi extension (~/.pi/agent/extensions/ai-notify.ts); a same-named file you own stays
  • Remove TELEGRAM_* keys from ~/.config/ai-notify/config
  • Delete {self.hook} with its built-in templates (your ~/.config/ai-notify/templates/ stays)
  • 關閉 Codex 新通知，合作式停止自有按需檢查器
  • 移除 ~/.config/ai-notify/hooks/codex-wait.py 與其 requirements 檔
  • 移除 ~/.config/ai-notify/runtime/codex-wait/ 與自有 codex 狀態檔
""")
        if menu.read_prompt("Continue? [y/N]: ").lower() != "y":
            print("Aborted.")
            return 0
        print()
        try:
            self._disable_notifications()
        except Exception as error:
            print(f"ERROR: Could not disable notifications in {self.config.path}: {error}", file=sys.stderr)
            print(f"未完成：停用通知。請處理後重跑 {SETUP} uninstall。")
            return 1

        incomplete = []

        def attempt(label, action, *, success=None):
            try:
                result = action()
            except Exception as error:
                incomplete.append((label, str(error)))
                print(f"ERROR: {label}: {error}", file=sys.stderr)
                return None
            if success:
                print(success)
            return result

        results = attempt("解除宿主註冊", lambda: hosts.unregister_hook(self.hook)) or []
        copilot = attempt("解除 Copilot 註冊", self._unregister_copilot)
        if copilot is not None:
            results.append(copilot)
        for result in results:
            if result.status == "failed":
                incomplete.append((f"{result.label} ({result.path})", result.reason))

        remaining = attempt("掃描剩餘宿主設定", lambda: hosts.remaining_hosts(self.hook)) or []
        attempt("Antigravity notification state", hosts.clear_antigravity_notify_state,
                success="✓ Removed Antigravity notification state")
        codex = f"Codex notification runtime ({self.root / deploy.RUNTIME})"
        if attempt(codex, lambda: deploy.remove_codex_notify_runtime(self.root, remove_files=False)) is False:
            incomplete.append((codex, "檢查器尚未停止"))

        if not remaining and not incomplete:
            attempt("部署的通知檔案", self._remove_deployed_hook)
            if not incomplete:
                attempt("移除停用設定", self._clear_uninstall_flag)

        hosts.print_summary(results)
        if remaining or incomplete:
            if remaining:
                print("\n以下設定仍有通知項目或無法確認，已保留部署的 hook：")
                for path, reason in remaining:
                    print(f"  • {path} ({reason})")
            if incomplete:
                print("未完成：")
                for label, reason in incomplete:
                    print(f"  • {label} ({reason})")
            print(f"請處理後重跑 {SETUP} uninstall。")
            return int(bool(incomplete))
        print(f"\n✓ Telegram Notify uninstalled.\n  To reinstall: {SETUP} install\n")
        return 0


def main(args: list[str]) -> int:
    if not args or args[0] not in ("install", "update", "uninstall"):
        print(USAGE, file=sys.stderr)
        return 1
    setup = Setup(Path.home() / ".config/ai-notify")
    try:
        if args[0] == "uninstall":
            return setup.uninstall()
        setup.settings = setup.config.read()
        if args[0] == "install":
            return setup.install()
        return setup.update(args[1] if len(args) > 1 else "")
    except EOFError:
        return 1
    except KeyboardInterrupt:
        return 130
    except (NotifyError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
