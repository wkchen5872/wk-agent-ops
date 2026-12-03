---
type: Reference
title: AI CLI 通知系統文件導覽
description: 支援 Claude Code、Codex、Antigravity CLI、Pi 與 Copilot CLI 的通知設定、架構與擴充入口。
tags: [notifications, telegram, hooks, index]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:14:00+08:00 }
---

# AI CLI 通知系統（`ai-notify`）

當 Claude Code、Codex、Antigravity CLI、Pi 或 Copilot CLI 完成任務、等待授權或輸入、或異常停止時，透過本機 Hook 或全域 Extension 即時發送通知（目前支援 **Telegram**）。

---

## 快速安裝

```bash
# 互動式安裝精靈（推薦）
python3 scripts/notify/telegram/setup.py install

# 或在 Claude Code 內執行
/notify-setup
```

---

## 文件導覽

| 文件 | 說明內容 |
|---|---|
| [Telegram 通知設定與操作手冊](telegram.md) | 安裝步驟、Codex `/hooks` 啟用檢查、通知開關、自訂範本、測試、移除與疑難排解 |
| [通知系統架構與整合原理](architecture.md) | 系統架構圖、Hook 事件資料流、各 Provider 整合細節、30 秒延遲授權狀態機與安全設計 |
| [Provider 擴充指南（維護者）](../../scripts/notify/README.md) | 如何在 `scripts/notify/` 新增第二個通知管道（例如 Line Notify、Slack）與測試套件 |
| [Provider Hooks 總覽](../hooks/index.md) | 各 AI 工具的 Hook 註冊位置與生命週期對照 |
