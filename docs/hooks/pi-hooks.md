---
type: Reference
title: Pi Extension 整合
description: Pi 全域 Extension 的管理方式、通知條件、Ownership 保護與安裝移除步驟。
tags: [hooks, pi, notifications, telegram]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# Pi Extension 整合

Pi 沒有可登記指令的 hook 設定檔，而是於啟動時自動載入 `~/.pi/agent/extensions/*.ts`（可透過 `PI_CODING_AGENT_DIR` 變更根目錄）。本專案為 Pi 安裝兩個彼此獨立的 extension：

| 檔案 | 安裝入口 | 用途 |
|---|---|---|
| `ai-notify.ts` | `python3 scripts/notify/telegram/setup.py install`、`setup.py update fix-hooks` | Telegram 通知（本文件） |
| `wk-handoff.ts` | `scripts/handoff/install.sh` | 交接迴圈路由與 worktree 信任，見 [Agent Handoff 指南](/docs/agent-handoff/README.md) |

## 通知事件與觸發範圍

`scripts/notify/pi/ai-notify.ts` 僅做事件轉接，以 detached 背景程序執行 `python3 ~/.config/ai-notify/hooks/telegram-notify.py <event> Pi`（任何失敗皆靜默忽略，絕不阻塞 Pi）。

- **觸發事件**：僅於 `agent_settled`（完成結算，避免 `agent_end` 後自動重試造成誤報）送出 `pi-stop:completed`／`pi-stop:error`（`aborted` 靜默），以及執行中開啟 UI 選單（`ui_prompt_start`）時送出 `pi-question`。
- **無授權通知**：Pi 原生無命令授權攔截機制，純文字提問亦不偵測。
- **僅限互動主 Session**：嚴格檢查 `ctx.mode === 'tui'` 且無 `PI_SUBAGENT_PARENT_SESSION`，靜默排除 `pi -p`、`--mode json`、`--mode rpc` 與 pstack subagent。
- **隱私邊界**：僅傳遞 `hook_event_name`、`session_id`、`cwd`、`stop_reason` 與 `model`（`ctx.model.id`），提示內容與錯誤原文不離開 Pi。

## 安裝、更新與 Ownership 保護

前置條件：已執行過 Telegram 通知安裝，且本機有 `pi` 指令或 Pi agent 目錄。

```bash
python3 scripts/notify/telegram/setup.py update fix-hooks # 安裝或修復 ai-notify.ts
python3 scripts/notify/telegram/setup.py update status    # 查看 Pi 註冊狀態
```

- 已開啟的 Pi Session 須執行 **`/reload`**（或重開）才會載入變更。
- **擁有標記保護**：檔案首行帶有 `// managed by wk-agent-ops ai-notify`。安裝與移除程式只操作帶此標記的一般檔案；若已存在無標記的自訂檔案或符號連結，將保留不動並於 `status` 顯示 `unavailable`。
- **移除**：執行 `python3 scripts/notify/telegram/setup.py uninstall` 或手動刪除 `ai-notify.ts` 後執行 `/reload`。

## 常見問題

- **Pi 完成一輪卻沒有通知**：檢查 `setup.py update status` 是否為 `registered`（否則執行 `fix-hooks` 並 `/reload`）；確認非 `pi -p`／subagent、非按 `Esc` 中止，且 `NOTIFY_COMPLETION` 未關閉（見 [Telegram 通知手冊](/docs/notify/telegram.md)）。
- **`status` 顯示 `unavailable`**：`~/.pi/agent/extensions/ai-notify.ts` 為自訂檔案或 symlink；移走或改名後重跑 `fix-hooks`。
