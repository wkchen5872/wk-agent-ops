"""Edit notification settings without changing the config until confirmation."""

from __future__ import annotations

from dataclasses import dataclass
import re
import sys

from .config import CATEGORY_KEYS, HANDOFF_KEYS, LEGACY_CATEGORY_KEYS, Config, normalize_level


KEYS = (*CATEGORY_KEYS, *HANDOFF_KEYS)
LABELS = (
    "工作結束",
    "授權要求",
    "等待回應",
    "異常停止（Claude Code、Antigravity、Pi 提供訊號）",
    "交件單交給下一階段",
    "交件單退回",
    "交件單迴圈完成",
)


@dataclass
class Draft:
    values: dict[str, str]
    level: str
    delay: int


def read_prompt(prompt: str) -> str:
    if sys.stdin.isatty():
        print(prompt, file=sys.stderr, end="", flush=True)
    line = sys.stdin.readline()
    if not line.endswith("\n"):
        raise EOFError
    return line[:-1].strip(" \t")


def notify_authorization_delay(settings: dict[str, str]) -> int:
    value = settings.get("NOTIFY_AUTHORIZATION_DELAY_SECONDS", "")
    if not re.fullmatch(r"[0-9]+", value):
        return 30
    # Match Bash's signed 64-bit arithmetic for the displayed delay.
    seconds = 0
    for digit in value:
        seconds = (seconds * 10 + int(digit)) % (1 << 64)
    return seconds - (1 << 64) if seconds >= (1 << 63) else seconds


def init_notify_draft(config: Config, settings: dict[str, str]) -> Draft:
    level = normalize_level(settings.get("NOTIFY_LEVEL", ""))
    return Draft({key: config.category_value(key, level) for key in KEYS},
                 level, notify_authorization_delay(settings))


def show_notify_draft(draft: Draft) -> None:
    print("\n── 通知類型 ──────────────────────────")
    for index, (key, label) in enumerate(zip(KEYS, LABELS), start=1):
        if index == 5:
            print("\n── 交接迴圈 ──────────────────────────")
        switch = "開" if draft.values[key] == "true" else "關"
        print(f"  {index}  [{switch}] {label}")
        if index == 2:
            print(f"           Agent 仍在等待授權 {draft.delay} 秒後才通知；自動審核放行的請求不通知")
        elif index == 3:
            print("           Agent 提問、等待你輸入時立即通知")
    print("           「需要你處理」（迴圈停下等你）一律送出，不受開關影響")


def show_notify_help(delay: int) -> None:
    print("\n工作結束：各工具既有的完成事件；不保證整個專案所有工作均完成。")
    print(f"授權要求：Claude Code、Codex、Antigravity 提出授權後，延遲 {delay} 秒仍在等才通知，")
    print("          同一段等待只通知一次。延遲由 NOTIFY_AUTHORIZATION_DELAY_SECONDS 設定，0 為立即。")
    print("          Codex 無法查詢執行狀態時，改發「Approval Status Unknown」（可能在等待授權，無法確認）的通知。")
    print("等待回應：Claude 的提問與等待輸入、Codex 的結構化問題；一般文字問句不偵測。")
    print("異常停止：依 Antigravity 與 Pi 的錯誤／終止原因辨識，其他工具未提供對應訊號。")
    print("交件單：交接迴圈交給下一階段、退回與迴圈完成，缺少設定時為開；「需要你處理」一律送出。")
    print("Codex 的授權與同步問題由 hook 觸發的暫時檢查器判斷，輪次結束即退出；")
    print("需要 Python 3 與專用環境中的 websocket-client，不修改全域 Python。")
    print("若介面或 hook 不支援，狀態畫面會列出限制；勾選不等於已實測可用。")


def edit_notify_types(config: Config, settings: dict[str, str]) -> Draft | None:
    draft = init_notify_draft(config, settings)
    while True:
        show_notify_draft(draft)
        print("\n輸入編號切換；h 說明；s 儲存；q 放棄")
        print("舊版快速預設：all / attention_required（選取即確認此預設）")
        try:
            choice = read_prompt("選擇：")
        except EOFError:
            choice = "q"
        if choice in ("1", "2", "3", "4", "5", "6", "7"):
            key = KEYS[int(choice) - 1]
            draft.values[key] = "false" if draft.values[key] == "true" else "true"
        elif choice in ("h", "H"):
            show_notify_help(draft.delay)
        elif choice in ("q", "Q"):
            print("已取消，未儲存。")
            return None
        elif choice in ("s", "S"):
            print("── 儲存摘要 ──")
            show_notify_draft(draft)
            if any(draft.values[key] == "true" for key in ("NOTIFY_AUTHORIZATION", "NOTIFY_USER_INPUT")):
                print("將部署 Codex 按需檢查器與專用 Python 環境；原本的授權流程不變。")
            try:
                if read_prompt("儲存以上設定？[y/N]：") in ("y", "Y"):
                    return draft
            except EOFError:
                return None
        elif choice in ("all", "attention_required"):
            draft.level = choice
            draft.values["NOTIFY_COMPLETION"] = "true" if choice == "all" else "false"
            print("── 儲存摘要：套用層級預設；只改變工作結束 ──")
            show_notify_draft(draft)
            return draft
        else:
            print("請輸入畫面上的編號或指令。")


def save_notify_draft(config: Config, draft: Draft, extra: dict[str, str] | None = None) -> None:
    config.update_keys({**(extra or {}), "NOTIFY_LEVEL": draft.level, **draft.values},
                       drop=LEGACY_CATEGORY_KEYS)
