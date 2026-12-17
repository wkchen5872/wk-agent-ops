---
type: Reference
title: Claude Code Hook 整合
description: Claude Code hook 設定位置、註冊事件與 wk-agent-ops 的 Ownership 邊界。
tags: [hooks, claude-code, workflow, notifications]
generated: { by: Antigravity/Gemini 4 Hydrogen, at: 2026-12-02T14:36:00+08:00 }
---

# Claude Code Hook 整合

本文件只描述 `wk-agent-ops` 實際安裝的 Claude Code hooks；完整官方事件規格請以 Claude Code 文件為準。

## 設定位置

所有 user-level hooks 寫入 `~/.claude/settings.json`。安裝程式只增刪自己擁有的 command，不覆蓋其他 hook groups。

## 已註冊的事件

| 功能 | 事件 | Matcher | 執行腳本 |
|---|---|---|---|
| OpenSpec 分支相容 | `PostToolUse` | `Bash` | `~/.config/wk-workflow/hooks/openspec-branch-creator.sh` |
| Handoff 交接派送 | `Stop` | 無 | `~/.config/wk-workflow/handoff/handoff-route` |
| Telegram 完成通知 | `Stop` | 無 | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |
| Telegram 異常停止通知 | `StopFailure` | 無 | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |
| Telegram 注意通知 | `Notification` | 無 | `python3 ~/.config/ai-notify/hooks/telegram-notify.py` |

- **OpenSpec hook** 是 fail-soft 相容層；正式 branch-first 規範仍是 Agent 在建立或繼續 change 前執行 `opsx-branch <change-id>`。
- **Handoff hook** 在交接輪次結束時讀取 `.agent-handoff/` 並派送下一棒；背景 subagent 或 workflow 仍在執行時，等它們結束後的下一次 `Stop` 才派送。
- **Telegram hook** 為背景通知（`async: true`、`timeout: 15`），絕不回傳批准或阻擋決策；授權延遲（預設 30 秒）、`AskUserQuestion` 即時轉譯與 `transcript_path` Model 顯示規則詳見 [通知系統架構與整合原理](/docs/notify/architecture.md)。

## 安裝與檢查

```bash
bash scripts/workflow/install.sh
bash scripts/handoff/install.sh
python3 scripts/notify/telegram/setup.py install
```

在 Claude Code 內執行 `/hooks` 可檢查載入狀態；重新註冊 Telegram hooks 可執行：

```bash
python3 scripts/notify/telegram/setup.py update fix-hooks
```

## 相關文件

- [Provider Hook 整合總覽](/docs/hooks/index.md)
- [Telegram 通知設定與操作手冊](/docs/notify/telegram.md)
- [通知系統架構與整合原理](/docs/notify/architecture.md)（[SVG 架構圖](/docs/notify/diagrams/notify-architecture.svg)）
- [Agent Handoff 交接迴圈指南](/docs/agent-handoff/README.md)
- [Workflow 腳本手冊](/scripts/workflow/README.md)
