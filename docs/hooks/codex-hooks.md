---
type: Reference
title: Codex Hook 整合
description: Codex hook 註冊位置、兩階段啟用流程與 wk-agent-ops 事件對應。
tags: [hooks, codex, workflow, notifications]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# Codex Hook 整合

## 設定位置與兩階段啟用

`wk-agent-ops` 將 Codex hooks 寫入 `~/.codex/hooks.json`。寫入成功只代表 **configured**；每個 hook 還必須開啟新 Codex Session，在 `/hooks` 面板完成兩項動作才會執行：

1. 確認顯示為 `Trust: Trusted`。
2. 將 `[ ] Hook 1` 切換為 `[x] Hook 1`。

面板會自動保存狀態；未信任或未勾選時，設定檔存在但不會執行。

## 已註冊的事件

| 功能 | 事件 | Matcher | 執行腳本 |
|---|---|---|---|
| OpenSpec 分支相容 | `PostToolUse` | `Bash` | `~/.config/wk-workflow/hooks/openspec-branch-creator.sh` |
| Handoff 交接派送 | `Stop` | 無 | `~/.config/wk-workflow/handoff/handoff-route` |
| Telegram 完成通知 | `Stop` | 無 | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |
| Telegram 操作確認與檢查 | `PermissionRequest` | 無 | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |
| Telegram 同步問題檢查 | `PreToolUse` | `^(request_user_input\|request_user_input_async)$` | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |
| Telegram 非同步問題通知 | `PostToolUse` | `^request_user_input_async$` | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |

- **OpenSpec hook**：正規化 Codex payload、忽略失敗的 tool execution，並交由 `opsx-branch` 處理；正式流程仍以 Agent-mediated branch guard 為主。
- **Handoff hook**：於輪次結束時判定交接狀態。Codex 角色可在 `.agent-handoff/roles.yaml` 選用 `profile: handoff-net`（由 `scripts/handoff/install.sh` 缺少時建立 `~/.codex/handoff-net.config.toml`）。
- **Telegram hook**：所有 handler 皆回傳中立 `{}`，絕不干預執行。`PermissionRequest` 僅啟動按需檢查器並套用 30 秒延遲確認（終端機啟動的 Codex 不在 daemon 中，無法確認時會送 `Approval Status Unknown`），詳見 [通知系統架構與整合原理](/docs/notify/architecture.md)。

## `/hooks` 顯示名稱（`statusMessage`）

`/hooks` 以 handler 的 `statusMessage` 作為名稱，本專案註冊的六個 handler 預設名稱如下：

| 功能 | 事件 | 預設 `statusMessage` | 安裝／修復指令（於 repo 根目錄） |
|---|---|---|---|
| Telegram 完成 | `Stop` | `Telegram 完成通知` | `python3 scripts/notify/telegram/setup.py install`、`setup.py update fix-hooks` |
| Telegram 操作確認與檢查 | `PermissionRequest` | `Telegram 操作確認與等待檢查` | 同上 |
| Telegram 同步問題檢查 | `PreToolUse` | `Telegram 同步問題等待檢查` | 同上 |
| Telegram 非同步問題 | `PostToolUse` | `Telegram 非同步問題通知` | 同上 |
| OpenSpec 分支相容 | `PostToolUse` | `OpenSpec 規劃分支檢查` | `bash scripts/workflow/openspec-branch-creator/install.sh` |
| Agent 交接 | `Stop` | `Agent 交接派送` | `bash scripts/handoff/install.sh` |

- 一般重跑安裝程式只會在名稱缺少或空白時補上預設值，保留非空白的自訂名稱；`setup.py update fix-hooks` 則會重建 Telegram handler 並重設為預設名稱。
- 新增或改變名稱會變更 hook 定義，須重新開啟 Codex Session 至 `/hooks` 重新信任並勾選。

## 檢查與修復

```bash
python3 scripts/notify/telegram/setup.py update status
python3 scripts/notify/telegram/setup.py update fix-hooks
```

`status` 只能確認 `hooks.json` 註冊、依賴與 daemon 連線，無法從外部讀取 `/hooks` 的信任與勾選狀態。

## 相關文件

- [Provider Hook 整合總覽](/docs/hooks/index.md)
- [Agent Handoff 交接迴圈指南](/docs/agent-handoff/README.md)
- [Telegram 通知設定與操作手冊](/docs/notify/telegram.md)
- [通知系統架構與整合原理](/docs/notify/architecture.md)
- [Workflow 腳本手冊](/scripts/workflow/README.md)
- [Codex hooks 官方文件](https://learn.chatgpt.com/docs/hooks)
- [Codex App Server](https://learn.chatgpt.com/docs/app-server)
