---
type: Reference
title: AI CLI 通知系統文件導覽
description: 支援 Claude Code、Codex、Antigravity CLI、Pi 與 Copilot CLI 的通知設定、架構與擴充入口。
tags: [notifications, telegram, hooks, index]
generated: { by: Codex/GPT-6, at: "2026-12-03T22:52:26+08:00" }
---

# AI CLI 通知系統（`ai-notify`）

`ai-notify` 透過本機 Hook 或全域 Extension，將 Claude Code、Codex、Antigravity CLI、Pi、Copilot CLI 的事件送到 Telegram。各宿主可觸發的通知不同，授權等待預設延遲 30 秒再檢查。

---

## 快速安裝

在 repo 根目錄執行。需要 Python 3.9 以上、Bash 與 curl。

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
| [通知系統架構與整合原理](architecture.md) | [架構與流程圖](diagrams/notify-architecture.svg)、Python Hook 資料流、各宿主的等待判斷與派送規則 |
| [Provider 擴充指南（維護者）](../../scripts/notify/README.md) | `scripts/notify/` 的模組分工、通知管道擴充與測試方式 |
| [Provider Hooks 總覽](../hooks/index.md) | 各 AI 工具的 Hook 註冊位置與生命週期對照 |
