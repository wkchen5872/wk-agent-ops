---
type: Reference
title: Antigravity CLI Hook 整合
description: Antigravity 完成與授權觀察整合方式及分支檢查邊界。
tags: [hooks, antigravity, workflow, notifications]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# Antigravity CLI Hook 整合

Antigravity 目前僅由 Telegram 通知使用原生 Hook／狀態列整合；OpenSpec 分支檢查不安裝廣泛的 Shell Hook，而是直接由 `docs/agent-protocol.md` 規範的 Agent guard 執行 `opsx-branch <change-id>`。

## 本專案使用的設定

| 功能 | 設定位置 | 事件／來源 | 行為摘要 |
|---|---|---|---|
| 完成／停止通知 | `~/.gemini/config/hooks.json` | named `Stop` hook | 僅於 `fullyIdle=true` 時依 `terminationReason` 分類結果（回傳 `{"decision":"stop"}`） |
| 授權等待觀察 | `~/.gemini/antigravity-cli/settings.json` | `statusLine.command` | 監聽 `tool_confirmation_pending: true`，套用 30 秒延遲確認（以欄位消失或 `Stop` 作為解除證據） |
| OpenSpec 分支檢查 | managed `docs/agent-protocol.md` | Agent action | `opsx-branch` 失敗即停止 OpenSpec 動作 |

> 核准與授權觀察的實測邊界（欄位消失、`Esc` 不觸發 `Stop`、600 秒重武裝與 `statusLine` 衝突保留）詳見 [通知系統架構與整合原理](/docs/notify/architecture.md)。

## 安裝與狀態

```bash
python3 scripts/notify/telegram/setup.py install
python3 scripts/notify/telegram/setup.py update status
```

`status` 會分開回報 completion 與 approval 狀態；若 `~/.gemini/antigravity-cli/settings.json` 已有其他 `statusLine.command`，安裝程式會保留原設定並回報 conflict。

## 相關文件

- [Provider Hook 整合總覽](/docs/hooks/index.md)
- [Telegram 通知設定與操作手冊](/docs/notify/telegram.md)
- [通知系統架構與整合原理](/docs/notify/architecture.md)（[SVG 架構圖](/docs/notify/diagrams/notify-architecture.svg)）
- [OpenSpec、Git 與 Session 邊界](/docs/workflow/concepts.md)
